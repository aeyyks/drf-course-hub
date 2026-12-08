from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from materials.models import Course, Lesson, Subscription
from users.models import User


class LessonTestCase(APITestCase):
    def setUp(self):
        # Создаем пользователей с разными правами
        self.user = User.objects.create(email='owner@example.com')
        self.other_user = User.objects.create(email='other@example.com')
        self.moder_user = User.objects.create(email='moder@example.com')

        # Создаем группу модераторов и добавляем туда moder_user
        self.moder_group, _ = Group.objects.get_or_create(name='moderators')
        self.moder_user.groups.add(self.moder_group)

        # Создаем курс и урок от имени self.user
        self.course = Course.objects.create(
            title='Тестовый курс',
            description='Описание курса',
            owner=self.user,
        )
        self.lesson = Lesson.objects.create(
            course=self.course,
            title='Тестовый урок',
            description='Описание урока',
            video_url='https://youtube.com',
            owner=self.user,
        )

    def test_lesson_create_by_owner(self):
        """Создание урока обычным авторизованным пользователем с валидной ссылкой."""
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:lesson-create')
        data = {
            'course': self.course.pk,
            'title': 'Новый урок',
            'description': 'Описание нового урока',
            'video_url': 'https://youtu.be',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Lesson.objects.count(), 2)
        self.assertEqual(response.data['owner'], self.user.pk)

    def test_lesson_create_invalid_video_url(self):
        """Ошибка валидации при попытке добавить ссылку не на youtube.com."""
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:lesson-create')
        data = {
            'course': self.course.pk,
            'title': 'Урок со сторонней ссылкой',
            'video_url': 'https://rutube.ru',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Lesson.objects.count(), 1)

    def test_lesson_create_by_moder_forbidden(self):
        """Запрет на создание урока модератором."""
        self.client.force_authenticate(user=self.moder_user)
        url = reverse('materials:lesson-create')
        data = {
            'course': self.course.pk,
            'title': 'Урок от модератора',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Lesson.objects.count(), 1)

    def test_lesson_list_permissions(self):
        """Проверка вывода списка уроков с пагинацией для владельца, другого пользователя и модератора."""
        url = reverse('materials:lesson-list')

        # Владелец видит свой урок
        self.client.force_authenticate(user=self.user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

        # Другой пользователь не видит чужих уроков
        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 0)

        # Модератор видит все уроки
        self.client.force_authenticate(user=self.moder_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_lesson_retrieve_permissions(self):
        """Проверка просмотра одного урока."""
        url = reverse('materials:lesson-get', args=(self.lesson.pk,))

        # Владелец может просматривать
        self.client.force_authenticate(user=self.user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], self.lesson.title)

        # Модератор может просматривать
        self.client.force_authenticate(user=self.moder_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Другой пользователь получает 403
        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_lesson_update_permissions(self):
        """Проверка редактирования урока владельцем, модератором и посторонним пользователем."""
        url = reverse('materials:lesson-update', args=(self.lesson.pk,))

        # Посторонний пользователь получает 403
        self.client.force_authenticate(user=self.other_user)
        response = self.client.patch(url, {'title': 'Взлом'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Владелец может обновить
        self.client.force_authenticate(user=self.user)
        response = self.client.patch(url, {'title': 'Обновленный урок'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Обновленный урок')

        # Модератор может обновить
        self.client.force_authenticate(user=self.moder_user)
        response = self.client.patch(url, {'title': 'Отредактировано модератором'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Отредактировано модератором')

    def test_lesson_delete_forbidden_for_others_and_moder(self):
        """Посторонний пользователь и модератор не могут удалить урок."""
        url = reverse('materials:lesson-delete', args=(self.lesson.pk,))

        # Посторонний пользователь
        self.client.force_authenticate(user=self.other_user)
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Модератор
        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.moder_user)
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Lesson.objects.count(), 1)

    def test_lesson_unauthorized_access(self):
        """Неавторизованный пользователь получает 401."""
        url = reverse('materials:lesson-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class SubscriptionTestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create(email='subscriber@example.com')
        self.course = Course.objects.create(
            title='Курс для подписки',
            description='Описание',
            owner=self.user,
        )
        self.subscribe_url = reverse('materials:subscription-toggle')
        self.course_detail_url = reverse('materials:courses-detail', args=(self.course.pk,))

    def test_subscription_toggle_and_course_flag(self):
        """Проверка добавления подписки, отображения is_subscribed в курсе и удаления подписки."""
        self.client.force_authenticate(user=self.user)

        # 1. Изначально подписки нет -> is_subscribed == False
        course_response = self.client.get(self.course_detail_url)
        self.assertEqual(course_response.status_code, status.HTTP_200_OK)
        self.assertFalse(course_response.data['is_subscribed'])

        # 2. Добавляем подписку
        response = self.client.post(self.subscribe_url, {'course_id': self.course.pk})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'подписка добавлена')
        self.assertTrue(
            Subscription.objects.filter(user=self.user, course=self.course).exists()
        )

        # Проверяем, что в курсе is_subscribed стал True
        course_response = self.client.get(self.course_detail_url)
        self.assertTrue(course_response.data['is_subscribed'])

        # 3. Повторный запрос удаляет подписку
        response = self.client.post(self.subscribe_url, {'course_id': self.course.pk})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'подписка удалена')
        self.assertFalse(
            Subscription.objects.filter(user=self.user, course=self.course).exists()
        )

        # Проверяем, что в курсе is_subscribed снова False
        course_response = self.client.get(self.course_detail_url)
        self.assertFalse(course_response.data['is_subscribed'])

    def test_subscription_nonexistent_course(self):
        """Запрос на подписку к несуществующему курсу возвращает 404."""
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.subscribe_url, {'course_id': 9999})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
