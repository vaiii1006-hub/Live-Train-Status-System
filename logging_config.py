"""
logging_config.py
------------------
Centralised logger setup. Operational events (refresh cycles, tracker
thread lifecycle, booking creation, cancellations, errors) go through
Python's logging module to stderr. User-facing console output stays on
stdout via print() in menu.py – the two streams never mix, which is the
standard production pattern for a CLI tool.
"""
import logging
import sys

def configure_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure and return the root application logger. Idempotent -
    calling this more than once will not duplicate handlers."""
    logger = logging.getLogger(name="railway")
    if logger.handlers:
        return logger

    logger.setLevel(level=level)
    handler = logging.StreamHandler(stream=sys.stderr)
    handler.setFormatter(fmt=logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    ))
    logger.addHandler(hdlr=handler)
    logger.propagate = False
    return logger


logger = configure_logging()