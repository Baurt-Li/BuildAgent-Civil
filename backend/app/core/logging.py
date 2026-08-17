"""统一日志配置。

返回一个同时输出到控制台与文件的 logger，避免重复添加 handler。
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from app.core.config import PROJECT_ROOT

_LOGGERS: dict[str, logging.Logger] = {}


def get_logger(name: str = "buildagent") -> logging.Logger:
    """获取（或创建）命名 logger，console + 文件双输出。"""
    if name in _LOGGERS:
        return _LOGGERS[name]

    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if not logger.handlers:
        console = logging.StreamHandler(sys.stdout)
        console.setLevel(logging.INFO)
        console.setFormatter(fmt)
        logger.addHandler(console)

        file_handler = logging.FileHandler(log_dir / "app.log", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(fmt)
        logger.addHandler(file_handler)

    _LOGGERS[name] = logger
    return logger


logger = get_logger()
