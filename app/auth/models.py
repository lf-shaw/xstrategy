from datetime import datetime
from typing import Dict, Any, Union, List

from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from sqlalchemy import (
    Table,
    Column,
    Integer,
    String,
    select,
    UniqueConstraint,
    ForeignKey,
)

from sqlalchemy.orm import (
    Mapped,
    relationship,
    mapped_column,
)
from sqlalchemy.sql import Select, func
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_users.db import (
    SQLAlchemyBaseOAuthAccountTableUUID,
    SQLAlchemyBaseUserTableUUID,
)

from fastapi_users_db_sqlalchemy.generics import TIMESTAMPAware


from ..base import Base


# 多对多 用户 - 角色 映射表
user_role_map = Table(
    "user_role_map",
    Base.metadata,
    Column("user_id", ForeignKey("user.id"), primary_key=True),
    Column("role_id", ForeignKey("role.id"), primary_key=True),
    UniqueConstraint("user_id", "role_id", name="uix_user_role_pair"),
)


class Role(Base):
    """角色"""

    __tablename__ = "role"

    # 自增主键
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 角色名
    name: Mapped[str] = mapped_column(String(length=32), unique=True, nullable=False)

    # 描述
    description: Mapped[str] = mapped_column(
        String(length=64), unique=False, nullable=False
    )

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware, default=func.now(), nullable=False
    )

    # 更新时间
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware, default=None, nullable=True
    )

    # 关联
    users: Mapped[List["User"]] = relationship(
        secondary=user_role_map, back_populates="roles"
    )


class Group(Base):
    """用户组"""

    __tablename__ = "group"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, unique=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    # 描述
    description: Mapped[str] = mapped_column(
        String(length=64), unique=False, nullable=False
    )
    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware, default=func.now(), nullable=False
    )
    # 更新时间
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware, default=None, nullable=True
    )

    users: Mapped[List["User"]] = relationship(
        back_populates="group_obj"
    )  # one to many


class OAuthAccount(SQLAlchemyBaseOAuthAccountTableUUID, Base):
    pass


class User(SQLAlchemyBaseUserTableUUID, Base):
    # 唯一用户名
    username: Mapped[str] = mapped_column(
        String(length=32), unique=True, index=True, nullable=False
    )

    oauth_accounts: Mapped[list[OAuthAccount]] = relationship(
        "OAuthAccount", lazy="joined"
    )

    # 组名
    group: Mapped[str] = mapped_column(ForeignKey("group.name"), nullable=True)
    # 外键关联组对象
    group_obj: Mapped["Group"] = relationship(back_populates="users")

    # 角色列表: joined 时候加载，不然异步模式下 model_validate 会出现 ValidationError
    # 如需 懒加载 则需要调用 refresh 方法手动加载 relation
    roles: Mapped[List["Role"]] = relationship(
        secondary=user_role_map, back_populates="users", lazy="joined"
    )


class UserDataBase(SQLAlchemyUserDatabase):
    """扩展维护 Role/Group 等表的功能"""

    session: AsyncSession
    user_table: User
    oauth_account_table: OAuthAccount
    role_table: Role
    group_table: Group

    def __init__(
        self,
        session,
        user_table: User,
        oauth_account_table: OAuthAccount,
        role_table: Role,
        group_table: Group,
    ):
        super().__init__(session, user_table, oauth_account_table)

        self.role_table = role_table
        self.group_table = group_table

    async def get_user_by_name(self, username: str) -> User | None:
        statement = select(self.user_table).where(self.user_table.username == username)
        return await self.__execute(statement)

    async def list_users(self) -> List[User]:
        statement = select(self.user_table)
        return await self.__execute(statement, only_one=False, unique=True)

    async def query_users_by_name(self, username: str) -> List[User]:
        """模糊查询用户列表"""
        statement = select(self.user_table).where(
            self.user_table.username.like(f"%{username}%")
        )
        return await self.__execute(statement, only_one=False, unique=True)

    async def list_roles(self) -> List[Role]:
        statement = select(self.role_table)
        return await self.__execute(statement, only_one=False)

    async def list_groups(self) -> List[Group]:
        statement = select(self.group_table)
        return await self.__execute(statement, only_one=False)

    async def get_role_by_name(self, role_name: str) -> Union[Role, None]:
        statement = select(self.role_table).where(self.role_table.name == role_name)
        return await self.__execute(statement)

    async def get_multiple_roles_by_names(self, names: List[str]) -> List[Role]:
        """根据多个 name 获取角色列表"""
        statement = select(self.role_table).where(self.role_table.name.in_(names))
        return await self.__execute(statement, only_one=False)

    async def get_group_by_name(self, group_name: str) -> Union[Group, None]:
        statement = select(self.group_table).where(self.group_table.name == group_name)
        return await self.__execute(statement)

    async def query_roles_by_name(self, name: str) -> List[Role]:
        statement = select(self.role_table).where(
            self.role_table.name.like(f"%{name}%")
        )
        return await self.__execute(statement, only_one=False)

    async def query_groups_by_name(self, name: str) -> List[Group]:
        statement = select(self.group_table).where(
            self.group_table.name.like(f"%{name}%")
        )
        return await self.__execute(statement, only_one=False)

    async def add_role(self, create_dict: Dict[str, Any]) -> Union[Role, None]:
        return await self.__add_record(self.role_table, create_dict)

    async def add_group(self, create_dict: Dict[str, Any]) -> Union[Group, None]:
        return await self.__add_record(self.group_table, create_dict)

    async def delete_role(self, role: Role) -> None:
        await self.__delete_record(role)

    async def delete_group(self, group: Group) -> None:
        await self.__delete_record(group)

    async def update_role(
        self, role: Role, update_dict: Dict[str, Any]
    ) -> Union[Role, None]:
        return await self.__update_record(role, update_dict)

    async def add_user_role(self, user: User, role: Role) -> User | None:
        """为用户添加角色"""
        if role not in user.roles:
            user.roles.append(role)
            await self.session.commit()
            return user
        else:
            return None

    async def remove_user_role(self, user: User, role: Role) -> User | None:
        if role in user.roles:
            user.roles.remove(role)
            await self.session.commit()
            return user
        else:
            return None

    async def update_group(
        self, group: Group, update_dict: Dict[str, Any]
    ) -> Union[Group, None]:
        return await self.__update_record(group, update_dict)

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
