from sqlalchemy import BigInteger, Column, MetaData, Numeric, Select, String, Table, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Engine, RowMapping

from deribit_tracker.domain.prices import PriceQuote, Ticker


def create_price_quotes_table() -> Table:
    return Table(
        "price_quotes",
        MetaData(),
        Column("ticker", String(7), primary_key=True),
        Column("timestamp", BigInteger, primary_key=True),
        Column("price", Numeric, nullable=False),
    )


class PostgresPriceRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        self._table = create_price_quotes_table()

    def save(self, quote: PriceQuote) -> None:
        statement = (
            insert(self._table)
            .values(ticker=quote.ticker.value, price=quote.price, timestamp=quote.timestamp)
            .on_conflict_do_nothing(index_elements=self._table.primary_key.columns)
        )

        with self._engine.begin() as connection:
            connection.execute(statement)

    def history(self, ticker: Ticker) -> list[PriceQuote]:
        return self._fetch_quotes(self._ordered_quotes(ticker))

    def latest(self, ticker: Ticker) -> PriceQuote | None:
        statement = self._ordered_quotes(ticker).limit(1)
        with self._engine.connect() as connection:
            row = connection.execute(statement).mappings().one_or_none()
            return None if row is None else _to_quote(row)

    def between(self, ticker: Ticker, start: int, end: int) -> list[PriceQuote]:
        timestamp = self._table.c.timestamp
        statement = self._ordered_quotes(ticker).where(timestamp >= start, timestamp < end)
        return self._fetch_quotes(statement)

    def _fetch_quotes(self, statement: Select) -> list[PriceQuote]:
        with self._engine.connect() as connection:
            rows = connection.execute(statement).mappings()
            return [_to_quote(row) for row in rows]

    def _ordered_quotes(self, ticker: Ticker) -> Select:
        return (
            select(self._table)
            .where(self._table.c.ticker == ticker.value)
            .order_by(self._table.c.timestamp.desc())
        )


def _to_quote(row: RowMapping) -> PriceQuote:
    return PriceQuote(Ticker(row["ticker"]), row["price"], row["timestamp"])
