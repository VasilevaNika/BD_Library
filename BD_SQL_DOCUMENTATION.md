# Полная документация базы данных библиотеки (bd.sql)

## Оглавление

1. [Общая информация](#общая-информация)
2. [Структура базы данных](#структура-базы-данных)
3. [Нормализация (3NF)](#нормализация-3nf)
4. [Таблицы Django Auth](#таблицы-django-auth)
5. [Основные таблицы библиотеки](#основные-таблицы-библиотеки)
6. [Представления (Views)](#представления-views)
7. [Функции и процедуры](#функции-и-процедуры)
8. [Триггеры и история изменений](#триггеры-и-история-изменений)
9. [Ролевая модель](#ролевая-модель)
10. [Тестовые данные](#тестовые-данные)
11. [Особенности PostgreSQL](#особенности-postgresql)

---

## Общая информация

**Файл:** `library/sql/bd.sql`  
**СУБД:** PostgreSQL  
**Назначение:** База данных для системы управления библиотекой  
**Нормализация:** Третья нормальная форма (3NF)  
**Особенности:** Интеграция с Django ORM, автоматическое логирование изменений, ролевая модель доступа

---

## Структура базы данных

База данных состоит из следующих компонентов:

1. **Системные таблицы Django** (auth_user, auth_group, auth_permission, django_content_type)
2. **Основные таблицы библиотеки** (6 сущностей в 3NF)
3. **Связующие таблицы** (library_book_authors)
4. **Служебные таблицы** (library_datahistory)
5. **Представления (Views)** - 4 представления
6. **Функции и процедуры** - 5 функций/процедур
7. **Триггеры** - 6 триггеров для логирования
8. **Роли и права доступа**

---

## Нормализация (3NF)

База данных спроектирована в **третьей нормальной форме (3NF)**, что означает:

### Признаки 3NF:

1. **Таблица находится во 2NF** (все неключевые атрибуты полностью зависят от первичного ключа)
2. **Нет транзитивных зависимостей** (неключевые атрибуты не зависят от других неключевых атрибутов)

### Примеры нормализации в проекте:

#### Таблица `library_book`:
- **Первичный ключ:** `id`
- **Функциональные зависимости:**
  - `id` → `title`, `id_genre`, `id_publisher`, `isbn`, `pages`
  - `id_genre` → (ссылка на `library_genre`)
  - `id_publisher` → (ссылка на `library_publisher`)
- **Нет транзитивных зависимостей:** все атрибуты зависят только от `id` или внешних ключей

#### Разделение авторов и книг:
- **Таблица `library_author`** - хранит информацию об авторах
- **Таблица `library_book_authors`** - связующая таблица для связи "многие-ко-многим"
- Это позволяет одной книге иметь несколько авторов и одному автору иметь несколько книг

### Преимущества 3NF:

✅ Устранение избыточности данных  
✅ Упрощение обновления данных  
✅ Снижение риска аномалий вставки, обновления и удаления  
✅ Улучшение целостности данных

---

## Таблицы Django Auth

### 1. `auth_user` - Пользователи системы

```sql
create table if not exists auth_user (
    id serial primary key,
    username varchar(150) not null unique,
    first_name varchar(150) not null default '',
    last_name varchar(150) not null default '',
    email varchar(254) not null default '',
    password varchar(128) not null,
    is_staff boolean not null default false,
    is_active boolean not null default true,
    is_superuser boolean not null default false,
    date_joined timestamp with time zone not null default now()
);
```

**Назначение:** Хранит информацию о пользователях системы (читателях, библиотекарях, администраторах)

**Поля:**
- `id` - первичный ключ (serial = auto-increment)
- `username` - уникальное имя пользователя (макс. 150 символов)
- `first_name`, `last_name` - имя и фамилия
- `email` - электронная почта (макс. 254 символа по стандарту RFC)
- `password` - хеш пароля (Django использует PBKDF2, 128 символов)
- `is_staff` - флаг доступа к админ-панели Django
- `is_active` - флаг активности пользователя
- `is_superuser` - флаг суперпользователя (полный доступ)
- `date_joined` - дата регистрации (timestamp with time zone)

**Особенности:**
- `if not exists` - таблица создается только если не существует
- `serial` - автоматически увеличивающийся целочисленный тип
- `timestamp with time zone` - хранит время с учетом часового пояса

### 2. `auth_group` - Группы (роли)

```sql
create table if not exists auth_group (
    id serial primary key,
    name varchar(150) not null unique
);
```

**Назначение:** Хранит роли пользователей (Библиотекарь, Читатель, Администратор)

**Поля:**
- `id` - первичный ключ
- `name` - название роли (уникальное)

### 3. `auth_permission` - Права доступа

```sql
create table if not exists auth_permission (
    id serial primary key,
    name varchar(255) not null,
    content_type_id integer not null,
    codename varchar(100) not null,
    unique(content_type_id, codename)
);
```

**Назначение:** Хранит права доступа к моделям Django

**Поля:**
- `id` - первичный ключ
- `name` - человекочитаемое название права
- `content_type_id` - ссылка на тип контента (модель Django)
- `codename` - код права (например, `view_book`, `add_book`)

**Ограничение:** `unique(content_type_id, codename)` - одно право на модель уникально

### 4. `django_content_type` - Типы контента

```sql
create table if not exists django_content_type (
    id serial primary key,
    app_label varchar(100) not null,
    model varchar(100) not null,
    unique(app_label, model)
);
```

**Назначение:** Хранит информацию о моделях Django (приложение и имя модели)

**Поля:**
- `id` - первичный ключ
- `app_label` - название приложения Django (например, `library`)
- `model` - название модели (например, `book`, `author`)

### 5. `auth_group_permissions` - Связь групп и прав

```sql
create table if not exists auth_group_permissions (
    id serial primary key,
    group_id integer not null,
    permission_id integer not null,
    unique(group_id, permission_id),
    foreign key (group_id) references auth_group(id) on delete cascade,
    foreign key (permission_id) references auth_permission(id) on delete cascade
);
```

**Назначение:** Связывает роли с правами доступа (связь "многие-ко-многим")

**Внешние ключи:**
- `group_id` → `auth_group(id)` с `on delete cascade` - при удалении группы удаляются все связи
- `permission_id` → `auth_permission(id)` с `on delete cascade` - при удалении права удаляются все связи

**Ограничение:** `unique(group_id, permission_id)` - одна роль не может иметь одно право дважды

---

## Основные таблицы библиотеки

### 1. `library_genre` - Жанры

```sql
create table library_genre (
    id serial primary key,
    name text not null unique,
    description text
);
```

**Назначение:** Хранит жанры книг

**Поля:**
- `id` - первичный ключ
- `name` - название жанра (уникальное, обязательное)
- `description` - описание жанра (необязательное)

**Ограничения:**
- `unique(name)` - название жанра уникально
- `not null` на `name` - название обязательно

**Примеры данных:** роман, поэзия, драма, повесть, рассказ

### 2. `library_publisher` - Издательства

```sql
create table library_publisher (
    id serial primary key,
    name text not null unique,
    city text,
    address text,
    phone text,
    email text
);
```

**Назначение:** Хранит информацию об издательствах

**Поля:**
- `id` - первичный ключ
- `name` - название издательства (уникальное, обязательное)
- `city` - город
- `address` - адрес
- `phone` - телефон
- `email` - электронная почта

**Особенности:**
- Все поля кроме `name` необязательные (могут быть NULL)
- Используется тип `text` вместо `varchar` для гибкости

### 3. `library_author` - Авторы

```sql
create table library_author (
    id serial primary key,
    first_name text not null,
    last_name text not null,
    patronymic text not null default '',
    birth_year integer,
    unique(first_name, last_name, patronymic)
);
```

**Назначение:** Хранит информацию об авторах книг

**Поля:**
- `id` - первичный ключ
- `first_name` - имя (обязательное)
- `last_name` - фамилия (обязательное)
- `patronymic` - отчество (по умолчанию пустая строка)
- `birth_year` - год рождения (необязательное)

**Ограничение:** `unique(first_name, last_name, patronymic)` - комбинация ФИО уникальна

**Особенности:**
- `default ''` для `patronymic` - если отчество не указано, используется пустая строка
- Использование `integer` для года рождения (не `date`) - упрощает хранение

### 4. `library_book` - Книги

```sql
create table library_book (
    id serial primary key,
    title text not null,
    id_genre integer not null,
    id_author integer,
    id_publisher integer not null,
    publish_year integer,
    status text not null default 'available' check(status in ('available', 'borrowed', 'lost')),
    isbn text unique,
    publication_year integer,
    pages integer check(pages > 0),
    total_copies integer not null default 1 check(total_copies >= 0),
    available_copies integer not null default 1 check(available_copies >= 0),
    description text,
    foreign key (id_genre) references library_genre(id) on delete restrict,
    foreign key (id_author) references library_author(id) on delete restrict,
    foreign key (id_publisher) references library_publisher(id) on delete restrict
);
```

**Назначение:** Хранит информацию о книгах

**Поля:**
- `id` - первичный ключ
- `title` - название книги (обязательное)
- `id_genre` - ссылка на жанр (обязательное)
- `id_author` - ссылка на автора (необязательное, т.к. может быть несколько авторов через `library_book_authors`)
- `id_publisher` - ссылка на издательство (обязательное)
- `publish_year` - год публикации
- `status` - статус книги: `available` (доступна), `borrowed` (выдана), `lost` (утрачена)
- `isbn` - международный стандартный номер книги (уникальный)
- `publication_year` - год издания
- `pages` - количество страниц (должно быть > 0)
- `total_copies` - общее количество экземпляров (≥ 0)
- `available_copies` - доступное количество экземпляров (≥ 0)
- `description` - описание книги

**Ограничения:**
- `check(status in ('available', 'borrowed', 'lost'))` - статус может быть только одним из трех значений
- `check(pages > 0)` - количество страниц должно быть положительным
- `check(total_copies >= 0)` - общее количество не может быть отрицательным
- `check(available_copies >= 0)` - доступное количество не может быть отрицательным
- `unique(isbn)` - ISBN уникален

**Внешние ключи:**
- `id_genre` → `library_genre(id)` с `on delete restrict` - нельзя удалить жанр, если есть книги этого жанра
- `id_author` → `library_author(id)` с `on delete restrict` - нельзя удалить автора, если есть его книги
- `id_publisher` → `library_publisher(id)` с `on delete restrict` - нельзя удалить издательство, если есть его книги

**Особенности:**
- Два поля для года: `publish_year` и `publication_year` (возможно, для разных целей или одно из них лишнее)
- `id_author` необязательное, т.к. авторы могут быть связаны через `library_book_authors`

### 5. `library_reader` - Читатели

```sql
create table library_reader (
    id serial primary key,
    first_name text,
    last_name text,
    phone text,
    email text,
    library_card text not null unique,
    user_id integer,
    address text,
    registration_date date not null default current_date,
    foreign key (user_id) references auth_user(id) on delete set null
);
```

**Назначение:** Хранит информацию о читателях библиотеки

**Поля:**
- `id` - первичный ключ
- `first_name`, `last_name` - имя и фамилия
- `phone` - телефон
- `email` - электронная почта
- `library_card` - номер читательского билета (уникальный, обязательный)
- `user_id` - ссылка на пользователя Django (необязательное)
- `address` - адрес
- `registration_date` - дата регистрации (по умолчанию текущая дата)

**Внешний ключ:**
- `user_id` → `auth_user(id)` с `on delete set null` - при удалении пользователя Django, связь обнуляется (читатель остается, но без привязки к аккаунту)

**Особенности:**
- `library_card` уникален - каждый читатель имеет уникальный номер билета
- Связь с `auth_user` необязательная - читатель может существовать без аккаунта в системе

### 6. `library_bookloan` - Выдачи книг

```sql
create table library_bookloan (
    id serial primary key,
    id_book integer not null,
    id_reader integer not null,
    loan_date date not null default current_date,
    return_date date,
    status text not null default 'active' check(status in ('active', 'returned', 'overdue')),
    due_date date,
    fine_amount decimal(10, 2) not null default 0.00 check(fine_amount >= 0),
    foreign key (id_book) references library_book(id) on delete restrict,
    foreign key (id_reader) references library_reader(id) on delete restrict
);
```

**Назначение:** Хранит информацию о выдачах книг читателям

**Поля:**
- `id` - первичный ключ
- `id_book` - ссылка на книгу (обязательное)
- `id_reader` - ссылка на читателя (обязательное)
- `loan_date` - дата выдачи (по умолчанию текущая дата)
- `return_date` - дата возврата (NULL, если книга не возвращена)
- `status` - статус выдачи: `active` (активна), `returned` (возвращена), `overdue` (просрочена)
- `due_date` - срок возврата
- `fine_amount` - сумма штрафа (≥ 0, по умолчанию 0.00)

**Ограничения:**
- `check(status in ('active', 'returned', 'overdue'))` - статус может быть только одним из трех значений
- `check(fine_amount >= 0)` - штраф не может быть отрицательным
- `decimal(10, 2)` - точность до 2 знаков после запятой, максимум 10 цифр

**Внешние ключи:**
- `id_book` → `library_book(id)` с `on delete restrict` - нельзя удалить книгу, если есть активные выдачи
- `id_reader` → `library_reader(id)` с `on delete restrict` - нельзя удалить читателя, если есть его выдачи

**Особенности:**
- `return_date` может быть NULL для активных выдач
- `due_date` используется для расчета просрочки

### 7. `library_book_authors` - Связь книг и авторов

```sql
create table library_book_authors (
    id serial primary key,
    book_id integer not null,
    author_id integer not null,
    foreign key (book_id) references library_book(id) on delete cascade,
    foreign key (author_id) references library_author(id) on delete cascade,
    unique(book_id, author_id)
);
```

**Назначение:** Связующая таблица для связи "многие-ко-многим" между книгами и авторами

**Поля:**
- `id` - первичный ключ
- `book_id` - ссылка на книгу
- `author_id` - ссылка на автора

**Ограничение:** `unique(book_id, author_id)` - одна книга не может иметь одного автора дважды

**Внешние ключи:**
- `book_id` → `library_book(id)` с `on delete cascade` - при удалении книги удаляются все связи с авторами
- `author_id` → `library_author(id)` с `on delete cascade` - при удалении автора удаляются все связи с книгами

**Особенности:**
- Использование `cascade` вместо `restrict` - связи можно удалять вместе с сущностями
- Позволяет одной книге иметь несколько авторов (например, сборник рассказов)

### 8. `library_datahistory` - История изменений

```sql
create table library_datahistory (
    id serial primary key,
    table_name varchar(100) not null,
    record_id integer not null,
    action varchar(20) not null,
    old_values jsonb,
    new_values jsonb,
    changed_by integer,
    changed_at timestamp with time zone not null default now(),
    foreign key (changed_by) references auth_user(id) on delete set null
);
```

**Назначение:** Хранит историю всех изменений в основных таблицах библиотеки

**Поля:**
- `id` - первичный ключ
- `table_name` - название таблицы, в которой произошло изменение
- `record_id` - ID записи, которая была изменена
- `action` - действие: `insert`, `update`, `delete`
- `old_values` - старые значения (JSONB, NULL для insert)
- `new_values` - новые значения (JSONB, NULL для delete)
- `changed_by` - пользователь, который внес изменение (ссылка на auth_user)
- `changed_at` - время изменения (timestamp with time zone)

**Внешний ключ:**
- `changed_by` → `auth_user(id)` с `on delete set null` - при удалении пользователя связь обнуляется

**Особенности:**
- `jsonb` - бинарный формат JSON в PostgreSQL для эффективного хранения и запросов
- Позволяет отслеживать все изменения в системе
- Используется триггерами для автоматического логирования

---

## Представления (Views)

Представления - это виртуальные таблицы, созданные на основе запросов. Они упрощают доступ к часто используемым данным.

### 1. `v_books_on_loan` - Книги на руках

```sql
create view v_books_on_loan as
select 
    bl.id,
    bl.id_reader as reader_id,
    r.library_card,
    u.first_name || ' ' || u.last_name as reader_name,
    bl.id_book as book_id,
    b.title,
    b.isbn,
    a.last_name || ' ' || a.first_name as author_name,
    bl.loan_date,
    bl.due_date,
    bl.return_date,
    bl.fine_amount,
    case 
        when current_date > bl.due_date and bl.status != 'returned' 
        then (current_date - bl.due_date) * 10.00
        else 0.00
    end as current_fine,
    case 
        when current_date > bl.due_date and bl.status != 'returned' 
        then (current_date - bl.due_date)
        else 0
    end as days_overdue
from library_bookloan bl
join library_reader r on bl.id_reader = r.id
join auth_user u on r.user_id = u.id
join library_book b on bl.id_book = b.id
left join library_book_authors ba on b.id = ba.book_id
left join library_author a on ba.author_id = a.id
where bl.status != 'returned';
```

**Назначение:** Показывает все активные выдачи книг с информацией о читателе, книге и просрочке

**Поля:**
- `id` - ID выдачи
- `reader_id` - ID читателя
- `library_card` - номер читательского билета
- `reader_name` - ФИО читателя (конкатенация через `||`)
- `book_id` - ID книги
- `title` - название книги
- `isbn` - ISBN книги
- `author_name` - ФИО автора
- `loan_date` - дата выдачи
- `due_date` - срок возврата
- `return_date` - дата возврата
- `fine_amount` - текущий штраф
- `current_fine` - **вычисляемый штраф** (10 руб. за день просрочки)
- `days_overdue` - **количество дней просрочки**

**Особенности:**
- Использует `CASE` для расчета просрочки и штрафа
- `LEFT JOIN` для авторов - книга может не иметь автора в `library_book_authors`
- Фильтр `where bl.status != 'returned'` - только активные выдачи
- Конкатенация строк через `||` (оператор PostgreSQL)

**Использование:**
```sql
SELECT * FROM v_books_on_loan WHERE days_overdue > 0;  -- Просроченные выдачи
```

### 2. `v_reading_history` - История чтения

```sql
create view v_reading_history as
select 
    r.id as reader_id,
    r.library_card,
    u.first_name || ' ' || u.last_name as reader_name,
    b.id as book_id,
    b.title,
    b.isbn,
    coalesce(
        (select string_agg(a.last_name || ' ' || a.first_name, ', ')
         from library_book_authors ba
         join library_author a on ba.author_id = a.id
         where ba.book_id = b.id),
        a_direct.last_name || ' ' || a_direct.first_name,
        'Неизвестный автор'
    ) as authors,
    g.name as genre,
    bl.loan_date,
    bl.due_date,
    bl.return_date,
    bl.fine_amount,
    case 
        when bl.return_date is not null 
        then (bl.return_date - bl.loan_date)
        else null
    end as days_borrowed
from library_reader r
join auth_user u on r.user_id = u.id
join library_bookloan bl on r.id = bl.id_reader
join library_book b on bl.id_book = b.id
left join library_author a_direct on b.id_author = a_direct.id
left join library_genre g on b.id_genre = g.id
group by r.id, r.library_card, u.first_name, u.last_name, b.id, b.title, b.isbn, g.name, bl.id, bl.loan_date, bl.due_date, bl.return_date, bl.fine_amount, a_direct.last_name, a_direct.first_name
order by bl.loan_date desc;
```

**Назначение:** Показывает полную историю чтения всех читателей

**Особенности:**
- `COALESCE` - возвращает первое не-NULL значение:
  1. Список авторов из `library_book_authors` через `string_agg`
  2. Автор из `library_book.id_author` (прямая связь)
  3. 'Неизвестный автор' (если автора нет)
- `string_agg` - агрегатная функция PostgreSQL для объединения строк через разделитель
- `GROUP BY` - группировка для корректной работы агрегатных функций
- `ORDER BY bl.loan_date desc` - сортировка по дате выдачи (новые сначала)

**Использование:**
```sql
SELECT * FROM v_reading_history WHERE reader_id = 1;  -- История конкретного читателя
```

### 3. `v_book_statistics` - Статистика по книгам

```sql
create view v_book_statistics as
select 
    b.id,
    b.title,
    b.isbn,
    string_agg(a.last_name || ' ' || a.first_name, ', ') as authors,
    g.name as genre,
    p.name as publisher,
    b.total_copies,
    b.available_copies,
    count(bl.id) as total_loans,
    count(case when bl.status != 'returned' then 1 end) as current_loans,
    count(case when bl.status = 'returned' then 1 end) as completed_loans
from library_book b
left join library_book_authors ba on b.id = ba.book_id
left join library_author a on ba.author_id = a.id
left join library_genre g on b.id_genre = g.id
left join library_publisher p on b.id_publisher = p.id
left join library_bookloan bl on b.id = bl.id_book
group by b.id, b.title, b.isbn, g.name, p.name, b.total_copies, b.available_copies
order by total_loans desc;
```

**Назначение:** Показывает статистику по каждой книге (количество выдач, доступность и т.д.)

**Поля:**
- `id`, `title`, `isbn` - информация о книге
- `authors` - список авторов (через `string_agg`)
- `genre`, `publisher` - жанр и издательство
- `total_copies`, `available_copies` - количество экземпляров
- `total_loans` - общее количество выдач
- `current_loans` - текущие активные выдачи
- `completed_loans` - завершенные выдачи

**Особенности:**
- `count(case when ... then 1 end)` - условный подсчет (только для определенных условий)
- `LEFT JOIN` - все книги, даже без выдач
- Сортировка по `total_loans desc` - самые популярные книги первыми

**Использование:**
```sql
SELECT * FROM v_book_statistics WHERE total_loans = 0;  -- Книги, которые никогда не брали
```

### 4. `v_never_borrowed_books` - Книги, которые никогда не брали

```sql
create view v_never_borrowed_books as
select 
    b.id,
    b.title,
    b.isbn,
    string_agg(a.last_name || ' ' || a.first_name, ', ') as authors,
    g.name as genre,
    p.name as publisher,
    b.total_copies,
    b.available_copies,
    b.publication_year
from library_book b
left join library_book_authors ba on b.id = ba.book_id
left join library_author a on ba.author_id = a.id
left join library_genre g on b.id_genre = g.id
left join library_publisher p on b.id_publisher = p.id
left join library_bookloan bl on b.id = bl.id_book
where bl.id is null
group by b.id, b.title, b.isbn, g.name, p.name, b.total_copies, b.available_copies, b.publication_year
order by b.title;
```

**Назначение:** Показывает книги, которые никогда не выдавались читателям

**Особенности:**
- `where bl.id is null` - фильтр для книг без выдач
- `LEFT JOIN` с `library_bookloan` - присоединяем выдачи, но фильтруем только те, где их нет
- Сортировка по названию книги

**Использование:**
```sql
SELECT * FROM v_never_borrowed_books;  -- Все непопулярные книги
```

---

## Функции и процедуры

### 1. `get_reader_books(reader_card varchar)` - Получить книги читателя

```sql
create or replace function get_reader_books(reader_card varchar)
returns table (
    book_title varchar,
    loan_date date,
    due_date date,
    days_overdue integer,
    fine_amount decimal
) as $$
begin
    return query
    select 
        b.title,
        bl.loan_date,
        bl.due_date,
        case 
            when current_date > bl.due_date and bl.status != 'returned' 
            then current_date - bl.due_date
            else 0
        end,
        bl.fine_amount
    from library_bookloan bl
    join library_book b on bl.id_book = b.id
    join library_reader r on bl.id_reader = r.id
    where r.library_card = reader_card and bl.status != 'returned';
end;
$$ language plpgsql;
```

**Назначение:** Возвращает список книг, которые читатель сейчас держит на руках

**Параметры:**
- `reader_card` - номер читательского билета

**Возвращает:** Таблицу с полями:
- `book_title` - название книги
- `loan_date` - дата выдачи
- `due_date` - срок возврата
- `days_overdue` - дни просрочки
- `fine_amount` - сумма штрафа

**Особенности:**
- `create or replace` - создает функцию или заменяет существующую
- `returns table` - функция возвращает таблицу (множество строк)
- `language plpgsql` - язык процедур PostgreSQL
- `return query` - возвращает результат запроса
- Фильтр `bl.status != 'returned'` - только активные выдачи

**Использование:**
```sql
SELECT * FROM get_reader_books('r0001');
```

### 2. `calculate_fine(loan_id integer)` - Посчитать штраф

```sql
create or replace function calculate_fine(loan_id integer)
returns decimal as $$
declare
    v_due_date date;
    v_return_date date;
    v_status text;
    v_days_overdue integer;
    v_fine decimal := 0.00;
begin
    select due_date, return_date, status 
    into v_due_date, v_return_date, v_status
    from library_bookloan
    where id = loan_id;
    
    if v_status = 'returned' and v_return_date is not null then
        if v_return_date > v_due_date then
            v_days_overdue := v_return_date - v_due_date;
            v_fine := v_days_overdue * 10.00;
        end if;
    elsif v_status != 'returned' and current_date > v_due_date then
        v_days_overdue := current_date - v_due_date;
        v_fine := v_days_overdue * 10.00;
    end if;
    
    return v_fine;
end;
$$ language plpgsql;
```

**Назначение:** Вычисляет штраф за просрочку возврата книги

**Параметры:**
- `loan_id` - ID выдачи

**Возвращает:** Сумму штрафа (decimal)

**Логика:**
1. Получает данные о выдаче
2. Если книга возвращена с опозданием - считает штраф по дате возврата
3. Если книга не возвращена и просрочена - считает штраф по текущей дате
4. Штраф = 10 руб. за каждый день просрочки

**Особенности:**
- `declare` - объявление локальных переменных
- `select ... into` - сохранение результата запроса в переменные
- Условная логика через `if ... elsif ... end if`
- Возвращает одно значение (не таблицу)

**Использование:**
```sql
SELECT calculate_fine(1);  -- Штраф для выдачи с ID=1
```

### 3. `issue_book(...)` - Выдать книгу (процедура)

```sql
create or replace procedure issue_book(
    p_book_id integer,
    p_reader_id integer,
    p_due_date date
) as $$
declare
    v_available integer;
begin
    select available_copies into v_available
    from library_book
    where id = p_book_id;
    
    if v_available <= 0 then
        raise exception 'книга недоступна для выдачи';
    end if;
    
    insert into library_bookloan (id_book, id_reader, loan_date, due_date, status)
    values (p_book_id, p_reader_id, current_date, p_due_date, 'active');
    
    update library_book
    set available_copies = available_copies - 1
    where id = p_book_id;
    
    commit;
end;
$$ language plpgsql;
```

**Назначение:** Выдает книгу читателю с проверкой доступности

**Параметры:**
- `p_book_id` - ID книги
- `p_reader_id` - ID читателя
- `p_due_date` - срок возврата

**Логика:**
1. Проверяет доступное количество экземпляров
2. Если экземпляров нет - выбрасывает исключение
3. Создает запись о выдаче
4. Уменьшает количество доступных экземпляров
5. Фиксирует транзакцию (`commit`)

**Особенности:**
- `procedure` - процедура (не возвращает значение, выполняет действия)
- `raise exception` - выбрасывает ошибку, если книга недоступна
- `commit` - явное подтверждение транзакции
- Атомарная операция - либо все выполняется, либо ничего

**Использование:**
```sql
CALL issue_book(1, 1, '2024-12-31');
```

### 4. `return_book(p_loan_id integer)` - Вернуть книгу (процедура)

```sql
create or replace procedure return_book(
    p_loan_id integer
) as $$
declare
    v_book_id integer;
    v_fine decimal;
begin
    select id_book into v_book_id
    from library_bookloan
    where id = p_loan_id;
    
    v_fine := calculate_fine(p_loan_id);
    
    update library_bookloan
    set return_date = current_date,
        status = 'returned',
        fine_amount = v_fine
    where id = p_loan_id;
    
    update library_book
    set available_copies = available_copies + 1
    where id = v_book_id;
    
    commit;
end;
$$ language plpgsql;
```

**Назначение:** Обрабатывает возврат книги читателем

**Параметры:**
- `p_loan_id` - ID выдачи

**Логика:**
1. Получает ID книги из выдачи
2. Вычисляет штраф через функцию `calculate_fine`
3. Обновляет выдачу: устанавливает дату возврата, статус и штраф
4. Увеличивает количество доступных экземпляров
5. Фиксирует транзакцию

**Особенности:**
- Использует другую функцию (`calculate_fine`) внутри процедуры
- Автоматически рассчитывает штраф при возврате
- Атомарная операция

**Использование:**
```sql
CALL return_book(1);
```

### 5. `get_popular_author_month(p_month integer, p_year integer)` - Популярный автор месяца

```sql
create or replace function get_popular_author_month(p_month integer, p_year integer)
returns table (
    author_id integer,
    author_name varchar,
    loan_count bigint
) as $$
begin
    return query
    select 
        a.id,
        a.last_name || ' ' || a.first_name as author_name,
        count(bl.id) as loan_count
    from library_author a
    join library_book_authors ba on a.id = ba.author_id
    join library_book b on ba.book_id = b.id
    join library_bookloan bl on b.id = bl.id_book
    where extract(month from bl.loan_date) = p_month
      and extract(year from bl.loan_date) = p_year
    group by a.id, a.last_name, a.first_name
    order by loan_count desc
    limit 1;
end;
$$ language plpgsql;
```

**Назначение:** Определяет самого популярного автора за указанный месяц

**Параметры:**
- `p_month` - месяц (1-12)
- `p_year` - год

**Возвращает:** Таблицу с данными автора и количеством выдач

**Особенности:**
- `extract(month from ...)` - извлечение месяца из даты
- `extract(year from ...)` - извлечение года из даты
- `limit 1` - только один результат (самый популярный)
- Сортировка по `loan_count desc` - по убыванию количества выдач

**Использование:**
```sql
SELECT * FROM get_popular_author_month(12, 2024);  -- Популярный автор в декабре 2024
```

---

## Триггеры и история изменений

### Функция логирования `log_data_changes()`

```sql
create or replace function log_data_changes()
returns trigger as $$
declare
    v_old_data jsonb;
    v_new_data jsonb;
    v_user_id integer;
begin
    v_user_id := current_setting('app.current_user_id', true)::integer;
    
    if tg_op = 'delete' then
        v_old_data := to_jsonb(old);
        insert into library_datahistory (
            table_name, record_id, action, old_values, changed_by, changed_at
        ) values (
            tg_table_name, old.id, 'delete', v_old_data, v_user_id, now()
        );
        return old;
    elsif tg_op = 'update' then
        v_old_data := to_jsonb(old);
        v_new_data := to_jsonb(new);
        insert into library_datahistory (
            table_name, record_id, action, old_values, new_values, changed_by, changed_at
        ) values (
            tg_table_name, new.id, 'update', v_old_data, v_new_data, v_user_id, now()
        );
        return new;
    elsif tg_op = 'insert' then
        v_new_data := to_jsonb(new);
        insert into library_datahistory (
            table_name, record_id, action, new_values, changed_by, changed_at
        ) values (
            tg_table_name, new.id, 'insert', v_new_data, v_user_id, now()
        );
        return new;
    end if;
    return null;
end;
$$ language plpgsql;
```

**Назначение:** Автоматически логирует все изменения в таблицах библиотеки

**Особенности:**
- `returns trigger` - функция-триггер
- `tg_op` - операция, вызвавшая триггер (`insert`, `update`, `delete`)
- `tg_table_name` - название таблицы, на которой сработал триггер
- `old` - старая запись (для update/delete)
- `new` - новая запись (для insert/update)
- `to_jsonb()` - преобразование записи в JSONB формат
- `current_setting('app.current_user_id', true)` - получение ID пользователя из настроек сессии
- `::integer` - приведение типа

**Логика:**
- **DELETE:** Сохраняет старые значения
- **UPDATE:** Сохраняет и старые, и новые значения
- **INSERT:** Сохраняет новые значения

### Триггеры на таблицах

```sql
create trigger trg_book_history
    after insert or update or delete on library_book
    for each row execute function log_data_changes();

create trigger trg_author_history
    after insert or update or delete on library_author
    for each row execute function log_data_changes();

-- ... и т.д. для других таблиц
```

**Назначение:** Привязывают функцию логирования к таблицам

**Особенности:**
- `after` - срабатывает после выполнения операции
- `insert or update or delete` - на все операции изменения
- `for each row` - для каждой измененной строки
- `execute function` - выполняет функцию-триггер

**Таблицы с триггерами:**
- `library_book`
- `library_author`
- `library_reader`
- `library_bookloan`
- `library_genre`
- `library_publisher`

---

## Ролевая модель

### Создание ролей

```sql
insert into auth_group (name) values 
    ('библиотекарь'),
    ('читатель'),
    ('администратор')
on conflict do nothing;
```

**Назначение:** Создает три роли в системе

**Особенности:**
- `on conflict do nothing` - если роль уже существует, не создавать дубликат
- Использует стандартную систему групп Django

### Права библиотекаря

```sql
insert into auth_group_permissions (group_id, permission_id)
select 
    (select id from auth_group where name = 'библиотекарь'),
    p.id
from auth_permission p
join django_content_type ct on p.content_type_id = ct.id
where ct.app_label = 'library'
  and (
    p.codename like '%view_%' or
    p.codename like '%add_%' or
    p.codename like '%change_%' or
    p.codename = 'delete_bookloan'
  );
```

**Права библиотекаря:**
- `view_*` - просмотр всех моделей
- `add_*` - добавление записей
- `change_*` - изменение записей
- `delete_bookloan` - удаление выдач (возврат книг)

**Особенности:**
- `like '%view_%'` - шаблон для поиска прав на просмотр
- Подзапрос для получения ID группы
- Фильтр по `app_label = 'library'` - только права приложения library

### Права читателя

```sql
insert into auth_group_permissions (group_id, permission_id)
select 
    (select id from auth_group where name = 'читатель'),
    p.id
from auth_permission p
join django_content_type ct on p.content_type_id = ct.id
where ct.app_label = 'library'
  and (
    p.codename like '%view_%' or
    p.codename = 'add_bookloan' 
  );
```

**Права читателя:**
- `view_*` - просмотр каталога
- `add_bookloan` - создание выдачи (взять книгу)

### Права администратора

```sql
insert into auth_group_permissions (group_id, permission_id)
select 
    (select id from auth_group where name = 'администратор'),
    p.id
from auth_permission p
join django_content_type ct on p.content_type_id = ct.id
where ct.app_label = 'library';
```

**Права администратора:**
- Все права на все модели приложения `library`

---

## Тестовые данные

### 1. Жанры

```sql
insert into library_genre (name, description) values
    ('роман', 'художественная проза'),
    ('поэзия', 'поэтические произведения'),
    ('драма', 'драматические произведения'),
    ('повесть', 'повествовательная проза'),
    ('рассказ', 'короткая проза')
on conflict (name) do nothing;
```

**Особенности:**
- `on conflict (name) do nothing` - если жанр уже существует, не вставлять дубликат
- Использует уникальное ограничение на поле `name`

### 2. Издательства

```sql
insert into library_publisher (name, city, address, phone) values
    ('художественная литература', 'москва', 'москва', '+7 (495) 621-46-28'),
    ('аст', 'москва', 'москва', '+7 (495) 956-38-00'),
    ('эксмо', 'москва', 'москва', '+7 (495) 411-68-86')
on conflict (name) do nothing;
```

### 3. Авторы

```sql
insert into library_author (first_name, last_name, patronymic, birth_year) values
    ('лев', 'толстой', 'николаевич', 1828),
    ('федор', 'достоевский', 'михайлович', 1821),
    ('александр', 'пушкин', 'сергеевич', 1799),
    ('антон', 'чехов', 'павлович', 1860),
    ('иван', 'тургенев', 'сергеевич', 1818),
    ('николай', 'гоголь', 'васильевич', 1809)
on conflict (first_name, last_name, patronymic) do nothing;
```

**Особенности:**
- Использует составной уникальный ключ `(first_name, last_name, patronymic)`

### 4. Книги

```sql
insert into library_book (title, id_genre, id_author, id_publisher, publish_year, status, isbn, pages, total_copies, available_copies, description) values
    ('война и мир', 
     (select id from library_genre where name = 'роман'),
     (select id from library_author where last_name = 'толстой' and first_name = 'лев'),
     (select id from library_publisher where name = 'художественная литература'),
     2015, 'available', '978-5-17-123456-7', 1274, 10, 10, 'эпический роман о русском обществе эпохи наполеоновских войн'),
    ...
```

**Особенности:**
- Использует подзапросы для получения ID связанных сущностей
- Все данные в нижнем регистре (студенческий стиль)
- Реалистичные ISBN номера
- Описания книг на русском языке

### 5. Пользователи и читатели

```sql
insert into auth_user (username, first_name, last_name, email, password, is_staff, is_active, is_superuser, date_joined) values
    ('reader1', 'александр', 'смирнов', 'smirnov@example.com', 'pbkdf2_sha256$600000$dummy$dummy=', false, true, false, now()),
    ...
```

**Особенности:**
- Пароли - заглушки (в реальной системе должны быть настоящие хеши)
- `now()` - текущее время
- `false`, `true` - булевы значения

```sql
insert into library_reader (first_name, last_name, phone, email, library_card, user_id, registration_date) values
    ('александр', 'смирнов', '+7 (999) 123-45-67', 'smirnov@example.com', 'r0001', 
     (select id from auth_user where username = 'reader1'), current_date - interval '180 days'),
    ...
```

**Особенности:**
- `current_date - interval '180 days'` - дата регистрации 180 дней назад
- Связь с `auth_user` через подзапрос

### 6. Выдачи книг

**Активные выдачи:**
```sql
insert into library_bookloan (id_book, id_reader, loan_date, due_date, return_date, status, fine_amount) values
    ((select id from library_book where title = 'война и мир'), 
     (select id from library_reader where library_card = 'r0001'),
     current_date - interval '5 days', current_date + interval '9 days', null, 'active', 0.00),
    ...
```

**Особенности:**
- `current_date - interval '5 days'` - выдача 5 дней назад
- `current_date + interval '9 days'` - срок возврата через 9 дней
- `null` для `return_date` - книга не возвращена

**Просроченные выдачи:**
```sql
insert into library_bookloan (..., current_date - interval '20 days', current_date - interval '6 days', null, 'overdue', 60.00),
```

**Особенности:**
- `due_date` в прошлом - просрочена
- `status = 'overdue'` - статус просрочена
- `fine_amount` - предварительно рассчитанный штраф

**Возвращенные выдачи:**
```sql
insert into library_bookloan (..., current_date - interval '30 days', current_date - interval '16 days', current_date - interval '15 days', 'returned', 0.00),
```

**Особенности:**
- `return_date` указан - книга возвращена
- `status = 'returned'` - статус возвращена

### 7. Обновление количества доступных книг

```sql
update library_book set available_copies = available_copies - 1, status = case when available_copies - 1 = 0 then 'borrowed' else 'available' end
where id in (
    select distinct id_book from library_bookloan 
    where status in ('active', 'overdue')
);
```

**Назначение:** Обновляет количество доступных экземпляров после вставки выдач

**Логика:**
- Уменьшает `available_copies` на 1 для каждой книги с активными выдачами
- Если `available_copies` становится 0, меняет статус на `'borrowed'`
- Использует `CASE` для условного обновления статуса

---

## Особенности PostgreSQL

### 1. Типы данных

- **`serial`** - автоматически увеличивающийся целочисленный тип (аналог AUTO_INCREMENT)
- **`text`** - неограниченная строка (вместо VARCHAR)
- **`jsonb`** - бинарный JSON для эффективного хранения и запросов
- **`timestamp with time zone`** - время с учетом часового пояса
- **`decimal(10, 2)`** - точные десятичные числа (для денег)

### 2. Операторы и функции

- **`||`** - конкатенация строк
- **`string_agg()`** - агрегатная функция для объединения строк
- **`coalesce()`** - возвращает первое не-NULL значение
- **`extract()`** - извлечение части даты (месяц, год)
- **`current_date`** - текущая дата
- **`now()`** - текущее время с временной зоной
- **`interval 'N days'`** - интервал времени

### 3. Ограничения (Constraints)

- **`check()`** - проверочное ограничение (например, `status in (...)`)
- **`unique`** - уникальность
- **`not null`** - обязательность поля
- **`default`** - значение по умолчанию

### 4. Внешние ключи (Foreign Keys)

- **`on delete restrict`** - запрещает удаление, если есть связанные записи
- **`on delete cascade`** - удаляет связанные записи при удалении родителя
- **`on delete set null`** - обнуляет внешний ключ при удалении родителя

### 5. Язык процедур PL/pgSQL

- **`declare`** - объявление переменных
- **`begin ... end`** - блок кода
- **`if ... elsif ... end if`** - условная логика
- **`return query`** - возврат результата запроса
- **`raise exception`** - выбрасывание ошибки

### 6. Триггеры

- **`after`** - срабатывает после операции
- **`before`** - срабатывает до операции
- **`for each row`** - для каждой строки
- **`for each statement`** - для каждой инструкции
- **`tg_op`** - операция (insert/update/delete)
- **`old`**, **`new`** - старая и новая запись

### 7. Представления (Views)

- Виртуальные таблицы на основе запросов
- Упрощают доступ к часто используемым данным
- Можно использовать как обычные таблицы в SELECT

### 8. Функции и процедуры

- **Функции** - возвращают значение
- **Процедуры** - выполняют действия (не возвращают значение)
- **`create or replace`** - создание или замена существующей

---

## Заключение

База данных `bd.sql` представляет собой полнофункциональную систему управления библиотекой с:

✅ **Нормализацией 3NF** - устранение избыточности данных  
✅ **Целостностью данных** - внешние ключи и ограничения  
✅ **Автоматическим логированием** - триггеры для истории изменений  
✅ **Удобными представлениями** - упрощение запросов  
✅ **Бизнес-логикой** - функции и процедуры для операций библиотеки  
✅ **Ролевой моделью** - разграничение доступа  
✅ **Интеграцией с Django** - использование системных таблиц Django

Все компоненты работают вместе для обеспечения надежной и эффективной работы системы управления библиотекой.

