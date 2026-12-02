from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, field_serializer

from deribit_tracker.application.use_cases import ReadPrices
from deribit_tracker.domain.prices import PriceQuote, Ticker


class QuoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticker: Ticker
    price: Decimal
    timestamp: int

    @field_serializer("price")
    def format_price(self, price: Decimal) -> str:
        return format(price, "f")


def price_router(read_prices: ReadPrices) -> APIRouter:
    router = APIRouter(prefix="/prices", tags=["prices"])

    @router.get("", response_model=list[QuoteResponse])
    def history(ticker: Ticker) -> list[PriceQuote]:
        return read_prices.history(ticker)

    @router.get("/latest", response_model=QuoteResponse, responses={404: {"description": "No prices recorded"}})
    def latest(ticker: Ticker) -> PriceQuote:
        quote = read_prices.latest(ticker)
        if quote is None:
            raise HTTPException(status_code=404, detail="No prices recorded for this ticker")
        return quote

    @router.get("/by-date", response_model=list[QuoteResponse])
    def by_date(
        ticker: Ticker,
        day: Annotated[str, Query(alias="date", pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")],
    ) -> list[PriceQuote]:
        try:
            calendar_day = date.fromisoformat(day)
        except ValueError as error:
            raise HTTPException(status_code=422, detail="Invalid calendar date") from error
        return read_prices.by_date(ticker, calendar_day)

    return router
