import uuid

from datetime import datetime

from typing import Optional, List

from fastapi_users import schemas
from pydantic import BaseModel, field_validator

from app import utils


class UserRead(schemas.BaseUser[uuid.UUID]):
    username: str

    group: Optional[str] = None
    roles: Optional[List[str]] = None

    @field_validator("roles", mode="before")
    def to_str_list(cls, v):
        li = []
        for e in v:
            if isinstance(e, str):
                li.append(e)
            else:
                try:
                    li.append(e.name)
                except Exception:
                    pass  # 忽略非目标类型或字符串
        return li


class UserCreate(schemas.BaseUserCreate):
    username: str
    group: Optional[str] = None


class UserUpdate(schemas.BaseUserUpdate):
    pass


class RoleBase(BaseModel):
    name: str
    description: str


class Role(RoleBase):
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True  # 可以从 ORM 模型中读取数据


class RoleCreate(RoleBase):
    def to_create_dict(self):
        d = self.model_dump(
            exclude_none=True,
            exclude_unset=True,
            exclude={"id"},
        )

        return d


class RoleUpdate(BaseModel):
    """只能更新 description 和 updated_at"""

    description: str

    def to_update_dict(self):
        d = {"description": self.description, "updated_at": utils.utc_now()}
        return d


class GroupBase(BaseModel):
    name: str
    description: str


class Group(GroupBase):
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True  # 可以从 ORM 模型中读取数据


class GroupCreate(GroupBase):
    def to_create_dict(self):
        d = self.model_dump(
            exclude_none=True,
            exclude_unset=True,
            exclude={"id"},
        )

        return d


class GroupUpdate(BaseModel):
    """只能更新 description 和 updated_at"""

    description: str

    def to_update_dict(self):
        d = {"description": self.description, "updated_at": utils.utc_now()}
        return d
