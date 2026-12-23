from datetime import timedelta
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from materials.models import Course, Lesson
from users.models import User, Payment
from users.tasks import block_inactive_users


class UserTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@sky.pro',
            password='testpassword123',
            first_name='Евгений',
            last_name='Иванов',
            city='Красноярск',
            phone='+79990000000'
        )
        self.other_user = User.objects.create_user(
            email='other@sky.pro',
            password='testpassword123',
            first_name='Иван',
            last_name='Петров'
        )
        self.course = Course.objects.create(title='Python-разработчик', owner=self.user)
        self.payment = Payment.objects.create(
            user=self.user,
            paid_course=self.course,
            amount=45000.00,
            payment_method=Payment.PAYMENT_TRANSFER
        )

    def test_user_register_login_and_token_refresh(self):
        # 1. Регистрация нового пользователя (без авторизации)
        register_url = reverse('users:user-register')
        response = self.client.post(register_url, {
            'email': 'newuser@sky.pro',
            'password': 'strongpassword123',
            'first_name': 'Алексей'
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # 2. Получение пары JWT-токенов
        login_url = reverse('users:login')
        login_response = self.client.post(login_url, {
            'email': 'newuser@sky.pro',
            'password': 'strongpassword123'
        })
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        tokens = login_response.json()
        self.assertIn('access', tokens)
        self.assertIn('refresh', tokens)

        # 3. Обновление access-токена по refresh-токену
        refresh_url = reverse('users:token-refresh')
        refresh_response = self.client.post(refresh_url, {'refresh': tokens['refresh']})
        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertIn('access', refresh_response.json())

    def test_user_list(self):
        url = reverse('users:user-list')

        # Без авторизации — 401
        self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)

        # Авторизованный пользователь получает список пользователей
        self.client.force_authenticate(user=self.user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 2)

    def test_user_retrieve_own_vs_other_profile(self):
        self.client.force_authenticate(user=self.user)

        # Свой профиль: полные данные (фамилия и история платежей)
        own_url = reverse('users:user-detail', args=(self.user.pk,))
        own_data = self.client.get(own_url).json()
        self.assertEqual(own_data['last_name'], 'Иванов')
        self.assertEqual(len(own_data['payments']), 1)

        # Чужой профиль: только общие поля (без фамилии, пароля и платежей)
        other_url = reverse('users:user-detail', args=(self.other_user.pk,))
        other_data = self.client.get(other_url).json()
        self.assertEqual(other_data['first_name'], 'Иван')
        self.assertNotIn('last_name', other_data)
        self.assertNotIn('payments', other_data)
        self.assertNotIn('password', other_data)

    def test_user_update_and_delete_permissions(self):
        self.client.force_authenticate(user=self.user)

        # Чужой профиль редактировать и удалять запрещено
        other_update_url = reverse('users:user-update', args=(self.other_user.pk,))
        other_delete_url = reverse('users:user-delete', args=(self.other_user.pk,))
        self.assertEqual(self.client.patch(other_update_url, {'city': 'Сочи'}).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(other_delete_url).status_code, status.HTTP_403_FORBIDDEN)

        # Свой профиль можно обновить и удалить
        own_update_url = reverse('users:user-update', args=(self.user.pk,))
        response = self.client.patch(own_update_url, {'city': 'Москва'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        own_delete_url = reverse('users:user-delete', args=(self.user.pk,))
        self.assertEqual(self.client.delete(own_delete_url).status_code, status.HTTP_204_NO_CONTENT)

    def test_block_inactive_users_task(self):
        active_user = User.objects.create_user(email='active@sky.pro', password='testpassword123')
        active_user.last_login = timezone.now() - timedelta(days=5)
        active_user.save()

        inactive_user = User.objects.create_user(email='inactive@sky.pro', password='testpassword123')
        inactive_user.last_login = timezone.now() - timedelta(days=35)
        inactive_user.save()

        block_inactive_users()

        active_user.refresh_from_db()
        inactive_user.refresh_from_db()
        self.assertTrue(active_user.is_active)
        self.assertFalse(inactive_user.is_active)



class PaymentTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(email='student@sky.pro', password='testpassword123')
        self.client.force_authenticate(user=self.user)

        self.course = Course.objects.create(title='Курс по DRF', owner=self.user)
        self.lesson = Lesson.objects.create(title='Урок по фильтрации', course=self.course, owner=self.user)

        self.payment_course = Payment.objects.create(
            user=self.user,
            paid_course=self.course,
            amount=30000.00,
            payment_method=Payment.PAYMENT_TRANSFER
        )
        self.payment_course.payment_date = timezone.now() - timedelta(days=1)
        self.payment_course.save()

        self.payment_lesson = Payment.objects.create(
            user=self.user,
            paid_lesson=self.lesson,
            amount=2500.00,
            payment_method=Payment.PAYMENT_CASH
        )

    def test_payment_list_and_filters(self):
        url = reverse('users:payment-list')
        self.assertEqual(len(self.client.get(url).json()), 2)
        self.assertEqual(len(self.client.get(url, {'paid_course': self.course.pk}).json()), 1)
        self.assertEqual(len(self.client.get(url, {'paid_lesson': self.lesson.pk}).json()), 1)
        self.assertEqual(len(self.client.get(url, {'payment_method': Payment.PAYMENT_CASH}).json()), 1)

    def test_payment_ordering(self):
        url = reverse('users:payment-list')
        asc = self.client.get(url, {'ordering': 'payment_date'}).json()
        desc = self.client.get(url, {'ordering': '-payment_date'}).json()
        self.assertEqual(asc[0]['id'], self.payment_course.pk)
        self.assertEqual(desc[0]['id'], self.payment_lesson.pk)


class StripePaymentTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(email='payer@sky.pro', password='testpassword123')
        self.client.force_authenticate(user=self.user)
        self.course = Course.objects.create(title='Курс по Stripe', owner=self.user)

    @patch('users.views.create_stripe_session')
    @patch('users.views.create_stripe_price')
    @patch('users.views.create_stripe_product')
    def test_payment_create_stripe(self, mock_product, mock_price, mock_session):
        mock_product.return_value = 'prod_test_123'
        mock_price.return_value = 'price_test_123'
        mock_session.return_value = ('cs_test_123', 'https://stripe.com')

        url = reverse('users:payment-create')
        data = {
            'paid_course': self.course.pk,
            'amount': '15000.00',
            'payment_method': Payment.PAYMENT_TRANSFER
        }
        response = self.client.post(url, data)
        res_data = response.json()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_data['session_id'], 'cs_test_123')
        self.assertEqual(res_data['payment_link'], 'https://stripe.com')
        mock_product.assert_called_once_with(self.course.title)

    @patch('users.views.retrieve_stripe_session')
    def test_payment_status_stripe(self, mock_retrieve):
        mock_retrieve.return_value = {
            'id': 'cs_test_123',
            'status': 'complete',
            'payment_status': 'paid',
        }
        payment = Payment.objects.create(
            user=self.user,
            paid_course=self.course,
            amount=15000.00,
            payment_method=Payment.PAYMENT_TRANSFER,
            session_id='cs_test_123'
        )

        url = reverse('users:payment-status', args=(payment.pk,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['payment_status'], 'paid')

    def test_swagger_docs_available(self):
        response = self.client.get(reverse('swagger-ui'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)