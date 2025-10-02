"""Logging configuration helpers."""
from __future__ import annotations

import logging
from logging.config import dictConfig
from pathlib import Path

from pythonjsonlogger import jsonlogger


class JsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter injecting contextual defaults."""

    def add_fields(self, log_record, record, message_dict) -> None:  # type: ignore[override]
        super().add_fields(log_record, record, message_dict)
        log_record.setdefault("level", record.levelname)
        log_record.setdefault("logger", record.name)
        if not log_record.get("time"):
            log_record["time"] = self.formatTime(record, self.datefmt)


LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "structured": {
            "()": JsonFormatter,
            "fmt": "%(time)s %(level)s %(logger)s %(message)s",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "structured",
            "level": "INFO",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "formatter": "structured",
            "filename": "logs/app.log",
            "maxBytes": 5_000_000,
            "backupCount": 5,
            "level": "INFO",
        },
    },
    "loggers": {
        "": {
            "handlers": ["console", "file"],
            "level": "INFO",
        }
    },
}


def configure_logging() -> None:
    """Apply the logging configuration if not already configured."""

    if not logging.getLogger().handlers:
        Path("logs").mkdir(parents=True, exist_ok=True)
        dictConfig(LOGGING_CONFIG)
