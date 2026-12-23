# Online Learning Platform (LMS)

Backend-сервис для образовательной онлайн-платформы, реализованный на **Django** и **Django REST Framework**.

Проект реализует полный цикл REST API для LMS-системы: управление курсами и уроками, учёт платежей, JWT-аутентификацию, ролевую модель прав доступа, валидацию данных, подписку на обновления, пагинацию, автодокументацию OpenAPI, интеграцию платёжной системы Stripe и фоновые/периодические задачи на базе Celery и Redis.

---

## Стек технологий

* **Python 3.13**
* **Django 6.x**
* **Django REST Framework (DRF)**
* **djangorestframework-simplejwt** (JWT-аутентификация)
* **django-filter** (фильтрация и сортировка данных)
* **drf-spectacular** (OpenAPI 3.0, Swagger UI и ReDoc)
* **Stripe API** (`stripe` — онлайн-оплата курсов и проверка статуса сессий)
* **Celery & Redis** (`celery`, `redis`, `django-celery-beat` — асинхронная рассылка писем и периодические задачи)
* **PostgreSQL** (`psycopg2-binary`)
* **Poetry** (управление зависимостями)
* **coverage** (оценка покрытия кода тестами)
* **Pillow** (работа с изображениями)
* **python-dotenv** (переменные окружения)

---

## Реализованный функционал

### Этап 1: ViewSets и Generics
* **Приложение `users`**:
  * Кастомная модель пользователя `User` на базе `AbstractUser` с авторизацией по `email` (без поля `username`).
  * Дополнительные поля профиля: телефон (`phone`), город (`city`), аватар (`avatar`).
  * Кастомный менеджер `UserManager` для создания пользователей и суперпользователей.
* **Приложение `materials`**:
  * Модели `Course` (Курс) и `Lesson` (Урок), связанные отношением `ForeignKey`.
  * Полный CRUD для курсов на базе `ModelViewSet` и для уроков на базе `Generic`-контроллеров.

### Этап 2: Сериализаторы и фильтрация
* **Расширенный сериализатор курса (`CourseSerializer`)**:
  * Подсчёт количества уроков в курсе через `SerializerMethodField` (`lessons_count`).
  * Вывод списка всех уроков курса через вложенный `LessonSerializer` (`lessons`).
* **Модель платежей (`Payment`) и фильтрация**:
  * Модель `Payment` с привязкой к пользователю (`user`), оплаченному курсу (`paid_course`) или уроку (`paid_lesson`), суммой (`amount`), датой оплаты (`payment_date`) и способом оплаты (`cash` / `transfer`).
  * Кастомная management-команда `fill_payments` и самодостаточная фикстура `users/fixtures/payments.json` для наполнения базы тестовыми данными.
  * Эндпоинт списка платежей (`PaymentListAPIView`) с сортировкой по дате оплаты (`OrderingFilter`) и фильтрацией по курсу, уроку и способу оплаты (`DjangoFilterBackend`).
* **История платежей в профиле**:
  * Вывод полной истории платежей с вложенными данными об оплаченных курсах и уроках (`PaymentDetailSerializer`) при просмотре собственного профиля.

### Этап 3: Права доступа и JWT-авторизация
* **JWT-аутентификация и CRUD пользователей**:
  * Глобальная аутентификация по JWT-токенам (`JWTAuthentication`) и закрытие всех эндпоинтов по умолчанию (`IsAuthenticated`).
  * Открытые эндпоинты для регистрации (`POST /users/register/`), получения пары `access`/`refresh` токенов (`POST /users/login/`) и обновления токена (`POST /users/token/refresh/`).
  * Полный CRUD для пользователей (`List`, `Retrieve`, `Update`, `Destroy`) с ограничением редактирования и удаления только своего аккаунта (`IsCurrentUser`) и скрытием приватных полей при просмотре чужого профиля (`UserPublicSerializer`).
* **Роли и права доступа к курсам и урокам**:
  * В модели `Course` и `Lesson` добавлено поле владельца (`owner`), автоматически заполняемое при создании объекта (`perform_create`).
  * Создана группа модераторов `moderators` и выгружена фикстура `users/fixtures/groups.json`.
  * Реализованы кастомные permission-классы `IsModer` и `IsOwner`.

### Этап 4: Валидаторы, подписка на курсы и пагинация
* **Валидация внешних ссылок (`materials/validators.py`)**:
  * Реализованы валидатор поля `validate_youtube_url` и класс-валидатор `NoExternalLinksValidator`, запрещающие сохранение ссылок на сторонние ресурсы (допускается только `youtube.com`).
* **Подписка на обновления курса (`Subscription`)**:
  * Создана модель `Subscription` с уникальной связью `(user, course)`.
  * Реализован эндпоинт `POST /courses/subscribe/` (`SubscriptionAPIView`) для переключения статуса подписки и вычисляемое поле `is_subscribed` в `CourseSerializer`.
* **Пагинация (`materials/paginators.py`)**:
  * Реализован класс `MaterialsPagination` (`PageNumberPagination` с параметрами `page_size`, `page_size_query_param`, `max_page_size`) для курсов и уроков.

### Этап 5: Документация API и интеграция оплаты через Stripe
* **Автогенерация документации (`drf-spectacular`)**:
  * Подключена генерация схемы OpenAPI 3.0 и интерактивные интерфейсы **Swagger UI** (`/api/docs/`) и **ReDoc** (`/api/redoc/`).
* **Интеграция платёжной системы Stripe (`users/services.py`)**:
  * Модель `Payment` расширена полями `session_id`, `payment_link` и `payment_status`.
  * Вынесены сервисные функции взаимодействия со Stripe API: создание продукта (`create_stripe_product`), создание цены в копейках (`create_stripe_price`), создание платёжной сессии (`create_stripe_session`) и получение статуса сессии (`retrieve_stripe_session`).
  * Реализован эндпоинт создания платежа и получения ссылки на оплату (`POST /users/payments/create/`), а также эндпоинт проверки статуса оплаты в Stripe (`GET /users/payments/<id>/status/`).

### Этап 6: Асинхронные и периодические задачи (Celery и Redis)
* **Настройка Celery и Celery Beat (`config/celery.py`, `config/settings.py`)**:
  * Создан и настроен инстанс приложения Celery с подключением брокера и бэкенда результатов Redis через переменные окружения `.env`.
  * Настроен планировщик периодических задач `django-celery-beat` с единым часовым поясом (`TIME_ZONE` и `CELERY_TIMEZONE`).
* **Асинхронная рассылка уведомлений (`materials/tasks.py`)**:
  * Реализована задача `send_course_update_email`, отправляющая письма подписчикам курса при его обновлении.
  * При обновлении отдельного урока добавлена проверка времени последнего обновления курса (`updated_at`): уведомление отправляется только в том случае, если курс не обновлялся более 4 часов.
* **Периодическая блокировка неактивных пользователей (`users/tasks.py`)**:
  * Реализована периодическая задача `block_inactive_users`, ежедневно проверяющая поле `last_login` и блокирующая пользователей (`is_active=False` батчевым обновлением), не заходивших на платформу более 30 дней.

---

## Установка и локальный запуск

1. **Клонируйте репозиторий и перейдите в директорию проекта:**
   ```bash
   git clone https://github.com
   cd online_learning
   ```

2. **Установите зависимости через Poetry (или pip):**
   ```bash
   poetry install
   poetry shell
   ```
   *(Альтернативно для развёртывания: `pip install -r requirements.txt`)*

3. **Создайте файл `.env` в корне проекта** по образцу `.env.sample` и заполните переменные окружения:
   ```env
   SECRET_KEY=ваш_секретный_ключ
   DEBUG=True

   DB_NAME=online_learning
   DB_USER=postgres
   DB_PASSWORD=ваш_пароль
   DB_HOST=localhost
   DB_PORT=5432

   STRIPE_API_KEY=sk_test_ваш_тестовый_ключ_stripe

   CELERY_BROKER_URL=redis://localhost:6379/0
   CELERY_RESULT_BACKEND=redis://localhost:6379/0

   EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
   EMAIL_HOST=smtp.yandex.ru
   EMAIL_PORT=465
   EMAIL_USE_SSL=True
   EMAIL_HOST_USER=
   EMAIL_HOST_PASSWORD=
   ```

4. **Примените миграции и заполните базу тестовыми данными** (строго в указанном порядке):
   ```bash
   python manage.py migrate
   ```
   * **Загрузите фикстуру группы модераторов:**
     ```bash
     python manage.py loaddata users/fixtures/groups.json
     ```
   * **Заполните таблицу платежей** (выберите один из двух способов):
     * **Вариант А (через кастомную команду — подходит для любой базы):**
       ```bash
       python manage.py fill_payments
       ```
     * **Вариант Б (через фикстуру — рассчитана на чистую базу сразу после `migrate`):**
       ```bash
       python manage.py loaddata users/fixtures/payments.json
       ```
   *(При необходимости создайте администратора: `python manage.py createsuperuser`)*

5. **Запустите Redis, сервер Django, воркер Celery и планировщик Celery Beat:**
   * **Сервер разработки Django:**
     ```bash
     python manage.py runserver
     ```
   * **Воркер Celery** (для Windows добавляется флаг `--pool=solo`):
     ```bash
     celery -A config worker -l info --pool=solo
     ```
   * **Планировщик периодических задач Celery Beat:**
     ```bash
     celery -A config beat -l info -S django
     ```

---
## Запуск проекта в Docker (Docker Compose)

1. **Клонируйте репозиторий и создайте файл `.env`** на основе `.env.sample`:
   ```bash
   git clone https://github.com
   cd online_learning
   cp .env.sample .env
   
---
## Основные эндпоинты API

### Документация API
* `GET /api/schema/` — скачать схему OpenAPI в формате YAML/JSON
* `GET /api/docs/` — интерактивная документация **Swagger UI**
* `GET /api/redoc/` — документация **ReDoc**

### Аутентификация и пользователи
* `POST /users/register/` — регистрация нового пользователя (доступно без токена)
* `POST /users/login/` — получение пары JWT-токенов (`access` и `refresh`)
* `POST /users/token/refresh/` — обновление `access`-токена по `refresh`-токену
* `GET /users/` — список пользователей (требуется JWT-токен)
* `GET /users/<id>/` — просмотр профиля (полный с историей платежей для владельца, сокращённый для других пользователей)
* `PUT / PATCH /users/update/<id>/` — редактирование своего профиля
* `DELETE /users/delete/<id>/` — удаление своего профиля

### Курсы и подписки (`ViewSet`, требуется JWT-токен)
* `GET /courses/` — список курсов с пагинацией (владелец видит свои, модератор — все)
* `POST /courses/` — создать новый курс (запрещено для модераторов, проверка ссылок на `youtube.com`)
* `GET /courses/<id>/` — детальная информация о курсе (включая `lessons_count`, `lessons` и признак подписки `is_subscribed`)
* `PUT / PATCH /courses/<id>/` — обновить курс (владелец или модератор; запускает фоновую рассылку писем подписчикам)
* `DELETE /courses/<id>/` — удалить курс (только владелец)
