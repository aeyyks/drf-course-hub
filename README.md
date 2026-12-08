# DRF Course Hub

REST API образовательного хаба: курсы, уроки, подписки и платежи. Авторизация — JWT (SimpleJWT), кастомная модель `User` с входом по email. Права разграничены ролями: владелец объекта и модератор (группа `moderators`). Оплата — через Stripe Checkout, документация — drf-spectacular.

## Стек

- Python 3.x, Django 6.1, Django REST Framework
- djangorestframework-simplejwt, django-filter, drf-spectacular (+ sidecar)
- Stripe (Checkout Session), python-dotenv
- SQLite (`db.sqlite3`), Pillow (`ImageField`)

## Структура

```
config/      # настройки проекта, корневые URL, схема OpenAPI
materials/   # курсы, уроки, подписки: модели, сериализаторы, views, urls
users/       # User, Payment, JWT, permissions, services (Stripe), management-команды
```

## Маршруты API

| Метод | Путь | Описание |
|---|---|---|
| POST | `/users/register/` | Регистрация (без токена) |
| POST | `/users/login/` | Получение пары JWT |
| POST | `/users/token/refresh/` | Обновление access-токена |
| GET | `/users/` | Список пользователей |
| GET | `/users/{id}/` | Пользователь |
| PUT/PATCH | `/users/{id}/update/` | Изменение (только свой профиль) |
| DELETE | `/users/{id}/delete/` | Удаление (только свой профиль) |
| GET | `/users/payments/` | Платежи: фильтры `paid_course`, `paid_lesson`, `payment_method`, `ordering=payment_date` |
| POST | `/users/payments/create/` | Создание платежа, возврат ссылки Stripe |
| GET/POST | `/materials/courses/` | Список / создание курса (пагинация 5) |
| GET/PUT/PATCH/DELETE | `/materials/courses/{id}/` | CRUD курса |
| GET | `/materials/lessons/` | Список уроков |
| POST | `/materials/lessons/create/` | Создание урока |
| GET | `/materials/lessons/{id}/` | Урок |
| PUT/PATCH | `/materials/lessons/{id}/update/` | Изменение урока |
| DELETE | `/materials/lessons/{id}/delete/` | Удаление урока |
| POST | `/materials/subscriptions/` | Переключить подписку на курс (`course_id`) |
| GET | `/api/schema/` | OpenAPI-схема |
| GET | `/api/docs/` | Swagger UI |
| GET | `/api/redoc/` | ReDoc |

Все эндпоинты, кроме регистрации и токенов, требуют заголовок `Authorization: Bearer <access>`.

## Установка и запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # указать STRIPE_SECRET_KEY
python manage.py migrate
python manage.py loaddata users/fixtures/groups.json
python manage.py fill_payments  # тестовые пользователи и платежи
python manage.py createsuperuser
python manage.py runserver
```

## Примеры запросов

```bash
# Токен
curl -X POST http://127.0.0.1:8000/users/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "secret123"}'

# Список курсов
curl -H "Authorization: Bearer <access>" http://127.0.0.1:8000/materials/courses/

# Создание платежа (возвращает payment_url)
curl -X POST http://127.0.0.1:8000/users/payments/create/ \
  -H "Authorization: Bearer <access>" -H "Content-Type: application/json" \
  -d '{"paid_course": 1, "amount": "99.00", "payment_method": "transfer"}'

# Подписка на курс (повторный вызов — отписка)
curl -X POST http://127.0.0.1:8000/materials/subscriptions/ \
  -H "Authorization: Bearer <access>" -H "Content-Type: application/json" \
  -d '{"course_id": 1}'
```
