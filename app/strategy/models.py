from datetime import datetime
from typing import Dict, Any, Union, List

from sqlalchemy.orm import (
    Mapped,
    relationship,
    mapped_column,
)
from sqlalchemy import (
    Integer,
    String,
    and_,
    select,
    UniqueConstraint,
    ForeignKey,
    desc,
)
from sqlalchemy.sql import Select, func
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_users_db_sqlalchemy.generics import TIMESTAMPAware

from app.utils import utc_now
from ..base import Base

from . import enums


class Strategy(Base):
    """策略"""

    __tablename__ = "strategy"

    # 自增主键
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 路径
    path: Mapped[str] = mapped_column(String(length=1024), nullable=False)
    # 策略名称
    name: Mapped[str] = mapped_column(String(length=32), nullable=False)
    # 用户名
    username: Mapped[str] = mapped_column(String(length=32), nullable=False)
    # 描述
    description: Mapped[str] = mapped_column(
        String(length=1024), unique=False, nullable=True
    )
    # 基准指数
    benchmark: Mapped[str] = mapped_column(String(length=32), nullable=True)

    # 数据源标签
    ds_tag: Mapped[str] = mapped_column(String(length=32), nullable=False)
    # 策略模式
    mode: Mapped[int] = mapped_column(Integer, nullable=False)

    # 策略状态: NEW/TESTING/SUBMITTED
    status: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware, default=func.now(), nullable=False
    )
    # 最后运行时间
    last_run_at: Mapped[datetime] = mapped_column(TIMESTAMPAware, nullable=True)

    # 关系定义，用于级联删除
    tasks: Mapped[List["StrategyTask"]] = relationship(
        "StrategyTask", cascade="all, delete-orphan"
    )

    UniqueConstraint("username", "path", "name", name="uix_username_path_name")


class StrategyTask(Base):
    __tablename__ = "strategy_task"

    # 自增主键
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 策略 id
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategy.id"), nullable=False)

    # 开始时间
    started_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware, default=func.now(), nullable=False
    )

    # 结束时间
    finished_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware, default=func.now(), nullable=True
    )

    # 状态
    status: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # 消息
    message: Mapped[str] = mapped_column(String(length=1024), nullable=True)


class StrategyDatabase:
    """策略数据库"""

    session: AsyncSession
    strategy_table: Strategy
    task_table: StrategyTask

    def __init__(
        self,
        session: AsyncSession,
        strategy_table: Strategy,
        task_table: StrategyTask,
    ) -> None:
        self.session = session
        self.strategy_table = strategy_table
        self.task_table = task_table

    async def create_strategy(
        self,
        username: str,
        path: str,
        name: str,
        ds_tag: str,
        mode: int,
        description: str = None,
        benchmark: str = None,
    ) -> Strategy:
        """创建策略"""
        data = {
            "username": username,
            "path": path,
            "name": name,
            "ds_tag": ds_tag,
            "mode": mode,
            "benchmark": benchmark,
            "description": description,
            "status": enums.StrategyStatus.NEW.value,
        }
        strategy = await self.__add_record(Strategy, data)
        return strategy

    async def get_strategy_by_username_and_path_and_name(
        self, username: str, path: str, name: str
    ) -> Strategy | None:
        statement = select(Strategy).where(
            and_(
                Strategy.name == name,
                Strategy.path == path,
                Strategy.username == username,
            )
        )
        return await self.__execute(statement)

    async def list_strategies(self, username: str) -> List[Strategy]:
        """查询用户策略列表"""
        statement = select(self.strategy_table).where(
            self.strategy_table.username == username
        )

        statement = statement.order_by(desc(self.strategy_table.created_at))

        result = await self.__execute(statement, only_one=False, unique=True)
        return result

    async def get_strategy_by_id(self, id: int) -> Strategy | None:
        statement = select(self.strategy_table).where(self.strategy_table.id == id)
        result = await self.__execute(statement)
        return result

    async def delete_strategy(self, strategy: Strategy) -> None:
        """删除策略"""
        await self.__delete_record(strategy)

    async def update_strategy_description(
        self, strategy: Strategy, description: str
    ) -> Strategy:
        obj = await self.__update_record(strategy, {"description": description})
        return obj

    async def update_strategy_after_successfull_run_by_id(
        self, strategy_id: int
    ) -> Strategy:
        strategy = await self.get_strategy_by_id(strategy_id)
        if strategy is None:
            return None

        # 只有 NEW 需要自动改变为 DRAFT
        if strategy.status == enums.StrategyStatus.NEW.value:
            data = {
                "last_run_at": utc_now(),
                "status": enums.StrategyStatus.DRAFT.value,
            }
        else:
            data = {
                "last_run_at": utc_now(),
            }
        obj = await self.__update_record(strategy, data)
        return obj

    async def update_strategy_status(self, strategy: Strategy, status: int) -> Strategy:
        obj = await self.__update_record(strategy, {"status": status})
        return obj

    async def get_strategy_task_by_id(self, task_id: int) -> StrategyTask | None:
        statement = select(self.task_table).where(self.task_table.id == task_id)
        result = await self.__execute(statement)
        return result

    async def create_strategy_task(
        self,
        strategy: Strategy,
    ) -> StrategyTask:
        """创建策略任务记录"""

        # 插入新记录
        data = {
            "strategy_id": strategy.id,
            "status": enums.StrategyTaskStatus.RUNNING.value,
            "started_at": utc_now(),
        }
        task_record = await self.__add_record(StrategyTask, data)

        # 如果数量超过 20 则删除一条旧纪录
        stmt = select(func.count(self.task_table.id)).where(
            self.task_table.strategy_id == strategy.id
        )
        count = await self.session.execute(stmt)
        count = count.scalar()

        if count > 20:
            oldest_record = await self.__execute(
                (
                    select(self.task_table)
                    .where(self.task_table.strategy_id == strategy.id)
                    .order_by(self.task_table.id.asc())
                    .limit(1)
                )
            )

            # 删除最老的记录
            await self.__delete_record(oldest_record)

        return task_record

    async def get_latest_strategy_task(self, strategy_id: int) -> StrategyTask | None:
        """获取策略最新的任务记录"""
        statement = select(self.task_table).where(
            self.task_table.strategy_id == strategy_id
        )
        statement = statement.order_by(desc(self.task_table.started_at)).limit(1)
        return await self.__execute(statement, only_one=True, unique=True)

    async def finish_strategy_task(
        self,
        task_record: StrategyTask,
        status: int,
        message: str = None,
    ) -> StrategyTask:
        """更新策略任务记录"""
        data = {
            "status": status,
            "finished_at": utc_now(),
        }
        if message:
            data["message"] = message
        obj = await self.__update_record(task_record, data)
        return obj

    async def finish_strategy_task_by_id(
        self,
        task_id: int,
        status: int,
        message: str = None,
    ) -> StrategyTask | None:
        """更新策略任务记录"""

        stmt_select = select(self.task_table).where(self.task_table.id == task_id)
        task = await self.__execute(stmt_select)
        if task is None:
            return None

        data = {
            "status": status,
            "finished_at": utc_now(),
        }
        if message:
            data["message"] = message
        obj = await self.__update_record(task, data)
        return obj

    async def get_tasks_of_strategy(self, strategy_id: int) -> List[StrategyTask]:
        statement = select(self.task_table).where(
            self.task_table.strategy_id == strategy_id
        )
        statement = statement.order_by(desc(self.task_table.started_at))
        result = await self.__execute(statement, only_one=False, unique=True)
        return result

    async def __execute(self, statement: Select, only_one=True, unique=False):
        """执行语句

        Parameters
        ----------
        statement : Select
            待执行的语句
        only_one : bool, optional
            是否只取一条数据或者无数据时返回 None，适合唯一性数据查询, by default True
        unique : bool, optional
            当有联合查询时结果需要 unique 时调用, by default False

        Returns
        -------
        object or list of object
            结果或者结果集合
        """
        results = await self.session.execute(statement)
        if only_one:
            return results.unique().scalar_one_or_none()
        else:
            if unique:
                return [r[0] for r in results.unique().all()]
            else:
                return [r[0] for r in results.all()]

    async def __add_record(self, Obj, create_dict: Dict[str, Any]):
        obj = Obj(**create_dict)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def __update_record(self, obj, update_dict: Dict[str, Any]):
        """更新 非外键 字段"""
        for key, value in update_dict.items():
            setattr(obj, key, value)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def __delete_record(self, obj) -> None:
        await self.session.delete(obj)
        await self.session.commit()

    async def refresh_attribute(self, obj, attribute_names: List[str]):
        """force lazy-loaded relationships to load

        ref: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#sqlalchemy.ext.asyncio.AsyncSession.refresh
        """
        await self.session.refresh(obj, attribute_names=attribute_names)
