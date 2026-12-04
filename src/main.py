from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, cast

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

from src.database import Base, engine
from src.routes import router as recipes_router

API_DESCRIPTION = """
Асинхронный REST API сервиса **«Кулинарная книга»** на базе FastAPI и SQLAlchemy.

### Экраны клиентского приложения
1. **Экран 1 — Таблица рецептов (`GET /recipes`)**:
   Отображает название блюда, количество просмотров (`views`) и время приготовления
   в минутах (`cooking_time`). Поддерживает пагинацию (`page`, `per_page`) и
   сортировку по популярности по убыванию, а при равенстве — по времени приготовления
   по возрастанию.
2. **Экран 2 — Детальная карточка рецепта (`GET /recipes/{recipe_id}`)**:
   Возвращает название блюда, время приготовления, упорядоченный список ингредиентов
   и пошаговое описание. Каждое открытие карточки атомарно увеличивает счётчик
   просмотров на 1.
3. **Добавление рецепта (`POST /recipes`)**:
   Создаёт новый рецепт с валидацией полей и начальным значением `views = 0`.
"""

OPENAPI_TAGS: list[dict[str, Any]] = [
    {
        "name": "recipes",
        "description": (
            "Операции просмотра списка рецептов, открытия детальной карточки "
            "с подсчётом популярности и добавления новых рецептов."
        ),
    }
]


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """
    Управляет жизненным циклом приложения: создаёт таблицы БД при старте
    и освобождает пул соединений при завершении работы.

    :param application: Экземпляр FastAPI.
    :yield: Контроль передаётся работающему ASGI-приложению.
    """
    target_engine = cast(AsyncEngine, getattr(application.state, "engine", engine))
    async with target_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield
    finally:
        await target_engine.dispose()


def create_app() -> FastAPI:
    """
    Создаёт и настраивает экземпляр FastAPI-приложения с роутами и lifespan.

    :return: Сконфигурированное ASGI-приложение FastAPI.
    """
    application = FastAPI(
        title="Кулинарная книга API",
        description=API_DESCRIPTION.strip(),
        version="1.0.0",
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )
    application.include_router(recipes_router)
    return application


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
