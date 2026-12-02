from decimal import Decimal
from typing import Protocol

from deribit_tracker.domain.prices import PriceQuote, Ticker


class PriceSourceError(Exception):
    """The price source did not return a usable index price."""


class IndexPriceSource(Protocol):
    def get_price(self, ticker: Ticker) -> Decimal: ...


class PriceRepository(Protocol):
    def save(self, quote: PriceQuote) -> None: ...

    def history(self, ticker: Ticker) -> list[PriceQuote]: ...

    def latest(self, ticker: Ticker) -> PriceQuote | None: ...

    def between(self, ticker: Ticker, start: int, end: int) -> list[PriceQuote]: ...
