# FastAPI Cookbook

[![CI](https://github.com/MortuisVMain/fastapi-cookbook-ci/actions/workflows/ci.yml/badge.svg)](https://github.com/MortuisVMain/fastapi-cookbook-ci/actions/workflows/ci.yml)

Асинхронный REST API «Кулинарная книга» на FastAPI и SQLAlchemy 2.0 (SQLite + aiosqlite) с проверками в GitHub Actions.

## Эндпоинты

| Метод | Путь | Описание |
| --- | --- | --- |
| `GET` | `/recipes?page=1&per_page=50` | Список рецептов с пагинацией, сортировка по `views DESC`, `cooking_time ASC`, `id ASC` |
| `GET` | `/recipes/{recipe_id}` | Детальная карточка рецепта, увеличивает счётчик `views` на 1 |
| `POST` | `/recipes` | Добавление нового рецепта и списка ингредиентов |
| `GET` | `/docs` | Swagger UI |

В сравнении с исходной версией из 26 модуля добавлена пагинация для `GET /recipes`, атомарное обновление `views` через `UPDATE ... RETURNING`, а операции записи в БД обёрнуты в `try ... except SQLAlchemyError` с `rollback()`.

## Локальный запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
```

## Линтеры и тесты

```bash
flake8 src tests
black --check --diff src tests
isort --check-only --diff src tests
mypy src tests
bandit -c pyproject.toml -r src
pytest -v --cov=src --cov-report=term-missing --cov-fail-under=90 tests
```
