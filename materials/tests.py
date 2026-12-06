from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from materials.models import Course, Lesson


class CourseTestCase(APITestCase):

    def setUp(self):
        self.course = Course.objects.create(
            title='Python-разработчик',
            description='Базовый курс по Python и Django'
        )
        self.lesson = Lesson.objects.create(
            title='Урок 1. Введение в DRF',
            description='Изучаем ViewSets и Generics',
            course=self.course
        )

    def test_course_create(self):
        url = reverse('materials:courses-list')
        data = {
            'title': 'Frontend-разработчик',
            'description': 'Курс по HTML, CSS и JS'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Course.objects.count(), 2)

    def test_course_list(self):
        url = reverse('materials:courses-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 1)

    def test_course_retrieve(self):
        url = reverse('materials:courses-detail', args=(self.course.pk,))
        response = self.client.get(url)
        data = response.json()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(data['title'], self.course.title)
        self.assertEqual(data['lessons_count'], 1)
        self.assertEqual(len(data['lessons']), 1)
        self.assertEqual(data['lessons'][0]['title'], self.lesson.title)

    def test_course_update(self):
        url = reverse('materials:courses-detail', args=(self.course.pk,))
        data = {'title': 'Python-разработчик PRO'}
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, 'Python-разработчик PRO')

    def test_course_delete(self):
        url = reverse('materials:courses-detail', args=(self.course.pk,))
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Course.objects.count(), 0)


class LessonTestCase(APITestCase):

    def setUp(self):
        self.course = Course.objects.create(
            title='Python-разработчик',
            description='Базовый курс'
        )
        self.lesson = Lesson.objects.create(
            title='Урок 1. Введение в DRF',
            description='Изучаем ViewSets и Generics',
            video_url='https://youtube.com',
            course=self.course
        )

    def test_lesson_create(self):
        url = reverse('materials:lesson-create')
        data = {
            'title': 'Урок 2. Сериализаторы',
            'description': 'Работа с ModelSerializer',
            'course': self.course.pk
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Lesson.objects.count(), 2)

    def test_lesson_list(self):
        url = reverse('materials:lesson-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()), 1)

    def test_lesson_retrieve(self):
        url = reverse('materials:lesson-get', args=(self.lesson.pk,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['title'], self.lesson.title)

    def test_lesson_update(self):
        url = reverse('materials:lesson-update', args=(self.lesson.pk,))
        data = {'title': 'Обновлённый урок 1'}
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Обновлённый урок 1')

    def test_lesson_delete(self):
        url = reverse('materials:lesson-delete', args=(self.lesson.pk,))
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Lesson.objects.count(), 0)
