# DRF Course Hub

REST API образовательного хаба: курсы, уроки, подписки и платежи. Авторизация — JWT (SimpleJWT), кастомная модель `User` с входом по email. Права разграничены ролями: владелец объекта и модератор (группа `moderators`). Оплата — через Stripe Checkout, документация — drf-spectacular, фоновые и периодические задачи — Celery + `django-celery-beat` (Redis).

Развёрнутое приложение доступно по адресу: **`http://<ТВОЙ_IP_ИЛИ_ДОМЕН>/`** (документация Swagger UI: `http://<ТВОЙ_IP_ИЛИ_ДОМЕН>/api/docs/`).

---

## Быстрый запуск через Docker Compose (одной командой)

1. Клонируйте репозиторий и создайте файл `.env` на основе `.env.template`:
   ```bash
   git clone <ссылка_на_репозиторий>
   cd drf-course-hub
   cp .env.template .env
   ```
2. Запустите все сервисы (Django, PostgreSQL, Redis, Celery worker, Celery beat, Nginx) одной командой:
   ```bash
   docker compose up -d --build
   ```

## Стек

- **Backend:** Python 3.12+, Django 6.1, Django REST Framework
- **Аутентификация и API:** djangorestframework-simplejwt, django-filter, drf-spectacular (+ sidecar)
- **Интеграции и утилиты:** Stripe (Checkout Session), python-dotenv, Pillow (`ImageField`)
- **Очереди и планировщик:** Celery, Redis, django-celery-beat
- **База данных:** PostgreSQL (в продакшене) / SQLite (локально)
- **Продакшен и CI/CD:** Gunicorn, Nginx, Systemd, GitHub Actions

---

## Структура проекта

```text
.github/workflows/  # пайплайны GitHub Actions (тесты -> линт -> билд -> деплой)
config/             # настройки проекта, корневые URL, WSGI, Celery, схема OpenAPI
materials/          # курсы, уроки, подписки: модели, сериализаторы, views, urls, tasks
users/              # User, Payment, JWT, permissions, services (Stripe), tasks, management-команды
.env.template       # шаблон переменных окружения без секретных данных
requirements.txt    # зависимости проекта
```

---

## Переменные окружения (`.env.template`)

Для работы приложения необходимо создать файл `.env` в корне проекта на основе шаблона `.env.template` и заполнить его актуальными значениями:

```bash
cp .env.template .env
```

Основные переменные:

```env
# Django
SECRET_KEY=your-secret-key
DEBUG=False
ALLOWED_HOSTS=127.0.0.1,localhost,<ТВОЙ_IP_ИЛИ_ДОМЕН>

# База данных (PostgreSQL)
POSTGRES_DB=drf_db
POSTGRES_USER=drf_user
POSTGRES_PASSWORD=your-strong-password
DB_HOST=localhost
DB_PORT=5432

# Stripe
STRIPE_SECRET_KEY=sk_test_...

# Celery / Redis
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0
```

---

## Локальная установка и запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.template .env            # заполнить переменные окружения
python manage.py migrate
python manage.py loaddata users/fixtures/groups.json
python manage.py fill_payments  # тестовые пользователи и платежи
python manage.py createsuperuser
python manage.py runserver
```

### Фоновые задачи (Celery)

Для работы рассылок и периодических задач требуется запущенный Redis. В отдельных терминалах:

```bash
# Воркер (на Windows добавьте -P solo)
python -m celery -A config worker -l info

# Планировщик периодических задач
python -m celery -A config beat -l info
```

- `materials.tasks.send_course_update_email` — рассылка подписчикам при обновлении курса.
- `users.tasks.deactivate_inactive_users` — ежедневная проверка в `00:00` (`UTC`): ставит `is_active = False` не-суперпользователям с `last_login` старше 30 дней.

---

## Развёртывание на сервере (Production)

Проект развёрнут на удалённом Ubuntu-сервере под управлением **Nginx + Gunicorn + Systemd**:

1. **Веб-сервер:** Nginx принимает входящие запросы на `80` порт, отдаёт статику (`/static/`) и медиа (`/media/`), а остальные запросы проксирует на сокет Gunicorn (`/run/gunicorn.sock`).
2. **Приложение:** Gunicorn запущен как системный демон (`gunicorn.service`) с параметром `Restart=always`, что обеспечивает автоматический перезапуск при сбоях или перезагрузке сервера.
3. **Безопасность:** Файрвол `ufw` разрешает трафик только по портам `22` (SSH), `80` (HTTP) и `443` (HTTPS). Доступ по SSH настроен по ключу.

---

## CI/CD (GitHub Actions)

Автоматизация настроена в `.github/workflows/` и запускается при каждом `push` и `pull_request` в ветку `main`:

1. **Test:** поднимает сервис PostgreSQL и запускает автотесты (`python manage.py test`).
2. **Lint:** проверяет стиль кода линтером (`flake8`).
3. **Build:** выполняет системную проверку Django (`manage.py check`) и тестовую сборку статики (`collectstatic`).
4. **Deploy** *(только при `push` в `main`)*: подключается к удалённому серверу по SSH, подтягивает свежий код, обновляет зависимости, применяет миграции, собирает статику и перезапускает сервис `gunicorn`.

### Необходимые GitHub Secrets

Для корректной работы pipeline в настройках репозитория (**Settings → Secrets and variables → Actions**) добавлены следующие секреты:

| Секрет | Описание |
|---|---|
| `SSH_HOST` | IP-адрес или домен удалённого сервера |
| `SSH_USER` | Имя пользователя на сервере для деплоя |
| `SSH_KEY` | Приватный SSH-ключ для доступа к серверу |
| `SSH_PORT` | Порт SSH (по умолчанию `22`) |
| `SECRET_KEY` | Секретный ключ Django для запуска тестов и сборки |

---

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

---

## Примеры запросов

```bash
# Получение токена
curl -X POST http://<ТВОЙ_IP_ИЛИ_ДОМЕН>/users/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "secret123"}'

# Список курсов
curl -H "Authorization: Bearer <access>" http://<ТВОЙ_IP_ИЛИ_ДОМЕН>/materials/courses/

# Создание платежа (возвращает payment_url)
curl -X POST http://<ТВОЙ_IP_ИЛИ_ДОМЕН>/users/payments/create/ \
  -H "Authorization: Bearer <access>" -H "Content-Type: application/json" \
  -d '{"paid_course": 1, "amount": "99.00", "payment_method": "transfer"}'

# Подписка на курс (повторный вызов — отписка)
curl -X POST http://<ТВОЙ_IP_ИЛИ_ДОМЕН>/materials/subscriptions/ \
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