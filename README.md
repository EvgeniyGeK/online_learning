# Online Learning Platform (LMS)

Backend-сервис для образовательной онлайн-платформы, реализованный на **Django** и **Django REST Framework**.

Проект разрабатывается поэтапно в рамках серии домашних заданий по созданию полноценного REST API для LMS-системы (управление курсами и уроками, учёт платежей, JWT-аутентификация, разграничение прав доступа, валидация, подписка на обновления, пагинация, автодокументация API, интеграция платёжной системы Stripe и асинхронные задачи).

---

## Стек технологий

* **Python 3.13**
* **Django 6.x**
* **Django REST Framework (DRF)**
* **djangorestframework-simplejwt** (JWT-аутентификация)
* **django-filter** (фильтрация и сортировка данных)
* **drf-spectacular** (OpenAPI 3.0, Swagger UI и ReDoc)
* **Stripe API** (`stripe` — онлайн-оплата курсов и проверка статуса сессий)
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

### Этап 4: Валидаторы, подписка на курсы, пагинация и тестирование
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
  * Для кастомных `APIView` добавлено ручное описание схем запросов и ответов с помощью декоратора `@extend_schema`.
* **Интеграция платёжной системы Stripe (`users/services.py`)**:
  * Модель `Payment` расширена полями `session_id`, `payment_link` и `payment_status`.
  * Вынесены сервисные функции взаимодействия со Stripe API: создание продукта (`create_stripe_product`), создание цены в копейках (`create_stripe_price`), создание платёжной сессии (`create_stripe_session`) и получение статуса сессии (`retrieve_stripe_session`).
  * Реализован эндпоинт создания платежа и получения ссылки на оплату (`POST /users/payments/create/`), а также эндпоинт проверки статуса оплаты в Stripe (`GET /users/payments/<id>/status/`).
  * Написаны unit-тесты с мокированием запросов к Stripe (`unittest.mock.patch`).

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

3. **Создайте файл `.env` в корне проекта** по образцу `.env.sample` и заполните параметры подключения к PostgreSQL и тестовый ключ Stripe:
   ```env
   SECRET_KEY=ваш_секретный_ключ
   DEBUG=True

   DB_NAME=online_learning
   DB_USER=postgres
   DB_PASSWORD=ваш_пароль
   DB_HOST=localhost
   DB_PORT=5432

   STRIPE_API_KEY=sk_test_ваш_тестовый_ключ_stripe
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

5. **Запустите сервер разработки:**
   ```bash
   python manage.py runserver
   ```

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
* `PUT / PATCH /courses/<id>/` — обновить курс (владелец или модератор)
* `DELETE /courses/<id>/` — удалить курс (только владелец)
* `POST /courses/subscribe/` — установка или удаление подписки на курс (в теле запроса передаётся `{"course_id": <id>}`)

### Уроки (`Generics`, требуется JWT-токен)
* `GET /lessons/` — список уроков с пагинацией (владелец видит свои, модератор — все)
* `POST /lessons/create/` — создать новый урок (запрещено для модераторов, проверка ссылок на `youtube.com`)
* `GET /lessons/<id>/` — детальная информация об уроке
* `PUT / PATCH /lessons/<id>/update/` — обновить урок (владелец или модератор)
* `DELETE /lessons/<id>/delete/` — удалить урок (только владелец)

### Платежи и оплата через Stripe (требуется JWT-токен)
* `GET /users/payments/` — список платежей с поддержкой сортировки (`?ordering=payment_date` / `-payment_date`) и фильтрации (`?paid_course=<id>`, `?paid_lesson=<id>`, `?payment_method=cash|transfer`)
* `POST /users/payments/create/` — создание платежа и генерация платёжной сессии Stripe (возвращает `session_id` и `payment_link`)
* `GET /users/payments/<id>/status/` — проверка актуального статуса оплаты платежа в Stripe

---

## Запуск тестов и проверка покрытия

Для запуска автотестов (при запуске тестов автоматически используется локальная БД SQLite):
```bash
python manage.py test
```

Для оценки покрытия кода тестами с помощью `coverage`:
```bash
coverage run --source='materials,users' --omit='*/migrations/*,*/tests.py' manage.py test
coverage report -m
```
