import os
from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_URL = f"sqlite+aiosqlite:///{BASE_DIR.parent / 'cookbook.db'}"
DATABASE_URL = os.getenv("COOKBOOK_DATABASE_URL", DEFAULT_DB_URL)

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


class Base(DeclarativeBase):
    """Базовый класс декларативных ORM-моделей SQLAlchemy."""


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Предоставляет асинхронную сессию базы данных для каждого HTTP-запроса.

    :yield: Активный экземпляр AsyncSession, закрываемый после обработки запроса.
    """
    async with async_session() as session:
        yield session
