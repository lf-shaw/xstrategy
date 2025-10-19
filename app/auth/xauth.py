from typing import Any, Optional, cast

import httpx

from httpx_oauth.exceptions import GetIdEmailError, GetProfileError
from httpx_oauth.oauth2 import BaseOAuth2, OAuth2Token, RefreshTokenError


class XAuthOAuth2(BaseOAuth2[dict[str, Any]]):
    """OAuth2 client for XAuth API."""

    display_name = "XAuth"

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        authorize_endpoint: str,
        access_token_endpoint: str,
        profile_endpoint: str,
        scopes: Optional[list[str]] = [],
        name: str = "XAuth",
    ):
        super().__init__(
            client_id,
            client_secret,
            authorize_endpoint,
            access_token_endpoint,
            name=name,
            base_scopes=scopes,
            token_endpoint_auth_method="client_secret_post",
        )

        self.profile_endpoint = profile_endpoint

    async def refresh_token(self, refresh_token: str) -> OAuth2Token:
        """
        Requests a new access token using a refresh token.

        Args:
            refresh_token: The refresh token.

        Returns:
            An access token response dictionary.

        Raises:
            RefreshTokenError: An error occurred while refreshing the token.
            RefreshTokenNotSupportedError: The provider does not support token refresh.

        Examples:
            ```py
            access_token = await client.refresh_token("REFRESH_TOKEN")
            ```
        """
        async with self.get_httpx_client() as client:
            request, auth = self.build_request(
                client,
                "POST",
                self.access_token_endpoint,
                auth_method=self.token_endpoint_auth_method,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                },
            )
            response = await self.send_request(
                client, request, auth, exc_class=RefreshTokenError
            )

            data = self.get_json(response, exc_class=RefreshTokenError)

            return OAuth2Token(data)

    async def get_profile(self, token: str) -> dict[str, Any]:
        async with httpx.AsyncClient(
            headers={**self.request_headers, "Authorization": f"Bearer {token}"}
        ) as client:
            response = await client.get(self.profile_endpoint)

            if response.status_code >= 400:
                raise GetProfileError(response=response)

            return cast(dict[str, Any], response.json())

    async def get_id_email(self, token: str) -> tuple[str, Optional[str]]:
        try:
            profile = await self.get_profile(token)
        except GetProfileError as e:
            raise GetIdEmailError(response=e.response) from e

        return profile["sub"], profile["email"]
