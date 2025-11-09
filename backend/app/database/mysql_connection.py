"""
MySQL database connection and session management
"""

from typing import AsyncGenerator, Callable

from app.core.config import settings
from app.core.logging import get_logger
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base

logger = get_logger(__name__)

# Create async engine for MySQL
mysql_engine = create_async_engine(
    settings.products_db.url,
    echo=settings.global_.sql_debug_mode,
    pool_pre_ping=True,
    pool_recycle=300,
)

# Create async session factory for MySQL
AsyncMySQLSessionLocal = async_sessionmaker(
    mysql_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Create declarative base for MySQL models
MySQLBase = declarative_base()


async def get_mysql_db() -> AsyncGenerator:
    """Dependency to get MySQL database session"""
    async with AsyncMySQLSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error("MySQL database session error", error=str(e))
            raise
        finally:
            await session.close()


def mysql_db_provider() -> Callable[[], AsyncGenerator]:
    """Return a callable to be used as async context manager provider for MySQL sessions."""

    async def _provider():
        async with AsyncMySQLSessionLocal() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    return _provider


async def init_mysql_db():
    """Initialize MySQL database tables (if needed)"""
    # For a read-only catalog, we might not need to create tables programmatically
    # if the schema is managed externally.
    # If we need to create tables, we'd define models using MySQLBase.
    # Test connection by executing a simple query
    try:
        async with mysql_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("MySQL database initialization (read-only catalog)")
    except Exception as e:
        logger.error(f"Failed to connect to MySQL database: {e}")
        raise


async def close_mysql_db():
    """Close MySQL database connections"""
    try:
        await mysql_engine.dispose()
        logger.info("MySQL database connections closed")
    except Exception as e:
        logger.error("Error closing MySQL database connections", error=str(e))
