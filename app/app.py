import os
import redis.asyncio as redis

from contextlib import asynccontextmanager

from fastapi import FastAPI

from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
)

from app.database import engine, create_db_and_tables

from app.auth.xauth import XAuthOAuth2
from app.auth.strategy import RedisStrategy

from app.auth.auth import UserAPI
from app.auth.schemas import UserRead, UserUpdate
from app.auth import init_admin
from app.auth.manager import get_user_manager

from app.strategy.strategy import StrategyAPI


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Not needed if you setup a migration system like Alembic
    await create_db_and_tables()

    # 创建一个初始用户
    if "MODE" in os.environ and os.environ["MODE"] == "dev":
        await init_admin.init(engine)

    yield


app = FastAPI(lifespan=lifespan)

# xauth oauth2 认证客户端
xauth_oauth_client = XAuthOAuth2(
    os.environ["OIDC_CLIENT_ID"],
    os.environ["OIDC_CLIENT_SECRET"],
    os.environ["OIDC_AUTH_URI"],
    os.environ["OIDC_TOKEN_URI"],
    os.environ["OIDC_USERINFO_URI"],
)


def get_redis_strategy() -> RedisStrategy:
    redis_client = redis.from_url("redis://redis:6379", decode_responses=True)
    return RedisStrategy(
        redis_client,
        os.environ["SECRET_KEY"],
        3600 * 24 * 1,  # 1 天无活动将过期
        3600 * 24 * 3,  # 3 天后强制过期
    )


auth_backend = AuthenticationBackend(
    name="redis",
    transport=BearerTransport(tokenUrl="auth/login"),
    get_strategy=get_redis_strategy,
)

user_api = UserAPI(get_user_manager, [auth_backend])

if "MODE" in os.environ and os.environ["MODE"] == "dev":
    app.include_router(
        user_api.get_auth_router(auth_backend), prefix="/auth", tags=["auth"]
    )

# users 路由
app.include_router(
    user_api.get_users_router(UserRead, UserUpdate),
    prefix="/users",
    tags=["users"],
)

app.include_router(
    user_api.get_role_router(),
    prefix="/users",
    tags=["roles"],
)

# oauth 路由
app.include_router(
    user_api.get_oauth_router(
        xauth_oauth_client,
        auth_backend,
        os.environ["SECRET_KEY"],
        redirect_url=os.environ["OIDC_REDIRECT_URI"],
    ),
    prefix="/auth/xauth",
    tags=["auth"],
)

# 策略路由
strategy_api = StrategyAPI(get_user_manager, [auth_backend])

app.include_router(
    strategy_api.get_strategy_router(),
    prefix="/strategy",
    tags=["strategy"],
)
