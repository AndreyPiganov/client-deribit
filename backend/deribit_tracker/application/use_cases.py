from collections.abc import Callable
from datetime import UTC, date, datetime, time

from deribit_tracker.application.ports import IndexPriceSource, PriceRepository
from deribit_tracker.domain.prices import PriceQuote, Ticker


class CollectPrice:
    def __init__(
        self,
        source: IndexPriceSource,
        repository: PriceRepository,
        unix_time: Callable[[], int],
    ) -> None:
        self._source = source
        self._repository = repository
        self._unix_time = unix_time

    def execute(self, ticker: Ticker) -> None:
        price = self._source.get_price(ticker)
        self._repository.save(PriceQuote(ticker, price, self._unix_time()))


class ReadPrices:
    def __init__(self, repository: PriceRepository) -> None:
        self._repository = repository

    def history(self, ticker: Ticker) -> list[PriceQuote]:
        return self._repository.history(ticker)

    def latest(self, ticker: Ticker) -> PriceQuote | None:
        return self._repository.latest(ticker)

    def by_date(self, ticker: Ticker, day: date) -> list[PriceQuote]:
        start = int(datetime.combine(day, time.min, tzinfo=UTC).timestamp())
        return self._repository.between(ticker, start, start + 86_400)
