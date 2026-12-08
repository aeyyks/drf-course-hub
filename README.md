# DRF Course Hub

REST API образовательного хаба: курсы, уроки, подписки и платежи. Авторизация — JWT (SimpleJWT), кастомная модель `User` с входом по email. Права разграничены ролями: владелец объекта и модератор (группа `moderators`).

## Стек

- Python 3.x, Django 6.1, Django REST Framework
- djangorestframework-simplejwt, django-filter
- SQLite (`db.sqlite3`), Pillow (`ImageField`)

## Структура

```
config/      # настройки проекта, корневые URL
materials/   # курсы, уроки, подписки: модели, сериализаторы, views, urls
users/       # User, Payment, JWT-эндпоинты, permissions, management-команды
```

## Маршруты API

| Метод | Путь | Описание |
|---|---|---|
| POST | `/users/register/` | Регистрация (без токена) |
| POST | `/users/login/` | Получение пары JWT |
| POST | `/users/token/refresh/` | Обновление access-токена |
| GET | `/users/payments/` | Платежи: фильтры `paid_course`, `paid_lesson`, `payment_method`, `ordering=payment_date` |
| GET | `/users/` | Список пользователей |
| GET | `/users/{id}/` | Пользователь |
| PUT/PATCH | `/users/{id}/update/` | Изменение (только свой профиль) |
| DELETE | `/users/{id}/delete/` | Удаление (только свой профиль) |
| GET/POST | `/materials/courses/` | Список / создание курса (пагинация 5) |
| GET/PUT/PATCH/DELETE | `/materials/courses/{id}/` | CRUD курса |
| GET | `/materials/lessons/` | Список уроков |
| POST | `/materials/lessons/create/` | Создание урока |
| GET | `/materials/lessons/{id}/` | Урок |
| PUT/PATCH | `/materials/lessons/{id}/update/` | Изменение урока |
| DELETE | `/materials/lessons/{id}/delete/` | Удаление урока |
| POST | `/materials/subscriptions/` | Переключить подписку на курс (`course_id`) |

Все эндпоинты, кроме регистрации и токенов, требуют заголовок `Authorization: Bearer <access>`.

## Установка и запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata users/fixtures/groups.json
python manage.py fill_payments   # тестовые пользователи и платежи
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

# Подписка на курс (повторный вызов — отписка)
curl -X POST http://127.0.0.1:8000/materials/subscriptions/ \
  -H "Authorization: Bearer <access>" -H "Content-Type: application/json" \
  -d '{"course_id": 1}'

# Платежи с фильтрацией и сортировкой
curl -H "Authorization: Bearer <access>" \
  "http://127.0.0.1:8000/users/payments/?payment_method=cash&ordering=-payment_date"
```
