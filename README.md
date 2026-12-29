# DRF Course Hub

REST API образовательного хаба: курсы, уроки, подписки и платежи. Авторизация — JWT (SimpleJWT), кастомная модель `User` с входом по email. Права разграничены ролями: владелец объекта и модератор (группа `moderators`). Оплата — через Stripe Checkout, документация — drf-spectacular, фоновые и периодические задачи — Celery + `django-celery-beat` (Redis).

Развёрнутое приложение доступно по адресу: **`http://89.169.134.236/`** (документация Swagger UI: **`http://89.169.134.236/api/docs/`**).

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
3. При необходимости загрузите фикстуры, тестовые данные и создайте суперпользователя:
   ```bash
   docker compose exec web python manage.py loaddata users/fixtures/groups.json
   docker compose exec web python manage.py fill_payments
   docker compose exec web python manage.py createsuperuser
   ```
4. После запуска приложение и документация доступны локально по адресам:
   - Swagger UI: `http://127.0.0`
   - ReDoc: `http://127.0.0`
5. Остановка контейнеров (с сохранением данных в volumes):
   ```bash
   docker compose down
   ```

---

## Стек

- **Backend:** Python 3.12+, Django 6.0+, Django REST Framework
- **Аутентификация и API:** djangorestframework-simplejwt, django-filter, drf-spectacular (+ sidecar)
- **Интеграции и утилиты:** Stripe (Checkout Session), python-dotenv, Pillow (`ImageField`)
- **Очереди и планировщик:** Celery, Redis, django-celery-beat
- **База данных:** PostgreSQL (в Docker / продакшене) / SQLite (локально без Docker)
- **Контейнеризация и CI/CD:** Docker, Docker Compose, Gunicorn, Nginx, GitHub Actions, Docker Hub

---

## Структура проекта

```text
.github/workflows/  # пайплайны GitHub Actions (тесты -> линт -> сборка образа -> деплой)
config/             # настройки проекта, корневые URL, WSGI, Celery, схема OpenAPI
materials/          # курсы, уроки, подписки: модели, сериализаторы, views, urls, tasks
nginx/              # конфигурация reverse-proxy сервера Nginx
users/              # User, Payment, JWT, permissions, services (Stripe), tasks, management-команды
Dockerfile          # сборка образа Django-приложения
docker-compose.yml  # оркестрация сервисов (web, db, redis, celery, celery-beat, nginx)
.env.template       # шаблон переменных окружения без секретных данных
requirements.txt    # зависимости проекта
```

---

## Переменные окружения (`.env.template`)

Для работы приложения необходимо создать файл `.env` в корне проекта на основе шаблона `.env.template` и заполнить его актуальными значениями:

```bash
cp .env.template .env
```

Основные переменные для запуска в Docker Compose:

```env
# Django
SECRET_KEY=your-secret-key
DEBUG=False
ALLOWED_HOSTS=127.0.0.1,localhost,89.169.134.236

# База данных (PostgreSQL)
POSTGRES_DB=drf_db
POSTGRES_USER=drf_user
POSTGRES_PASSWORD=your-strong-password
DB_HOST=db
DB_PORT=5432

# Stripe
STRIPE_SECRET_KEY=sk_test_...

# Celery / Redis
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

---

## Локальная установка и запуск (без Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.template .env            # для SQLite оставьте POSTGRES_DB пустым, для Redis укажите 127.0.0.1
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

Проект развёрнут на удалённом Ubuntu-сервере (`89.169.134.236`) в изолированных Docker-контейнерах под управлением **Docker Compose**:

1. **Nginx (`nginx`):** принимает входящие HTTP-запросы на `80` порт, напрямую отдаёт статику (`/static/`) и медиа (`/media/`) из общих Docker volumes и проксирует API-запросы в контейнер `web`.
2. **Backend (`web`):** запускает миграции, собирает статику и обслуживает приложение через **Gunicorn** на порту `8000`.
3. **База данных и брокер (`db`, `redis`):** PostgreSQL 15 с постоянным хранением данных в volume `postgres_data` и Redis 7 с проверками `healthcheck`.
4. **Фоновые задачи (`celery`, `celery-beat`):** отдельные контейнеры для обработки очереди задач и запуска периодического расписания.
5. **Отказоустойчивость и безопасность:** всем контейнерам задана политика `restart: always`, доступ к серверу настроен по SSH-ключу, открыты только необходимые порты (`22`, `80`, `443`).

---

## CI/CD (GitHub Actions)

Автоматизация настроена в `.github/workflows/` и запускается при каждом `push` и `pull_request`:

1. **Test (`test`):** поднимает сервис PostgreSQL 15, применяет миграции и запускает автотесты (`python manage.py test`).
2. **Lint (`lint`):** проверяет стиль кода на соответствие PEP8 с помощью линтера `flake8`.
3. **Build (`build`):** авторизуется в **Docker Hub**, собирает Docker-образ приложения и публикует его в реестр.
4. **Deploy (`deploy`):** подключается к удалённому серверу (`89.169.134.236`) по SSH, обновляет конфигурацию из репозитория, скачивает свежий образ из Docker Hub (`docker compose pull`) и перезапускает все контейнеры (`docker compose up -d --remove-orphans`).

### Необходимые GitHub Secrets

Для корректной работы pipeline в настройках репозитория (**Settings → Secrets and variables → Actions**) добавлены следующие секреты:

| Секрет | Описание |
|---|---|
| `SSH_HOST` | IP-адрес удалённого сервера (`89.169.134.236`) |
| `SSH_USER` | Имя пользователя на сервере для деплоя |
| `SSH_KEY` | Приватный SSH-ключ для доступа к серверу |
| `SSH_PORT` | Порт SSH (по умолчанию `22`) |
| `DOCKER_HUB_USERNAME` | Логин учётной записи Docker Hub |
| `DOCKER_HUB_ACCESS_TOKEN` | Токен доступа (Personal Access Token) для Docker Hub |
| `SECRET_KEY` | Секретный ключ Django для запуска тестов в CI |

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
curl -X POST http://89.169.134 \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "secret123"}'

# Список курсов
curl -H "Authorization: Bearer <access>" http://89.169.134

# Создание платежа (возвращает payment_url)
curl -X POST http://89.169.134 \
  -H "Authorization: Bearer <access>" -H "Content-Type: application/json" \
  -d '{"paid_course": 1, "amount": "99.00", "payment_method": "transfer"}'

# Подписка на курс (повторный вызов — отписка)
curl -X POST http://89.169.134 \
  -H "Authorization: Bearer <access>" -H "Content-Type: application/json" \
  -d '{"course_id": 1}'
```
