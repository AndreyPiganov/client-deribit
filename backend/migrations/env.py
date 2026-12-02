from alembic import context
from sqlalchemy import create_engine, pool

from deribit_tracker.adapters.postgres import create_price_quotes_table
from deribit_tracker.entrypoints.settings import Settings


def run_migrations() -> None:
    metadata = create_price_quotes_table().metadata
    database_url = Settings.from_env().database_url
    if context.is_offline_mode():
        context.configure(url=database_url, target_metadata=metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_engine(database_url, poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
