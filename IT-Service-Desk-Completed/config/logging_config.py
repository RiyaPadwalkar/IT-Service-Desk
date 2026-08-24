import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path


def configure_logging(app):
    """Configure rotating application and audit logs.

    Logs are written to logs/application.log. The file is rotated when it
    reaches the configured size so local development does not grow it forever.
    """

    log_dir = Path(
        os.getenv(
            "LOG_DIR",
            str(Path(app.root_path) / "logs"),
        )
    )
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = Path(
        os.getenv(
            "LOG_FILE",
            str(log_dir / "application.log"),
        )
    )
    log_file.parent.mkdir(parents=True, exist_ok=True)

    log_level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_name, logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Avoid duplicate handlers when Flask debug mode reloads the application.
    app.logger.setLevel(log_level)
    app.logger.propagate = False

    if not any(
        isinstance(handler, RotatingFileHandler)
        and getattr(handler, "baseFilename", None) == str(log_file.resolve())
        for handler in app.logger.handlers
    ):
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=int(os.getenv("LOG_MAX_BYTES", 5 * 1024 * 1024)),
            backupCount=int(os.getenv("LOG_BACKUP_COUNT", 5)),
            encoding="utf-8",
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        app.logger.addHandler(file_handler)

    if not any(isinstance(handler, logging.StreamHandler) for handler in app.logger.handlers):
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        app.logger.addHandler(console_handler)

    audit_logger = logging.getLogger("it_service_desk.audit")
    audit_logger.setLevel(log_level)
    audit_logger.propagate = False

    if not any(
        isinstance(handler, RotatingFileHandler)
        and getattr(handler, "baseFilename", None) == str(log_file.resolve())
        for handler in audit_logger.handlers
    ):
        audit_handler = RotatingFileHandler(
            log_file,
            maxBytes=int(os.getenv("LOG_MAX_BYTES", 5 * 1024 * 1024)),
            backupCount=int(os.getenv("LOG_BACKUP_COUNT", 5)),
            encoding="utf-8",
        )
        audit_handler.setLevel(log_level)
        audit_handler.setFormatter(formatter)
        audit_logger.addHandler(audit_handler)

    app.config["LOG_FILE"] = str(log_file)
    return app


def audit_log(message, level=logging.INFO):
    """Write a security/business audit event without sensitive credentials."""
    logging.getLogger("it_service_desk.audit").log(level, message)
