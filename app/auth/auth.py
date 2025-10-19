from typing import Optional

from httpx_oauth.oauth2 import BaseOAuth2

from fastapi import APIRouter
from fastapi_users import FastAPIUsers, models
from fastapi_users.authentication import AuthenticationBackend

from fastapi_users.jwt import SecretType


from .routers.role_group import get_role_router
from .routers.auth import get_oauth_router


class UserAPI(FastAPIUsers[models.UP, models.ID]):
    """用户 API 对象"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def get_oauth_router(
        self,
        oauth_client: BaseOAuth2,
        backend: AuthenticationBackend[models.UP, models.ID],
        state_secret: SecretType,
        redirect_url: Optional[str] = None,
        associate_by_email: bool = False,
        is_verified_by_default: bool = False,
    ) -> APIRouter:
        """
        Return an OAuth router for a given OAuth client and authentication backend.

        :param oauth_client: The HTTPX OAuth client instance.
        :param backend: The authentication backend instance.
        :param state_secret: Secret used to encode the state JWT.
        :param redirect_url: Optional arbitrary redirect URL for the OAuth2 flow.
        If not given, the URL to the callback endpoint will be generated.
        :param associate_by_email: If True, any existing user with the same
        e-mail address will be associated to this user. Defaults to False.
        :param is_verified_by_default: If True, the `is_verified` flag will be
        set to `True` on newly created user. Make sure the OAuth Provider you're
        using does verify the email address before enabling this flag.
        """
        return get_oauth_router(
            oauth_client,
            backend,
            self.get_user_manager,
            state_secret,
            redirect_url,
            associate_by_email,
            is_verified_by_default,
        )

    def get_role_router(self):
        return get_role_router(self.get_user_manager, self.authenticator)
