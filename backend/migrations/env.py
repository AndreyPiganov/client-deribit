from alembic import context
from sqlalchemy import create_engine, pool

from deribit_tracker.adapters.postgres import create_price_quotes_table
from deribit_tracker.entrypoints.settings import Settings


def include_name(name, type_, parent_names) -> bool:
    # Kombu creates and maintains its own tables alongside the application's.
    return type_ != "table" or name not in {"kombu_message", "kombu_queue"}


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
            context.configure(connection=connection, target_metadata=metadata, include_name=include_name)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
