"""
MySQL database connection and session management
"""

import asyncio
from typing import AsyncGenerator, Callable

from sqlalchemy.exc import DisconnectionError
from sqlalchemy.exc import TimeoutError as SQLTimeoutError
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base

from app.core.config import settings
from app.core.logging import get_logger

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
    """Dependency to get MySQL database session with retry mechanism"""
    retry_count = 0
    max_retries = 3

    while retry_count < max_retries:
        try:
            async with AsyncMySQLSessionLocal() as session:
                try:
                    yield session
                    break  # Success, exit retry loop
                except DisconnectionError as e:
                    await session.rollback()
                    logger.warning(
                        "MySQL connection error, retrying",
                        error=str(e),
                        retry_count=retry_count + 1,
                        max_retries=max_retries,
                    )
                    if retry_count < max_retries - 1:
                        retry_count += 1
                        await asyncio.sleep(
                            min(2**retry_count, 10)
                        )  # Exponential backoff
                        continue
                    else:
                        logger.error(
                            "MySQL connection failed after all retries",
                            error=str(e),
                        )
                        raise
                except SQLTimeoutError as e:
                    await session.rollback()
                    logger.error("MySQL timeout error", error=str(e))
                    raise
                except Exception as e:
                    await session.rollback()
                    logger.error("MySQL database session error", error=str(e))
                    raise
                finally:
                    # Session is automatically closed by async context manager
                    pass
        except Exception as e:
            if retry_count >= max_retries - 1:
                logger.error(
                    "Failed to create MySQL session after all retries",
                    error=str(e),
                )
                raise
            retry_count += 1
            await asyncio.sleep(min(2**retry_count, 10))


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
    logger.info("MySQL database initialization (read-only catalog)")


async def close_mysql_db():
    """Close MySQL database connections"""
    try:
        await mysql_engine.dispose()
        logger.info("MySQL database connections closed")
    except Exception as e:
        logger.error("Error closing MySQL database connections", error=str(e))
