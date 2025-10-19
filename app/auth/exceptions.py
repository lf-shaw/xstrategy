from fastapi_users.exceptions import FastAPIUsersException


class RoleNameAlreadyExists(FastAPIUsersException):
    pass


class RoleNotExists(FastAPIUsersException):
    pass


class GroupNotExists(FastAPIUsersException):
    pass


class GroupNameAlreadyExists(FastAPIUsersException):
    pass
