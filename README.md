# FastAPI Cookbook CI

[![CI Quality Gates](https://github.com/MortuisVMain/fastapi-cookbook-ci/actions/workflows/ci.yml/badge.svg)](https://github.com/MortuisVMain/fastapi-cookbook-ci/actions/workflows/ci.yml)

Асинхронный REST API сервис **«Кулинарная книга»** (FastAPI + SQLAlchemy 2.0 + Pydantic V2 + `aiosqlite`), настроенный с автоматическими Quality Gates в GitHub Actions.

## Эндпоинты API

| Метод | Путь | Назначение |
| --- | --- | --- |
| `GET` | `/recipes?page=1&per_page=50` | Таблица рецептов с пагинацией, сортировкой по `views DESC`, `cooking_time ASC`, `id ASC` |
| `GET` | `/recipes/{recipe_id}` | Детальная карточка рецепта с атомарным инкрементом `views` |
| `POST` | `/recipes` | Создание нового рецепта (`views = 0`) и списка ингредиентов |
| `GET` | `/docs` | Интерактивная документация Swagger UI |

## Архитектурные улучшения

- **Транзакционная целостность:** операции записи (`POST /recipes`, инкремент просмотров в `GET /recipes/{recipe_id}`) обёрнуты в `try ... except SQLAlchemyError` с обязательным `await session.rollback()`.
- **Атомарный счётчик просмотров:** обновление `views` выполняется на стороне БД через `UPDATE ... SET views = views + 1 RETURNING id` без гонки состояний.
- **Пагинация коллекций:** `GET /recipes` поддерживает `page` (`>= 1`) и `per_page` (`1..100`) с детерминированной сортировкой.
- **Строгая типизация:** зависимости FastAPI оформлены через `typing.Annotated` (`flake8-bugbear` B008 clean, `mypy --strict` clean).

## Локальный запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
```

## Проверки качества (CI Quality Gates)

```bash
flake8 src tests
black --check --diff src tests
isort --check-only --diff src tests
mypy src tests
bandit -c pyproject.toml -r src
pytest -v --cov=src --cov-report=term-missing --cov-fail-under=90 tests
```
