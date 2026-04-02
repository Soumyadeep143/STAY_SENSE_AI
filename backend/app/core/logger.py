# backend/app/core/logger.py

import logging
import sys
from pathlib import Path


def get_logger(name: str):
    logger = logging.getLogger(name)

    if not logger.handlers:
        backend_root = Path(__file__).resolve().parents[2]
        logs_dir = backend_root / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        log_file = logs_dir / "app.log"

        formatter = logging.Formatter(
            '{"time":"%(asctime)s","level":"%(levelname)s","message":"%(message)s"}'
        )

        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        logger.setLevel(logging.INFO)
        logger.propagate = False

    return logger