# Система управления библиотекой

Django приложение для управления библиотекой с использованием PostgreSQL и SQL файла `bd.sql` как единственного источника истины для структуры базы данных.

> **⚠️ ВАЖНО:** Перед загрузкой `bd.sql` обязательно выполните `python manage.py migrate` для создания системных таблиц Django!  
> См. `SETUP_INSTRUCTIONS.md` для подробной инструкции.

## Быстрый старт

### 1. Установка зависимостей

```bash
# Windows (PowerShell/CMD)
python -m pip install -r requirements.txt
# или если python не работает:
py -m pip install -r requirements.txt

# Linux/Mac
pip install -r requirements.txt
# или
python3 -m pip install -r requirements.txt
```

**Примечание:** Если `pip` не найден, используйте `python -m pip` или `py -m pip` (Windows). Подробнее см. `QUICK_START.md`

### 2. Настройка базы данных PostgreSQL

**Установите PostgreSQL** (если еще не установлен):
- Windows: [postgresql.org/download/windows/](https://www.postgresql.org/download/windows/)
- При установке запомните пароль для пользователя `postgres`

**Создайте базу данных:**

**Вариант 1: Через командную строку (если psql в PATH)**
```bash
psql -U postgres -c "CREATE DATABASE library_db;"
```

**Вариант 2: Через скрипт (Windows, автоматический поиск PostgreSQL)**
```powershell
.\setup_database.bat
```
Скрипт автоматически найдет PostgreSQL и настроит базу данных.

**Вариант 3: Через полный путь (Windows, если знаете путь)**
```powershell
# Замените 15 на вашу версию PostgreSQL
& "C:\Program Files\PostgreSQL\15\bin\psql.exe" -U postgres -c "CREATE DATABASE library_db;"
```

**Вариант 4: Через pgAdmin (рекомендуется, если psql не работает)**
1. Откройте pgAdmin (найдите в меню Пуск)
2. Подключитесь к серверу PostgreSQL (введите пароль, который указали при установке)
3. Правой кнопкой на "Databases" → "Create" → "Database"
4. Имя: `library_db` → "Save"
5. Подробная инструкция: см. `setup_database_pgadmin.md`

**Настройте `library_system/settings.py`:**
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'library_db',
        'USER': 'postgres',
        'PASSWORD': 'ваш_пароль',  # ← Измените на ваш пароль
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### 3. Создайте системные таблицы Django (ОБЯЗАТЕЛЬНО!)

**ВАЖНО:** Сначала нужно создать системные таблицы Django (`auth_user`, `auth_group` и т.д.):

```bash
# Windows
python manage.py migrate
# или
py manage.py migrate

# Linux/Mac
python manage.py migrate
# или
python3 manage.py migrate
```

Это создаст все системные таблицы Django, необходимые для работы приложения.

### 4. Загрузка базы данных из bd.sql

**После выполнения миграций Django** загрузите структуру библиотеки:

**Вариант 1: Через командную строку (если psql в PATH)**
```bash
# Windows
psql -U postgres -d library_db -f library\sql\bd.sql

# Linux/Mac
psql -U postgres -d library_db -f library/sql/bd.sql
```

**Вариант 2: Через скрипт (Windows, автоматический поиск PostgreSQL)**
```powershell
.\setup_database.bat
```
Скрипт автоматически найдет PostgreSQL и загрузит базу данных.

**Вариант 3: Через полный путь (Windows, если знаете путь)**
```powershell
# Замените 15 на вашу версию PostgreSQL
& "C:\Program Files\PostgreSQL\15\bin\psql.exe" -U postgres -d library_db -f library\sql\bd.sql
```

**Вариант 4: Через pgAdmin (рекомендуется, если psql не работает)**
1. Откройте pgAdmin (найдите в меню Пуск)
2. Подключитесь к серверу PostgreSQL (введите пароль)
3. Найдите базу данных `library_db` в дереве слева
4. Правой кнопкой на `library_db` → "Query Tool"
5. File → Open → выберите `library\sql\bd.sql`
6. Нажмите F5 или кнопку "Execute" (▶)

> **Подробнее:** 
> - `QUICK_START.md` - решение проблем с установкой PostgreSQL
> - `setup_database_pgadmin.md` - подробная инструкция по настройке через pgAdmin

### 4. Запуск приложения

```bash
# Windows
python manage.py runserver
# или
py manage.py runserver

# Linux/Mac
python manage.py runserver
# или
python3 manage.py runserver
```

Откройте в браузере: `http://127.0.0.1:8000`

## Структура проекта

```
bd2/
├── library/                    # Основное приложение
│   ├── models.py              # Django модели
│   ├── views.py               # Представления
│   ├── admin.py               # Админ-панель
│   ├── sql/
│   │   └── bd.sql             # Единственный источник истины для БД
│   └── management/commands/
│       └── sync_roles.py      # Синхронизация ролей
├── library_system/            # Настройки проекта
│   └── settings.py            # Конфигурация Django
├── templates/                 # HTML шаблоны
├── static/                    # Статические файлы
├── README.md                  # Этот файл
└── QUICK_START.md             # Подробная инструкция по установке
```

## База данных

### Единственный источник истины

**`library/sql/bd.sql`** - это единственный файл, который определяет структуру базы данных:
- Таблицы
- Представления (Views)
- Функции и процедуры PostgreSQL
- Триггеры
- Роли и права доступа
- Тестовые данные

### Что создается

1. **Таблицы:**
   - `library_genre` - жанры
   - `library_publisher` - издательства
   - `library_author` - авторы
   - `library_book` - книги
   - `library_reader` - читатели
   - `library_bookloan` - выдачи книг
   - `library_book_authors` - связь книг и авторов
   - `library_datahistory` - история изменений

2. **Представления:**
   - `v_books_on_loan` - книги на руках
   - `v_reading_history` - история чтения
   - `v_book_statistics` - статистика по книгам
   - `v_never_borrowed_books` - книги, которые никогда не брали

3. **Функции и процедуры:**
   - `get_reader_books(reader_card)` - получить книги читателя
   - `calculate_fine(loan_id)` - посчитать штраф
   - `issue_book(...)` - выдать книгу
   - `return_book(...)` - вернуть книгу
   - `get_popular_author_month(...)` - популярный автор месяца

4. **Триггеры:**
   - Автоматическое логирование изменений в таблицах

## Роли и права доступа

Система использует стандартную Django систему групп (`auth_group`):

- **Библиотекарь** - может выдавать и принимать книги, просматривать информацию
- **Читатель** - может просматривать каталог и брать книги
- **Администратор** - полный доступ ко всем функциям

### Управление ролями

**Через Django Admin:**
1. Откройте `/admin/`
2. Перейдите в раздел "Группы"
3. Редактируйте роли, назначайте права и пользователей

**Через pgAdmin:**
- Таблица `auth_group` - роли
- Таблица `auth_group_permissions` - права ролей
- Таблица `auth_user_groups` - назначение ролей пользователям

Подробнее: см. раздел "Управление ролями" в этом файле

## Команды Django

### Синхронизация ролей

После изменения ролей в базе данных напрямую:

```bash
# Windows
python manage.py sync_roles
# или
py manage.py sync_roles

# Linux/Mac
python manage.py sync_roles
# или
python3 manage.py sync_roles
```

## Пересоздание базы данных

Если нужно пересоздать базу:

**Через pgAdmin (рекомендуется):**
1. Правой кнопкой на `library_db` → "Delete/Drop" → "OK"
2. Правой кнопкой на "Databases" → "Create" → "Database"
3. Имя: `library_db` → Encoding: `UTF8` → "Save"

**Через psql:**
```bash
# Удалить и создать заново (каждая команда отдельно!)
psql -U postgres -c "DROP DATABASE library_db;"
psql -U postgres -c "CREATE DATABASE library_db WITH ENCODING 'UTF8';"

# Затем выполните миграции
python manage.py migrate

# Загрузить данные
# Windows
psql -U postgres -d library_db -f library\sql\bd.sql

# Linux/Mac
psql -U postgres -d library_db -f library/sql/bd.sql
```

> **Важно:** `DROP DATABASE` нельзя выполнять внутри транзакции! См. `DROP_DATABASE_INSTRUCTIONS.md` для подробностей.

## Важные замечания

1. **Порядок настройки важен:**
   - Сначала: `python manage.py migrate` (создает системные таблицы Django)
   - Затем: загрузите `bd.sql` (создает таблицы библиотеки и данные)

2. **Миграции Django нужны только для системных таблиц:**
   - `auth_user`, `auth_group`, `django_content_type` и т.д.
   - Таблицы библиотеки создаются из `bd.sql`

3. **Изменение структуры библиотеки:**
   - Редактируйте `bd.sql` и пересоздайте базу
   - Или используйте Django миграции для таблиц библиотеки (если нужно)

4. **Django модели** - используются для работы с данными через ORM

5. **Роли** - создаются автоматически при загрузке `bd.sql`

## Документация

- `README.md` - этот файл (основная информация)
- `QUICK_START.md` - подробная инструкция по установке и решению проблем

## Технологии

- **Backend:** Django 4.2
- **База данных:** PostgreSQL
- **Язык:** Python 3.x

