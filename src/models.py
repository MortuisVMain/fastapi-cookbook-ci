from sqlalchemy import ForeignKey, Index, Integer, String, Text, desc
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class Recipe(Base):
    """ORM-модель кулинарного рецепта."""

    __tablename__ = "recipes"
    __table_args__ = (
        Index("ix_recipes_popularity", desc("views"), "cooking_time", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    views: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    cooking_time: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    ingredient_items: Mapped[list["Ingredient"]] = relationship(
        "Ingredient",
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="Ingredient.position",
        lazy="raise",
    )

    @property
    def ingredients(self) -> list[str]:
        """
        Возвращает упорядоченный список названий ингредиентов рецепта.

        :return: Список строк с названиями и пропорциями ингредиентов.
        """
        return [item.name for item in self.ingredient_items]


class Ingredient(Base):
    """ORM-модель отдельного ингредиента в составе рецепта."""

    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    recipe: Mapped["Recipe"] = relationship(
        "Recipe",
        back_populates="ingredient_items",
        lazy="raise",
    )
