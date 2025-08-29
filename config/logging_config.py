"""Logging configuration module.

Provides a predefined logging setup for console output with a consistent format and INFO level.
Can be extended or reused across the application.
"""

from logging.config import dictConfig

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
            "level": "INFO",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}

def setup_logging():
    """Apply the predefined logging configuration.

    This function sets up logging based on the LOGGING_CONFIG dictionary,
    enabling formatted console output with INFO-level logging by default.
    """
    dictConfig(LOGGING_CONFIG)
