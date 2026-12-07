from django.core.management.base import BaseCommand
from materials.models import Course, Lesson
from users.models import Payment, User


class Command(BaseCommand):
    help = 'Заполнение базы данных тестовыми платежами'

    def handle(self, *args, **options):
        # 1. Создаем или получаем тестовых пользователей
        user1, _ = User.objects.get_or_create(email='student1@example.com')
        user1.set_password('12345')
        user1.save()

        user2, _ = User.objects.get_or_create(email='student2@example.com')
        user2.set_password('12345')
        user2.save()

        # 2. Создаем или получаем курс и уроки для привязки платежей
        course, _ = Course.objects.get_or_create(
            title='Python-разработчик',
            defaults={'description': 'Полный курс по Python и Django'},
        )
        lesson1, _ = Lesson.objects.get_or_create(
            course=course,
            title='Введение в DRF',
            defaults={'description': 'Основы REST API'},
        )
        lesson2, _ = Lesson.objects.get_or_create(
            course=course,
            title='Сериализаторы и ViewSets',
            defaults={'description': 'Работа с сериализаторами'},
        )

        # 3. Очищаем старые тестовые платежи при повторном запуске
        Payment.objects.all().delete()

        # 4. Создаем платежи
        payments_data = [
            {
                'user': user1,
                'paid_course': course,
                'paid_lesson': None,
                'amount': 45000.00,
                'payment_method': 'transfer',
            },
            {
                'user': user1,
                'paid_course': None,
                'paid_lesson': lesson1,
                'amount': 2500.00,
                'payment_method': 'cash',
            },
            {
                'user': user2,
                'paid_course': None,
                'paid_lesson': lesson2,
                'amount': 3000.00,
                'payment_method': 'transfer',
            },
            {
                'user': user2,
                'paid_course': course,
                'paid_lesson': None,
                'amount': 45000.00,
                'payment_method': 'cash',
            },
        ]

        payments_to_create = [Payment(**data) for data in payments_data]
        Payment.objects.bulk_create(payments_to_create)

        self.stdout.write(
            self.style.SUCCESS(f'Успешно добавлено платежей: {len(payments_to_create)}')
        )
