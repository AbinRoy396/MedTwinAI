"""Runtime configuration shared by the API and container deployment."""

from dataclasses import dataclass, field
import os
from pathlib import Path
import stat


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    cors_origins: list[str]


def get_settings() -> Settings:
    origins = os.getenv("BACKEND_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    try:
        database_secret = read_secret("DATABASE_URL")
    except ValueError:
        raise RuntimeError("invalid_database_configuration") from None
    return Settings(
        database_url=database_secret or
        "postgresql+psycopg://medtwinai:change-me-for-local-development@localhost:5432/medtwinai",
        cors_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
    )


def read_secret(name: str, *, file_only: bool = False) -> str | None:
    inline, filename = os.getenv(name), os.getenv(name + "_FILE")
    if (inline is not None and filename is not None) or (file_only and inline is not None):
        raise ValueError("invalid_secret_source")
    if filename is None:
        if inline is not None and not inline.strip():
            raise ValueError("invalid_secret_source")
        return inline
    try:
        path = Path(filename)
        if not path.is_absolute():
            raise ValueError
        # Inspect the opened file so a FIFO cannot stall preflight and a
        # path replacement cannot substitute a non-regular secret source.
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags), "rb") as source:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise ValueError
            value = source.read(8193)
        if len(value) > 8192 or not value.strip():
            raise ValueError
        return value.decode("utf-8").strip()
    except (OSError, ValueError):
        raise ValueError("invalid_secret_source") from None
