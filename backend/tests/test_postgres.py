import os
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from deribit_tracker.adapters.broker import prune_delivered_messages
from deribit_tracker.adapters.postgres import PostgresPriceRepository
from deribit_tracker.application.use_cases import ReadPrices
from deribit_tracker.domain.prices import PriceQuote, Ticker
from deribit_tracker.entrypoints.settings import Settings


@pytest.fixture
def database():
    if os.environ.get("RUN_POSTGRES_TESTS") != "1":
        pytest.skip("Set RUN_POSTGRES_TESTS=1 against an initialized Compose database")
    engine = create_engine(
        Settings.from_env().database_url,
        poolclass=StaticPool,
        connect_args={"options": "-c search_path=pg_temp"},
    )
    try:
        with engine.begin() as connection:
            for table in ("price_quotes", "kombu_queue", "kombu_message"):
                connection.exec_driver_sql(
                    f"CREATE TEMP TABLE {table} (LIKE public.{table} INCLUDING ALL)"
                )
        yield engine
    finally:
        engine.dispose()


def test_price_repository_against_postgres(database):
    repo = PostgresPriceRepository(database)
    day_start = 1735689600  # 2025-01-01 00:00:00 UTC
    btc = Ticker.BTC_USD
    first = PriceQuote(btc, Decimal("98765.1234567890123456789"), day_start)
    last = PriceQuote(btc, Decimal("99999.01"), day_start + 86399)
    before = PriceQuote(btc, Decimal("98000"), day_start - 1)
    after = PriceQuote(btc, Decimal("100000"), day_start + 86400)
    ether = PriceQuote(Ticker.ETH_USD, Decimal("3012.55"), day_start)
    assert repo.latest(btc) is None
    for quote in (last, first, before, after, ether):
        repo.save(quote)
    repo.save(PriceQuote(btc, Decimal("1"), day_start))

    assert repo.history(btc) == [after, last, first, before]
    assert repo.latest(btc) == after
    assert ReadPrices(repo).by_date(btc, date(2025, 1, 1)) == [last, first]
    assert repo.history(Ticker.ETH_USD) == [ether]


def test_pruning_preserves_pending_recent_and_other_queue_messages(database):
    with database.begin() as connection:
        connection.execute(text("INSERT INTO kombu_queue (id, name) VALUES (1, 'prices'), (2, 'other')"))
        connection.execute(text("""
            INSERT INTO kombu_message (id, queue_id, visible, timestamp, payload, version)
            VALUES
              (1, 1, false, CURRENT_TIMESTAMP - INTERVAL '8 days', '{}', 1),
              (2, 1, true,  CURRENT_TIMESTAMP - INTERVAL '8 days', '{}', 1),
              (3, 1, false, CURRENT_TIMESTAMP, '{}', 1),
              (4, 2, false, CURRENT_TIMESTAMP - INTERVAL '8 days', '{}', 1)
        """))

    assert prune_delivered_messages(database, "prices") == 1
    assert prune_delivered_messages(database, "prices") == 0
    with database.connect() as connection:
        assert connection.scalars(text("SELECT id FROM kombu_message ORDER BY id")).all() == [2, 3, 4]
