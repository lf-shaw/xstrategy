from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class StrategyCreateRequest(BaseModel):
    """创建策略的请求"""

    path: str
    name: str
    ds_tag: str
    mode: str
    description: Optional[str] = None
    benchmark: Optional[str] = None


class Strategy(BaseModel):
    id: int
    path: str
    name: str
    username: str
    description: Optional[str] = None
    benchmark: Optional[str] = None
    ds_tag: str
    mode: str
    status: str
    created_at: datetime
    last_run_at: Optional[datetime] = None


class StrategySaveRequest(BaseModel):
    """保存策略的请求"""

    id: int
    content: str


class StrategyCopyRequest(BaseModel):
    """复制策略的请求"""

    id: int
    name: str


class StrategySaveResponse(BaseModel):
    content: str
    formatted: bool


class MarginParams(BaseModel):
    type: str
    risk_free_rate: float
    margin_cash_cost: float
    margin_security_cost: float
    margin_cash_ratio: float
    margin_ratio_long: float
    margin_ratio_short: float
    annualization_factor: int


class CostParams(BaseModel):
    type: str
    commission_rate: float
    min_commission: float
    tax_rate: float


class TradingParams(BaseModel):
    is_t0: bool
    shortable: bool
    instant_fill: bool
    record_daily_position: bool
    fill_type: str
    stop_limit: float
    slippage: float


class DailyPnL(BaseModel):
    dt: str
    cash: float
    cost: float
    net_value: float
    market_value: float
    turnover: float


class Holding(BaseModel):
    sid: str
    net_value: float
    weight: float


class StrategyResult(BaseModel):
    pnls: List[DailyPnL]
    holdings: List[Holding]


class StrategyRunRequest(BaseModel):
    id: int
    since: str
    until: str
    init_cash: float
    trading_params: TradingParams
    margin_params: MarginParams
    cost_params: CostParams


class StrategyLoadRequest(BaseModel):
    id: int


class StrategyLoadResponse(BaseModel):
    content: str
    strategy: Strategy
    cash: Optional[float] = None
    since: Optional[str] = None
    until: Optional[str] = None
    trading_params: TradingParams
    margin_params: MarginParams
    cost_params: CostParams


class StrategyResumeRequest(BaseModel):
    id: int


class FreezeStrategyRequest(BaseModel):
    id: int


class SubmitStrategyRequest(BaseModel):
    id: int


class StrategyTask(BaseModel):
    id: int
    strategy_id: int
    started_at: datetime
    status: str
    finished_at: Optional[datetime] = None
    message: Optional[str] = None


class StrategyTaskRunner(BaseModel):

    progress: int
    started_at: datetime
    status: str

    # 出错时需要的字段
    message: Optional[str] = None
    finished_at: Optional[datetime] = None

    # 以下字段仅在批量获取后台运行任务时提供
    strategy_id: Optional[int] = None
    username: Optional[str] = None
    path: Optional[str] = None
    name: Optional[str] = None
