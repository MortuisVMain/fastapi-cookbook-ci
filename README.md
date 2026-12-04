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

| Gate | Инструмент | Что проверяет |
| --- | --- | --- |
| Formatting | `black --check --diff src tests` | Единый стиль кода (длина строки 88) |
| Imports | `isort --check-only --diff src tests` | Сортировка и группировка импортов (`profile = "black"`) |
| Lint | `flake8 src tests` | PEP 8, `flake8-bugbear` (B008/B043), `flake8-pie` |
| Typing | `mypy src tests` | Строгая статическая типизация (`strict = true`, `pydantic.mypy`) |
| Security | `bandit -c pyproject.toml -r src` | SAST-анализ исходного кода на уязвимости |
| Tests & Coverage | `pytest -v --cov=src --cov-fail-under=90 tests` | 23 автотеста API, пагинации и отката транзакций |

### Примеры запросов (`curl`)

```bash
curl -s -X POST http://127.0.0.1:8000/recipes \
  -H "Content-Type: application/json" \
  -d '{"title":"Паста Карбонара","cooking_time":25,"ingredients":["Спагетти — 200 г","Яичные желтки — 3 шт."],"description":"Отварите пасту и смешайте с соусом."}'

curl -s "http://127.0.0.1:8000/recipes?page=1&per_page=10"
curl -s http://127.0.0.1:8000/recipes/1
```

Локальный запуск всех проверок:

```bash
flake8 src tests
black --check --diff src tests
isort --check-only --diff src tests
mypy src tests
bandit -c pyproject.toml -r src
pytest -v --cov=src --cov-report=term-missing --cov-fail-under=90 tests
```
