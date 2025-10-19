import os
import shutil
import black
import pandas as pd

import grpc
import backer


from fastapi import BackgroundTasks, Depends

from app.protos import bs_pb2, bs_pb2_grpc
from app.database import get_strategy_db

from .models import StrategyDatabase
from . import exceptions, enums, schemas, utils, task


class StrategyManager:
    def __init__(self, db: StrategyDatabase):
        # 此处使用容器名作为服务地址
        # 必须是异步channel
        channel = grpc.aio.insecure_channel("backer:50051")
        self.__stub = bs_pb2_grpc.BackerServiceStub(channel)
        # 数据库
        self.__db = db

    async def get_strategy_by_id(self, username: str, strategy_id: int):
        strategy = await self.__db.get_strategy_by_id(strategy_id)
        if strategy is None:
            raise exceptions.StrategyNotFound(strategy_id)
        if strategy.username != username:
            raise exceptions.StrategyNotBelongToUser()

        return strategy

    async def update_strategy_description(self, strategy_id: int, description: str):
        """更新策略描述，只有非提交状态下才可以更新"""
        strategy = await self.__db.get_strategy_by_id(strategy_id)
        if strategy is None:
            raise exceptions.StrategyNotFound()

        # 已提交或者更高级别状态禁止修改策略描述
        if strategy.status >= enums.StrategyStatus.SUBMITTED.value:
            raise exceptions.StrategyStatusNotModifialbe()
        strategy = await self.__db.update_strategy_description(strategy, description)
        return strategy

    async def upgrade_strategy_status(self, strategy_id: int, status: int):
        """升级策略状态

        Notes
        -----
        策略状态不能降级
        """
        strategy = await self.__db.get_strategy_by_id(strategy_id)
        if strategy is None:
            raise exceptions.StrategyNotFound()
        if strategy.status >= status:
            raise exceptions.StrategyStatusCannotDowngrade()
        strategy = await self.__db.update_strategy_status(strategy, status)
        return strategy

    async def freeze_strategy(
        self, username: str, strategy_id: int
    ) -> schemas.Strategy:
        strategy = await self.__db.get_strategy_by_id(strategy_id)
        if strategy is None:
            raise exceptions.StrategyNotFound()
        if strategy.username != username:
            raise exceptions.StrategyNotBelongToUser()
        if strategy.status != enums.StrategyStatus.DRAFT.value:
            raise exceptions.StrategyStatusCannotFreeze()
        strategy = await self.__db.update_strategy_status(
            strategy, enums.StrategyStatus.TESTED.value
        )

        s = schemas.Strategy(
            id=strategy.id,
            path=strategy.path,
            username=strategy.username,
            name=strategy.name,
            description=strategy.description,
            benchmark=strategy.benchmark,
            ds_tag=strategy.ds_tag,
            mode=enums.StrategyMode(strategy.mode).name,
            status=enums.StrategyStatus(strategy.status).name,
            created_at=strategy.created_at,
            last_run_at=strategy.last_run_at,
        )
        return s

    async def submit_strategy(
        self, username: str, strategy_id: int
    ) -> schemas.Strategy:
        strategy = await self.__db.get_strategy_by_id(strategy_id)
        if strategy is None:
            raise exceptions.StrategyNotFound()
        if strategy.username != username:
            raise exceptions.StrategyNotBelongToUser()
        if strategy.status != enums.StrategyStatus.TESTED.value:
            raise exceptions.StrategyStatusCannotSubmit()
        strategy = await self.__db.update_strategy_status(
            strategy, enums.StrategyStatus.SUBMITTED.value
        )

        s = schemas.Strategy(
            id=strategy.id,
            path=strategy.path,
            username=strategy.username,
            name=strategy.name,
            description=strategy.description,
            benchmark=strategy.benchmark,
            ds_tag=strategy.ds_tag,
            mode=enums.StrategyMode(strategy.mode).name,
            status=enums.StrategyStatus(strategy.status).name,
            created_at=strategy.created_at,
            last_run_at=strategy.last_run_at,
        )
        return s

    async def list_strategies(self, username: str) -> list[schemas.Strategy]:
        """获得策略列表"""
        # 列出所有的策略
        li = await self.__db.list_strategies(username)
        res = []
        for obj in li:
            res.append(
                schemas.Strategy(
                    id=obj.id,
                    path=obj.path,
                    username=obj.username,
                    name=obj.name,
                    description=obj.description,
                    benchmark=obj.benchmark,
                    ds_tag=obj.ds_tag,
                    mode=enums.StrategyMode(obj.mode).name,
                    status=enums.StrategyStatus(obj.status).name,
                    created_at=obj.created_at,
                    last_run_at=obj.last_run_at,
                )
            )
        return res

    async def create_folder(self, username: str, path: str):
        """创建策略文件夹"""
        # 当前策略所在路径：${STRATEGY_DIR}/${username}/${name}/
        utils.get_strategy_dir(username, path)
        return path

    async def create(
        self,
        username: str,
        path: str,
        name: str,
        ds_tag: str,
        mode: str,
        description: str = None,
        benchmark: str = None,
    ) -> schemas.Strategy:
        """新建策略"""
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_username_and_path_and_name(
            username, path, name
        )
        if existed is not None:
            raise exceptions.StrategyAlreadyExists()

        # 当前策略所在路径：${STRATEGY_DIR}/${username}/${name}/
        strategy_dir = utils.get_strategy_dir(username, path)
        # 策略文件
        sfile = os.path.join(strategy_dir, f"{name}.py")

        if mode == "BATCH":
            shutil.copy(utils.get_strategy_template(False), sfile)
            mode_ = enums.StrategyMode.BATCH.value
        elif mode == "SINGLE":
            shutil.copy(utils.get_strategy_template(True), sfile)
            mode_ = enums.StrategyMode.SINGLE.value
        else:
            raise exceptions.StrategyModeNotSupported(f"不支持的策略运行模式 {mode}")

        strategy_in_db = await self.__db.create_strategy(
            username=username,
            path=path,
            name=name,
            ds_tag=ds_tag,
            mode=mode_,
            description=description,
            benchmark=benchmark,
        )

        # 返回构造的策略
        strategy = schemas.Strategy(
            id=strategy_in_db.id,
            path=path,
            username=username,
            name=name,
            description=description,
            benchmark=benchmark,
            ds_tag=ds_tag,
            mode=mode,  # 直接使用传入变量，无需转换
            status=enums.StrategyStatus(strategy_in_db.status).name,  # 需要转换
            last_run_at=strategy_in_db.last_run_at,
            created_at=strategy_in_db.created_at,
        )
        return strategy

    async def get_default_margin_params(self):
        model = backer.pybacker.StockMargin()
        return schemas.MarginParams(
            type="STOCK",
            risk_free_rate=model.risk_free_rate,
            margin_cash_cost=model.margin_cash_cost,
            margin_security_cost=model.margin_security_cost,
            margin_cash_ratio=model.margin_cash_ratio,
            margin_ratio_long=model.margin_ratio_long,
            margin_ratio_short=model.margin_ratio_short,
            annualization_factor=model.annualization_factor,
        )

    async def get_default_cost_params(self):
        model = backer.pybacker.StockCost()
        return schemas.CostParams(
            type="STOCK",
            commission_rate=model.commission_rate,
            min_commission=model.min_commission,
            tax_rate=model.tax_rate,
        )

    async def get_default_trading_params(self):
        params = backer.pybacker.TradingParams()
        return schemas.TradingParams(
            is_t0=params.is_t0,
            shortable=params.shortable,
            instant_fill=params.instant_fill,
            record_daily_position=params.record_daily_position,
            fill_type=params.fill_type,
            stop_limit=params.stop_limit,
            slippage=params.slippage,
        )

    async def save(
        self, username: str, id: int, content: str
    ) -> schemas.StrategySaveResponse:
        """保存策略内容"""
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_id(id)
        if existed is None:
            raise exceptions.StrategyNotFound()
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()
        if existed.status >= enums.StrategyStatus.TESTED.value:
            raise exceptions.StrategyStatusCannotSave()

        # 格式化
        try:
            content = black.format_str(content, mode=black.Mode())
            response = schemas.StrategySaveResponse(content=content, formatted=True)
        except Exception as e:
            response = schemas.StrategySaveResponse(content=str(e), formatted=False)

        strategy_dir = utils.get_strategy_dir(username, existed.path)
        sfile = os.path.join(strategy_dir, f"{existed.name}.py")
        try:
            with open(sfile, "wb") as f:  # w-覆盖写入
                f.write(content.encode())
        except Exception as e:
            print(f"策略保存失败 {str(e)}")
            raise exceptions.StrategySaveFailed() from None

        return response

    async def delete(self, username: str, id: int):
        """删除策略"""
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_id(id)
        if existed is None:
            raise exceptions.StrategyNotFound()
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()

        path = existed.path
        name = existed.name

        # 删除数据库记录
        await self.__db.delete_strategy(existed)

        # 删除文件
        strategy_dir = utils.get_strategy_dir(username, path)  # 策略目录
        sfile = os.path.join(strategy_dir, f"{name}.py")  # 策略文件
        dfile = os.path.join(strategy_dir, f"{name}.db")  # 数据文件
        if os.path.exists(sfile):
            os.remove(sfile)
        if os.path.exists(dfile):
            os.remove(dfile)

    async def copy(self, username: str, id: int, name: str):
        """复制策略"""
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_id(id)
        if existed is None:
            raise exceptions.StrategyNotFound()
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()

        path = existed.path
        src_name = existed.name

        # 只复制策略文件
        strategy_dir = utils.get_strategy_dir(username, path)
        src_sfile = os.path.join(strategy_dir, f"{src_name}.py")  # 原策略文件
        des_sfile = os.path.join(strategy_dir, f"{name}.py")  # 目标策略文件
        # 复制文件
        shutil.copy(src_sfile, des_sfile)

        # 创建数据库记录
        strategy_in_db = await self.__db.create_strategy(
            username=username,
            path=path,
            name=name,
            ds_tag=existed.ds_tag,
            mode=existed.mode,
            description=existed.description,
            benchmark=existed.benchmark,
        )

        # 返回构造的策略
        strategy = schemas.Strategy(
            id=strategy_in_db.id,
            path=path,
            username=username,
            name=name,
            description=existed.description,
            benchmark=existed.benchmark,
            ds_tag=existed.ds_tag,
            mode=enums.StrategyMode(existed.mode).name,  # 直接使用传入变量，无需转换
            status=enums.StrategyStatus(strategy_in_db.status).name,  # 需要转换
            last_run_at=strategy_in_db.last_run_at,
            created_at=strategy_in_db.created_at,
        )

        return strategy

    async def run(
        self,
        username: str,
        request: schemas.StrategyRunRequest,
        background_tasks: BackgroundTasks,
    ):
        """新运行策略"""
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_id(request.id)
        if existed is None:
            raise exceptions.StrategyNotFound()
        if existed.status >= enums.StrategyStatus.TESTED.value:
            raise exceptions.StrategyCannotRunForCurrStatus()
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()

        # 禁止重复运行
        if task.is_running(existed.id):
            raise exceptions.StrategyIsRunning()

        # 检查正在运行中策略的数量
        count = task.count_running_tasks(username)
        max_running_count = utils.get_max_running_count()
        if count >= max_running_count:
            raise exceptions.StrategyMaxRunningCountExceeded(max_running_count)

        # 策略路径
        path = existed.path
        name = existed.name

        # 策略文件
        strategy_dir = utils.get_strategy_dir(username, path)  # 策略目录
        strategy_name = f"{name}.py"
        sfile = os.path.join(strategy_dir, strategy_name)
        # 策略内容
        try:
            with open(sfile, "rb") as f:  # w-覆盖写入
                content = f.read().decode()
        except Exception as e:
            print(f"策略读取失败 {str(e)}")
            raise exceptions.StrategyReadContentFailed() from None

        # 向策略服务器发送的请求
        rpc_request = bs_pb2.StrategyRequest(
            name=name,
            account_id=username,
            cash=request.init_cash,
            content=content.encode(),
            cur_oid=0,  # 新运行为 0
            cur_dt=0,  # 新运行为 0
        )

        datasource = bs_pb2.DataSource(
            tag=existed.ds_tag,
            since=request.since,
            until=request.until,
        )
        rpc_request.datasource.CopyFrom(datasource)

        trading_params = utils.create_pb_trading_params(
            request.trading_params, enums.StrategyMode(existed.mode).name
        )
        rpc_request.trading_params.CopyFrom(trading_params)

        margin_params = utils.create_pb_margin_params(request.margin_params)
        rpc_request.margin_params.CopyFrom(margin_params)

        cost_params = utils.create_pb_cost_params(request.cost_params)
        rpc_request.cost_params.CopyFrom(cost_params)

        # 添加策略任务
        t = await self.__db.create_strategy_task(existed)
        runner = task.StrategyRunner(
            task_id=t.id,
            username=existed.username,
            name=existed.name,
            path=existed.path,
            strategy_id=existed.id,
            started_at=t.started_at,
            progress=0,
            status=enums.StrategyTaskStatus.RUNNING,
        )
        task.add_task(existed.id, runner)

        background_tasks.add_task(
            task.run_backgroup_test,
            username,
            existed.id,
            strategy_dir,
            rpc_request,
            runner,
            t.id,
            True,  # 新运行
        )

    async def get_task_runner(
        self, username: str, strategy_id: int
    ) -> task.StrategyRunner | None:
        """获取任务运行记录"""
        runner = task.get_task(strategy_id)

        if runner is None:
            return None
        if runner.username != username:
            raise exceptions.StrategyNotBelongToUser()
        return runner

    async def list_task_runners(self, username: str) -> list[task.StrategyRunner]:
        """获取所有正在运行的任务"""
        return task.list_tasks(username)

    async def get_latest_strategy_task(
        self, username: str, strategy_id: int
    ) -> schemas.StrategyTask:
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_id(strategy_id)
        if existed is None:
            raise exceptions.StrategyNotFound()
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()

        task = await self.__db.get_latest_strategy_task(strategy_id)
        if task is None:
            return None

        res = schemas.StrategyTask(
            id=task.id,
            strategy_id=task.strategy_id,
            started_at=task.started_at,
            status=enums.StrategyTaskStatus(task.status).name,
            finished_at=task.finished_at,
            message=task.message,
        )
        return res

    async def get_tasks(
        self, username: str, strategy_id: int
    ) -> list[schemas.StrategyTask]:
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_id(strategy_id)
        if existed is None:
            raise exceptions.StrategyNotFound()
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()

        li = await self.__db.get_tasks_of_strategy(strategy_id)
        res = []
        for task in li:
            res.append(
                schemas.StrategyTask(
                    id=task.id,
                    strategy_id=task.strategy_id,
                    started_at=task.started_at,
                    status=enums.StrategyTaskStatus(task.status).name,
                    finished_at=task.finished_at,
                    message=task.message,
                )
            )

    async def load(self, username: str, request: schemas.StrategyLoadRequest):
        """加载（但不运行）策略"""
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_id(request.id)
        if existed is None:
            raise exceptions.StrategyNotFound()

        # 此处由于要加载路径因此要求必须一致，外层处理分享逻辑
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()

        # 策略目录
        name = existed.name
        path = existed.path
        strategy_dir = utils.get_strategy_dir(username, path)  # 策略目录

        # 读取策略代码内容
        content = utils.read_strategy_content(name, strategy_dir)
        if content is None:
            raise exceptions.StrategyReadContentFailed()

        cash = None
        since = None
        until = None

        # 如果策略还没有测试过
        if existed.status == enums.StrategyStatus.NEW.value:
            params = backer.pybacker.TradingParams()  # 默认的
            margin_model = backer.pybacker.StockMargin()  # 默认股票
            cost_model = backer.pybacker.StockCost()  # 默认股票

        else:
            # 加载策略：不加载数据源
            try:
                ss = backer.strategy.Strategy.load(
                    name, strategy_dir, load_datasource=False
                )
            except Exception as e:
                print(f"load strategy {name} from {strategy_dir} failed: {e}")
                raise exceptions.StrategyLoadFromDumpFailed() from None

            params = ss.get_trading_params()
            margin_model = ss.get_margin_model()
            cost_model = ss.get_cost_model()
            cash = ss.portfolio.cash
            pnl = ss.get_pnl()
            if len(pnl) > 0:
                since = pd.to_datetime(pnl[0].dt).strftime("%Y-%m-%d")
                until = pd.to_datetime(pnl[-1].dt).strftime("%Y-%m-%d")

        trading_params = utils.create_schemas_trading_params_from_backer(params)
        margin_params = utils.create_schemas_margin_params_from_model(margin_model)
        cost_params = utils.create_schemas_cost_params_from_model(cost_model)

        res = schemas.StrategyLoadResponse(
            content=content.decode(),
            cash=cash,
            since=since,
            until=until,
            strategy=schemas.Strategy(
                id=existed.id,
                path=existed.path,
                username=existed.username,
                name=existed.name,
                description=existed.description,
                benchmark=existed.benchmark,
                ds_tag=existed.ds_tag,
                mode=enums.StrategyMode(existed.mode).name,
                status=enums.StrategyStatus(existed.status).name,
                created_at=existed.created_at,
                last_run_at=existed.last_run_at,
            ),
            trading_params=trading_params,
            margin_params=margin_params,
            cost_params=cost_params,
        )

        return res

    async def resume(
        self,
        username: str,
        request: schemas.StrategyResumeRequest,
        background_tasks: BackgroundTasks,
    ):
        # 检查数据库中是否存在
        existed = await self.__db.get_strategy_by_id(request.id)
        if existed is None:
            raise exceptions.StrategyNotFound()
        if existed.status >= enums.StrategyStatus.SUBMITTED.value:
            raise exceptions.StrategyCannotRunForCurrStatus()
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()

        # 禁止重复运行
        if task.is_running(existed.id):
            raise exceptions.StrategyIsRunning()

        # 检查正在运行中策略的数量
        count = task.count_running_tasks(username)
        max_running_count = utils.get_max_running_count()
        if count >= max_running_count:
            raise exceptions.StrategyMaxRunningCountExceeded(max_running_count)

        # 策略路径
        path = existed.path
        name = existed.name

        # 策略文件
        strategy_dir = utils.get_strategy_dir(username, path)  # 策略目录
        strategy_name = f"{name}.py"
        sfile = os.path.join(strategy_dir, strategy_name)
        # 策略内容
        try:
            with open(sfile, "rb") as f:  # w-覆盖写入
                content = f.read().decode()
        except Exception as e:
            print(f"策略读取失败 {str(e)}")
            raise exceptions.StrategyReadContentFailed() from None

        # 加载策略：不加载数据源
        try:
            strategy = backer.strategy.Strategy.load(
                name, strategy_dir, load_datasource=False
            )
        except Exception as e:
            print(f"load strategy {name} from {strategy_dir} failed: {e}")
            raise exceptions.StrategyLoadFromDumpFailed() from None

        # 向策略服务器发送的请求
        cash = strategy.portfolio.cash
        cur_oid = strategy.get_current_oid()
        cur_dt = strategy.get_current_dt()
        params = strategy.get_trading_params()
        margin_model = strategy.get_margin_model()
        cost_model = strategy.get_cost_model()

        # 向策略服务器发送的请求
        rpc_request = bs_pb2.StrategyRequest(
            name=name,
            account_id=username,
            cash=cash,
            cur_oid=cur_oid,
            cur_dt=cur_dt,
            content=content.encode(),
        )

        extra_params = strategy._get_extra_params()
        if extra_params:
            rpc_request.extra_params = extra_params

        datasource = bs_pb2.DataSource(
            tag=existed.ds_tag,
            since=pd.to_datetime(cur_dt).strftime("%Y-%m-%d"),
        )
        rpc_request.datasource.CopyFrom(datasource)

        trading_params = utils.create_pb_trading_params_from_backer(
            params, enums.StrategyMode(existed.mode).name
        )
        rpc_request.trading_params.CopyFrom(trading_params)

        margin_params = utils.create_pb_margin_params_from_model(margin_model)
        rpc_request.margin_params.CopyFrom(margin_params)

        cost_params = utils.create_pb_cost_params_from_model(cost_model)
        rpc_request.cost_params.CopyFrom(cost_params)

        positions = utils.create_pb_positions(strategy.portfolio.positions)
        rpc_request.positions.extend(positions)

        cached_order = utils.create_pb_cached_orders(
            strategy.get_copied_cached_orders()
        )
        rpc_request.cached_orders.extend(cached_order)

        # 添加策略任务
        t = await self.__db.create_strategy_task(existed)
        runner = task.StrategyRunner(
            task_id=t.id,
            username=existed.username,
            name=existed.name,
            path=existed.path,
            strategy_id=existed.id,
            started_at=t.started_at,
            progress=0,
            status=enums.StrategyTaskStatus.RUNNING,
        )
        task.add_task(existed.id, runner)

        background_tasks.add_task(
            task.run_backgroup_test,
            username,
            existed.id,
            strategy_dir,
            rpc_request,
            runner,
            t.id,
            False,  # 不是新运行
        )

    async def get_strategy_result(
        self, username: str, id: int
    ) -> schemas.StrategyResult | None:
        """获取策略结果"""
        existed = await self.__db.get_strategy_by_id(id)
        if existed is None:
            raise exceptions.StrategyNotFound()
        # 此处由于要加载路径因此要求必须一致，外层处理分享逻辑
        if existed.username != username:
            raise exceptions.StrategyNotBelongToUser()

        # 策略目录
        name = existed.name
        path = existed.path
        strategy_dir = utils.get_strategy_dir(username, path)  # 策略目录

        # 如果策略还没有测试过
        if existed.status == enums.StrategyStatus.NEW.value:
            ss = None
        # 如果策略正在测试中
        elif task.is_running(id):
            ss = None
        # 加载之前的策略数据
        else:
            # 加载策略：不加载数据源
            try:
                ss = backer.strategy.Strategy.load(
                    name, strategy_dir, load_datasource=False
                )
            except Exception as e:
                print(f"load strategy {name} from {strategy_dir} failed: {e}")
                raise exceptions.StrategyLoadFromDumpFailed() from None

        if ss is not None:
            # 如果有 result
            pnls = []
            for pnl in ss.get_pnl():
                pnls.append(
                    schemas.DailyPnL(
                        dt=pd.to_datetime(pnl.dt).strftime("%Y-%m-%d"),
                        cash=pnl.cash,
                        cost=pnl.cost,
                        net_value=pnl.net_value,
                        market_value=pnl.market_value,
                        turnover=pnl.turnover,
                    )
                )

            holdings = []
            cash = ss.portfolio.cash
            net_value = ss.portfolio.net_value
            holdings.append(
                schemas.Holding(sid="cash", net_value=cash, weight=cash / net_value)
            )
            for h in ss.portfolio.positions:
                holdings.append(
                    schemas.Holding(
                        sid=h.sid,
                        net_value=h.margin_balance,
                        weight=h.margin_balance / net_value,
                    )
                )

            result = schemas.StrategyResult(pnls=pnls, holdings=holdings)
            return result


async def get_strategy_manager(db: StrategyDatabase = Depends(get_strategy_db)):
    yield StrategyManager(db)
