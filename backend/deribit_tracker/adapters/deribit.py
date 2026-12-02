import asyncio
import json
from decimal import Decimal
from functools import partial

import aiohttp

from deribit_tracker.application.ports import PriceSourceError
from deribit_tracker.domain.prices import Ticker


class DeribitPriceClient:
    def __init__(self, base_url: str, timeout_seconds: float = 5) -> None:
        self._endpoint = f"{base_url.rstrip('/')}/public/get_index_price"
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    def get_price(self, ticker: Ticker) -> Decimal:
        return asyncio.run(self._fetch_price(ticker))

    async def _fetch_price(self, ticker: Ticker) -> Decimal:
        try:
            async with aiohttp.ClientSession(timeout=self._timeout) as session:
                async with session.get(self._endpoint, params={"index_name": ticker.value}) as response:
                    response.raise_for_status()
                    payload = await response.json(
                        loads=partial(json.loads, parse_float=Decimal, parse_int=Decimal)
                    )
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            raise PriceSourceError(f"Deribit request for {ticker} failed: {error}") from error

        if not isinstance(payload, dict):
            raise PriceSourceError(f"Deribit returned an invalid response for {ticker}")
        if "error" in payload:
            raise PriceSourceError(f"Deribit returned a JSON-RPC error for {ticker}: {payload['error']}")

        result = payload.get("result")
        price = result.get("index_price") if isinstance(result, dict) else None
        if not isinstance(price, Decimal) or not price.is_finite() or price <= 0:
            raise PriceSourceError(f"Deribit returned an invalid index price for {ticker}")
        return price
