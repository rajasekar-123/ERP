from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

_engine: AsyncEngine | None = None
_maker: async_sessionmaker[AsyncSession] | None = None


def init_engine(url: str | None = None) -> AsyncEngine:
    global _engine, _maker
    _engine = create_async_engine(url or get_settings().database_url, future=True)
    _maker = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine


def get_engine() -> AsyncEngine:
    return _engine or init_engine()


async def get_session() -> AsyncIterator[AsyncSession]:
    """One transaction per request: commit on success, roll back on any error."""
    get_engine()
    assert _maker is not None
    async with _maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def set_tenant(session: AsyncSession, company_id: str) -> None:
    """Feed PostgreSQL RLS policies for the current transaction. No-op on other dialects."""
    if session.bind.dialect.name == "postgresql":
        await session.execute(text("SELECT set_config('app.company_id', :c, true)"), {"c": company_id})
