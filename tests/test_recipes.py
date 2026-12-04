from collections.abc import AsyncGenerator, Iterator
from pathlib import Path
from typing import Any, cast
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.database import get_session
from src.main import app


class CookbookTestBase:
    """Базовый класс тестов с изолированной временной БД SQLite."""

    client: TestClient
    test_engine: AsyncEngine
    session_maker: async_sessionmaker[AsyncSession]

    @pytest.fixture(autouse=True)
    def setup_isolated_db(self, tmp_path: Path) -> Iterator[None]:
        """
        Создаёт временную БД для каждого теста и подменяет get_session.

        :param tmp_path: Временный каталог pytest.
        :yield: Контроль передаётся тестовому методу.
        """
        db_path = tmp_path / "test_cookbook.db"
        self.test_engine = create_async_engine(
            f"sqlite+aiosqlite:///{db_path}",
            echo=False,
        )
        self.session_maker = async_sessionmaker(
            self.test_engine,
            expire_on_commit=False,
            class_=AsyncSession,
        )

        async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
            async with self.session_maker() as session:
                yield session

        app.state.engine = self.test_engine
        app.dependency_overrides[get_session] = override_get_session

        with TestClient(app) as client:
            self.client = client
            yield

        app.dependency_overrides.clear()
        if hasattr(app.state, "engine"):
            del app.state.engine

    def create_sample_recipe(
        self,
        title: str,
        cooking_time: int,
        ingredients: list[str],
        description: str,
    ) -> dict[str, Any]:
        """
        Создаёт тестовый рецепт через POST /recipes и проверяет статус 201.

        :param title: Название блюда.
        :param cooking_time: Время приготовления в минутах.
        :param ingredients: Список ингредиентов.
        :param description: Пошаговое описание.
        :return: JSON-представление созданного рецепта.
        """
        response = self.client.post(
            "/recipes",
            json={
                "title": title,
                "cooking_time": cooking_time,
                "ingredients": ingredients,
                "description": description,
            },
        )
        assert response.status_code == 201
        return cast(dict[str, Any], response.json())


class TestRecipesCoreAPI(CookbookTestBase):
    """Тесты базовых эндпоинтов, сортировки, счётчика просмотров и OpenAPI."""

    def test_empty_recipes_list_returns_200(self) -> None:
        """GET /recipes на пустой базе возвращает 200 и пустой список."""
        response = self.client.get("/recipes")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_recipe_returns_201_and_persists_fields(self) -> None:
        """POST /recipes создаёт рецепт с views=0 и сохраняет порядок ингредиентов."""
        ingredients = [
            "Томаты, нарезанные кубиками — 300 г",
            "Оливковое масло, первого отжима — 2 ст. л.",
            "Чеснок — 2 зубчика",
        ]
        data = self.create_sample_recipe(
            title="Брускетта с томатами",
            cooking_time=15,
            ingredients=ingredients,
            description="Подсушите багет и выложите томаты с чесноком и маслом.",
        )
        assert data["id"] == 1
        assert data["title"] == "Брускетта с томатами"
        assert data["cooking_time"] == 15
        assert data["ingredients"] == ingredients
        assert data["views"] == 0
        assert "Подсушите багет" in data["description"]

    def test_screen_1_fields_and_contract(self) -> None:
        """GET /recipes возвращает только поля таблицы первого экрана."""
        self.create_sample_recipe(
            title="Омлет классический",
            cooking_time=10,
            ingredients=["Яйца — 3 шт.", "Молоко — 50 мл"],
            description="Взбейте яйца с молоком и обжарьте на сливочном масле.",
        )
        response = self.client.get("/recipes")
        assert response.status_code == 200
        items = response.json()
        assert len(items) == 1
        assert set(items[0].keys()) == {"id", "title", "views", "cooking_time"}
        assert "description" not in items[0]
        assert "ingredients" not in items[0]

    def test_screen_2_detail_and_views_increment(self) -> None:
        """GET /recipes/{id} возвращает полную карточку и увеличивает views на 1."""
        ingredients = [
            "Спагетти — 200 г",
            "Гуанчиале — 100 г",
            "Пармезан — 50 г",
            "Желтки — 3 шт.",
        ]
        created = self.create_sample_recipe(
            title="Паста Карбонара",
            cooking_time=25,
            ingredients=ingredients,
            description="Отварите пасту и смешайте с тёплым соусом из желтков.",
        )
        recipe_id = created["id"]

        for expected_views in (1, 2, 3):
            detail_resp = self.client.get(f"/recipes/{recipe_id}")
            assert detail_resp.status_code == 200
            detail = detail_resp.json()
            assert detail["id"] == recipe_id
            assert detail["title"] == "Паста Карбонара"
            assert detail["cooking_time"] == 25
            assert detail["ingredients"] == ingredients
            assert detail["views"] == expected_views

    def test_sorting_by_views_desc_then_cooking_time_asc(self) -> None:
        """Рецепты сортируются по views DESC, а при равенстве — по cooking_time ASC."""
        r_slow = self.create_sample_recipe(
            title="Томлёная говядина",
            cooking_time=45,
            ingredients=["Говядина — 600 г"],
            description="Тушите говядину на медленном огне со специями.",
        )
        r_fast = self.create_sample_recipe(
            title="Быстрый салат",
            cooking_time=15,
            ingredients=["Огурцы — 200 г"],
            description="Нарежьте свежие овощи и заправьте маслом.",
        )
        r_mid = self.create_sample_recipe(
            title="Крем-суп тыквенный",
            cooking_time=30,
            ingredients=["Тыква — 500 г"],
            description="Запеките тыкву и взбейте блендером со сливками.",
        )

        initial_titles = [item["title"] for item in self.client.get("/recipes").json()]
        assert initial_titles == [
            "Быстрый салат",
            "Крем-суп тыквенный",
            "Томлёная говядина",
        ]

        self.client.get(f"/recipes/{r_slow['id']}")
        self.client.get(f"/recipes/{r_slow['id']}")
        self.client.get(f"/recipes/{r_mid['id']}")
        self.client.get(f"/recipes/{r_fast['id']}")

        tie_state = self.client.get("/recipes").json()
        assert [
            (item["title"], item["views"], item["cooking_time"]) for item in tie_state
        ] == [
            ("Томлёная говядина", 2, 45),
            ("Быстрый салат", 1, 15),
            ("Крем-суп тыквенный", 1, 30),
        ]

    def test_get_nonexistent_recipe_returns_404(self) -> None:
        """Запрос несуществующего рецепта возвращает статус 404."""
        response = self.client.get("/recipes/999")
        assert response.status_code == 404
        assert "не найден" in response.json()["detail"]

    @pytest.mark.parametrize("bad_id", ["0", "-5", "abc"])
    def test_invalid_recipe_id_returns_422(self, bad_id: str) -> None:
        """Некорректный ID (<= 0 или строка) возвращает 422."""
        response = self.client.get(f"/recipes/{bad_id}")
        assert response.status_code == 422

    @pytest.mark.parametrize(
        "payload",
        [
            {
                "title": "   ",
                "cooking_time": 10,
                "ingredients": ["Соль — 5 г"],
                "description": "Нормальное описание рецепта.",
            },
            {
                "title": " а ",
                "cooking_time": 10,
                "ingredients": ["Соль — 5 г"],
                "description": "Нормальное описание рецепта.",
            },
            {
                "title": "Борщ",
                "cooking_time": 60,
                "ingredients": ["Свёкла — 300 г"],
                "description": " абв ",
            },
            {
                "title": "Борщ",
                "cooking_time": 0,
                "ingredients": ["Свёкла — 300 г"],
                "description": "Нормальное описание рецепта.",
            },
            {
                "title": "Борщ",
                "cooking_time": 60,
                "ingredients": [],
                "description": "Нормальное описание рецепта.",
            },
            {
                "title": "Борщ",
                "cooking_time": 60,
                "ingredients": ["   "],
                "description": "Нормальное описание рецепта.",
            },
            {
                "title": "Борщ",
                "cooking_time": 60,
                "ingredients": ["Свёкла — 300 г"],
                "description": "   ",
            },
        ],
    )
    def test_post_validation_rejects_invalid_payloads(
        self, payload: dict[str, Any]
    ) -> None:
        """POST /recipes отклоняет пустые строки, время <= 0 и пустые ингредиенты."""
        response = self.client.post("/recipes", json=payload)
        assert response.status_code == 422

    def test_openapi_documentation_completeness(self) -> None:
        """OpenAPI-схема и Swagger UI содержат актуальную документацию API."""
        docs_response = self.client.get("/docs")
        assert docs_response.status_code == 200

        schema_response = self.client.get("/openapi.json")
        assert schema_response.status_code == 200
        schema = schema_response.json()

        assert schema["info"]["title"] == "Кулинарная книга API"
        assert "/recipes" in schema["paths"]
        assert "/recipes/{recipe_id}" in schema["paths"]


class TestPaginationAndTransactions(CookbookTestBase):
    """Тесты пагинации GET /recipes и отката транзакций при SQLAlchemyError."""

    def test_list_recipes_pagination(self) -> None:
        """GET /recipes поддерживает параметры page и per_page."""
        for idx in range(1, 6):
            self.create_sample_recipe(
                title=f"Рецепт #{idx}",
                cooking_time=10 + idx,
                ingredients=[f"Ингредиент {idx} — 100 г"],
                description=f"Подробное описание приготовления рецепта #{idx}.",
            )

        page_1 = self.client.get("/recipes?page=1&per_page=2")
        page_2 = self.client.get("/recipes?page=2&per_page=2")
        page_4 = self.client.get("/recipes?page=4&per_page=2")

        assert page_1.status_code == 200
        assert page_2.status_code == 200
        assert page_4.status_code == 200
        assert [item["title"] for item in page_1.json()] == ["Рецепт #1", "Рецепт #2"]
        assert [item["title"] for item in page_2.json()] == ["Рецепт #3", "Рецепт #4"]
        assert page_4.json() == []

    @pytest.mark.parametrize("query", ["page=0", "per_page=0", "per_page=101"])
    def test_list_recipes_rejects_invalid_pagination(self, query: str) -> None:
        """Некорректные значения page или per_page отклоняются со статусом 422."""
        response = self.client.get(f"/recipes?{query}")
        assert response.status_code == 422

    def test_create_recipe_rolls_back_on_sqlalchemy_error(self) -> None:
        """При ошибке БД во время POST /recipes выполняется rollback и ответ 500."""
        failing_session = AsyncMock(spec=AsyncSession)
        failing_session.commit.side_effect = SQLAlchemyError("simulated commit failure")

        async def override_failing_session() -> AsyncGenerator[AsyncSession, None]:
            yield failing_session

        app.dependency_overrides[get_session] = override_failing_session

        response = self.client.post(
            "/recipes",
            json={
                "title": "Тестовый рецепт",
                "cooking_time": 15,
                "ingredients": ["Соль — 5 г"],
                "description": "Описание для проверки отката транзакции.",
            },
        )
        assert response.status_code == 500
        assert "Ошибка базы данных" in response.json()["detail"]
        failing_session.rollback.assert_awaited_once()

    def test_get_recipe_detail_rolls_back_on_sqlalchemy_error(self) -> None:
        """При ошибке БД во время GET /recipes/{id} выполняется rollback и 500."""
        failing_session = AsyncMock(spec=AsyncSession)
        failing_session.execute.side_effect = SQLAlchemyError("simulated db error")

        async def override_failing_session() -> AsyncGenerator[AsyncSession, None]:
            yield failing_session

        app.dependency_overrides[get_session] = override_failing_session

        response = self.client.get("/recipes/1")
        assert response.status_code == 500
        assert "Ошибка базы данных" in response.json()["detail"]
        failing_session.rollback.assert_awaited_once()
