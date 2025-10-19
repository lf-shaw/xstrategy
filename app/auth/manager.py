import os
import uuid
from typing import List, Optional

from fastapi import Depends, Request
from fastapi_users import (
    BaseUserManager,
    UUIDIDMixin,
    models,
    exceptions,
)

from fastapi_users.types import DependencyCallable
from fastapi_users.exceptions import UserAlreadyExists, UserNotExists
from app.database import get_user_db
from .models import Group, User, Role, UserDataBase
from .schemas import (
    UserCreate,
    RoleCreate,
    RoleUpdate,
    GroupCreate,
    GroupUpdate,
)

from . import exceptions


SECRET = "SECRET"


class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    reset_password_token_secret = os.environ["SECRET_KEY"]
    verification_token_secret = os.environ["SECRET_KEY"]

    def __init__(self, user_db: UserDataBase, password_helper=None):
        super().__init__(user_db, password_helper)
        self.user_db: UserDataBase = user_db  # 覆盖

    async def init_admin(self):
        email = "test@test.com"
        username = "test"
        password = "1234"
        user = await self.user_db.get_by_email(email)

        # 已存在不处理
        if user is not None:
            return

        try:
            await self.add_group(
                GroupCreate(name="admin", description="this is admin group")
            )
        except Exception:
            pass

        user_create = UserCreate(
            username=username,
            email=email,
            group="admin",
            password=password,
            is_superuser=True,
            is_verified=True,
        )
        try:
            await self.create(user_create, safe=False)
        except:
            pass

    async def oauth_callback_with_name(
        self: "BaseUserManager[models.UOAP, models.ID]",
        oauth_name: str,
        access_token: str,
        account_id: str,
        account_name: str,
        account_email: str,
        expires_at: Optional[int] = None,
        refresh_token: Optional[str] = None,
        request: Optional[Request] = None,
        *,
        associate_by_email: bool = False,
        is_verified_by_default: bool = False,
    ) -> models.UOAP:
        """
        从 oauth 平台获取用户信息，并创建用户，相对于 oauth_callback 方法增加了对 username 的处理
        """
        oauth_account_dict = {
            "oauth_name": oauth_name,
            "access_token": access_token,
            "account_id": account_id,
            "account_email": account_email,
            "expires_at": expires_at,
            "refresh_token": refresh_token,
        }

        try:
            user = await self.get_by_oauth_account(oauth_name, account_id)
        except UserNotExists:
            try:
                # Associate account
                user = await self.get_by_email(account_email)
                if not associate_by_email:
                    raise UserAlreadyExists()
                user = await self.user_db.add_oauth_account(user, oauth_account_dict)
            except UserNotExists:
                # Create account
                password = self.password_helper.generate()
                user_dict = {
                    "username": account_name,
                    "email": account_email,
                    "hashed_password": self.password_helper.hash(password),
                    "is_verified": is_verified_by_default,
                }

                user = await self.user_db.create(user_dict)
                user = await self.user_db.add_oauth_account(user, oauth_account_dict)
                await self.on_after_register(user, request)
        else:
            # Update oauth
            for existing_oauth_account in user.oauth_accounts:
                if (
                    existing_oauth_account.account_id == account_id
                    and existing_oauth_account.oauth_name == oauth_name
                ):
                    user = await self.user_db.update_oauth_account(
                        user, existing_oauth_account, oauth_account_dict
                    )

        return user

    async def get_user_by_name(self, username: str) -> User:
        user = await self.user_db.get_user_by_name(username)
        if user is None:
            raise UserNotExists()
        return user

    async def get_role_by_name(self, name: str) -> Role:
        """通过角色名称获取角色对象

        Parameters
        ----------
        name : str
            角色名称

        Returns
        -------
        Role
            角色对象

        Raises
        ------
        RoleNotExists
            角色不存在
        """
        role = await self.user_db.get_role_by_name(name)
        if role is None:
            raise exceptions.RoleNotExists()

        return role

    async def add_role(self, role_create: RoleCreate) -> Role:
        """添加角色

        Parameters
        ----------
        role_create : schemas.RoleCreate
            待添加的角色模型

        Returns
        -------
        Role
            添加的角色对象

        Raises
        ------
        RoleNameAlreadyExists
            角色名称已存在
        """
        existed = await self.user_db.get_role_by_name(role_create.name)

        if existed is not None:
            raise exceptions.RoleNameAlreadyExists()

        added = await self.user_db.add_role(role_create.to_create_dict())
        return added

    async def add_role_to_user(self, username: str, role_name: str) -> User | None:
        user = await self.user_db.get_user_by_name(username)
        role = await self.get_role_by_name(role_name)
        res = await self.user_db.add_user_role(user, role)
        if res is None:
            return user
        return res

    async def remove_role_from_user(self, username: str, role_name: str) -> User | None:
        user = await self.user_db.get_user_by_name(username)
        role = await self.get_role_by_name(role_name)
        res = await self.user_db.remove_user_role(user, role)
        if res is None:
            return user
        return res

    async def update_role(
        self,
        role_update: RoleUpdate,
        role: Role,
    ) -> Role:
        """更新角色信息

        Parameters
        ----------
        role_update : schemas.RoleUpdate
            角色更新模型
        role : Role
            待更新的角色对象

        Returns
        -------
        Role
            更新后的角色对象
        """
        update_dict = role_update.to_update_dict()
        updated = await self.user_db.update_role(role, update_dict)
        return updated

    async def list_roles(self) -> List[Role]:
        """get all roles from db"""
        return await self.user_db.list_roles()

    async def query_roles(self, name: str) -> List[Role]:
        """模糊查询"""
        return await self.user_db.query_roles_by_name(name)

    async def delete_role(self, role: Role) -> None:
        """删除一个角色

        Parameters:
        -----------
        user : User
            待删除的用户
        """
        await self.user_db.delete_role(role)

    async def get_group_by_name(self, name: str) -> Group:
        group = await self.user_db.get_group_by_name(name)
        if group is None:
            raise exceptions.GroupNotExists()
        return group

    async def add_group(
        self,
        group_create: GroupCreate,
    ) -> Group:
        """增加用户组

        Parameters
        ----------
        group_create : schemas.GroupCreate
            用户组模型

        Returns
        -------
        Group
            增加的用户组对象

        Raises
        ------
        GroupNameAlreadyExists
            用户组名称已存在
        """
        existed = await self.user_db.get_group_by_name(group_create.name)
        if existed is not None:
            raise exceptions.GroupNameAlreadyExists()
        added = await self.user_db.add_group(group_create.to_create_dict())
        return added

    async def delete_group(self, group: Group) -> None:
        await self.user_db.delete_group(group)

    async def update_group(
        self,
        group_update: GroupUpdate,
        group: Group,
    ) -> Group:
        update_dict = group_update.to_update_dict()
        updated = await self.user_db.update_group(group, update_dict)
        return updated

    async def list_groups(self) -> List[Group]:
        """get all groups from db"""
        return await self.user_db.list_groups()

    async def query_groups(self, name: str) -> List[Group]:
        """模糊查询"""
        return await self.user_db.query_groups_by_name(name)

    async def change_user_group(self, user: User, group_name: str) -> User:
        """更改用户组别"""
        group = await self.user_db.get_group_by_name(group_name)
        if group is None:
            raise exceptions.GroupNotExists()
        user.group_obj = group

        # 刷新属性
        await self.user_db.refresh_attribute(user, ["group"])

        return user


UserManagerDependency = DependencyCallable[UserManager]


async def get_user_manager(user_db: UserDataBase = Depends(get_user_db)):
    yield UserManager(user_db)
