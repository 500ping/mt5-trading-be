import logging
import sys
import uuid
from contextvars import ContextVar
from typing import Any, Optional

from loguru import logger

from src.commons.configs.settings import get_settings

# Context variable to store request ID across the request lifecycle
request_id_context: ContextVar[Optional[str]] = ContextVar("request_id", default=None)


class InterceptHandler(logging.Handler):
    """
    Default handler from examples in loguru documentation.
    This handler intercepts all log records and redirects them to loguru.
    """

    def emit(self, record: logging.LogRecord) -> None:
        # Get corresponding Loguru level if it exists
        level: str | int
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated the logged message
        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def setup_logging() -> None:
    """
    Setup application logging configuration.

    This function:
    1. Removes all existing loggers
    2. Sets up loguru with console output
    3. Configures log level based on settings.debug
    4. Intercepts standard library logging
    """
    settings = get_settings()

    # Remove all existing loguru handlers
    logger.remove()

    # Determine log level based on debug setting
    log_level = "DEBUG" if settings.DEBUG else "INFO"

    # Add console handler with custom format
    logger.add(
        sys.stdout,
        level=log_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<cyan>{extra[request_id]}</cyan> | "
            "<level>{message}</level>"
        ),
        colorize=True,
        backtrace=True,
        diagnose=True,
        filter=lambda record: record["extra"].update(request_id=get_request_id() or "-")
        or True,
    )

    # Intercept standard library logging
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)

    # Set levels for specific loggers to reduce noise
    logging.getLogger("werkzeug").setLevel(logging.ERROR)

    # SQLAlchemy logging configuration
    sqlalchemy_logger = logging.getLogger("sqlalchemy")
    sqlalchemy_logger.setLevel(logging.ERROR)
    sqlalchemy_logger.propagate = False  # Prevent propagation to avoid duplicates


def get_logger(name: str) -> Any:
    """
    Get a logger instance for a specific module.

    Args:
        name: Usually __name__ of the calling module

    Returns:
        Loguru logger instance with request ID context
    """
    return logger.bind(name=name)


def set_request_id(request_id: Optional[str] = None) -> None:
    """
    Set the request ID in the current context.

    Args:
        request_id: The request ID to set
    """
    request_id_context.set(request_id or str(uuid.uuid4())[:8])


def get_request_id() -> Optional[str]:
    """
    Get the current request ID from context.

    Returns:
        The current request ID or None if not set
    """
    return request_id_context.get()
