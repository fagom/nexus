from functools import lru_cache

from sqlalchemy import Engine, create_engine

from nexus.settings import get_settings

LOCAL_USER_ID = "00000000-0000-0000-0000-000000000001"


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True, pool_size=5, max_overflow=5)


def psycopg_dsn(url: str) -> str:
    """SQLAlchemy URL → libpq DSN (for LangGraph's PostgresSaver)."""
    return url.replace("postgresql+psycopg://", "postgresql://", 1)
