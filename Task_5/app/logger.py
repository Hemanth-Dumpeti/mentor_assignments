"""Central logging setup (console + rotating file, with timestamps and levels)."""
import logging
import os
from logging.handlers import RotatingFileHandler

from app.config import settings

ROOT_NAME = "event_manager"


def setup_logging() -> None:
    logger = logging.getLogger(ROOT_NAME)
    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
    logger.handlers.clear()
    logger.propagate = False

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s", "%Y-%m-%d %H:%M:%S"
    )
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    logger.addHandler(console)

    if settings.log_to_file:
        os.makedirs(os.path.dirname(settings.log_file) or ".", exist_ok=True)
        file_handler = RotatingFileHandler(
            settings.log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(fmt)
        logger.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"{ROOT_NAME}.{name}")


def mask_email(email: str) -> str:
    """j***@example.com - keeps personal data out of the logs."""
    try:
        local, domain = email.split("@", 1)
        return f"{local[:1]}***@{domain}"
    except ValueError:
        return "***"
