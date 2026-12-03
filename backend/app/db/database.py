"""SQLite engine and session management."""

from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    get_settings().resolved_database_url, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


@event.listens_for(engine, "connect")
def _enable_foreign_keys(connection, _record) -> None:
    connection.execute("PRAGMA foreign_keys=ON")


def init_db() -> None:
    """Create missing tables. Does not migrate changed ones: delete the dev DB for now."""
    from app.db import models  # noqa: F401  (registers tables)

    Base.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
