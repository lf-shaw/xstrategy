import { http } from "@/utils/http";
import { baseUrlApi } from "./utils";

export type Strategy = {
  id: number;
  username: string;
  path: string;
  name: string;
  description?: string;
  benchmark?: string;
  ds_tag: string;
  mode: string;
  status: string;
  created_at?: string;
  last_run_at?: string;
};

export type StrategyCreateRequest = {
  path: string;
  name: string;
  ds_tag: string;
  mode: string;
  description?: string;
  benchmark?: string;
};

export type StrategySaveRequest = {
  id: number;
  content: string;
};

export type StrategySaveResponse = {
  content: string;
  formatted: boolean;
};

export type MarginParams = {
  type: string;
  risk_free_rate: number;
  margin_cash_cost: number;
  margin_security_cost: number;
  margin_cash_ratio: number;
  margin_ratio_long: number;
  margin_ratio_short: number;
  annualization_factor: number;
};

export type CostParams = {
  type: string;
  commission_rate: number;
  min_commission: number;
  tax_rate: number;
};

export type TradingParams = {
  is_t0: boolean;
  shortable: boolean;
  instant_fill: boolean;
  record_daily_position: boolean;
  fill_type: string;
  stop_limit: number;
  slippage: number;
};

export type DailyPnL = {
  dt: string;
  cash: number;
  cost: number;
  net_value: number;
  market_value: number;
  turnover: number;
};

export type Holding = {
  sid: string;
  net_value: number;
  weight: number;
};

export type StrategyResult = {
  pnls: DailyPnL[];
  holdings: Holding[];
};

export type StrategyRunRequest = {
  id: number;
  since: string;
  until: string;
  init_cash: number;
  trading_params: TradingParams;
  margin_params: MarginParams;
  cost_params: CostParams;
};

export type StrategyLoadRequest = {
  id: number;
};

export type StrategyRequestWithId = {
  id: number;
};

export type StrategyLoadResponse = {
  content: string;
  cash: number;
  since: string;
  until: string;
  strategy: Strategy;
  trading_params: TradingParams;
  margin_params: MarginParams;
  cost_params: CostParams;
};

export type StrategyResumeRequest = {
  id: number;
};

export type StrategyCopyRequest = {
  id: number;
  name: string;
};

export type StrategyTask = {
  id: number;
  strategy_id: number;
  started_at: string;
  status: string;
  finished_at?: string;
  message?: string;
};

export type StrategyTaskRunner = {
  progress: number;
  started_at: string;
  status: string;

  message?: string;
  finished_at?: string;

  strategy_id?: number;
  username?: string;
  path?: string;
  name?: string;
};

export const listStrategy = () => {
  return http.request<Strategy[]>("get", baseUrlApi("strategy/list"));
};

export const createStrategy = (data: StrategyCreateRequest) => {
  return http.request<Strategy>("post", baseUrlApi("strategy/create"), {
    data
  });
};

// 保存（并尝试格式化）代码内容
export const saveStrategy = (data: StrategySaveRequest) => {
  return http.request<StrategySaveResponse>(
    "post",
    baseUrlApi("strategy/save"),
    {
      data
    }
  );
};

export const deleteStrategy = (id: number) => {
  return http.request<object>("delete", baseUrlApi(`strategy/${id}`));
};

export const copyStrategy = (data: StrategyCopyRequest) => {
  return http.request<Strategy>("post", baseUrlApi("strategy/copy"), {
    data
  });
};

export const runStrategy = (data: StrategyRunRequest) => {
  return http.request<StrategyResult>("post", baseUrlApi("strategy/run"), {
    data
  });
};

export const freezeStrategy = (data: StrategyRequestWithId) => {
  return http.request<Strategy>("post", baseUrlApi("strategy/freeze"), {
    data
  });
};

export const submitStrategy = (data: StrategyRequestWithId) => {
  return http.request<Strategy>("post", baseUrlApi("strategy/submit"), {
    data
  });
};
export const loadStrategy = (data: StrategyLoadRequest) => {
  return http.request<StrategyLoadResponse>(
    "post",
    baseUrlApi("strategy/load"),
    {
      data
    }
  );
};

export const getStrategyResult = (
  id: number
): Promise<StrategyResult | null> => {
  return http.request<StrategyResult | null>(
    "get",
    baseUrlApi(`strategy/get_result/${id}`)
  );
};

export const resumeStrategy = (data: StrategyResumeRequest) => {
  return http.request<StrategyResult>("post", baseUrlApi("strategy/resume"), {
    data
  });
};

export const listStrategyTask = (id: number) => {
  return http.request<StrategyTask[]>(
    "get",
    baseUrlApi(`strategy/list_tasks/${id}`)
  );
};

export const getStrategyStatus = (id: number) => {
  return http.request<string>("get", baseUrlApi(`strategy/get_status/${id}`));
};

export const getLatestStrategyTask = (id: number) => {
  return http.request<StrategyTask>(
    "get",
    baseUrlApi(`strategy/get_latest_task/${id}`)
  );
};

export const getStrategyTaskRunner = (id: number) => {
  return http.request<StrategyTaskRunner>(
    "get",
    baseUrlApi(`strategy/get_task_runner/${id}`)
  );
};

export const listStrategyTaskRunner = () => {
  return http.request<StrategyTaskRunner[]>(
    "get",
    baseUrlApi(`strategy/list_task_runners`)
  );
};
