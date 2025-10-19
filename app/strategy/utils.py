import os

import backer

from google.protobuf.internal import containers

from . import schemas
from ..protos import bs_pb2

STRATEGY_DATA_DIR = "/strategy/user_data"
STRATEGY_TEMPLATES_DIR = "/strategy/templates"
DATASOURCE_SERVER_ADDRESS = os.environ["DATASOURCE_SERVER_ADDRESS"]


def get_max_running_count() -> int:
    """获取最大正在运行策略的数量，默认为 2"""
    if "STRATEGY_MAX_RUNNING" in os.environ:
        try:
            return int(os.environ["STRATEGY_MAX_RUNNING"])
        except:
            return 2
    else:
        return 2


def get_user_dir(username: str, path: str) -> str:
    """获取用户所在路径

    Notes
    ------
    如果策略不存在，则创建目录

    Returns
    -------
    str
        返回策略文件夹 ${STRATEGY_DATA_DIR}/${username}/${path}
    """
    path = os.path.join(STRATEGY_DATA_DIR, username, path)
    if not os.path.exists(path):
        os.makedirs(path)
    return path


def get_strategy_dir(username: str, path: str) -> str:
    """获取策略所在路径

    Notes
    ------
    如果策略不存在，则创建目录

    Returns
    -------
    str
        返回策略文件夹 ${STRATEGY_DATA_DIR}/${username}/${path}
    """
    path = os.path.join(STRATEGY_DATA_DIR, username, path)
    if not os.path.exists(path):
        os.makedirs(path)
    return path


def get_strategy_indices(username: str, name: str) -> list[int]:
    """获取升序排列的策略序号列表，如果策略不存在，则返回空列表 []"""
    # 返回的文件应该均为 ${strategy_name}_{xxx}.py 的形式
    py_files = [
        f
        for f in os.listdir(get_strategy_dir(username, name))
        if f.endswith(".py") and f.startswith(name)
    ]

    # 文件命名规则为 ${strategy_name}_${index}.py
    indices = [int(f[:-3].split("_")[-1]) for f in py_files]
    indices.sort()
    return indices


def get_current_strategy_idx(username: str, name: str) -> int:
    """获取当前策略序号，如果策略不存在，则返回 0"""
    indices = get_strategy_indices(username, name)
    if len(indices) == 0:
        return 0
    else:
        return indices[-1]


def get_strategy_template(is_single: bool) -> bytes:
    """获取策略模板文件路径"""
    if is_single:
        return os.path.join(STRATEGY_TEMPLATES_DIR, "single_template.py")
    else:
        return os.path.join(STRATEGY_TEMPLATES_DIR, "batch_template.py")


def read_strategy_content(strategy_name: str, strategy_dir: str) -> bytes | None:
    """读取策略内容"""
    try:
        with open(os.path.join(strategy_dir, f"{strategy_name}.py"), "rb") as f:
            return f.read()
    except Exception as e:
        print(f"read strategy {strategy_name} from {strategy_dir} failed: {e}")
        return None


def create_pb_trading_params(
    params: schemas.TradingParams, mode: str
) -> bs_pb2.TradingParams:
    """转换成 backer.pybacker.TradingParams"""
    trading_params = bs_pb2.TradingParams(
        is_t0=params.is_t0,
        shortable=params.shortable,
        instant_fill=params.instant_fill,
        record_daily_position=params.record_daily_position,
        stop_limit=params.stop_limit,
        slippage=params.slippage,
        fill_type=params.fill_type,
        mode=mode,
    )

    return trading_params


def create_backer_trading_params(
    params: bs_pb2.TradingParams,
) -> backer.pybacker.TradingParams:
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


def create_backer_datasource(tag: str) -> backer.pybacker.DataSource:
    """创建数据源"""
    dsc = backer.dsc.DataSourceClient(DATASOURCE_SERVER_ADDRESS)
    meta = dsc.inspect(tag)
    # 创建一个空的数据源
    ds = backer.pybacker.DataSource(meta.fields, DATASOURCE_SERVER_ADDRESS, meta.tag)
    return ds


def create_pb_margin_params(params: schemas.MarginParams) -> bs_pb2.MarginParams:
    model_params = bs_pb2.MarginParams(
        type=params.type,
        risk_free_rate=params.risk_free_rate,
        margin_cash_cost=params.margin_cash_cost,
        margin_security_cost=params.margin_security_cost,
        margin_cash_ratio=params.margin_cash_ratio,
        margin_ratio_long=params.margin_ratio_long,
        margin_ratio_short=params.margin_ratio_short,
        annualization_factor=params.annualization_factor,
    )
    return model_params


def create_pb_margin_params_from_model(
    model: backer.pybacker.MarginModel,
) -> bs_pb2.MarginParams:
    model_params = bs_pb2.MarginParams(
        type=model.get_type().name,
        risk_free_rate=model.risk_free_rate,
        margin_cash_cost=model.margin_cash_cost,
        margin_security_cost=model.margin_security_cost,
        margin_cash_ratio=model.margin_cash_ratio,
        margin_ratio_long=model.margin_ratio_long,
        margin_ratio_short=model.margin_ratio_short,
        annualization_factor=model.annualization_factor,
    )
    return model_params


def create_schemas_margin_params_from_model(
    model: backer.pybacker.MarginModel,
) -> schemas.MarginParams:
    model_params = schemas.MarginParams(
        type=model.get_type().name,
        risk_free_rate=model.risk_free_rate,
        margin_cash_cost=model.margin_cash_cost,
        margin_security_cost=model.margin_security_cost,
        margin_cash_ratio=model.margin_cash_ratio,
        margin_ratio_long=model.margin_ratio_long,
        margin_ratio_short=model.margin_ratio_short,
        annualization_factor=model.annualization_factor,
    )
    return model_params


def create_pb_cost_params(params: schemas.CostParams) -> bs_pb2.CostParams:
    cost_params = bs_pb2.CostParams(
        type=params.type,
        commission_rate=params.commission_rate,
        min_commission=params.min_commission,
        tax_rate=params.tax_rate,
    )
    return cost_params


def create_pb_cost_params_from_model(
    model: backer.pybacker.CostModel,
) -> bs_pb2.CostParams:
    cost_params = bs_pb2.CostParams(
        type=model.get_type().name,
        commission_rate=model.commission_rate,
        min_commission=model.min_commission,
        tax_rate=model.tax_rate,
    )
    return cost_params


def create_schemas_cost_params_from_model(
    model: backer.pybacker.CostModel,
) -> schemas.CostParams:
    cost_params = schemas.CostParams(
        type=model.get_type().name,
        commission_rate=model.commission_rate,
        min_commission=model.min_commission,
        tax_rate=model.tax_rate,
    )
    return cost_params


def create_schemas_trading_params_from_backer(
    params: backer.pybacker.TradingParams,
) -> schemas.TradingParams:
    trading_params = schemas.TradingParams(
        is_t0=params.is_t0,
        shortable=params.shortable,
        instant_fill=params.instant_fill,
        record_daily_position=params.record_daily_position,
        fill_type=params.fill_type.name,
        stop_limit=params.stop_limit,
        slippage=params.slippage,
    )
    return trading_params


def create_pb_trading_params_from_backer(
    params: backer.pybacker.TradingParams, mode: str
) -> bs_pb2.TradingParams:
    trading_params = bs_pb2.TradingParams(
        is_t0=params.is_t0,
        shortable=params.shortable,
        instant_fill=params.instant_fill,
        record_daily_position=params.record_daily_position,
        mode=mode,
        fill_type=params.fill_type.name,
        stop_limit=params.stop_limit,
        slippage=params.slippage,
    )
    return trading_params


def create_pb_positions(
    positions: backer.pybacker.PositionVector,
) -> list[bs_pb2.Position]:
    res = []
    for position in positions:
        p = bs_pb2.Position(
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


def create_pb_cached_orders(orders: backer.pybacker.OrderVector):
    res = []
    for order in orders:
        o = bs_pb2.Order(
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
        res.append(o)

    return res


def create_backer_positions(
    positions: containers.RepeatedCompositeFieldContainer[bs_pb2.Position],
) -> backer.pybacker.PositionVector:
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


def create_backer_cached_orders(
    orders: containers.RepeatedCompositeFieldContainer[bs_pb2.Order],
) -> backer.pybacker.OrderVector:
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


def create_backer_pnls(
    pnls: containers.RepeatedCompositeFieldContainer[bs_pb2.PnL],
) -> backer.pybacker.PnLVector:
    res = backer.pybacker.PnLVector()
    for pnl in pnls:
        p = backer.pybacker.PnL(
            dt=pnl.dt,
            cash=pnl.cash,
            cost=pnl.cost,
            net_value=pnl.net_value,
            market_value=pnl.market_value,
            turnover=pnl.turnover,
        )
        res.append(p)
    return res


def create_margin_model(params: bs_pb2.MarginParams) -> backer.pybacker.MarginModel:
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


def create_cost_model(params: bs_pb2.CostParams) -> backer.pybacker.CostModel:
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


def remove_empty_folders(path):
    # 遍历目录中的所有文件和子目录
    for root, dirs, files in os.walk(path, topdown=False):
        # 对于每个子目录，检查是否为空文件夹
        for dir in dirs:
            dir_path = os.path.join(root, dir)
            try:
                # 尝试删除空文件夹
                os.rmdir(dir_path)
                print(f"Removed empty folder: {dir_path}")
            except OSError:
                # 如果文件夹不为空，则忽略
                pass
