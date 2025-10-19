"""
跟 role 相关的
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Response, status

from fastapi_users.exceptions import UserNotExists
from fastapi_users.authentication import Authenticator

from ..manager import UserManager, UserManagerDependency
from ..schemas import (
    UserRead,
    Role,
    RoleCreate,
    RoleUpdate,
    Group,
    GroupCreate,
    GroupUpdate,
)
from .. import exceptions

from ..common import ErrorCode, ErrorModel


def get_role_router(
    get_user_manager: UserManagerDependency,
    authenticator: Authenticator,
    requires_verification: bool = False,
) -> APIRouter:
    """生成 role 相关的路由"""
    router = APIRouter()

    get_current_superuser = authenticator.current_user(
        active=True, verified=requires_verification, superuser=True
    )

    @router.post(
        "/role/create",
        response_model=Role,
        dependencies=[Depends(get_current_superuser)],
        name="users:create role",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
            status.HTTP_400_BAD_REQUEST: {
                "model": ErrorModel,
                "content": {
                    "application/json": {
                        "examples": {
                            ErrorCode.USER_ROLE_NAME_ALREADY_EXISTS: {
                                "summary": "A role with this name already exists.",
                                "value": {
                                    "detail": ErrorCode.USER_ROLE_NAME_ALREADY_EXISTS
                                },
                            },
                        }
                    }
                },
            },
        },
    )
    async def add_role(
        role: RoleCreate,
        user_manager: UserManager = Depends(get_user_manager),
    ):
        try:
            added = await user_manager.add_role(role)
        except exceptions.RoleNameAlreadyExists:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.USER_ROLE_NAME_ALREADY_EXISTS,
            )
        except Exception:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.UNKNOWN_ERROR,
            )

        return added

    @router.patch(
        "/role/{name}",
        response_model=Role,
        dependencies=[Depends(get_current_superuser)],
        name="role:update",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
        },
    )
    async def update_role(
        name: str,  # 路径参数
        role_update: RoleUpdate,  # type: ignore
        user_manager: UserManager = Depends(get_user_manager),
    ):
        try:
            role = await user_manager.get_role_by_name(name)
        except exceptions.RoleNotExists as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="RoleNotExists"
            ) from e
        except Exception:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.UNKNOWN_ERROR,
            )

        role = await user_manager.update_role(role_update, role)
        return role

    @router.delete(
        "/role/{name}",
        status_code=status.HTTP_204_NO_CONTENT,
        response_class=Response,
        dependencies=[Depends(get_current_superuser)],
        name="role:delete",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
        },
    )
    async def delete_role(
        name: str,  # 路径参数
        user_manager: UserManager = Depends(get_user_manager),
    ):
        try:
            role = await user_manager.get_role_by_name(name)
        except exceptions.RoleNotExists as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="RoleNotExists"
            ) from e
        except Exception:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.UNKNOWN_ERROR,
            )

        await user_manager.delete_role(role)
        return None

    @router.get(
        "/role/list",
        response_model=List[Role],
        dependencies=[Depends(get_current_superuser)],
        name="users:roles",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
        },
    )
    async def list_roles(
        user_manager: UserManager = Depends(get_user_manager),
    ):
        roles = await user_manager.list_roles()
        li = [Role.model_validate(u) for u in roles]
        return li

    @router.get(
        "/role/query/",
        response_model=List[Role],
        dependencies=[Depends(get_current_superuser)],
        name="users:query_roles",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
        },
    )
    async def query_roles(
        name: str,
        user_manager: UserManager = Depends(get_user_manager),
    ):
        roles = await user_manager.query_roles(name)
        li = [Role.model_validate(v) for v in roles]
        return li

    @router.post("/role/add_to_user", response_model=UserRead)
    async def add_to_user(
        username: str,
        role_name: str,
        user_manager: UserManager = Depends(get_user_manager),
    ):
        user = await user_manager.add_role_to_user(username, role_name)
        return user

    @router.post("/role/remove_from_user", response_model=UserRead)
    async def remove_from_user(
        username: str,
        role_name: str,
        user_manager: UserManager = Depends(get_user_manager),
    ):
        try:
            user = await user_manager.remove_role_from_user(username, role_name)
        except UserNotExists:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=f"用户 {username} 不存在",
            )
        except exceptions.RoleNotExists:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=f"角色 {role_name} 不存在",
            )

        return user

    @router.post(
        "/group/create",
        response_model=Group,
        dependencies=[Depends(get_current_superuser)],
        name="users:create group",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
            status.HTTP_400_BAD_REQUEST: {
                "model": ErrorModel,
                "content": {
                    "application/json": {
                        "examples": {
                            ErrorCode.USER_GROUP_NAME_ALREADY_EXISTS: {
                                "summary": "A group with this name already exists.",
                                "value": {
                                    "detail": ErrorCode.USER_GROUP_NAME_ALREADY_EXISTS
                                },
                            },
                        }
                    }
                },
            },
        },
    )
    async def add_group(
        group: GroupCreate,
        user_manager: UserManager = Depends(get_user_manager),
    ):
        try:
            added = await user_manager.add_group(group)
        except exceptions.RoleNameAlreadyExists:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.USER_GROUP_NAME_ALREADY_EXISTS,
            )
        except Exception:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.UNKNOWN_ERROR,
            )

        return added

    @router.delete(
        "/group/{name}",
        status_code=status.HTTP_204_NO_CONTENT,
        response_class=Response,
        dependencies=[Depends(get_current_superuser)],
        name="role:delete",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
        },
    )
    async def delete_group(
        name: str,
        user_manager: UserManager = Depends(get_user_manager),
    ):
        try:
            group = await user_manager.get_group_by_name(name)
        except exceptions.GroupNotExists as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="GroupNotExists"
            ) from e
        except Exception:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.UNKNOWN_ERROR,
            )

        await user_manager.delete_group(group)
        return None

    @router.patch(
        "/group/{name}",
        response_model=Group,
        dependencies=[Depends(get_current_superuser)],
        name="group:update",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
        },
    )
    async def update_group(
        name: str,  # 路径参数
        group_update: GroupUpdate,  # type: ignore
        user_manager: UserManager = Depends(get_user_manager),
    ):
        try:
            group = await user_manager.get_group_by_name(name)
        except exceptions.GroupNotExists as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="GroupNotExists"
            ) from e
        except Exception:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.UNKNOWN_ERROR,
            )

        group = await user_manager.update_group(group_update, group)
        return group

    @router.get(
        "/group/list",
        response_model=List[Group],
        dependencies=[Depends(get_current_superuser)],
        name="users:groups",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
        },
    )
    async def list_groups(
        user_manager: UserManager = Depends(get_user_manager),
    ):
        groups = await user_manager.list_groups()
        li = [Group.model_validate(v) for v in groups]
        return li

    @router.get(
        "/group/query/",
        response_model=List[Group],
        dependencies=[Depends(get_current_superuser)],
        name="users:query_roles",
        responses={
            status.HTTP_401_UNAUTHORIZED: {
                "description": "Missing token or inactive user.",
            },
            status.HTTP_403_FORBIDDEN: {
                "description": "Not a superuser.",
            },
        },
    )
    async def query_groups(
        name: str,
        user_manager: UserManager = Depends(get_user_manager),
    ):
        groups = await user_manager.query_groups(name)
        li = [Group.model_validate(v) for v in groups]
        return li

    @router.post("/group/change_user_group", response_model=UserRead)
    async def change_user_group(
        username: str,
        group_name: str,
        user_manager: UserManager = Depends(get_user_manager),
    ):
        try:
            user = await user_manager.get_user_by_name(username)
        except UserNotExists:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="UserNotExists",
            )

        try:
            user = await user_manager.change_user_group(user, group_name)
        except exceptions.GroupNotExists:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="GroupNotExists",
            )

        return user

    return router
