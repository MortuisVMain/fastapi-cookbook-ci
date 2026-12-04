from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only, selectinload

from src.database import get_session
from src.models import Ingredient, Recipe
from src.schemas import ErrorResponse, RecipeCreate, RecipeDetailOut, RecipeListItemOut

router = APIRouter(prefix="/recipes", tags=["recipes"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
PageQuery = Annotated[
    int,
    Query(
        ge=1,
        title="Номер страницы",
        description="Номер страницы результатов (начинается с 1).",
        examples=[1],
    ),
]
PerPageQuery = Annotated[
    int,
    Query(
        ge=1,
        le=100,
        title="Размер страницы",
        description="Количество рецептов на одной странице (от 1 до 100).",
        examples=[50],
    ),
]
RecipeIdPath = Annotated[
    int,
    Path(
        ge=1,
        title="ID рецепта",
        description="Уникальный положительный идентификатор рецепта в базе данных.",
        examples=[1],
    ),
]


@router.get(
    "",
    response_model=list[RecipeListItemOut],
    status_code=status.HTTP_200_OK,
    summary="Получить таблицу рецептов с пагинацией (Экран 1)",
    description=(
        "Возвращает страницу списка рецептов для таблицы первого экрана: "
        "идентификатор, название блюда, количество просмотров и время "
        "приготовления в минутах. Записи отсортированы по убыванию популярности "
        "(`views DESC`), при равенстве — по времени приготовления (`cooking_time ASC`) "
        "и по идентификатору (`id ASC`)."
    ),
    response_description="Отсортированный список рецептов для таблицы первого экрана.",
)
async def list_recipes(
    session: SessionDep,
    page: PageQuery = 1,
    per_page: PerPageQuery = 50,
) -> list[Recipe]:
    """
    Возвращает страницу таблицы рецептов с детерминированной сортировкой.

    :param session: Асинхронная сессия SQLAlchemy.
    :param page: Номер запрашиваемой страницы (>= 1).
    :param per_page: Максимальное количество записей на странице (1..100).
    :return: Список ORM-объектов Recipe в порядке популярности.
    """
    offset = (page - 1) * per_page
    query = (
        select(Recipe)
        .options(
            load_only(
                Recipe.id,
                Recipe.title,
                Recipe.views,
                Recipe.cooking_time,
            )
        )
        .order_by(
            Recipe.views.desc(),
            Recipe.cooking_time.asc(),
            Recipe.id.asc(),
        )
        .offset(offset)
        .limit(per_page)
    )
    result = await session.execute(query)
    return list(result.scalars().all())


@router.get(
    "/{recipe_id}",
    response_model=RecipeDetailOut,
    status_code=status.HTTP_200_OK,
    summary="Получить детальный рецепт и увеличить счётчик просмотров (Экран 2)",
    description=(
        "Возвращает полную карточку рецепта для второго экрана: название, "
        "время приготовления, упорядоченный список ингредиентов и текстовое "
        "описание. Каждое успешное обращение атомарно увеличивает счётчик "
        "`views` на 1 в базе данных."
    ),
    response_description=(
        "Детальная информация о рецепте с актуальным счётчиком просмотров."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Рецепт с указанным идентификатором не найден.",
        },
        status.HTTP_500_INTERNAL_SERVER_ERROR: {
            "model": ErrorResponse,
            "description": "Ошибка базы данных при обновлении счётчика просмотров.",
        },
    },
)
async def get_recipe_detail(
    recipe_id: RecipeIdPath,
    session: SessionDep,
) -> Recipe:
    """
    Увеличивает счётчик просмотров рецепта на 1 и возвращает его детали.

    :param recipe_id: Идентификатор запрашиваемого рецепта.
    :param session: Асинхронная сессия SQLAlchemy.
    :return: ORM-объект Recipe с загруженными ингредиентами.
    :raises HTTPException: HTTP 404, если рецепт не найден; HTTP 500 при ошибке БД.
    """
    update_stmt = (
        update(Recipe)
        .where(Recipe.id == recipe_id)
        .values(views=Recipe.views + 1)
        .returning(Recipe.id)
    )
    try:
        update_result = await session.execute(update_stmt)
        updated_id = update_result.scalar_one_or_none()
        if updated_id is None:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Рецепт с ID {recipe_id} не найден",
            )
        await session.commit()
    except SQLAlchemyError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка базы данных при обновлении счётчика просмотров",
        ) from exc

    detail_query = (
        select(Recipe)
        .options(selectinload(Recipe.ingredient_items))
        .where(Recipe.id == recipe_id)
    )
    result = await session.execute(detail_query)
    recipe = result.scalar_one_or_none()
    if recipe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Рецепт с ID {recipe_id} не найден",
        )
    return recipe


@router.post(
    "",
    response_model=RecipeDetailOut,
    status_code=status.HTTP_201_CREATED,
    summary="Создать новый рецепт",
    description=(
        "Добавляет новый кулинарный рецепт в базу данных с начальным числом "
        "просмотров `views = 0` и сохраняет упорядоченный список ингредиентов."
    ),
    response_description="Созданный рецепт с присвоенным идентификатором.",
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {
            "model": ErrorResponse,
            "description": "Ошибка базы данных при создании рецепта.",
        },
    },
)
async def create_recipe(
    payload: RecipeCreate,
    session: SessionDep,
) -> Recipe:
    """
    Сохраняет новый рецепт и список его ингредиентов в базу данных.

    :param payload: Валидированные данные нового рецепта.
    :param session: Асинхронная сессия SQLAlchemy.
    :return: Созданный ORM-объект Recipe с загруженными ингредиентами.
    :raises HTTPException: HTTP 500 при ошибке сохранения в базу данных.
    """
    new_recipe = Recipe(
        title=payload.title,
        cooking_time=payload.cooking_time,
        description=payload.description,
        views=0,
        ingredient_items=[
            Ingredient(position=idx, name=ingredient_name)
            for idx, ingredient_name in enumerate(payload.ingredients)
        ],
    )
    try:
        session.add(new_recipe)
        await session.commit()
    except SQLAlchemyError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка базы данных при создании рецепта",
        ) from exc

    detail_query = (
        select(Recipe)
        .options(selectinload(Recipe.ingredient_items))
        .where(Recipe.id == new_recipe.id)
    )
    result = await session.execute(detail_query)
    return result.scalar_one()
