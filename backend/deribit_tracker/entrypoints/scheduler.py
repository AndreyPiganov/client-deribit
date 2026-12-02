from argparse import ArgumentParser
from time import time

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import create_engine

from deribit_tracker.application.use_cases import CollectPrice
from deribit_tracker.adapters.deribit import DeribitPriceClient
from deribit_tracker.domain.prices import Ticker
from deribit_tracker.adapters.postgres import PostgresPriceRepository
from deribit_tracker.entrypoints.settings import Settings


def create_celery(settings: Settings, collector: CollectPrice | None = None) -> Celery:
    app = Celery("deribit_tracker", broker=settings.broker_url, set_as_current=False)
    task_name = "collect_index_price"
    app.conf.update(
        timezone="UTC",
        task_default_queue="deribit_prices",
        task_ignore_result=True,
        worker_enable_remote_control=False,
        beat_schedule={
            f"collect_{ticker.value}": {
                "task": task_name,
                "schedule": crontab(minute="*", app=app),
                "args": (ticker.value,),
                "options": {"expires": 50},
            }
            for ticker in Ticker
        },
    )

    if collector is not None:
        @app.task(name=task_name, shared=False)
        def collect_index_price(ticker: str) -> None:
            collector.execute(Ticker(ticker))

    return app


def main() -> int | None:
    parser = ArgumentParser(description="Run one process of the price collector")
    parser.add_argument("command", choices=("prepare", "beat", "worker"))
    command = parser.parse_args().command
    settings = Settings.from_env()

    if command == "prepare":
        with create_celery(settings) as app, app.connection_for_write() as connection:
            queue = app.amqp.queues[app.conf.task_default_queue]
            queue(connection.default_channel).declare()
        return None

    if command == "beat":
        with create_celery(settings) as app:
            return app.start(["beat", "--loglevel=INFO", "--schedule=/tmp/celerybeat-schedule"])

    engine = create_engine(settings.database_url, pool_pre_ping=True)
    try:
        collector = CollectPrice(
            DeribitPriceClient(settings.deribit_base_url),
            PostgresPriceRepository(engine),
            lambda: int(time()),
        )
        with create_celery(settings, collector) as app:
            return app.start(["worker", "--loglevel=INFO", "--pool=solo", "--concurrency=1"])
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
