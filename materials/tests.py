from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from materials.models import Course, Lesson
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
            description='Изучаем права доступа',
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

    def test_course_create_moder_forbidden(self):
        self.client.force_authenticate(user=self.moder)
        url = reverse('materials:courses-list')
        response = self.client.post(url, {'title': 'Курс модератора'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_course_list_visibility(self):
        # Владелец видит свой курс
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:courses-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 1)

        # Другой обычный пользователь чужой курс не видит
        self.client.force_authenticate(user=self.other_user)
        response_other = self.client.get(url)
        self.assertEqual(len(response_other.json()), 0)

        # Модератор видит все курсы
        self.client.force_authenticate(user=self.moder)
        response_moder = self.client.get(url)
        self.assertEqual(len(response_moder.json()), 1)

    def test_course_retrieve(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:courses-detail', args=(self.course.pk,))
        response = self.client.get(url)
        data = response.json()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(data['lessons_count'], 1)
        self.assertEqual(len(data['lessons']), 1)

    def test_course_update_permissions(self):
        url = reverse('materials:courses-detail', args=(self.course.pk,))

        # Владелец может редактировать
        self.client.force_authenticate(user=self.user)
        response = self.client.patch(url, {'title': 'Python PRO'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Модератор может редактировать чужой курс
        self.client.force_authenticate(user=self.moder)
        response_moder = self.client.patch(url, {'title': 'Python PRO (отредактировано модератором)'})
        self.assertEqual(response_moder.status_code, status.HTTP_200_OK)

        # Другой пользователь не имеет доступа
        self.client.force_authenticate(user=self.other_user)
        response_other = self.client.patch(url, {'title': 'Взлом'})
        self.assertEqual(response_other.status_code, status.HTTP_404_NOT_FOUND)

    def test_course_delete_permissions(self):
        url = reverse('materials:courses-detail', args=(self.course.pk,))

        # Модератор не может удалять
        self.client.force_authenticate(user=self.moder)
        response_moder = self.client.delete(url)
        self.assertEqual(response_moder.status_code, status.HTTP_403_FORBIDDEN)

        # Владелец может удалить свой курс
        self.client.force_authenticate(user=self.user)
        response_owner = self.client.delete(url)
        self.assertEqual(response_owner.status_code, status.HTTP_204_NO_CONTENT)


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
            course=self.course,
            owner=self.user
        )

    def test_lesson_create_permissions(self):
        url = reverse('materials:lesson-create')
        data = {'title': 'Урок 2', 'course': self.course.pk}

        # Модератор не может создавать урок
        self.client.force_authenticate(user=self.moder)
        self.assertEqual(self.client.post(url, data).status_code, status.HTTP_403_FORBIDDEN)

        # Владелец создаёт урок и автоматически привязывается как owner
        self.client.force_authenticate(user=self.user)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()['owner'], self.user.pk)

    def test_lesson_list_and_retrieve(self):
        # Другой пользователь не видит чужие уроки
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(len(self.client.get(reverse('materials:lesson-list')).json()), 0)

        # Модератор видит все уроки
        self.client.force_authenticate(user=self.moder)
        self.assertEqual(len(self.client.get(reverse('materials:lesson-list')).json()), 1)

        # Владелец получает свой урок
        self.client.force_authenticate(user=self.user)
        url = reverse('materials:lesson-get', args=(self.lesson.pk,))
        self.assertEqual(self.client.get(url).status_code, status.HTTP_200_OK)

    def test_lesson_update_and_delete(self):
        update_url = reverse('materials:lesson-update', args=(self.lesson.pk,))
        delete_url = reverse('materials:lesson-delete', args=(self.lesson.pk,))

        # Модератор может обновить, но не может удалить
        self.client.force_authenticate(user=self.moder)
        self.assertEqual(self.client.patch(update_url, {'title': 'Правка модератора'}).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(delete_url).status_code, status.HTTP_403_FORBIDDEN)

        # Чужой пользователь не может обновить
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.patch(update_url, {'title': 'Чужая правка'}).status_code, status.HTTP_403_FORBIDDEN)

        # Владелец может удалить
        self.client.force_authenticate(user=self.user)
        self.assertEqual(self.client.delete(delete_url).status_code, status.HTTP_204_NO_CONTENT)
