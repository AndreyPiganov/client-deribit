from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from deribit_tracker.application.ports import PriceSourceError
from deribit_tracker.adapters.deribit import DeribitPriceClient
from deribit_tracker.domain.prices import Ticker


@pytest.fixture
def http_session():
    with patch("deribit_tracker.adapters.deribit.aiohttp.ClientSession") as session_factory:
        session = session_factory.return_value.__aenter__.return_value
        session.get = MagicMock()
        response = session.get.return_value.__aenter__.return_value
        response.raise_for_status = MagicMock()
        response.json = AsyncMock()
        yield session, response


def test_fetches_index_price_with_full_decimal_precision(http_session):
    session, response = http_session
    response.json.side_effect = lambda *, loads: loads(
        '{"result":{"index_price":32123.1234567890123456789,"estimated_delivery_price":19}}'
    )
    client = DeribitPriceClient("https://deribit.example/api/v2/")

    assert client.get_price(Ticker.BTC_USD) == Decimal("32123.1234567890123456789")
    session.get.assert_called_once_with(
        "https://deribit.example/api/v2/public/get_index_price",
        params={"index_name": "btc_usd"},
    )
    response.raise_for_status.assert_called_once()


def test_timeout_becomes_price_source_error(http_session):
    session, _ = http_session
    session.get.return_value.__aenter__.side_effect = TimeoutError
    client = DeribitPriceClient("https://deribit.example/api/v2")

    with pytest.raises(PriceSourceError, match="btc_usd"):
        client.get_price(Ticker.BTC_USD)


@pytest.mark.parametrize("body", [
    '{"error":{"code":1,"message":"Unavailable"}}',
    '{"result":{"index_price":"99.9"}}',
    '{"result":{"index_price":-1}}',
    '{"result":{"estimated_delivery_price":99}}',
    'malformed',
])
def test_rejects_invalid_exchange_responses(http_session, body):
    _, response = http_session
    response.json.side_effect = lambda *, loads: loads(body)

    with pytest.raises(PriceSourceError, match="eth_usd"):
        DeribitPriceClient("https://deribit.example/api/v2").get_price(Ticker.ETH_USD)
