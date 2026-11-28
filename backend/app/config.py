"""Runtime configuration shared by the API and container deployment."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    database_url: str
    cors_origins: list[str]


def get_settings() -> Settings:
    origins = os.getenv("BACKEND_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://medtwinai:change-me-for-local-development@localhost:5432/medtwinai",
        ),
        cors_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
    )
