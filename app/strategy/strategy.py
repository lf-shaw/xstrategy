from typing import Optional


from fastapi import APIRouter
from fastapi_users.authentication import AuthenticationBackend, Authenticator

from app.auth.manager import get_user_manager, UserManagerDependency
from app.auth.models import User
from .routers.strategy import get_strategy_router


class StrategyAPI:
    """用户 API 对象"""

    def __init__(
        self,
        get_user_manager,
        auth_backends: list[AuthenticationBackend],
    ):
        self.authenticator = Authenticator(auth_backends, get_user_manager)

    def get_strategy_router(self):
        return get_strategy_router(self.authenticator)
