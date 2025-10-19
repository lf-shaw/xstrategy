import redis.asyncio
import jwt

from typing import Optional, List


from app.auth.manager import UserManager

from fastapi_users.models import UP
from fastapi_users.authentication.strategy.base import Strategy
from fastapi_users.jwt import SecretType, generate_jwt, decode_jwt
from fastapi_users.exceptions import UserNotExists, InvalidID


class RedisStrategy(Strategy):
    def __init__(
        self,
        redis: redis.asyncio.Redis,
        secret: SecretType,
        lifetime_seconds_redis: Optional[int] = None,
        lifetime_seconds_jwt: Optional[int] = None,
        *,
        key_prefix: str = "xapp_users_token",
        token_audience: List[str] = ["xapp-users:auth"],
    ):
        self.redis = redis
        self.secret = secret
        self.lifetime_seconds_redis = lifetime_seconds_redis
        self.lifetime_seconds_jwt = lifetime_seconds_jwt
        self.key_prefix = key_prefix
        self.token_audience = token_audience

        if lifetime_seconds_redis is not None and lifetime_seconds_jwt is not None:
            assert (
                lifetime_seconds_redis < lifetime_seconds_jwt
            ), "token lifetime in redis must shorter than in jwt"

    async def read_token(
        self, token: Optional[str], user_manager: UserManager
    ) -> Optional[UP]:
        if token is None:
            return None

        # 解码传入的 token
        try:
            # 如果有过期时间且过期，则会抛出异常
            data = decode_jwt(
                token, self.secret, self.token_audience, algorithms=["HS256"]
            )
        except jwt.PyJWTError:
            return None

        user_id = data.get("sub")
        if user_id is None:
            return None

        key = f"{self.key_prefix}:{user_id}"

        user_id_saved: str = await self.redis.get(key)

        if user_id_saved != user_id:
            return None

        # 读取指定用户
        try:
            parsed_id = user_manager.parse_id(user_id)
            user = await user_manager.get(parsed_id)

            # 更新 token 在 redis 中的 lifetime
            await self.redis.set(key, user_id, ex=self.lifetime_seconds_redis)

            return user

        except (UserNotExists, InvalidID):
            return None

    async def write_token(self, user: UP) -> str:
        data = {"sub": str(user.id), "aud": self.token_audience, "name": user.username}
        key = f"{self.key_prefix}:{user.id}"

        # 产生 jwt token value
        token = generate_jwt(
            data,
            self.secret,
            self.lifetime_seconds_jwt,  # token 本身的生命
            algorithm="HS256",
        )

        # 设置在 redis 中的生命周期
        await self.redis.set(key, str(user.id), ex=self.lifetime_seconds_redis)

        return token

    async def destroy_token(self, token: str, user: UP) -> None:
        # 解码传入的 token
        try:
            # 如果有过期时间且过期，则会抛出异常
            data = decode_jwt(
                token, self.secret, self.token_audience, algorithms=["HS256"]
            )
        except jwt.PyJWTError:
            return

        user_id = data.get("sub")
        if user_id is None:
            return

        # 获取 token 中的 client_id，没有返回 None
        client_id = data.get("client_id")
        if client_id is not None:
            # 如果有 client_id 标明是 oidc token，同时删除 access_token 和 refresh_token
            key1 = f"{self.key_prefix}:{user_id}:{client_id}:authorization_code"
            key2 = f"{self.key_prefix}:{user_id}:{client_id}:refresh_token"
            await self.redis.delete(key1)
            await self.redis.delete(key2)
        else:
            key = f"{self.key_prefix}:{user_id}"
            await self.redis.delete(key)

    async def get_username_from_token(self, token: str) -> str | None:
        """解析 token 获取 username

        Notes
        -----
        这个方法无需读取数据库，效率更高，在验证 websockets 请求时可以使用这个方法
        """
        # 解码传入的 token
        try:
            # 如果有过期时间且过期，则会抛出异常
            data = decode_jwt(
                token, self.secret, self.token_audience, algorithms=["HS256"]
            )
        except jwt.PyJWTError:
            return None

        user_id = data.get("sub")
        if user_id is None:
            return None

        # 读取 redis 中的用户 id
        key = f"{self.key_prefix}:{user_id}"
        value = await self.redis.get(key)
        if value is None:
            return None

        return data.get("name", None)
