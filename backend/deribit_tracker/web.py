from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine

from deribit_tracker.api import create_api
from deribit_tracker.application import ReadPrices
from deribit_tracker.postgres import PostgresPriceRepository
from deribit_tracker.settings import Settings


def create_app() -> FastAPI:
    engine = create_engine(Settings.from_env().database_url, pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()

    return create_api(ReadPrices(PostgresPriceRepository(engine)), lifespan=lifespan)
