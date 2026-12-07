# DRF Course Hub

REST API для образовательного хаба: курсы, уроки (с видео и превью) и пользователи с авторизацией по email.
Курсы реализованы через `ModelViewSet`, уроки — через `Generic`-классы DRF. Кастомная модель `User` (`USERNAME_FIELD = 'email'`).

## Стек

- Python 3.x, Django 6.1, Django REST Framework
- SQLite (`db.sqlite3`), Pillow (для `ImageField`)

## Структура

```
config/        # настройки проекта, корневые URL
materials/     # курсы и уроки: модели, сериализаторы, views, urls
users/         # кастомная модель пользователя (email, phone, city, avatar)
```

## Маршруты API

| Метод | Путь | Описание |
|---|---|---|
| GET | `/materials/courses/` | Список курсов |
| POST | `/materials/courses/` | Создание курса |
| GET | `/materials/courses/{id}/` | Курс |
| PUT/PATCH | `/materials/courses/{id}/` | Изменение курса |
| DELETE | `/materials/courses/{id}/` | Удаление курса |
| GET | `/materials/lessons/` | Список уроков |
| POST | `/materials/lessons/create/` | Создание урока |
| GET | `/materials/lessons/{id}/` | Урок |
| PUT/PATCH | `/materials/lessons/{id}/update/` | Изменение урока |
| DELETE | `/materials/lessons/{id}/delete/` | Удаление урока |
| — | `/admin/` | Админка Django |
| — | `/media/` | Загруженные файлы (DEBUG) |

## Установка и запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install django djangorestframework pillow
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Примеры запросов

```bash
# Список курсов
curl http://127.0.0.1:8000/materials/courses/

# Создание курса
curl -X POST http://127.0.0.1:8000/materials/courses/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Django REST", "description": "Основы DRF"}'

# Создание урока
curl -X POST http://127.0.0.1:8000/materials/lessons/create/ \
  -H "Content-Type: application/json" \
  -d '{"course": 1, "title": "Первый урок", "video_url": "https://example.com/v/1"}'

# Удаление урока
curl -X DELETE http://127.0.0.1:8000/materials/lessons/1/delete/
```
