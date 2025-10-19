import backer


def initialize(ctx):
    ctx.done = False


def on_bar(ctx: backer.strategy.Strategy, bar: backer.pybacker.Bar):
    if ctx.done:
        return

    sid = bar.sid
    if sid == "600030.SH":
        print("aaa", sid, bar.close)
        portfolio = ctx.portfolio
        ctx.place_order(
            sid, backer.pybacker.OrderSide.BUY, (portfolio.cash / bar.close) - 100, 0
        )
        ctx.done = True
