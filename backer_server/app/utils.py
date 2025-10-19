import os

import backer

from google.protobuf.internal import containers

from .protos.bs_pb2 import (
    TradingParams,
    DataSource,
    MarginParams,
    CostParams,
    Position,
    Order,
    PnL,
)


def create_trading_params(params: TradingParams) -> backer.pybacker.TradingParams:
    """转换成 backer.pybacker.TradingParams"""
    trading_params = backer.pybacker.TradingParams()
    trading_params.is_t0 = params.is_t0
    trading_params.shortable = params.shortable
    trading_params.instant_fill = params.instant_fill
    trading_params.record_daily_position = params.record_daily_position
    trading_params.stop_limit = params.stop_limit
    trading_params.slippage = params.slippage

    mode = params.mode
    if mode == "SINGLE":
        trading_params.mode = backer.pybacker.StrategyMode.SINGLE
    elif mode == "BATCH":
        trading_params.mode = backer.pybacker.StrategyMode.BATCH
    else:
        raise ValueError(f"unsupported strategy mode {mode}")

    fill_type = params.fill_type
    if fill_type == "CLOSE":
        trading_params.fill_type = backer.pybacker.FillType.CLOSE
    elif fill_type == "OPEN":
        trading_params.fill_type = backer.pybacker.FillType.OPEN
    elif fill_type == "AVG":
        trading_params.fill_type = backer.pybacker.FillType.AVG
    elif fill_type == "INDEX":
        trading_params.fill_type = backer.pybacker.FillType.INDEX
    else:
        raise ValueError(f"unsupported fill type {fill_type}")

    return trading_params


def create_datasource(params: DataSource) -> backer.pybacker.DataSource:
    """创建数据源"""
    if "DATASOURCE_SERVER_ADDRESS" not in os.environ:
        raise ValueError("DATASOURCE_SERVER_ADDRESS not set")
    dsc = backer.dsc.DataSourceClient(os.environ["DATASOURCE_SERVER_ADDRESS"])
    ds = dsc.create(params.tag, since=params.since, until=params.until)
    return ds


def create_margin_model(params: MarginParams) -> backer.pybacker.MarginModel:
    margin_type = params.type
    if margin_type == "STOCK":
        model = backer.pybacker.StockMargin()
    elif margin_type == "FUTURES":
        model = backer.pybacker.FuturesMargin()
    else:
        raise ValueError(f"MarginModel type {margin_type} not supported")

    model.risk_free_rate = params.risk_free_rate
    model.margin_cash_cost = params.margin_cash_cost
    model.margin_security_cost = params.margin_security_cost
    model.margin_cash_ratio = params.margin_cash_ratio
    model.margin_ratio_long = params.margin_ratio_long
    model.margin_ratio_short = params.margin_ratio_short
    model.annualization_factor = params.annualization_factor

    return model


def create_cost_model(params: CostParams) -> backer.pybacker.CostModel:
    cost_type = params.type
    if cost_type == "STOCK":
        model = backer.pybacker.StockCost()
    elif cost_type == "ETF":
        model = backer.pybacker.ETFCost()
    else:
        raise ValueError(f"CostModel type {cost_type} not supported")

    model.commission_rate = params.commission_rate
    model.min_commission = params.min_commission
    model.tax_rate = params.tax_rate

    return model


def create_positions(positions: containers.RepeatedCompositeFieldContainer[Position]):
    res = backer.pybacker.PositionVector()
    for position in positions:
        p = backer.pybacker.Position(
            sid=position.sid,
            is_t0=position.is_t0,
            shortable=position.shortable,
            quantity=position.quantity,
            quantity_occupied=position.quantity_occupied,
            quantity_onway=position.quantity_onway,
            quantity_tradable=position.quantity_tradable,
            market_value=position.market_value,
            margin_balance=position.margin_balance,
            cost_for_mtm=position.cost_for_mtm,
            cost_accumulated=position.cost_accumulated,
            borrowed_cost=position.borrowed_cost,
            total_borrowed_cost=position.total_borrowed_cost,
            borrowed_volume=position.borrowed_volume,
            borrowed_value=position.borrowed_value,
        )
        res.append(p)

    return res


def create_cached_orders(orders: containers.RepeatedCompositeFieldContainer[Order]):
    res = backer.pybacker.OrderVector()
    for order in orders:
        o = backer.pybacker.Order(
            id=order.id,
            sid=order.sid,
            limit_price=order.limit_price,
            created_dt=order.created_dt,
            end_dt=order.end_dt,
            filled_price=order.filled_price,
            cost=order.cost,
            qty=order.qty,
            filled_qty=order.filled_qty,
            side=backer.pybacker.OrderSide(order.side),
            status=backer.pybacker.OrderStatus(order.status),
        )
        res.append(o)

    return res


def create_pb_positions(positions: backer.pybacker.PositionVector) -> list[Position]:
    li = []
    for position in positions:
        li.append(
            Position(
                sid=position.sid,
                is_t0=position.is_t0,
                shortable=position.shortable,
                quantity=position.quantity,
                quantity_occupied=position.quantity_occupied,
                quantity_onway=position.quantity_onway,
                quantity_tradable=position.quantity_tradable,
                market_value=position.market_value,
                margin_balance=position.margin_balance,
                cost_for_mtm=position.cost_for_mtm,
                cost_accumulated=position.cost_accumulated,
                borrowed_cost=position.borrowed_cost,
                total_borrowed_cost=position.total_borrowed_cost,
                borrowed_volume=position.borrowed_volume,
                borrowed_value=position.borrowed_value,
            )
        )
    return li


def create_pb_orders(orders: backer.pybacker.OrderVector) -> list[Order]:
    li = []
    for order in orders:
        li.append(
            Order(
                id=order.id,
                sid=order.sid,
                limit_price=order.limit_price,
                created_dt=order.created_dt,
                end_dt=order.end_dt,
                filled_price=order.filled_price,
                cost=order.cost,
                qty=order.qty,
                filled_qty=order.filled_qty,
                side=order.side.value,
                status=order.status.value,
            )
        )
    return li


def create_pb_pnls(pnls: backer.pybacker.PnLVector) -> list[PnL]:
    li = []
    for pnl in pnls:
        li.append(
            PnL(
                dt=pnl.dt,
                cash=pnl.cash,
                cost=pnl.cost,
                net_value=pnl.net_value,
                market_value=pnl.market_value,
                turnover=pnl.turnover,
            )
        )
    return li


def backup_globals():
    """备份当前全局符号表

    Returns
    -------
    dict
        当前全局符号字典
    """
    return globals().copy()


def restore_globals(backup):
    """从备份的全局变量还原全局符号表

    Parameters
    ----------
    backup : dict
        备份的全局符号字典
    """
    current_globals = globals()
    for key in list(current_globals.keys()):
        if key not in backup and key not in (
            "__name__",
            "__doc__",
            "__package__",
            "__loader__",
            "__spec__",
            "__annotations__",
            "__builtins__",
        ):
            del current_globals[key]

    # 更新 current_globals 为备份
    current_globals.update(backup)
