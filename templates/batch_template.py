"""
# 批量行情片策略模板

"""

from typing import Iterator

import backer
import pandas as pd


def initialize(ctx):
    """初始化"""


def on_bars(
    ctx: backer.strategy.Strategy, dt: pd.Timestamp, bars: Iterator[backer.pybacker.Bar]
):
    """响应批量行情

    Parameters
    ----------
    ctx : backer.strategy.Strategy
        策略对象
    dt : pd.Timestamp
        当前时间
    bars : Iterator[backer.pybacker.Bar]
        行情迭代器
    """
