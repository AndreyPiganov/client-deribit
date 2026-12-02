from sqlalchemy import text
from sqlalchemy.engine import Engine


def prune_delivered_messages(engine: Engine, queue: str) -> int:
    """Keep seven days of delivered messages for this collector's queue."""
    statement = text("""
        DELETE FROM kombu_message
        WHERE visible IS FALSE
          AND timestamp < (CURRENT_TIMESTAMP AT TIME ZONE 'UTC') - INTERVAL '7 days'
          AND queue_id = (SELECT id FROM kombu_queue WHERE name = :queue)
    """)
    with engine.begin() as connection:
        return connection.execute(statement, {"queue": queue}).rowcount
