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
