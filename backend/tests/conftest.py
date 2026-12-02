from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from deribit_tracker.adapters.http import price_router
from deribit_tracker.application.use_cases import ReadPrices
from deribit_tracker.domain.prices import PriceQuote, Ticker


class MemoryPriceRepository:
    def __init__(self) -> None:
        self.quotes: list[PriceQuote] = []

    def save(self, quote: PriceQuote) -> None:
        self.quotes.append(quote)

    def history(self, ticker: Ticker) -> list[PriceQuote]:
        return sorted(
            (quote for quote in self.quotes if quote.ticker == ticker),
            key=lambda quote: quote.timestamp,
            reverse=True,
        )

    def latest(self, ticker: Ticker) -> PriceQuote | None:
        return next(iter(self.history(ticker)), None)

    def between(self, ticker: Ticker, start: int, end: int) -> list[PriceQuote]:
        return [quote for quote in self.history(ticker) if start <= quote.timestamp < end]


@pytest.fixture
def repository() -> MemoryPriceRepository:
    return MemoryPriceRepository()


@pytest.fixture
def client(repository: MemoryPriceRepository) -> Iterator[TestClient]:
    app = FastAPI()
    app.include_router(price_router(ReadPrices(repository)))
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def seed_history(repository: MemoryPriceRepository) -> None:
    for ticker, price, timestamp in [
        (Ticker.BTC_USD, "80.01", 1735689599),
        (Ticker.BTC_USD, "82.02", 1735689600),
        (Ticker.ETH_USD, "31.20", 1735689600),
        (Ticker.BTC_USD, "84.03", 1735775999),
        (Ticker.BTC_USD, "85.04", 1735776000),
    ]:
        repository.save(PriceQuote(ticker, Decimal(price), timestamp))
