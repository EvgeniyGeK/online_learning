from django.core.management.base import BaseCommand
from materials.models import Course, Lesson
from users.models import User, Payment


class Command(BaseCommand):
    help = 'Заполняет таблицу платежей тестовыми данными'

    def handle(self, *args, **options):
        user, _ = User.objects.get_or_create(
            email='student@sky.pro',
            defaults={'first_name': 'Иван', 'city': 'Москва'}
        )
        course, _ = Course.objects.get_or_create(
            title='Python-разработчик',
            defaults={'description': 'Базовый курс'}
        )
        lesson, _ = Lesson.objects.get_or_create(
            title='Урок 1. Введение в DRF',
            course=course,
            defaults={'description': 'Изучаем сериализаторы'}
        )

        payments_data = [
            {
                'user': user,
                'paid_course': course,
                'paid_lesson': None,
                'amount': 45000.00,
                'payment_method': Payment.PAYMENT_TRANSFER,
            },
            {
                'user': user,
                'paid_course': None,
                'paid_lesson': lesson,
                'amount': 3500.00,
                'payment_method': Payment.PAYMENT_CASH,
            },
        ]

        for item in payments_data:
            Payment.objects.create(**item)

        self.stdout.write(self.style.SUCCESS('Платежи успешно добавлены в базу данных!'))

