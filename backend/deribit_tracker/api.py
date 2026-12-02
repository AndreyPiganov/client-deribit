from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, field_serializer

from deribit_tracker.application import ReadPrices
from deribit_tracker.domain import PriceQuote, Ticker


class QuoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticker: Ticker
    price: Decimal
    timestamp: int

    @field_serializer("price")
    def format_price(self, price: Decimal) -> str:
        return format(price, "f")


def create_api(
    read_prices: ReadPrices,
    lifespan: Callable[[FastAPI], AbstractAsyncContextManager[None]] | None = None,
) -> FastAPI:
    app = FastAPI(title="Deribit Index Prices", lifespan=lifespan)

    @app.get("/prices", response_model=list[QuoteResponse])
    def history(ticker: Ticker) -> list[PriceQuote]:
        return read_prices.history(ticker)

    @app.get("/prices/latest", response_model=QuoteResponse)
    def latest(ticker: Ticker) -> PriceQuote:
        quote = read_prices.latest(ticker)
        if quote is None:
            raise HTTPException(status_code=404, detail="No prices recorded for this ticker")
        return quote

    @app.get("/prices/by-date", response_model=list[QuoteResponse])
    def by_date(
        ticker: Ticker,
        day: Annotated[str, Query(alias="date", pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")],
    ) -> list[PriceQuote]:
        try:
            calendar_day = date.fromisoformat(day)
        except ValueError as error:
            raise HTTPException(status_code=422, detail="Invalid calendar date") from error
        return read_prices.by_date(ticker, calendar_day)

    return app
