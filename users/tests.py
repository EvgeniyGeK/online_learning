from datetime import timedelta
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from materials.models import Course, Lesson
from users.models import User, Payment


class UserTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@sky.pro',
            password='testpassword123',
            city='Москва',
            phone='+79990000000'
        )
        self.other_user = User.objects.create_user(
            email='other@sky.pro',
            password='testpassword123'
        )
        self.course = Course.objects.create(title='Python-разработчик')
        self.payment = Payment.objects.create(
            user=self.user,
            paid_course=self.course,
            amount=45000.00,
            payment_method=Payment.PAYMENT_TRANSFER
        )

    def test_user_retrieve_with_payments(self):
        url = reverse('users:user-detail', args=(self.user.pk,))
        response = self.client.get(url)
        data = response.json()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(data['payments']), 1)
        self.assertEqual(data['payments'][0]['paid_course']['title'], self.course.title)

    def test_user_update(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('users:user-update', args=(self.user.pk,))
        data = {
            'first_name': 'Евгений',
            'city': 'Красноярск',
            'phone': '+79991234567'
        }
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Евгений')
        self.assertEqual(self.user.city, 'Красноярск')
        self.assertEqual(self.user.phone, '+79991234567')

    def test_other_user_update_forbidden(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('users:user-update', args=(self.other_user.pk,))
        response = self.client.patch(url, {'city': 'Сочи'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class PaymentTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(email='student@sky.pro', password='testpassword123')
        self.course = Course.objects.create(title='Курс по DRF')
        self.lesson = Lesson.objects.create(title='Урок по фильтрации', course=self.course)

        self.payment_course = Payment.objects.create(
            user=self.user,
            paid_course=self.course,
            amount=30000.00,
            payment_method=Payment.PAYMENT_TRANSFER
        )
        # Сдвигаем дату первого платежа назад для проверки сортировки
        self.payment_course.payment_date = timezone.now() - timedelta(days=1)
        self.payment_course.save()

        self.payment_lesson = Payment.objects.create(
            user=self.user,
            paid_lesson=self.lesson,
            amount=2500.00,
            payment_method=Payment.PAYMENT_CASH
        )

    def test_payment_list(self):
        url = reverse('users:payment-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 2)

    def test_payment_filter_by_course(self):
        url = reverse('users:payment-list')
        response = self.client.get(url, {'paid_course': self.course.pk})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['id'], self.payment_course.pk)

    def test_payment_filter_by_lesson(self):
        url = reverse('users:payment-list')
        response = self.client.get(url, {'paid_lesson': self.lesson.pk})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['id'], self.payment_lesson.pk)

    def test_payment_filter_by_method(self):
        url = reverse('users:payment-list')
        response = self.client.get(url, {'payment_method': Payment.PAYMENT_CASH})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['id'], self.payment_lesson.pk)

    def test_payment_ordering(self):
        url = reverse('users:payment-list')
        response_asc = self.client.get(url, {'ordering': 'payment_date'})
        self.assertEqual(response_asc.json()[0]['id'], self.payment_course.pk)

        response_desc = self.client.get(url, {'ordering': '-payment_date'})
        self.assertEqual(response_desc.json()[0]['id'], self.payment_lesson.pk)

