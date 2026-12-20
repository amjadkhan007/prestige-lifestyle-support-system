import logging

from prestige_support.config import LOGS_DIR


def setup_logging():
    """Configure application logging."""

    logger = logging.getLogger("prestige_support")

    # Avoid adding duplicate handlers
    if logger.handlers:
        return logger

    # Create logs directory if it doesn't exist
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    # Define log message format
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    # Log to file
    file_handler = logging.FileHandler(
        LOGS_DIR / "application.log",
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    # Log to console
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.setLevel(logging.INFO)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False

    return logger