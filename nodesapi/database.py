from collections.abc import Generator

from sqlalchemy import create_engine
from sqlmodel import Session

from nodesapi.config import settings

engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
    pool_recycle=300,
)


def get_session() -> Generator[Session]:
    """Dependency that provides a database session."""
    with Session(engine) as session:
        yield session
