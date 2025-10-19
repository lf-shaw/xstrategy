import importlib.util
import io
import importlib
import threading
import queue
import json

import grpc
import backer

from contextlib import contextmanager
from types import MethodType

from .protos import bs_pb2, bs_pb2_grpc

from . import utils

from dataclasses import dataclass


@dataclass
class Message:
    type: int
    body: object


class BackerService(bs_pb2_grpc.BackerServiceServicer):
    def run(self, request: bs_pb2.StrategyRequest, context: grpc.ServicerContext):
        trading_params = utils.create_trading_params(request.trading_params)

        # 备份全局变量表
        globals_bk = utils.backup_globals()

        # 将代码字符串加载到 BytesIO 对象中
        module_stream = io.BytesIO(request.content)
        # 创建一个新的模块规范
        module_name = "user_strategy"
        spec = importlib.util.spec_from_loader(module_name, loader=None)
        # 创建一个新的模块
        module = importlib.util.module_from_spec(spec)
        # 将代码中的对象添加到模块中
        exec(module_stream.read(), module.__dict__)

        # 利用模块更新全局符号表
        attrs = vars(module)
        globals().update(attrs)

        if request.trading_params.mode == backer.pybacker.StrategyMode.SINGLE.name:
            assert "on_bar" in attrs, "on_bar 函数未定义"
        elif request.trading_params.mode == backer.pybacker.StrategyMode.BATCH.name:
            assert "on_bars" in attrs, "on_bars 函数未定义"

        # 在进度回调中发送计算进度给 客户端
        msg_queue = queue.Queue()

        class Strategy(backer.strategy.Strategy):
            # 重载策略
            def initialize(self):
                if "initialize" in attrs:
                    attrs["initialize"](self)

            def on_bar(self, bar: backer.pybacker.Bar):
                if "on_bar" in attrs:
                    attrs["on_bar"](self, bar)

            def on_bars(self, dt, bars):
                if "on_bars" in attrs:
                    attrs["on_bars"](self, dt, bars)

            def on_progress(self, progress: int):
                # 只发送 < 100 的进度
                if progress < 100:
                    resp = bs_pb2.StrategyResponse(progress=progress)
                    msg = Message(type=0, body=resp)
                    msg_queue.put(msg)

        # 创建一个策略对象
        strategy = Strategy(
            request.name,
            request.account_id,
            request.cash,
            trading_params,
            utils.create_datasource(request.datasource),
            utils.create_margin_model(request.margin_params),
            utils.create_cost_model(request.cost_params),
            request.cur_oid,
            request.cur_dt,
            utils.create_cached_orders(request.cached_orders),
            utils.create_positions(request.positions),
            backer.pybacker.PnLVector(),  # 空的即可，因为我们回测不需要历史的 PnL
        )

        # 覆盖额外参数
        if request.extra_params:
            params: dict = json.loads(request.extra_params)
            for k, v in params.items():
                setattr(strategy, k, v)

        # 使用线程来运行 strategy.run()
        def run_strategy():
            try:
                strategy.run()
            except Exception as e:
                err_msg = Message(type=1, body=str(e))
                msg_queue.put(err_msg)
            finally:
                msg_queue.put(None)  # 结束标志

        threading.Thread(target=run_strategy).start()

        # 处理进度消息队列
        while True:
            msg = msg_queue.get()
            if msg is None:
                break
            elif msg.type != 0:
                utils.restore_globals(globals_bk)
                context.set_details(msg.body)
                context.set_code(grpc.StatusCode.INTERNAL)
                return  # 退出
            else:
                yield msg.body

        # 还原全局变量表
        utils.restore_globals(globals_bk)

        # 返回结果
        result = bs_pb2.StrategyResult(
            cash=strategy.portfolio.cash,
            cur_oid=strategy.get_current_oid(),
            cur_dt=strategy.get_current_dt(),
        )

        # 提取额外参数
        extra_params = strategy._get_extra_params()
        if extra_params:
            result.extra_params = extra_params

        result.positions.extend(utils.create_pb_positions(strategy.portfolio.positions))

        result.cached_orders.extend(
            utils.create_pb_orders(strategy.get_copied_cached_orders())
        )
        result.pnls.extend(utils.create_pb_pnls(strategy.get_pnl()))

        # 发送 100 进度及结果
        resp = bs_pb2.StrategyResponse(progress=100, result=result)
        yield resp

    def ping(self, request: bs_pb2.Ping, context: grpc.ServicerContext):
        """测试应答"""
        return bs_pb2.Pong()
