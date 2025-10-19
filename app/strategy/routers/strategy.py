from typing import List, Union

from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    HTTPException,
    BackgroundTasks,
    Query,
    WebSocket,
    WebSocketDisconnect,
    WebSocketException,
    status,
)

from fastapi_users.authentication import Authenticator

from app.auth.strategy import RedisStrategy
from app.auth.models import User

from ..manager import StrategyManager, get_strategy_manager
from .. import schemas, exceptions, enums


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)


connection_manager = ConnectionManager()


async def get_token(
    _: WebSocket,
    session: str | None = Cookie(default=None),
    token: str | None = Query(default=None),
) -> str | None:
    if session is None and token is None:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)
    return token


def get_strategy_router(
    authenticator: Authenticator,
    requires_verification: bool = False,
) -> APIRouter:
    """生成 role 相关的路由"""
    router = APIRouter()

    get_current_active_user = authenticator.current_user(
        active=True, verified=requires_verification, superuser=False
    )

    @router.get(
        "/list",
        response_model=List[schemas.Strategy],
        dependencies=[Depends(get_current_active_user)],
        name="list strategies",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def list(
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        res = await strategy_manager.list_strategies(user.username)
        return res

    @router.post("/create_folder", response_model=str)
    async def create_folder(
        path: str,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            path = await strategy_manager.create_folder(user.username, path)
            return path
        except exceptions.StrategyAlreadyExists as e:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
            )

    @router.post(
        "/create",
        response_model=schemas.Strategy,
        dependencies=[Depends(get_current_active_user)],
        name="create strategy",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def create(
        strategy_create: schemas.StrategyCreateRequest,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            path = strategy_create.path
            while path.endswith("/"):
                path = path[:-1]

            strategy = await strategy_manager.create(
                username=user.username,
                path=strategy_create.path,
                name=strategy_create.name,
                ds_tag=strategy_create.ds_tag,
                mode=strategy_create.mode,
                description=strategy_create.description,
                benchmark=strategy_create.benchmark,
            )
        except exceptions.StrategyAlreadyExists as e:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略已经存在",
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

        return strategy

    @router.delete("/{id}")
    async def delete(
        id: int,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            await strategy_manager.delete(user.username, id)
        except exceptions.StrategyNotFound as e:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategySubmittedDeleteForbidden:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="无法删除已经提交的策略",
            )
        except exceptions.StrategyNotBelongToUser:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略不属于当前用户",
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    @router.post(
        "/copy",
        response_model=schemas.Strategy,
        dependencies=[Depends(get_current_active_user)],
        name="create strategy",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def copy(
        request: schemas.StrategyCopyRequest,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            strategy = await strategy_manager.copy(
                user.username,
                request.id,
                request.name,
            )
        except exceptions.StrategyNotBelongToUser:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略不属于当前用户",
            )
        except exceptions.StrategyNotFound as e:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )

        return strategy

    @router.get(
        "/get_default_margin_params",
        response_model=schemas.MarginParams,
        dependencies=[Depends(get_current_active_user)],
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def get_default_margin_params(
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            params = await strategy_manager.get_default_margin_params()
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

        return params

    @router.get(
        "/get_default_cost_params",
        response_model=schemas.CostParams,
        dependencies=[Depends(get_current_active_user)],
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def get_default_cost_params(
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            params = await strategy_manager.get_default_cost_params()
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

        return params

    @router.get(
        "/get_default_trading_params",
        response_model=schemas.TradingParams,
        dependencies=[Depends(get_current_active_user)],
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def get_default_trading_params(
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            params = await strategy_manager.get_default_trading_params()
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

        return params

    @router.post("/freeze", response_model=schemas.Strategy)
    async def freeze_strategy(
        request: schemas.FreezeStrategyRequest,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            strategy = await strategy_manager.freeze_strategy(user.username, request.id)
        except exceptions.StrategyNotFound as e:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategyNotBelongToUser:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略不属于当前用户",
            )
        except exceptions.StrategyStatusCannotFreeze:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="当前状态不能冻结",
            )
        return strategy

    @router.post("/submit", response_model=schemas.Strategy)
    async def submit_strategy(
        request: schemas.SubmitStrategyRequest,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            strategy = await strategy_manager.submit_strategy(user.username, request.id)
        except exceptions.StrategyNotFound as e:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategyNotBelongToUser:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略不属于当前用户",
            )
        except exceptions.StrategyStatusCannotFreeze:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="当前状态不能提交",
            )
        return strategy

    @router.get("/get_status/{id}", response_model=str)
    async def get_strategy_status(
        id: int,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            strategy = await strategy_manager.get_strategy_by_id(user.username, id)
        except exceptions.StrategyNotFound as e:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategyNotBelongToUser:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略不属于当前用户",
            )

        return enums.StrategyStatus(strategy.status).name

    @router.post(
        "/save",
        response_model=schemas.StrategySaveResponse,
        dependencies=[Depends(get_current_active_user)],
        name="save",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def save(
        request: schemas.StrategySaveRequest,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            result = await strategy_manager.save(
                user.username, request.id, request.content
            )

        except exceptions.StrategyNotFound as e:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategySaveFailed:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略保存失败",
            )
        except exceptions.StrategyStatusCannotSave:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="当前策略状态禁止编辑",
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        return result

    @router.post(
        "/load",
        response_model=schemas.StrategyLoadResponse,
        dependencies=[Depends(get_current_active_user)],
        name="load",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def load(
        request: schemas.StrategyLoadRequest,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            result = await strategy_manager.load(user.username, request)
        except exceptions.StrategyNotFound:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategyReadContentFailed:
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="读取策略内容失败",
            )
        except exceptions.StrategyLoadFromDumpFailed:
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="加载策略数据失败",
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        return result

    @router.post(
        "/run",
        dependencies=[Depends(get_current_active_user)],
        name="run",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def run(
        request: schemas.StrategyRunRequest,
        background_tasks: BackgroundTasks,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            await strategy_manager.run(user.username, request, background_tasks)
        except exceptions.StrategyNotFound:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategySaveFailed:
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="策略不保存失败",
            )
        except exceptions.StrategyRunFailed as e:
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"策略运行失败: {str(e)}",
            )
        except exceptions.StrategyResultEmpty:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="测试区间的净值序列为空",
            )
        except exceptions.StrategyCannotRunForCurrStatus:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="当前状态不能运行",
            )
        except exceptions.StrategyMaxRunningCountExceeded as e:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=f"超过最大可同时运行策略数量: {str(e)}",
            )
        except exceptions.StrategyIsRunning:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略正在运行",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )

    @router.get(
        "/get_task_runner/{id}",
        response_model=Union[schemas.StrategyTaskRunner, None],
    )
    async def task_runner(
        id: int,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            runner = await strategy_manager.get_task_runner(user.username, id)
        except exceptions.StrategyNotFound:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategyNotBelongToUser:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略不属于当前用户",
            )

        if runner is not None:
            res = schemas.StrategyTaskRunner(
                progress=runner.progress,
                status=runner.status.name,
                started_at=runner.started_at,
            )
            if runner.message is not None:
                res.message = runner.message
            if runner.finished_at is not None:
                res.finished_at = runner.finished_at
            return res
        return None

    @router.get(
        "/list_task_runners",
        response_model=List[schemas.StrategyTaskRunner],
    )
    async def list_task_runners(
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        runners = await strategy_manager.list_task_runners(user.username)
        res = []
        for runner in runners:
            obj = schemas.StrategyTaskRunner(
                progress=runner.progress,
                status=runner.status.name,
                started_at=runner.started_at,
                username=runner.username,
                strategy_id=runner.strategy_id,
                path=runner.path,
            )
            if runner.message is not None:
                obj.message = runner.message
            if runner.finished_at is not None:
                obj.finished_at = runner.finished_at
            res.append(obj)
        return res

    @router.get(
        "/get_latest_task/{id}",
        response_model=Union[schemas.StrategyTask, None],
    )
    async def get_latest_strategy_task(
        id: int,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            task = await strategy_manager.get_latest_strategy_task(user.username, id)
        except exceptions.StrategyNotFound:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
            )
        except exceptions.StrategyNotBelongToUser:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略不属于当前用户",
            )

        return task

    @router.get("/list_tasks/{id}", response_model=List[schemas.StrategyTask])
    async def list_tasks(
        id: int,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            tasks = await strategy_manager.get_tasks(user.username, id)
        except exceptions.StrategyNotFound:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategyNotBelongToUser:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略不属于当前用户",
            )
        return tasks

    @router.get("/get_result/{id}", response_model=Union[None, schemas.StrategyResult])
    async def get_result(
        id: int,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            result = await strategy_manager.get_strategy_result(user.username, id)
        except exceptions.StrategyNotFound:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
            )
        except exceptions.StrategyLoadFromDumpFailed:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="加载策略结果失败",
            )
        return result

    @router.post(
        "/resume",
        dependencies=[Depends(get_current_active_user)],
        name="resume",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
        },
    )
    async def resume(
        request: schemas.StrategyResumeRequest,
        background_tasks: BackgroundTasks,
        user: User = Depends(get_current_active_user),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        try:
            await strategy_manager.resume(user.username, request, background_tasks)
        except exceptions.StrategyNotFound:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail="策略不存在",
            )
        except exceptions.StrategySaveFailed:
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="策略不保存失败",
            )
        except exceptions.StrategyRunFailed as e:
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"策略运行失败: {str(e)}",
            )
        except exceptions.StrategyResultEmpty:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="测试区间的净值序列为空",
            )
        except exceptions.StrategyCannotRunForCurrStatus:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="当前状态不能运行",
            )
        except exceptions.StrategyMaxRunningCountExceeded as e:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=f"超过最大可同时运行策略数量: {str(e)}",
            )
        except exceptions.StrategyIsRunning:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="策略正在运行",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )

    @router.websocket("/{id}")
    async def websocket_endpoint(
        websocket: WebSocket,
        id: int,
        cookie_or_token: str = Depends(get_token),
        strategy_manager: StrategyManager = Depends(get_strategy_manager),
    ):
        await connection_manager.connect(websocket)
        try:
            while True:
                data = await websocket.receive_text()

                ss = authenticator.backends[0].get_strategy()

                username = None
                if isinstance(ss, RedisStrategy):
                    username = await ss.get_username_from_token(cookie_or_token)

                if username is None:
                    raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)

                # 构造消息
                try:
                    runner = await strategy_manager.get_task_runner(username, id)
                except Exception:
                    runner = None

                if runner is None:
                    msg = ""
                else:
                    res = schemas.StrategyTaskRunner(
                        progress=runner.progress,
                        status=runner.status.name,
                        started_at=runner.started_at,
                    )
                    if runner.message is not None:
                        res.message = runner.message
                    if runner.finished_at is not None:
                        res.finished_at = runner.finished_at

                    msg = res.model_dump_json(exclude_none=True)

                await connection_manager.send_personal_message(msg, websocket)

        except WebSocketDisconnect:
            print("websocket disconnect: ", id)
            connection_manager.disconnect(websocket)

    return router
