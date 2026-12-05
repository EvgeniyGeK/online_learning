# Online Learning Platform (LMS)

Backend-сервис для образовательной онлайн-платформы, реализованный на **Django** и **Django REST Framework**.

Проект разрабатывается поэтапно в рамках серии домашних заданий по созданию полноценного REST API для LMS-системы (управление курсами и уроками, аутентификация, права доступа, валидация, пагинация, интеграция платёжных систем, асинхронные задачи и деплой).

---

## Стек технологий

* **Python 3.13**
* **Django 6.x**
* **Django REST Framework (DRF)**
* **django-filter** (фильтрация и сортировка данных)
* **PostgreSQL** (`psycopg2-binary`)
* **Poetry** (управление зависимостями)
* **Pillow** (работа с изображениями)
* **python-dotenv** (переменные окружения)

---

## Текущий функционал (Этап 1: ViewSets и Generics)

* **Приложение `users`**:
  * Кастомная модель пользователя `User` на базе `AbstractUser` с авторизацией по `email` (без поля `username`).
  * Дополнительные поля профиля: телефон (`phone`), город (`city`), аватар (`avatar`).
  * Кастомный менеджер `UserManager` для корректного создания пользователей и суперпользователей.
  * Эндпоинт редактирования профиля пользователя (`UpdateAPIView`).
* **Приложение `materials`**:
  * Модели `Course` (Курс) и `Lesson` (Урок), связанные отношением `ForeignKey`.
  * Полный CRUD для курсов на базе `ModelViewSet`.
  * Полный CRUD для уроков на базе `Generic`-контроллеров (`CreateAPIView`, `ListAPIView`, `RetrieveAPIView`, `UpdateAPIView`, `DestroyAPIView`).
* **Тестирование**:
  * Unit-тесты (`APITestCase`) для проверки CRUD-операций курсов, уроков и обновления профиля пользователя.

### Этап 2: Сериализаторы и фильтрация
* **Расширенный сериализатор курса (`CourseSerializer`)**:
  * Подсчёт количества уроков в курсе через `SerializerMethodField` (`lessons_count`).
  * Вывод списка всех уроков курса через вложенный `LessonSerializer` (`lessons`).
* **Модель платежей (`Payment`) и фильтрация**:
  * Модель `Payment` с привязкой к пользователю (`user`), оплаченному курсу (`paid_course`) или уроку (`paid_lesson`), суммой (`amount`), датой оплаты (`payment_date`) и способом оплаты (`cash` / `transfer`).
  * Кастомная management-команда `fill_payments` и фикстура `users/fixtures/payments.json` для наполнения базы тестовыми платежами.
  * Эндпоинт списка платежей (`PaymentListAPIView`) с сортировкой по дате оплаты (`OrderingFilter`) и фильтрацией по курсу, уроку и способу оплаты (`DjangoFilterBackend`).
* **История платежей в профиле**:
  * Просмотр профиля пользователя (`UserRetrieveAPIView`) с выводом полной истории его платежей и вложенными данными об оплаченных курсах и уроках (`PaymentDetailSerializer`).
* **Тестирование**:
  * Unit-тесты (`APITestCase`) для проверки CRUD курсов и уроков, счётчика и списка уроков, прав доступа к профилю, истории платежей, фильтрации и сортировки.

## Установка и локальный запуск

1. **Клонируйте репозиторий и перейдите в директорию проекта:**
   ```bash
   git clone https://github.com
   cd online_learning
   ```

2. **Установите зависимости через Poetry:**
   ```bash
   poetry install
   poetry shell
   ```

3. **Создайте файл `.env` в корне проекта** (по образцу `.env.sample`) и заполните параметры подключения к PostgreSQL:
   ```env
   SECRET_KEY=ваш_секретный_ключ
   DEBUG=True

   DB_NAME=online_learning
   DB_USER=postgres
   DB_PASSWORD=ваш_пароль
   DB_HOST=localhost
   DB_PORT=5432
   ```

4. **Примените миграции и создайте суперпользователя:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py createsuperuser
   ```

5. **Запустите сервер разработки:**
   ```bash
   python manage.py runserver
   ```

---

## Основные эндпоинты API

### Курсы (`ViewSet`)
* `GET /courses/` — получить список курсов
* `POST /courses/` — создать новый курс
* `GET /courses/<id>/` — получить детальную информацию о курсе
* `PUT / PATCH /courses/<id>/` — обновить курс
* `DELETE /courses/<id>/` — удалить курс

### Уроки (`Generics`)
* `GET /lessons/` — получить список уроков
* `POST /lessons/create/` — создать новый урок
* `GET /lessons/<id>/` — получить детальную информацию об уроке
* `PUT / PATCH /lessons/<id>/update/` — обновить урок
* `DELETE /lessons/<id>/delete/` — удалить урок

### Пользователи и платежи
* `GET /users/<id>/` — просмотр профиля пользователя с историей платежей
* `PATCH /users/update/<id>/` — редактирование своего профиля (требуется авторизация)
* `GET /users/payments/` — список платежей с поддержкой параметров:
  * `?ordering=payment_date` или `?ordering=-payment_date` — сортировка по дате оплаты
  * `?paid_course=<id>` — фильтрация по ID курса
  * `?paid_lesson=<id>` — фильтрация по ID урока
  * `?payment_method=cash` или `?payment_method=transfer` — фильтрация по способу оплаты
---

## Запуск тестов

Для проверки работоспособности API выполните команду:
```bash
python manage.py test