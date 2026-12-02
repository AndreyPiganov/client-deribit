from dataclasses import dataclass
from os import environ

from sqlalchemy import URL


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: URL
    deribit_base_url: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=URL.create(
                "postgresql+psycopg",
                username=environ.get("POSTGRES_USER", "deribit"),
                password=environ["POSTGRES_PASSWORD"],
                host=environ.get("POSTGRES_HOST", "localhost"),
                port=int(environ.get("POSTGRES_PORT", "5432")),
                database=environ.get("POSTGRES_DB", "deribit"),
                query={"connect_timeout": "5"},
            ),
            deribit_base_url=environ.get(
                "DERIBIT_BASE_URL", "https://www.deribit.com/api/v2"
            ),
        )

    @property
    def broker_url(self) -> str:
        return f"sqla+{self.database_url.render_as_string(hide_password=False)}"
