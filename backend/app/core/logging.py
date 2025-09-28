"""
Logging configuration module
"""

import json
import logging
import sys
from pathlib import Path

import structlog

from app.core.config import settings


def configure_logging():
    """Configure structured logging"""

    # Ensure logs directory exists
    log_dir = Path(settings.log.file).parent
    log_dir.mkdir(exist_ok=True)

    # Configure standard logging
    logging.basicConfig(
        level=getattr(logging, settings.log.level.upper()),
        format="%(message)s",
        handlers=[
            logging.FileHandler(settings.log.file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )

    def _json_renderer_non_ascii(logger, name, event_dict):
        """Render log event dict as compact JSON with non-ASCII characters preserved."""
        return json.dumps(
            event_dict, ensure_ascii=False, separators=(",", ":")
        )

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            _json_renderer_non_ascii,
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance"""
    return structlog.get_logger(name)
