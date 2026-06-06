import logging
import colorlog
from typing import Optional

# 全局记录已配置的logger，避免重复添加handler
_configured_loggers = set()


def getLogger(name: Optional[str] = None, level: Optional[int] = logging.DEBUG) -> logging.Logger:
    """
    获取带颜色输出的日志记录器

    Args:
        name: 日志记录器名称

    Returns:
        logging.Logger: 配置好的日志记录器
    """
    log = logging.getLogger(name)

    # 如果这个logger已经配置过，直接返回
    if name in _configured_loggers:
        if level is not None:
            log.setLevel(level)
        return log
    if level is not None:
        log.setLevel(level)

    # 避免重复添加handler
    if not log.handlers:
        # 阻止向父日志器传播，防止重复打印
        log.propagate = False
        handler = colorlog.StreamHandler()
        formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s [%(name)s - %(lineno)s] [%(levelname)-7s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            reset=True,
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'bold_red'
            }
        )
        handler.setFormatter(formatter)
        log.addHandler(handler)

    # 记录已配置的logger
    if name is not None:
        _configured_loggers.add(name)

    return log


# 创建默认的根日志记录器
root_logger = getLogger()

