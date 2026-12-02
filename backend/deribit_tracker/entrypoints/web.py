from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine

from deribit_tracker.adapters.http import price_router
from deribit_tracker.application.use_cases import ReadPrices
from deribit_tracker.adapters.postgres import PostgresPriceRepository
from deribit_tracker.entrypoints.settings import Settings


def create_app() -> FastAPI:
    engine = create_engine(Settings.from_env().database_url, pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Deribit Index Prices", lifespan=lifespan)
    app.include_router(price_router(ReadPrices(PostgresPriceRepository(engine))))
    return app
