from decimal import Decimal
from unittest.mock import Mock

import pytest

from deribit_tracker.application.ports import PriceSourceError
from deribit_tracker.application.use_cases import CollectPrice
from deribit_tracker.domain.prices import PriceQuote, Ticker


def test_collect_saves_index_price_and_measurement_time(repository):
    source = Mock()
    source.get_price.return_value = Decimal("99812.12345")
    collector = CollectPrice(source, repository, lambda: 1735689601)

    collector.execute(Ticker.BTC_USD)

    source.get_price.assert_called_once_with(Ticker.BTC_USD)
    assert repository.quotes == [PriceQuote(Ticker.BTC_USD, Decimal("99812.12345"), 1735689601)]


def test_failure_for_one_ticker_does_not_prevent_later_collections(repository):
    source = Mock()
    source.get_price.side_effect = [PriceSourceError("timeout"), Decimal("123.49"), Decimal("99000")]
    collector = CollectPrice(source, repository, lambda: 1735689601)

    with pytest.raises(PriceSourceError):
        collector.execute(Ticker.BTC_USD)
    assert repository.quotes == []

    collector.execute(Ticker.ETH_USD)
    collector.execute(Ticker.BTC_USD)
    assert [quote.ticker for quote in repository.quotes] == [Ticker.ETH_USD, Ticker.BTC_USD]
