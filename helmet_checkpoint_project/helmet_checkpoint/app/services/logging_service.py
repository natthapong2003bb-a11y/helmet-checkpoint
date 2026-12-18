import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

def setup_logging(folder):
    Path(folder).mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = RotatingFileHandler(Path(folder) / "system.log", maxBytes=5*1024*1024, backupCount=7, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
