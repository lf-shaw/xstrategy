"""
# 行情逐一达到的策略模板

"""

import backer


def initialize(ctx):
    """初始化"""
    pass


def on_bar(ctx: backer.strategy.Strategy, bar: backer.pybacker.Bar):
    """响应批量行情

    Parameters
    ----------
    ctx : backer.strategy.Strategy
        策略对象
    bar : backer.pybacker.Bar
        当前行情
    """
    pass
