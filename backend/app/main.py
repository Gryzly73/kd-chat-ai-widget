"""
Main FastAPI application for Chat AI Widget Backend
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.chat import router as chat_router_v1
from app.api.v1.health import router as health_router_v1
from app.api.v1.ws import router as ws_router_v1
from app.api.v1.frontend_logs import router as frontend_logs_router_v1
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.database.connection import close_db, init_db
from app.database.mysql_connection import close_mysql_db, init_mysql_db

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
        logger.info("PostgreSQL database initialized successfully")
    except Exception as e:
        logger.warning(
            "Failed to initialize PostgreSQL database. "
            "Some features may not work. Error: %s",
            str(e),
        )
    
    try:
        await init_mysql_db()
        logger.info("MySQL database initialized successfully")
    except Exception as e:
        logger.warning(
            "Failed to initialize MySQL database. "
            "Product catalog features may not work. Error: %s",
            str(e),
        )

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
app.include_router(health_router_v1, prefix=f"/api/v1")
app.include_router(frontend_logs_router_v1, prefix=f"/api/v1")


# Health check endpoint
@app.get("/health")
async def health_check():
    """Global health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.global_.backend_service_name,
        "version": settings.api.version,
    }
