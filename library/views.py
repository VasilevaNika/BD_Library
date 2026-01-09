"""
Views для веб-интерфейса библиотеки
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import Group
from django.db.models import Q, Count, Sum
from django.contrib import messages
from django.core.paginator import Paginator
from datetime import date, timedelta
from decimal import Decimal

from .models import Book, Author, Reader, Genre, Publisher, BookLoan, DataHistory


def is_librarian(user):
    """Проверка, является ли пользователь библиотекарем"""
    if not user.is_authenticated:
        return False
    return user.groups.filter(name='Библиотекарь').exists() or user.is_staff


def is_reader(user):
    """Проверка, является ли пользователь читателем"""
    if not user.is_authenticated:
        return False
    return user.groups.filter(name='Читатель').exists() or hasattr(user, 'reader_profile')


@login_required
def index(request):
    """Главная страница"""
    context = {}
    
    if is_librarian(request.user):
        # Статистика для библиотекаря/админа
        total_books_count = Book.objects.aggregate(total=Sum('total_copies'))['total'] or 0
        available_books_count = Book.objects.aggregate(total=Sum('available_copies'))['total'] or 0
        borrowed_books_count = total_books_count - available_books_count
        
        context.update({
            'total_books': total_books_count,  # Общее количество экземпляров книг
            'available_books': available_books_count,  # Доступно книг
            'borrowed_books': borrowed_books_count,  # Выдано книг
            'total_readers': Reader.objects.count(),
            'active_loans': BookLoan.objects.filter(status='active').count(),
            'overdue_loans': BookLoan.objects.filter(status='overdue').count(),
        })
    elif is_reader(request.user):
        # Информация для читателя
        try:
            reader = request.user.reader_profile
            context.update({
                'my_loans': BookLoan.objects.filter(reader=reader, status__in=['active', 'overdue']),
                'my_history': BookLoan.objects.filter(reader=reader).order_by('-loan_date')[:10],
            })
        except Reader.DoesNotExist:
            pass
    
    return render(request, 'library/index.html', context)


@login_required
def book_list(request):
    """Список книг с поиском"""
    books = Book.objects.all().select_related('genre', 'publisher').prefetch_related('authors')
    
    # Поиск
    search_query = request.GET.get('search', '')
    search_type = request.GET.get('type', 'title')
    
    if search_query:
        if search_type == 'title':
            books = books.filter(title__icontains=search_query)
        elif search_type == 'author':
            books = books.filter(author__last_name__icontains=search_query) | \
                   books.filter(author__first_name__icontains=search_query) | \
                   books.filter(author__patronymic__icontains=search_query)
        elif search_type == 'genre':
            books = books.filter(genre__name__icontains=search_query)
        elif search_type == 'isbn':
            books = books.filter(isbn__icontains=search_query)
    
    # Фильтрация по жанру
    genre_id = request.GET.get('genre')
    if genre_id:
        books = books.filter(genre_id=genre_id)
    
    # Пагинация
    paginator = Paginator(books, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'search_type': search_type,
        'genres': Genre.objects.all(),
        'selected_genre': int(genre_id) if genre_id else None,
    }
    
    return render(request, 'library/book_list.html', context)


@login_required
def book_detail(request, book_id):
    """Детальная информация о книге"""
    try:
        book = Book.objects.get(pk=book_id)
    except Book.DoesNotExist:
        messages.error(request, f'Книга с ID {book_id} не найдена в базе данных.')
        return redirect('book_list')
    
    can_borrow = book.available_copies > 0 and book.status != 'borrowed'
    
    context = {
        'book': book,
        'can_borrow': can_borrow,
    }
    
    if is_reader(request.user):
        try:
            reader = request.user.reader_profile
            context['has_active_loan'] = BookLoan.objects.filter(
                book=book, 
                reader=reader, 
                status__in=['active', 'overdue']
            ).exists()
        except Reader.DoesNotExist:
            pass
    
    return render(request, 'library/book_detail.html', context)


@login_required
def borrow_book(request, book_id):
    """Читатель берет книгу сам"""
    book = get_object_or_404(Book, pk=book_id)
    
    # Проверяем, что пользователь - читатель
    if not is_reader(request.user):
        messages.error(request, 'Только читатели могут брать книги')
        return redirect('book_detail', book_id=book_id)
    
    try:
        reader = request.user.reader_profile
    except Reader.DoesNotExist:
        messages.error(request, 'Профиль читателя не найден')
        return redirect('book_detail', book_id=book_id)
    
    if request.method == 'POST':
        if book.available_copies <= 0 or book.status == 'borrowed':
            messages.error(request, 'Книга недоступна для выдачи')
            return redirect('book_detail', book_id=book_id)
        
        # Проверяем, нет ли уже активной выдачи этой книги у читателя
        if BookLoan.objects.filter(book=book, reader=reader, status__in=['active', 'overdue']).exists():
            messages.error(request, 'У вас уже есть эта книга')
            return redirect('book_detail', book_id=book_id)
        
        # Создаем выдачу (14 дней по умолчанию)
        due_date = date.today() + timedelta(days=14)
        loan = BookLoan.objects.create(
            book=book,
            reader=reader,
            due_date=due_date,
            status='active'
        )
        
        # Уменьшаем количество доступных экземпляров и обновляем статус
        book.available_copies = max(0, book.available_copies - 1)
        if book.available_copies == 0:
            book.status = 'borrowed'
        book.save()
        
        messages.success(request, f'Книга "{book.title}" успешно взята. Срок возврата: {due_date.strftime("%d.%m.%Y")}')
        return redirect('book_detail', book_id=book_id)
    
    return redirect('book_detail', book_id=book_id)


@login_required
@user_passes_test(is_librarian)
def issue_book(request, book_id):
    """Выдача книги библиотекарем"""
    book = get_object_or_404(Book, pk=book_id)
    
    if request.method == 'POST':
        library_card = request.POST.get('library_card', '').strip()
        days = int(request.POST.get('days', 14))
        
        if not library_card:
            messages.error(request, 'Введите номер читательского билета')
            return render(request, 'library/issue_book.html', {'book': book})
        
        try:
            reader = Reader.objects.get(library_card=library_card)
        except Reader.DoesNotExist:
            messages.error(request, f'Читатель с номером билета "{library_card}" не найден')
            return render(request, 'library/issue_book.html', {'book': book})
        
        if book.available_copies <= 0 or book.status == 'borrowed':
            messages.error(request, 'Книга недоступна для выдачи')
            return redirect('book_detail', book_id=book_id)
        
        # Проверяем, нет ли уже активной выдачи этой книги у читателя
        if BookLoan.objects.filter(book=book, reader=reader, status__in=['active', 'overdue']).exists():
            messages.error(request, 'У читателя уже есть эта книга')
            return redirect('book_detail', book_id=book_id)
        
        # Создаем выдачу
        due_date = date.today() + timedelta(days=days)
        loan = BookLoan.objects.create(
            book=book,
            reader=reader,
            due_date=due_date,
            status='active'
        )
        
        # Уменьшаем количество доступных экземпляров и обновляем статус
        book.available_copies = max(0, book.available_copies - 1)
        if book.available_copies == 0:
            book.status = 'borrowed'
        book.save()
        
        messages.success(request, f'Книга выдана читателю {reader}. Срок возврата: {due_date.strftime("%d.%m.%Y")}')
        return redirect('loan_detail', loan_id=loan.id)
    
    return render(request, 'library/issue_book.html', {'book': book})


@login_required
@user_passes_test(is_librarian)
def return_book(request, loan_id):
    """Возврат книги"""
    loan = get_object_or_404(BookLoan, pk=loan_id)
    
    if request.method == 'POST':
        if loan.status == 'returned':
            messages.error(request, 'Книга уже возвращена')
            return redirect('loan_detail', loan_id=loan_id)
        
        # Обновляем выдачу
        loan.return_date = date.today()
        loan.status = 'returned'
        loan.fine_amount = loan.calculate_fine()
        loan.save()
        
        # Увеличиваем количество доступных экземпляров и обновляем статус
        loan.book.available_copies += 1
        if loan.book.available_copies > 0:
            loan.book.status = 'available'
        loan.book.save()
        
        if loan.fine_amount > 0:
            messages.warning(request, f'Книга возвращена. Штраф: {loan.fine_amount} руб.')
        else:
            messages.success(request, 'Книга возвращена')
        
        return redirect('loan_detail', loan_id=loan_id)
    
    return render(request, 'library/return_book.html', {'loan': loan})


@login_required
def loan_detail(request, loan_id):
    """Детальная информация о выдаче"""
    loan = get_object_or_404(BookLoan, pk=loan_id)
    
    # Проверка прав доступа
    if not is_librarian(request.user):
        try:
            if request.user.reader_profile != loan.reader:
                messages.error(request, 'У вас нет доступа к этой информации')
                return redirect('index')
        except Reader.DoesNotExist:
            messages.error(request, 'У вас нет доступа к этой информации')
            return redirect('index')
    
    context = {
        'loan': loan,
        'current_fine': loan.calculate_fine(),
    }
    
    return render(request, 'library/loan_detail.html', context)


@login_required
@user_passes_test(is_librarian)
def reader_books(request, reader_id):
    """Книги на руках у читателя (Пр.1 - ключевой запрос)"""
    reader = get_object_or_404(Reader, pk=reader_id)
    loans = BookLoan.objects.filter(reader=reader, status__in=['active', 'overdue']).select_related('book', 'book__author')
    
    # Рассчитываем текущие штрафы для каждой выдачи
    for loan in loans:
        loan.current_fine = loan.calculate_fine()
        if loan.due_date and loan.status == 'overdue':
            loan.days_overdue = (date.today() - loan.due_date).days
        else:
            loan.days_overdue = 0
    
    context = {
        'reader': reader,
        'loans': loans,
    }
    
    return render(request, 'library/reader_books.html', context)


@login_required
@user_passes_test(is_librarian)
def popular_author_month(request):
    """Самый популярный автор месяца (Пр.1 - ключевой запрос)"""
    month = int(request.GET.get('month', date.today().month))
    year = int(request.GET.get('year', date.today().year))
    
    # Подсчитываем выдачи по авторам за месяц
    authors = Author.objects.filter(
        books__loans__loan_date__year=year,
        books__loans__loan_date__month=month
    ).annotate(
        loan_count=Count('books__loans')
    ).order_by('-loan_count')[:10]
    
    context = {
        'authors': authors,
        'month': month,
        'year': year,
    }
    
    return render(request, 'library/popular_author_month.html', context)


@login_required
@user_passes_test(is_librarian)
def never_borrowed_books(request):
    """Книги, которые никогда не брали (Пр.1 - ключевой запрос)"""
    # Книги, у которых нет ни одной выдачи
    books = Book.objects.annotate(
        loan_count=Count('loans')
    ).filter(loan_count=0)
    
    paginator = Paginator(books, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'library/never_borrowed_books.html', context)


@login_required
@user_passes_test(is_librarian)
def reading_history(request, reader_id):
    """История чтения для читателя"""
    reader = get_object_or_404(Reader, pk=reader_id)
    loans = BookLoan.objects.filter(reader=reader).order_by('-loan_date')
    
    paginator = Paginator(loans, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'reader': reader,
        'page_obj': page_obj,
    }
    
    return render(request, 'library/reading_history.html', context)


@login_required
@user_passes_test(is_librarian)
def readers_list(request):
    """Список всех читателей для админа"""
    readers = Reader.objects.all().select_related('user').order_by('library_card')
    
    # Поиск
    search_query = request.GET.get('search', '')
    if search_query:
        readers = readers.filter(
            Q(library_card__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    # Подсчитываем активные выдачи для каждого читателя
    for reader in readers:
        reader.active_loans_count = BookLoan.objects.filter(
            reader=reader, 
            status__in=['active', 'overdue']
        ).count()
        reader.overdue_loans_count = BookLoan.objects.filter(
            reader=reader, 
            status='overdue'
        ).count()
    
    # Пагинация
    paginator = Paginator(readers, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'total_readers': Reader.objects.count(),
    }
    
    return render(request, 'library/readers_list.html', context)


@login_required
def author_list(request):
    """Список всех авторов"""
    authors = Author.objects.all().order_by('last_name', 'first_name')
    
    # Поиск
    search_query = request.GET.get('search', '')
    if search_query:
        authors = authors.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(patronymic__icontains=search_query)
        )
    
    # Подсчитываем количество книг для каждого автора
    for author in authors:
        author.books_count = Book.objects.filter(author=author).count()
        author.available_books_count = Book.objects.filter(
            author=author, 
            status='available'
        ).count()
    
    # Пагинация
    paginator = Paginator(authors, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'total_authors': Author.objects.count(),
    }
    
    return render(request, 'library/author_list.html', context)


@login_required
def author_detail(request, author_id):
    """Детальная информация об авторе и его книги"""
    author = get_object_or_404(Author, pk=author_id)
    
    # Получаем все книги этого автора
    books = Book.objects.filter(author=author).select_related('genre', 'publisher').order_by('title')
    
    # Статистика по книгам автора
    total_books = books.count()
    available_books = books.filter(status='available').count()
    borrowed_books = books.filter(status='borrowed').count()
    
    # Подсчитываем общее количество экземпляров
    total_copies = books.aggregate(total=Sum('total_copies'))['total'] or 0
    available_copies = books.aggregate(total=Sum('available_copies'))['total'] or 0
    
    # Пагинация книг
    paginator = Paginator(books, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'author': author,
        'page_obj': page_obj,
        'total_books': total_books,
        'available_books': available_books,
        'borrowed_books': borrowed_books,
        'total_copies': total_copies,
        'available_copies': available_copies,
    }
    
    return render(request, 'library/author_detail.html', context)


@login_required
@user_passes_test(is_librarian)
def data_history(request):
    """История изменений данных"""
    # Начинаем с базового запроса
    history = DataHistory.objects.all().select_related('changed_by')
    
    # Фильтрация
    table_name = request.GET.get('table', '').strip()
    if table_name:
        history = history.filter(table_name=table_name)
    
    action = request.GET.get('action', '').strip()
    if action:
        history = history.filter(action=action)
    
    # Сортировка после фильтрации для стабильности пагинации
    # Используем id как вторичный ключ сортировки для гарантии стабильности
    history = history.order_by('-changed_at', '-id')
    
    # Создаем пагинатор
    paginator = Paginator(history, 50)
    page_number = request.GET.get('page', '1')
    
    try:
        page_number = int(page_number)
        if page_number < 1:
            page_number = 1
    except (ValueError, TypeError):
        page_number = 1
    
    try:
        page_obj = paginator.get_page(page_number)
    except:
        page_obj = paginator.get_page(1)
    
    context = {
        'page_obj': page_obj,
        'tables': DataHistory.objects.values_list('table_name', flat=True).distinct().order_by('table_name'),
        'selected_table': table_name,
        'selected_action': action,
    }
    
    return render(request, 'library/data_history.html', context)

