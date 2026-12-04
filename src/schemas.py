from pydantic import BaseModel, ConfigDict, Field, field_validator


class RecipeCreate(BaseModel):
    """Схема входных данных для создания нового рецепта (POST /recipes)."""

    title: str = Field(
        ...,
        min_length=2,
        max_length=200,
        title="Название блюда",
        description="Краткое и понятное название кулинарного рецепта.",
        examples=["Паста Карбонара"],
    )
    cooking_time: int = Field(
        ...,
        ge=1,
        le=10080,
        title="Время приготовления (мин)",
        description="Общее время приготовления блюда в минутах (от 1 до 10080).",
        examples=[25],
    )
    ingredients: list[str] = Field(
        ...,
        min_length=1,
        title="Список ингредиентов",
        description="Упорядоченный список ингредиентов с указанием граммовок.",
        examples=[
            [
                "Спагетти — 200 г",
                "Гуанчиале — 100 г",
                "Пармезан — 50 г",
                "Яичные желтки — 3 шт.",
                "Чёрный молотый перец — по вкусу",
            ]
        ],
    )
    description: str = Field(
        ...,
        min_length=5,
        max_length=10000,
        title="Пошаговое описание рецепта",
        description="Подробная текстовая инструкция по приготовлению блюда.",
        examples=[
            "Отварите спагетти до состояния аль денте, обжарьте гуанчиале и "
            "смешайте с соусом из желтков и пармезана."
        ],
    )

    @field_validator("title", "description")
    @classmethod
    def validate_non_blank_text(cls, value: str) -> str:
        """
        Очищает пробелы по краям и проверяет минимальную длину текста.

        :param value: Исходная строка из запроса.
        :return: Очищенная непустая строка.
        :raises ValueError: Если после удаления пробелов строка пуста.
        """
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Поле не должно быть пустым или состоять из пробелов")
        return cleaned

    @field_validator("title")
    @classmethod
    def validate_title_length(cls, value: str) -> str:
        """
        Проверяет длину названия после обрезки пробелов.

        :param value: Очищенная строка названия блюда.
        :return: Валидная строка названия блюда.
        :raises ValueError: Если длина названия меньше 2 символов.
        """
        if len(value) < 2:
            raise ValueError("Название блюда должно содержать минимум 2 символа")
        return value

    @field_validator("description")
    @classmethod
    def validate_description_length(cls, value: str) -> str:
        """
        Проверяет длину описания после обрезки пробелов.

        :param value: Очищенная строка описания рецепта.
        :return: Валидная строка описания рецепта.
        :raises ValueError: Если длина описания меньше 5 символов.
        """
        if len(value) < 5:
            raise ValueError("Описание рецепта должно содержать минимум 5 символов")
        return value

    @field_validator("ingredients")
    @classmethod
    def validate_ingredients(cls, items: list[str]) -> list[str]:
        """
        Проверяет, что каждый ингредиент не пуст, и сохраняет порядок списка.

        :param items: Список строк с ингредиентами.
        :return: Список очищенных непустых строк ингредиентов.
        :raises ValueError: Если передан пустой ингредиент или пустой список.
        """
        cleaned_items: list[str] = []
        for raw_item in items:
            cleaned = raw_item.strip()
            if not cleaned:
                raise ValueError("Ингредиент не может быть пустой строкой")
            cleaned_items.append(cleaned)
        return cleaned_items


class RecipeListItemOut(BaseModel):
    """Схема строки таблицы рецептов для первого экрана (GET /recipes)."""

    id: int = Field(
        ...,
        title="ID рецепта",
        description="Уникальный идентификатор рецепта для перехода на детальный экран.",
        examples=[1],
    )
    title: str = Field(
        ...,
        title="Название блюда",
        description="Название блюда в таблице рецептов.",
        examples=["Паста Карбонара"],
    )
    views: int = Field(
        ...,
        ge=0,
        title="Количество просмотров",
        description=(
            "Сколько раз пользователи открывали детальный экран данного рецепта."
        ),
        examples=[42],
    )
    cooking_time: int = Field(
        ...,
        ge=1,
        title="Время приготовления (мин)",
        description="Время приготовления блюда в минутах.",
        examples=[25],
    )

    model_config = ConfigDict(from_attributes=True)


class RecipeDetailOut(BaseModel):
    """Схема детальной карточки рецепта для второго экрана (GET /recipes/{id})."""

    id: int = Field(
        ...,
        title="ID рецепта",
        description="Уникальный идентификатор рецепта.",
        examples=[1],
    )
    title: str = Field(
        ...,
        title="Название блюда",
        description="Полное название блюда.",
        examples=["Паста Карбонара"],
    )
    cooking_time: int = Field(
        ...,
        ge=1,
        title="Время приготовления (мин)",
        description="Время приготовления блюда в минутах.",
        examples=[25],
    )
    ingredients: list[str] = Field(
        ...,
        title="Список ингредиентов",
        description="Упорядоченный список необходимых ингредиентов.",
        examples=[
            [
                "Спагетти — 200 г",
                "Гуанчиале — 100 г",
                "Пармезан — 50 г",
                "Яичные желтки — 3 шт.",
            ]
        ],
    )
    description: str = Field(
        ...,
        title="Текстовое описание",
        description="Пошаговая инструкция приготовления блюда.",
        examples=[
            "Отварите спагетти до состояния аль денте, обжарьте гуанчиале и "
            "смешайте с соусом из желтков и пармезана."
        ],
    )
    views: int = Field(
        ...,
        ge=0,
        title="Количество просмотров",
        description="Обновлённый счётчик просмотров после открытия карточки рецепта.",
        examples=[43],
    )

    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    """Схема стандартного сообщения об ошибке API."""

    detail: str = Field(
        ...,
        title="Описание ошибки",
        description="Человекочитаемое сообщение о причине ошибки.",
        examples=["Рецепт с ID 999 не найден"],
    )
