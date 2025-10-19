from enum import Enum


class StrategyStatus(Enum):
    """策略状态"""

    NEW = 0
    """新建，还没运行测试"""
    DRAFT = 1
    """草稿"""
    TESTED = 2
    """已测试"""
    SUBMITTED = 3
    """已经提交托管"""


class StrategyMode(Enum):
    SINGLE = 0
    """行情逐一到达的运行模式"""
    BATCH = 1
    """同一时间的行情批量到达的运行模式"""


class StrategyTaskStatus(Enum):
    """策略任务状态"""

    RUNNING = 0
    """正在测试中"""
    FAILED = 1
    """失败"""
    FINISHED = 2
    """已经完成"""
