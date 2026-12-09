from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.core import mail
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from materials.models import Course, Lesson, Subscription
from materials.tasks import send_course_update_email
from users.models import User


class CourseTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(email='owner@sky.pro', password='testpassword123')
        self.other_user = User.objects.create_user(email='other@sky.pro', password='testpassword123')
        self.moder = User.objects.create_user(email='moder@sky.pro', password='testpassword123')

        moder_group, _ = Group.objects.get_or_create(name='moderators')
        self.moder.groups.add(moder_group)

        self.course = Course.objects.create(
            title='Python-разработчик',
            description='Базовый курс по Python и Django',
            owner=self.user
        )
        self.lesson = Lesson.objects.create(
            title='Урок 1. Введение в DRF',
            description='Изучаем валидаторы и пагинацию',
            course=self.course,
            owner=self.user
        )

    def test_course_unauthorized(self):
        url = reverse('materials:courses-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_course_create_owner(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:courses-list')
        data = {'title': 'Frontend-разработчик', 'description': 'Курс по HTML, CSS и JS'}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()['owner'], self.user.pk)

    def test_course_create_invalid_link_validation(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:courses-list')
        data = {
            'title': 'Курс со сторонней ссылкой',
            'description': 'Подробности на https://example.com'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('description', response.json())

    def test_course_create_moder_forbidden(self):
        self.client.force_authenticate(user=self.moder)
        url = reverse('materials:courses-list')
        response = self.client.post(url, {'title': 'Курс модератора'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_course_list_pagination_and_visibility(self):
        url = reverse('materials:courses-list')

        # Владелец видит свой курс в пагинированном ответе (results)
        self.client.force_authenticate(user=self.user)
        response = self.client.get(url)
        data = response.json()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(data['count'], 1)
        self.assertEqual(len(data['results']), 1)

        # Другой обычный пользователь чужой курс не видит
        self.client.force_authenticate(user=self.other_user)
        response_other = self.client.get(url).json()
        self.assertEqual(response_other['count'], 0)
        self.assertEqual(len(response_other['results']), 0)

        # Модератор видит все курсы
        self.client.force_authenticate(user=self.moder)
        response_moder = self.client.get(url).json()
        self.assertEqual(response_moder['count'], 1)
        self.assertEqual(len(response_moder['results']), 1)

    def test_course_retrieve_and_subscription_flag(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:courses-detail', args=(self.course.pk,))

        # До оформления подписки is_subscribed == False
        response = self.client.get(url)
        data = response.json()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(data['lessons_count'], 1)
        self.assertEqual(len(data['lessons']), 1)
        self.assertFalse(data['is_subscribed'])

        # После оформления подписки is_subscribed == True
        Subscription.objects.create(user=self.user, course=self.course)
        response_sub = self.client.get(url).json()
        self.assertTrue(response_sub['is_subscribed'])

    def test_course_update_permissions(self):
        url = reverse('materials:courses-detail', args=(self.course.pk,))

        # Владелец может редактировать
        self.client.force_authenticate(user=self.user)
        response = self.client.patch(url, {'title': 'Python PRO'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Модератор может редактировать чужой курс
        self.client.force_authenticate(user=self.moder)
        response_moder = self.client.patch(url, {'title': 'Python PRO (правка модератора)'})
        self.assertEqual(response_moder.status_code, status.HTTP_200_OK)

        # Другой пользователь не имеет доступа
        self.client.force_authenticate(user=self.other_user)
        response_other = self.client.patch(url, {'title': 'Взлом'})
        self.assertEqual(response_other.status_code, status.HTTP_404_NOT_FOUND)

    def test_course_delete_permissions(self):
        url = reverse('materials:courses-detail', args=(self.course.pk,))

        # Модератор не может удалять
        self.client.force_authenticate(user=self.moder)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_403_FORBIDDEN)

        # Владелец может удалить свой курс
        self.client.force_authenticate(user=self.user)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT)

    @patch('materials.views.send_course_update_email.delay')
    def test_course_update_triggers_email_task(self, mock_delay):
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:courses-detail', args=(self.course.pk,))
        response = self.client.patch(url, {'title': 'Курс с рассылкой'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        mock_delay.assert_called_once_with(self.course.pk)

    def test_send_course_update_email_task_execution(self):
        Subscription.objects.create(user=self.user, course=self.course)
        send_course_update_email(self.course.pk)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.course.title, mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].to, [self.user.email])


class LessonTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(email='owner@sky.pro', password='testpassword123')
        self.other_user = User.objects.create_user(email='other@sky.pro', password='testpassword123')
        self.moder = User.objects.create_user(email='moder@sky.pro', password='testpassword123')

        moder_group, _ = Group.objects.get_or_create(name='moderators')
        self.moder.groups.add(moder_group)

        self.course = Course.objects.create(title='Python-разработчик', owner=self.user)
        self.lesson = Lesson.objects.create(
            title='Урок 1. Введение',
            video_url='https://youtube.com',
            course=self.course,
            owner=self.user
        )

    def test_lesson_create_valid_and_invalid_urls(self):
        url = reverse('materials:lesson-create')
        self.client.force_authenticate(user=self.user)

        # Успешное создание со ссылкой на youtube.com
        valid_data = {
            'title': 'Урок 2. Валидный',
            'video_url': 'https://youtube.com',
            'course': self.course.pk
        }
        response = self.client.post(url, valid_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()['owner'], self.user.pk)

        # Ошибка при попытке указать сторонний видеохостинг или сайт в video_url
        invalid_video_data = {
            'title': 'Урок 3. Стороннее видео',
            'video_url': 'https://rutube.ru',
            'course': self.course.pk
        }
        response_invalid_video = self.client.post(url, invalid_video_data)
        self.assertEqual(response_invalid_video.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('video_url', response_invalid_video.json())

        # Ошибка при попытке вставить стороннюю ссылку в описание урока
        invalid_desc_data = {
            'title': 'Урок 4. Ссылка в тексте',
            'description': 'Читайте статью на https://habr.com',
            'course': self.course.pk
        }
        response_invalid_desc = self.client.post(url, invalid_desc_data)
        self.assertEqual(response_invalid_desc.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('description', response_invalid_desc.json())

    def test_lesson_create_moder_forbidden(self):
        url = reverse('materials:lesson-create')
        self.client.force_authenticate(user=self.moder)
        data = {'title': 'Урок модератора', 'course': self.course.pk}
        self.assertEqual(self.client.post(url, data).status_code, status.HTTP_403_FORBIDDEN)

    def test_lesson_list_pagination_and_retrieve(self):
        list_url = reverse('materials:lesson-list')

        # Другой пользователь не видит чужие уроки
        self.client.force_authenticate(user=self.other_user)
        other_data = self.client.get(list_url).json()
        self.assertEqual(other_data['count'], 0)
        self.assertEqual(len(other_data['results']), 0)

        # Модератор видит все уроки с пагинацией
        self.client.force_authenticate(user=self.moder)
        moder_data = self.client.get(list_url).json()
        self.assertEqual(moder_data['count'], 1)
        self.assertEqual(len(moder_data['results']), 1)

        # Владелец получает детальный урок
        self.client.force_authenticate(user=self.user)
        detail_url = reverse('materials:lesson-get', args=(self.lesson.pk,))
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['title'], self.lesson.title)

    def test_lesson_update_and_delete(self):
        update_url = reverse('materials:lesson-update', args=(self.lesson.pk,))
        delete_url = reverse('materials:lesson-delete', args=(self.lesson.pk,))

        # Модератор может обновить, но не может удалить
        self.client.force_authenticate(user=self.moder)
        self.assertEqual(self.client.patch(update_url, {'title': 'Правка модератора'}).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(delete_url).status_code, status.HTTP_403_FORBIDDEN)

        # Чужой пользователь не может обновить или удалить
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.patch(update_url, {'title': 'Чужая правка'}).status_code,
                         status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(delete_url).status_code, status.HTTP_403_FORBIDDEN)
        # Владелец может обновить и удалить
        self.client.force_authenticate(user=self.user)
        self.assertEqual(self.client.patch(update_url, {'title': 'Правка владельца'}).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(delete_url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Lesson.objects.count(), 0)

    @patch('materials.views.send_course_update_email.delay')
    def test_lesson_update_4_hours_check(self, mock_delay):
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:lesson-update', args=(self.lesson.pk,))

        # 1. Курс только что создан (< 4 часов) — рассылка НЕ вызывается
        self.client.patch(url, {'title': 'Свежее обновление урока'})
        mock_delay.assert_not_called()

        # 2. Сдвигаем updated_at курса на 5 часов назад (> 4 часов) — рассылка вызывается
        Course.objects.filter(pk=self.course.pk).update(updated_at=timezone.now() - timedelta(hours=5))
        self.client.patch(url, {'title': 'Обновление урока спустя 5 часов'})
        mock_delay.assert_called_once_with(self.course.pk)

class SubscriptionTestCase(APITestCase):
    def setUp(self):

        self.user = User.objects.create_user(email='student@sky.pro', password='testpassword123')
        self.course = Course.objects.create(title='Курс по Django', owner=self.user)
        self.url = reverse('materials:course-subscribe')

    def test_subscription_unauthorized(self):
        response = self.client.post(self.url, {'course_id': self.course.pk})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_subscription_toggle_add_and_remove(self):
        self.client.force_authenticate(user=self.user)

        # 1. Первое обращение — подписка добавляется
        response_add = self.client.post(self.url, {'course_id': self.course.pk})
        self.assertEqual(response_add.status_code, status.HTTP_200_OK)
        self.assertEqual(response_add.json()['message'], 'подписка добавлена')
        self.assertTrue(Subscription.objects.filter(user=self.user, course=self.course).exists())
        # 2. Повторное обращение — подписка удаляется
        response_remove = self.client.post(self.url, {'course_id': self.course.pk})
        self.assertEqual(response_remove.status_code, status.HTTP_200_OK)
        self.assertEqual(response_remove.json()['message'], 'подписка удалена')
        self.assertFalse(Subscription.objects.filter(user=self.user, course=self.course).exists())

    def test_subscription_nonexistent_course(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(self.url, {'course_id': 9999})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


