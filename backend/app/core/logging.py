"""
Logging configuration module
"""

import json
import sys
from logging.config import dictConfig
from pathlib import Path

import structlog
from app.core.config import settings


def configure_logging():
    """Configure structured logging using dictConfig and ProcessorFormatter."""

    # Ensure logs directory exists
    log_dir = Path(settings.log.file).parent
    log_dir.mkdir(exist_ok=True)

    def _json_renderer_non_ascii(logger, name, event_dict):
        """Render log event dict as compact JSON with non-ASCII characters preserved."""
        return json.dumps(
            event_dict, ensure_ascii=False, separators=(",", ":"), default=str
        )

    def _console_renderer(logger, name, event_dict):
        """Render console log with colors."""
        level = (event_dict.get("level") or "").upper()
        timestamp = event_dict.get("timestamp") or event_dict.get("time") or ""
        message = event_dict.get("event") or ""

        # ANSI color codes
        RESET = "\x1b[0m"
        COLORS = {
            "DEBUG": "\x1b[36m",  # cyan
            "INFO": "\x1b[32m",  # green
            "WARNING": "\x1b[33m",  # yellow
            "ERROR": "\x1b[31m",  # red
            "CRITICAL": "\x1b[41m",  # red background
        }
        TIMESTAMP_COLOR = "\x1b[90m"  # light gray

        level_color = COLORS.get(level, "")
        timestamp_color = TIMESTAMP_COLOR

        # Only use colors when output is a tty
        if not sys.stdout.isatty():
            level_color = ""
            timestamp_color = ""

        colored_level = (
            f"{level_color}{level}{RESET}" if level_color else level
        )
        colored_timestamp = (
            f"{timestamp_color}{timestamp}{RESET}"
            if timestamp_color and timestamp
            else timestamp
        )

        any_color = bool(level_color) or bool(timestamp_color)
        suffix_reset = RESET if any_color else ""

        return (
            f"{colored_level} - {colored_timestamp} - {message}{suffix_reset}"
        )

    # dictConfig configuration with ProcessorFormatter to integrate structlog
    # Use TimedRotatingFileHandler for daily rotation and keep 7 days of logs
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "plain": {
                    "()": structlog.stdlib.ProcessorFormatter,
                    "processor": _console_renderer,
                    "foreign_pre_chain": [
                        structlog.processors.TimeStamper(fmt="iso"),
                        structlog.stdlib.add_log_level,
                    ],
                },
                "json": {
                    "()": structlog.stdlib.ProcessorFormatter,
                    "processor": _json_renderer_non_ascii,
                    "foreign_pre_chain": [
                        structlog.processors.TimeStamper(fmt="iso"),
                    ],
                },
            },
            "handlers": {
                "file": {
                    "class": "logging.handlers.TimedRotatingFileHandler",
                    "level": settings.log.level.upper(),
                    "formatter": "json",
                    "filename": settings.log.file,
                    "when": "midnight",
                    "interval": 1,
                    "backupCount": 7,
                    "encoding": "utf-8",
                    "utc": False,
                },
                "console": {
                    "class": "logging.StreamHandler",
                    "level": settings.log.level.upper(),
                    "formatter": "plain",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {
                "level": settings.log.level.upper(),
                "handlers": ["file", "console"],
            },
            "loggers": {
                "uvicorn": {
                    "handlers": ["console", "file"],
                    "level": "INFO",
                    "propagate": False,
                },
                "uvicorn.error": {
                    "handlers": ["console", "file"],
                    "level": "INFO",
                    "propagate": False,
                },
                "uvicorn.access": {
                    "handlers": ["console", "file"],
                    "level": "INFO",
                    "propagate": False,
                },
            },
        }
    )

    # Configure structlog to use stdlib logger factory and JSON renderer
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
