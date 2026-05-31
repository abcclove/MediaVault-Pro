"""Logging Configuration

基于 MoviePilot-V2 的日志系统，扩展 MediaVault Pro 的日志模块。
"""
import sys
from typing import Optional

from loguru import logger
from pydantic import BaseModel, ConfigDict

from app.utils.system import SystemUtils


class LogConfigModel(BaseModel):
    """
    Pydantic 配置模型，描述日志相关配置项及其类型和默认值
    """

    model_config = ConfigDict(extra="ignore")  # 忽略未定义的配置项

    # 配置文件目录
    CONFIG_DIR: Optional[str] = None
    # 是否为调试模式
    DEBUG: bool = False
    # 日志级别（DEBUG、INFO、WARNING、ERROR等）
    LOG_LEVEL: str = "INFO"
    # 日志文件最大大小（单位：MB）
    LOG_MAX_FILE_SIZE: int = 5
    # 备份的日志文件数量
    LOG_BACKUP_COUNT: int = 10
    # 控制台日志格式
    LOG_CONSOLE_FORMAT: str = "%(leveltext)s[%(name)s] %(asctime)s %(message)s"
    # 文件日志格式
    LOG_FILE_FORMAT: str = "【%(levelname)s】%(asctime)s - %(message)s"
    # 异步文件写入队列大小
    ASYNC_FILE_QUEUE_SIZE: int = 1000
    # 异步文件写入线程数
    ASYNC_FILE_WORKERS: int = 2
    # 批量写入大小
    BATCH_WRITE_SIZE: int = 50
    # 写入超时时间（秒）
    WRITE_TIMEOUT: float = 3.0


# 日志设置实例，供 config.py 中 Settings 类动态设置日志属性
log_settings = LogConfigModel()


def setup_logging():
    from app.core.config import settings

    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    )
    logger.add(
        "logs/mediavault_{time:YYYY-MM-DD}.log",
        rotation="00:00",
        retention="30 days",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    )
    return logger
