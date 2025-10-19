from sqlalchemy.ext.asyncio import async_sessionmaker

from app.auth.manager import UserManager

from app.auth.models import Group, OAuthAccount, Role, User, UserDataBase


# TODO 更好的实现方式
async def init(engine):
    async_session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with async_session_maker() as session:
        db = UserDataBase(session, User, OAuthAccount, Role, Group)
        manager = UserManager(db)
        await manager.init_admin()
