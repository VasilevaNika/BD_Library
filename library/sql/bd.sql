-- пр.1: 6 сущностей в 3nf

-- создание таблиц Django auth (если они еще не существуют)
-- auth_user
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

-- auth_group
create table if not exists auth_group (
    id serial primary key,
    name varchar(150) not null unique
);

-- auth_permission
create table if not exists auth_permission (
    id serial primary key,
    name varchar(255) not null,
    content_type_id integer not null,
    codename varchar(100) not null,
    unique(content_type_id, codename)
);

-- django_content_type
create table if not exists django_content_type (
    id serial primary key,
    app_label varchar(100) not null,
    model varchar(100) not null,
    unique(app_label, model)
);

-- auth_group_permissions
create table if not exists auth_group_permissions (
    id serial primary key,
    group_id integer not null,
    permission_id integer not null,
    unique(group_id, permission_id),
    foreign key (group_id) references auth_group(id) on delete cascade,
    foreign key (permission_id) references auth_permission(id) on delete cascade
);

-- жанры
create table library_genre (
    id serial primary key,
    name text not null unique,
    description text
);

-- издательства
create table library_publisher (
    id serial primary key,
    name text not null unique,
    city text,
    address text,
    phone text,
    email text
);

-- авторы
create table library_author (
    id serial primary key,
    first_name text not null,
    last_name text not null,
    patronymic text not null default '',
    birth_year integer,
    unique(first_name, last_name, patronymic)
);

-- книги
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

-- читатели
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

-- выдачи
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

-- связь книг и авторов
create table library_book_authors (
    id serial primary key,
    book_id integer not null,
    author_id integer not null,
    foreign key (book_id) references library_book(id) on delete cascade,
    foreign key (author_id) references library_author(id) on delete cascade,
    unique(book_id, author_id)
);

-- история изменений данных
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

-- пр.2: представления

-- книги на руках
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

-- история чтения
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

-- статистика по книгам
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

-- книги которые никогда не брали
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

-- пр.3: процедуры и функции

-- получить книги читателя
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

-- посчитать штраф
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

-- выдать книгу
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

-- вернуть книгу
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

-- популярный автор месяца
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

-- пр.4: история изменений

-- функция для логирования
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

-- триггеры
create trigger trg_book_history
    after insert or update or delete on library_book
    for each row execute function log_data_changes();

create trigger trg_author_history
    after insert or update or delete on library_author
    for each row execute function log_data_changes();

create trigger trg_reader_history
    after insert or update or delete on library_reader
    for each row execute function log_data_changes();

create trigger trg_bookloan_history
    after insert or update or delete on library_bookloan
    for each row execute function log_data_changes();

create trigger trg_genre_history
    after insert or update or delete on library_genre
    for each row execute function log_data_changes();

create trigger trg_publisher_history
    after insert or update or delete on library_publisher
    for each row execute function log_data_changes();

-- пр.5: роли

-- создание ролей
insert into auth_group (name) values 
    ('библиотекарь'),
    ('читатель'),
    ('администратор')
on conflict do nothing;

-- права библиотекаря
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

-- права читателя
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

-- права администратора
insert into auth_group_permissions (group_id, permission_id)
select 
    (select id from auth_group where name = 'администратор'),
    p.id
from auth_permission p
join django_content_type ct on p.content_type_id = ct.id
where ct.app_label = 'library';

-- 1. вставка жанров
insert into library_genre (name, description) values
    ('роман', 'художественная проза'),
    ('поэзия', 'поэтические произведения'),
    ('драма', 'драматические произведения'),
    ('повесть', 'повествовательная проза'),
    ('рассказ', 'короткая проза')
on conflict (name) do nothing;

-- 2. вставка издательств
insert into library_publisher (name, city, address, phone) values
    ('художественная литература', 'москва', 'москва', '+7 (495) 621-46-28'),
    ('аст', 'москва', 'москва', '+7 (495) 956-38-00'),
    ('эксмо', 'москва', 'москва', '+7 (495) 411-68-86')
on conflict (name) do nothing;

-- 3. вставка авторов
insert into library_author (first_name, last_name, patronymic, birth_year) values
    ('лев', 'толстой', 'николаевич', 1828),
    ('федор', 'достоевский', 'михайлович', 1821),
    ('александр', 'пушкин', 'сергеевич', 1799),
    ('антон', 'чехов', 'павлович', 1860),
    ('иван', 'тургенев', 'сергеевич', 1818),
    ('николай', 'гоголь', 'васильевич', 1809)
on conflict (first_name, last_name, patronymic) do nothing;

-- 4. вставка книг
insert into library_book (title, id_genre, id_author, id_publisher, publish_year, status, isbn, pages, total_copies, available_copies, description) values
    ('война и мир', 
     (select id from library_genre where name = 'роман'),
     (select id from library_author where last_name = 'толстой' and first_name = 'лев'),
     (select id from library_publisher where name = 'художественная литература'),
     2015, 'available', '978-5-17-123456-7', 1274, 10, 10, 'эпический роман о русском обществе эпохи наполеоновских войн'),
    
    ('анна каренина',
     (select id from library_genre where name = 'роман'),
     (select id from library_author where last_name = 'толстой' and first_name = 'лев'),
     (select id from library_publisher where name = 'художественная литература'),
     2016, 'available', '978-5-17-123457-4', 864, 8, 8, 'роман о трагической любви замужней дамы высшего света'),
    
    ('преступление и наказание',
     (select id from library_genre where name = 'роман'),
     (select id from library_author where last_name = 'достоевский' and first_name = 'федор'),
     (select id from library_publisher where name = 'аст'),
     2017, 'available', '978-5-17-123458-1', 671, 7, 7, 'психологический роман о студенте, совершившем убийство'),
    
    ('братья карамазовы',
     (select id from library_genre where name = 'роман'),
     (select id from library_author where last_name = 'достоевский' and first_name = 'федор'),
     (select id from library_publisher where name = 'аст'),
     2018, 'available', '978-5-17-123459-8', 824, 6, 6, 'философский роман о трех братьях и их отце'),
    
    ('евгений онегин',
     (select id from library_genre where name = 'поэзия'),
     (select id from library_author where last_name = 'пушкин' and first_name = 'александр'),
     (select id from library_publisher where name = 'художественная литература'),
     2014, 'available', '978-5-17-123460-5', 320, 9, 9, 'роман в стихах о жизни светского общества'),
    
    ('капитанская дочка',
     (select id from library_genre where name = 'повесть'),
     (select id from library_author where last_name = 'пушкин' and first_name = 'александр'),
     (select id from library_publisher where name = 'художественная литература'),
     2015, 'available', '978-5-17-123461-2', 256, 5, 5, 'историческая повесть о пугачевском восстании'),
    
    ('вишневый сад',
     (select id from library_genre where name = 'драма'),
     (select id from library_author where last_name = 'чехов' and first_name = 'антон'),
     (select id from library_publisher where name = 'эксмо'),
     2016, 'available', '978-5-17-123462-9', 128, 6, 6, 'пьеса о гибели дворянского гнезда'),
    
    ('рассказы',
     (select id from library_genre where name = 'рассказ'),
     (select id from library_author where last_name = 'чехов' and first_name = 'антон'),
     (select id from library_publisher where name = 'эксмо'),
     2017, 'available', '978-5-17-123463-6', 512, 5, 5, 'сборник рассказов антона павловича чехова'),
    
    ('отцы и дети',
     (select id from library_genre where name = 'роман'),
     (select id from library_author where last_name = 'тургенев' and first_name = 'иван'),
     (select id from library_publisher where name = 'аст'),
     2015, 'available', '978-5-17-123464-3', 288, 7, 7, 'роман о конфликте поколений и нигилизме'),
    
    ('мертвые души',
     (select id from library_genre where name = 'роман'),
     (select id from library_author where last_name = 'гоголь' and first_name = 'николай'),
     (select id from library_publisher where name = 'аст'),
     2016, 'available', '978-5-17-123465-0', 384, 6, 6, 'поэма о похождениях чичикова, скупающего мертвые души'),
    
    ('ревизор',
     (select id from library_genre where name = 'драма'),
     (select id from library_author where last_name = 'гоголь' and first_name = 'николай'),
     (select id from library_publisher where name = 'аст'),
     2017, 'available', '978-5-17-123466-7', 160, 8, 8, 'комедия о провинциальном чиновнике, принятом за ревизора');

-- 5. вставка пользователей и читателей
insert into auth_user (username, first_name, last_name, email, password, is_staff, is_active, is_superuser, date_joined) values
    ('reader1', 'александр', 'смирнов', 'smirnov@example.com', 'pbkdf2_sha256$600000$dummy$dummy=', false, true, false, now()),
    ('reader2', 'елена', 'кузнецова', 'kuznetsova@example.com', 'pbkdf2_sha256$600000$dummy$dummy=', false, true, false, now()),
    ('reader3', 'дмитрий', 'попов', 'popov@example.com', 'pbkdf2_sha256$600000$dummy$dummy=', false, true, false, now()),
    ('reader4', 'ольга', 'волкова', 'volkova@example.com', 'pbkdf2_sha256$600000$dummy$dummy=', false, true, false, now()),
    ('reader5', 'сергей', 'соколов', 'sokolov@example.com', 'pbkdf2_sha256$600000$dummy$dummy=', false, true, false, now());

insert into library_reader (first_name, last_name, phone, email, library_card, user_id, registration_date) values
    ('александр', 'смирнов', '+7 (999) 123-45-67', 'smirnov@example.com', 'r0001', 
     (select id from auth_user where username = 'reader1'), current_date - interval '180 days'),
    ('елена', 'кузнецова', '+7 (999) 234-56-78', 'kuznetsova@example.com', 'r0002',
     (select id from auth_user where username = 'reader2'), current_date - interval '150 days'),
    ('дмитрий', 'попов', '+7 (999) 345-67-89', 'popov@example.com', 'r0003',
     (select id from auth_user where username = 'reader3'), current_date - interval '120 days'),
    ('ольга', 'волкова', '+7 (999) 456-78-90', 'volkova@example.com', 'r0004',
     (select id from auth_user where username = 'reader4'), current_date - interval '90 days'),
    ('сергей', 'соколов', '+7 (999) 567-89-01', 'sokolov@example.com', 'r0005',
     (select id from auth_user where username = 'reader5'), current_date - interval '60 days');

-- 6. вставка выдач книг
-- активные выдачи
insert into library_bookloan (id_book, id_reader, loan_date, due_date, return_date, status, fine_amount) values
    ((select id from library_book where title = 'война и мир'), 
     (select id from library_reader where library_card = 'r0001'),
     current_date - interval '5 days', current_date + interval '9 days', null, 'active', 0.00),
    
    ((select id from library_book where title = 'преступление и наказание'),
     (select id from library_reader where library_card = 'r0002'),
     current_date - interval '3 days', current_date + interval '11 days', null, 'active', 0.00),
    
    ((select id from library_book where title = 'евгений онегин'),
     (select id from library_reader where library_card = 'r0003'),
     current_date - interval '7 days', current_date + interval '7 days', null, 'active', 0.00),
    
    ((select id from library_book where title = 'братья карамазовы'),
     (select id from library_reader where library_card = 'r0004'),
     current_date - interval '6 days', current_date + interval '8 days', null, 'active', 0.00),
    
    ((select id from library_book where title = 'мертвые души'),
     (select id from library_reader where library_card = 'r0005'),
     current_date - interval '2 days', current_date + interval '12 days', null, 'active', 0.00);

-- просроченные выдачи
insert into library_bookloan (id_book, id_reader, loan_date, due_date, return_date, status, fine_amount) values
    ((select id from library_book where title = 'анна каренина'),
     (select id from library_reader where library_card = 'r0001'),
     current_date - interval '20 days', current_date - interval '6 days', null, 'overdue', 60.00),
    
    ((select id from library_book where title = 'капитанская дочка'),
     (select id from library_reader where library_card = 'r0002'),
     current_date - interval '18 days', current_date - interval '4 days', null, 'overdue', 40.00),
    
    ((select id from library_book where title = 'вишневый сад'),
     (select id from library_reader where library_card = 'r0003'),
     current_date - interval '22 days', current_date - interval '8 days', null, 'overdue', 80.00);

-- возвращенные выдачи
insert into library_bookloan (id_book, id_reader, loan_date, due_date, return_date, status, fine_amount) values
    ((select id from library_book where title = 'рассказы'),
     (select id from library_reader where library_card = 'r0001'),
     current_date - interval '30 days', current_date - interval '16 days', current_date - interval '15 days', 'returned', 0.00),
    
    ((select id from library_book where title = 'отцы и дети'),
     (select id from library_reader where library_card = 'r0002'),
     current_date - interval '40 days', current_date - interval '26 days', current_date - interval '25 days', 'returned', 0.00),
    
    ((select id from library_book where title = 'братья карамазовы'),
     (select id from library_reader where library_card = 'r0003'),
     current_date - interval '48 days', current_date - interval '34 days', current_date - interval '33 days', 'returned', 0.00),
    
    ((select id from library_book where title = 'капитанская дочка'),
     (select id from library_reader where library_card = 'r0004'),
     current_date - interval '42 days', current_date - interval '28 days', current_date - interval '27 days', 'returned', 0.00),
    
    ((select id from library_book where title = 'ревизор'),
     (select id from library_reader where library_card = 'r0005'),
     current_date - interval '35 days', current_date - interval '21 days', current_date - interval '20 days', 'returned', 0.00);

-- обновление количества доступных книг
update library_book set available_copies = available_copies - 1, status = case when available_copies - 1 = 0 then 'borrowed' else 'available' end
where id in (
    select distinct id_book from library_bookloan 
    where status in ('active', 'overdue')
);



select * from auth_user