"""SQLAlchemy database foundation; tables and migrations are introduced in Phase 2."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    """Base class for future persisted models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides one database session per request."""
    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()
