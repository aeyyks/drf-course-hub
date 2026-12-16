# DRF Course Hub

REST API образовательного хаба: курсы, уроки, подписки и платежи. Авторизация — JWT (SimpleJWT), кастомная модель `User` с входом по email. Права разграничены ролями: владелец объекта и модератор (группа `moderators`). Оплата — через Stripe Checkout, документация — drf-spectacular, фоновые и периодические задачи — Celery + `django-celery-beat` (Redis).

## Стек

- Python 3.x, Django 6.1, Django REST Framework
- djangorestframework-simplejwt, django-filter, drf-spectacular (+ sidecar)
- Stripe (Checkout Session), python-dotenv
- Celery, Redis, django-celery-beat
- SQLite (`db.sqlite3`), Pillow (`ImageField`)

## Структура

```text
config/      # настройки проекта, корневые URL, Celery, схема OpenAPI
materials/   # курсы, уроки, подписки: модели, сериализаторы, views, urls, tasks
users/       # User, Payment, JWT, permissions, services (Stripe), tasks, management-команды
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
| GET/PUT/PATCH/DELETE | `/materials/courses/{id}/` | CRUD курса (при обновлении ставится рассылка подписчикам) |
| GET | `/materials/lessons/` | Список уроков |
| POST | `/materials/lessons/create/` | Создание урока |
| GET | `/materials/lessons/{id}/` | Урок |
| PUT/PATCH | `/materials/lessons/{id}/update/` | Изменение урока |
| DELETE | `/materials/lessons/{id}/delete/` | Удаление урока |
| POST | `/materials/subscriptions/` | Переключить подписку на курс (`course_id`) |
| GET | `/api/schema/` | OpenAPI-схема |
| GET | `/api/docs/` | Swagger UI |
| GET | `/api/redoc/` | ReDoc |

Все эндпоинты, кроме регистрации, токенов и схемы/документации, требуют заголовок `Authorization: Bearer <access>`.

## Переменные окружения

```env
STRIPE_SECRET_KEY=sk_test_...
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0
```

## Установка и запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # заполнить STRIPE_SECRET_KEY и URL Redis
python manage.py migrate
python manage.py loaddata users/fixtures/groups.json
python manage.py fill_payments  # тестовые пользователи и платежи
python manage.py createsuperuser
python manage.py runserver
```

## Фоновые задачи (Celery)

Нужен запущенный Redis. В отдельных терминалах:

```bash
# Воркер (на Windows добавьте -P solo)
python -m celery -A config worker -l info

# Планировщик периодических задач
python -m celery -A config beat -l info
```

- `materials.tasks.send_course_update_email` — рассылка подписчикам при обновлении курса (в разработке используется `console.EmailBackend`).
- `users.tasks.deactivate_inactive_users` — ежедневная проверка в `00:00` (`TIME_ZONE` = `CELERY_TIMEZONE` = `UTC`): ставит `is_active = False` не-суперпользователям с `last_login` старше 30 дней.

## Примеры запросов

```bash
# Токен
curl -X POST http://127.0.0 \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "secret123"}'

# Список курсов
curl -H "Authorization: Bearer <access>" http://127.0.0

# Создание платежа (возвращает payment_url)
curl -X POST http://127.0.0 \
  -H "Authorization: Bearer <access>" -H "Content-Type: application/json" \
  -d '{"paid_course": 1, "amount": "99.00", "payment_method": "transfer"}'

# Подписка на курс (повторный вызов — отписка)
curl -X POST http://127.0.0 \
  -H "Authorization: Bearer <access>" -H "Content-Type: application/json" \
  -d '{"course_id": 1}'
```

## Запуск в Docker

1. Скопируйте файл окружения и укажите адрес Redis как `redis://redis:6379/0`:
   ```bash
   cp .env.example .env
   ```

2. Соберите и запустите контейнеры в фоновом режиме:
   ```bash
   docker compose up -d --build
   ```

3. Загрузите фикстуры, тестовые данные и создайте суперпользователя:
   ```bash
   docker compose exec web python manage.py loaddata users/fixtures/groups.json
   docker compose exec web python manage.py fill_payments
   docker compose exec web python manage.py createsuperuser
   ```

4. После запуска API и документация доступны по адресам:
   - Swagger UI: http://127.0.0.0:8000/api/docs/
   - ReDoc: http://127.0.0.0:8000/api/redoc/

5. Остановка контейнеров (с сохранением данных в volumes):
   ```bash
   docker compose down
   ```