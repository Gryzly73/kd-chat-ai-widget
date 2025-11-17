"""
Database connection and session management
"""

import asyncio
from typing import AsyncGenerator

from asyncpg.exceptions import ConnectionDoesNotExistError, PostgresError
from sqlalchemy import text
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

# Create async engine with improved settings
engine = create_async_engine(
    settings.db.url,
    echo=settings.global_.sql_debug_mode,
    pool_pre_ping=True,
    pool_size=settings.db.pool_size,
    max_overflow=settings.db.max_overflow,
    pool_timeout=settings.db.pool_timeout,
    pool_recycle=settings.db.pool_recycle,
    connect_args={
        "server_settings": {
            "application_name": "chat_ai_widget",
            "statement_timeout": str(settings.db.statement_timeout),
        },
        "command_timeout": settings.db.connect_timeout,
    },
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Create declarative base
Base = declarative_base()


async def get_db() -> AsyncGenerator:
    """Dependency to get database session with retry mechanism"""
    retry_count = 0
    max_retries = 3

    while retry_count < max_retries:
        try:
            async with AsyncSessionLocal() as session:
                try:
                    yield session
                    break  # Success, exit retry loop
                except (
                    DisconnectionError,
                    ConnectionDoesNotExistError,
                    PostgresError,
                ) as e:
                    await session.rollback()
                    logger.warning(
                        "Database connection error, retrying",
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
                            "Database connection failed after all retries",
                            error=str(e),
                        )
                        raise
                except SQLTimeoutError as e:
                    await session.rollback()
                    logger.error("Database timeout error", error=str(e))
                    raise
                except Exception as e:
                    await session.rollback()
                    logger.error("Database session error", error=str(e))
                    raise
                finally:
                    # Session is automatically closed by async context manager
                    pass
        except Exception as e:
            if retry_count >= max_retries - 1:
                logger.error(
                    "Failed to create database session after all retries",
                    error=str(e),
                )
                raise
            retry_count += 1
            await asyncio.sleep(min(2**retry_count, 10))


async def acquire_background_db_session(
    max_retries: int = 3,
    backoff_base: int = 2,
    backoff_cap: int = 10,
) -> AsyncSession:
    """
    Acquire a database session for background tasks with retry and connection validation.

    Args:
        max_retries: Maximum number of retries to acquire a session.
        backoff_base: Base for exponential backoff calculation.
        backoff_cap: Maximum number of seconds to wait between retries.

    Returns:
        AsyncSession: A ready-to-use database session.

    Raises:
        Exception: If the session cannot be acquired after max_retries or on unrecoverable errors.
    """

    retry_count = 0

    while retry_count < max_retries:
        session = AsyncSessionLocal()
        try:
            # Validate connection before returning the session
            await session.execute(text("SELECT 1"))
            return session
        except (
            DisconnectionError,
            ConnectionDoesNotExistError,
            PostgresError,
        ) as e:
            await session.close()
            logger.warning(
                "Database connection error while acquiring background session",
                error=str(e),
                retry_count=retry_count + 1,
                max_retries=max_retries,
            )
            if retry_count < max_retries - 1:
                retry_count += 1
                await asyncio.sleep(
                    min(backoff_base**retry_count, backoff_cap)
                )
                continue
            logger.error(
                "Database connection failed for background session after all retries",
                error=str(e),
            )
            raise
        except SQLTimeoutError as e:
            await session.close()
            logger.error(
                "Database timeout while acquiring background session",
                error=str(e),
            )
            raise
        except Exception as e:
            await session.close()
            logger.error(
                "Unexpected error acquiring background session", error=str(e)
            )
            raise

    raise RuntimeError("Exceeded maximum retries when acquiring DB session")


async def init_db():
    """Initialize database tables"""
    try:
        async with engine.begin() as conn:
            # Import all models to ensure they are registered
            from app.models import chat  # noqa

            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
            logger.info("Database tables created successfully")
    except Exception as e:
        logger.error("Failed to initialize database", error=str(e))
        raise


async def close_db():
    """Close database connections"""
    try:
        await engine.dispose()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error("Error closing database connections", error=str(e))
