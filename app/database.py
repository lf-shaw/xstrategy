from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


from .base import Base
from .auth.models import Group, OAuthAccount, Role, User, UserDataBase

from .strategy.models import Strategy, StrategyTask, StrategyDatabase

engine = create_async_engine("postgresql+asyncpg://xapp:xapp@db:5432/xapp")
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


async def create_db_and_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session


async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    yield UserDataBase(session, User, OAuthAccount, Role, Group)


async def get_strategy_db(session: AsyncSession = Depends(get_async_session)):
    yield StrategyDatabase(session, Strategy, StrategyTask)
