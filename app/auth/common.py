from enum import Enum
from typing import Dict, Union

from pydantic import BaseModel


class ErrorModel(BaseModel):
    detail: Union[str, Dict[str, str]]


class ErrorCodeReasonModel(BaseModel):
    code: str
    reason: str


class ErrorCode(str, Enum):
    UNKNOWN_ERROR = "未知错误"
    ACCESS_DENIED = "访问被拒绝"

    USER_ROLE_NAME_ALREADY_EXISTS = "角色名已经存在"
    USER_GROUP_NAME_ALREADY_EXISTS = "角色名已经存在"
