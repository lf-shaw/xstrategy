import asyncio
import json
import grpc
import backer

from typing import Optional

from datetime import datetime
from dataclasses import dataclass

from app.protos import bs_pb2, bs_pb2_grpc

from .models import StrategyDatabase, Strategy, StrategyTask
from . import enums, utils
from ..database import async_session_maker


@dataclass
class StrategyRunner:
    task_id: int
    strategy_id: int
    name: str
    path: str
    username: str
    progress: int
    started_at: datetime
    status: enums.StrategyTaskStatus
    message: Optional[str] = None
    finished_at: Optional[datetime] = None


# 全局任务字典
# 记录策略的后台计算任务
# {
#   strategy_id: StrategyTask,
# }
# 记录的原因是不用频繁查询数据库
TASKS: dict[int, StrategyRunner] = {}


async def clean_tasks():
    global TASKS
    while True:
        # 剔除已完成超过 1 个小时的
        TASKS = {
            k: v
            for k, v in TASKS.items()
            if (v.status != enums.StrategyTaskStatus.FINISHED)
            or ((v.finished_at - v.started_at).total_seconds() < 3600)
        }
        await asyncio.sleep(120)


# 定期删除已经完成的任务
asyncio.create_task(clean_tasks())


def count_running_tasks(username: str):
    """计算运行中的策略数"""
    li = [
        k
        for k, v in TASKS.items()
        if (v.status == enums.StrategyTaskStatus.RUNNING) and (v.username == username)
    ]
    return len(li)


def add_task(strategy_id: int, runner: StrategyRunner):
    """添加任务"""
    TASKS[strategy_id] = runner


def get_task(strategy_id: int):
    """获取任务"""
    return TASKS.get(strategy_id)


def is_running(strategy_id: int):
    return (
        strategy_id in TASKS
        and TASKS[strategy_id].status == enums.StrategyTaskStatus.RUNNING
    )


def list_tasks(username: str) -> list[StrategyRunner]:
    """列出用户所有记录的任务"""
    res = []
    for runner in TASKS.values():
        if runner.username == username:
            res.append(runner)
    return res


async def run_backgroup_test(
    username: str,
    strategy_id: int,
    strategy_dir: str,
    request: bs_pb2.StrategyRequest,
    runner: StrategyRunner,
    task_id: int,
    is_new: bool = False,
):
    """运行后台测试任务"""
    channel = grpc.aio.insecure_channel("backer:50051")
    stub = bs_pb2_grpc.BackerServiceStub(channel)

    async with async_session_maker() as session:
        db = StrategyDatabase(session, Strategy, StrategyTask)

        try:
            async for response in stub.run(request):
                response: bs_pb2.StrategyResponse  # 标注 response 的类型

                # 更新进度
                runner.progress = response.progress  # type: ignore

                # 如果有结果了
                if response.HasField("result"):

                    result = response.result

                    # 如果没有任何净值序列
                    if len(result.pnls) == 0:
                        # 更新数据库中的任务状态
                        task = await db.finish_strategy_task_by_id(
                            task_id,
                            enums.StrategyTaskStatus.FINISHED.value,
                            "指定时间区间内净值序列为空",
                        )
                        runner = TASKS[strategy_id]
                        runner.status = enums.StrategyTaskStatus.FINISHED
                        runner.message = "指定时间区间内净值序列为空"
                        runner.finished_at = task.finished_at
                        return
                    else:
                        # 根据 response 重建策略
                        # 新运行的策略的 pnls 就是全部的
                        strategy = backer.strategy.Strategy(
                            request.name,
                            username,
                            result.cash,
                            utils.create_backer_trading_params(request.trading_params),
                            utils.create_backer_datasource(request.datasource.tag),
                            utils.create_margin_model(request.margin_params),
                            utils.create_cost_model(request.cost_params),
                            result.cur_oid,
                            result.cur_dt,
                            utils.create_backer_cached_orders(result.cached_orders),
                            utils.create_backer_positions(result.positions),
                            utils.create_backer_pnls(result.pnls),
                        )

                        # 更新/设置额外参数
                        if result.extra_params:
                            extra_params: dict = json.loads(result.extra_params)
                            for k, v in extra_params.items():
                                setattr(strategy, k, v)

                        # 保存策略数据
                        strategy.dump(strategy_dir, overwrite=is_new)

                        # TODO 使用事务

                        # 更新数据库中的策略
                        await db.update_strategy_after_successfull_run_by_id(
                            strategy_id
                        )

                        # 更新数据库中的任务状态
                        t = await db.finish_strategy_task_by_id(
                            task_id,
                            enums.StrategyTaskStatus.FINISHED.value,
                        )
                        runner = TASKS[strategy_id]
                        runner.status = enums.StrategyTaskStatus.FINISHED
                        runner.message = "成功"
                        runner.finished_at = t.finished_at
                        return

        except grpc.RpcError as e:
            # 更新数据库中的任务状态
            t = await db.finish_strategy_task_by_id(
                task_id, enums.StrategyTaskStatus.FAILED.value, e.details()
            )
            runner = TASKS[strategy_id]
            runner.status = enums.StrategyTaskStatus.FAILED
            runner.message = e.details()
            runner.finished_at = t.finished_at
            return
