"""
Main FastAPI application for Chat AI Widget Backend
"""

import time
from contextlib import asynccontextmanager

from app.api.v1.chat import router as chat_router_v1
from app.api.v1.health import router as health_router_v1
from app.api.v1.image import router as image_router_v1
from app.api.v1.speech import router as speech_router_v1
from app.api.v1.ws import router as ws_router_v1
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.database.connection import close_db, engine, init_db
from app.database.mysql_connection import close_mysql_db, init_mysql_db
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Configure logging
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info(
        "Starting Chat AI Widget Backend", version=settings.api.version
    )

    # Initialize database
    try:
        await init_db()
        await init_mysql_db()
        logger.info("Databases initialized successfully")
    except Exception as e:
        logger.error("Failed to initialize database", error=str(e))
        raise

    yield

    # Cleanup
    logger.info("Shutting down Chat AI Widget Backend")
    await close_db()
    await close_mysql_db()


# Create FastAPI application
app = FastAPI(
    title=settings.global_.project_name,
    version=settings.api.version,
    description="Backend for AI-powered chat widget for e-commerce",
    lifespan=lifespan,
    docs_url=f"/api/{settings.api.version}/docs",
    redoc_url=f"/api/{settings.api.version}/redoc",
    openapi_url=f"/api/{settings.api.version}/openapi.json",
)


# Add database monitoring middleware
@app.middleware("http")
async def db_monitoring_middleware(request: Request, call_next):
    """Middleware for monitoring database performance and connections"""
    start_time = time.time()

    # Log database pool status before request
    pool = engine.pool
    pool_status = {
        "size": pool.size(),
        "checked_in": pool.checkedin(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
    }

    try:
        response = await call_next(request)
        process_time = time.time() - start_time

        # Log successful request with database metrics
        logger.info(
            "Request processed successfully",
            path=request.url.path,
            method=request.method,
            duration=process_time,
            status_code=response.status_code,
            db_pool_size=pool_status["size"],
            db_checked_out=pool_status["checked_out"],
            db_overflow=pool_status["overflow"],
        )

        # Log warning if request took too long
        if process_time > 5.0:
            logger.warning(
                "Slow request detected",
                path=request.url.path,
                method=request.method,
                duration=process_time,
                db_pool_status=pool_status,
            )

        return response

    except Exception:
        process_time = time.time() - start_time

        # Log failed request with database metrics
        logger.exception(
            "Request failed",
            path=request.url.path,
            method=request.method,
            duration=process_time,
            db_pool_status=pool_status,
        )
        raise


# Add CORS middleware
cors_origins_list = [
    origin.strip()
    for origin in settings.security.cors_origins.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(chat_router_v1, prefix=f"/api/v1")
app.include_router(ws_router_v1, prefix=f"/api/v1")
app.include_router(speech_router_v1, prefix=f"/api/v1")
app.include_router(image_router_v1, prefix=f"/api/v1")
app.include_router(health_router_v1, prefix=f"/api/v1")


# Health check endpoint
@app.get("/health")
async def health_check():
    """Global health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.global_.backend_service_name,
        "version": settings.api.version,
    }


@app.exception_handler(Exception)
async def log_unhandled_exception(request: Request, exc: Exception):
    """
    Log full stack trace for any unhandled exception before FastAPI processes it.
    """
    logger.exception(
        "Unhandled exception",
        path=str(request.url),
        method=request.method,
    )
    raise exc
