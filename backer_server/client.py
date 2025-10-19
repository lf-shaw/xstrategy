import grpc

from app.protos import bs_pb2, bs_pb2_grpc


def run():
    channel = grpc.insecure_channel("localhost:50051")
    stub = bs_pb2_grpc.BackerServiceStub(channel)

    request = bs_pb2.StrategyRequest(
        name="demo", account_id="shaolifu", cash=10000000, cur_dt=0, cur_oid=0
    )
    with open("demo.py", "rb") as f:
        request.content = f.read()

    trading_params = bs_pb2.TradingParams()
    trading_params.is_t0 = False
    trading_params.shortable = False
    trading_params.instant_fill = False
    trading_params.record_daily_position = False
    trading_params.mode = "SINGLE"
    trading_params.fill_type = "CLOSE"
    trading_params.stop_limit = 0.95
    trading_params.slippage = 0.0
    request.trading_params.CopyFrom(trading_params)

    margin_params = bs_pb2.MarginParams()
    margin_params.type = "STOCK"
    margin_params.risk_free_rate = 0.02
    margin_params.margin_cash_cost = 0.03
    margin_params.margin_security_cost = 0.04
    margin_params.margin_cash_ratio = 0.5
    margin_params.margin_ratio_long = 1.0
    margin_params.margin_ratio_short = 0.5
    margin_params.annualization_factor = 242
    request.margin_params.CopyFrom(margin_params)

    cost_params = bs_pb2.CostParams()
    cost_params.type = "STOCK"
    cost_params.commission_rate = 0.00012
    cost_params.tax_rate = 0.0005
    cost_params.min_commission = 0
    request.cost_params.CopyFrom(cost_params)

    datasource = bs_pb2.DataSource()
    datasource.tag = "ashare"
    datasource.since = "2020-01-01"
    request.datasource.CopyFrom(datasource)

    try:
        for response in stub.run(request):
            print(response.progress)
    except grpc.RpcError as e:
        print(e.details())


if __name__ == "__main__":
    run()
