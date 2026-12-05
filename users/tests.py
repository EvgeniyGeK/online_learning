from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from users.models import User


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
