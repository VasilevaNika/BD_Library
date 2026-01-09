"""
Модели для информационной системы библиотеки
6 сущностей в 3NF: Книги, Авторы, Читатели, Жанры, Издательства, Выдача книг
Соответствует схеме БД с enum типами
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from decimal import Decimal
from datetime import date, timedelta


# Enum типы для статусов
class BookStatus(models.TextChoices):
    AVAILABLE = 'available', 'Доступна'
    BORROWED = 'borrowed', 'Выдана'
    LOST = 'lost', 'Утеряна'


class LoanStatus(models.TextChoices):
    ACTIVE = 'active', 'Активна'
    RETURNED = 'returned', 'Возвращена'
    OVERDUE = 'overdue', 'Просрочена'


class Genre(models.Model):
    """Жанр книги"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Название жанра")
    description = models.TextField(blank=True, verbose_name="Описание")
    
    class Meta:
        verbose_name = "Жанр"
        verbose_name_plural = "Жанры"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Publisher(models.Model):
    """Издательство"""
    name = models.CharField(max_length=200, unique=True, verbose_name="Название издательства")
    city = models.CharField(max_length=100, blank=True, verbose_name="Город")
    # Дополнительные поля для совместимости
    address = models.TextField(blank=True, verbose_name="Адрес")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    email = models.EmailField(blank=True, verbose_name="Email")
    
    class Meta:
        verbose_name = "Издательство"
        verbose_name_plural = "Издательства"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Author(models.Model):
    """Автор книги"""
    first_name = models.CharField(max_length=100, verbose_name="Имя")
    last_name = models.CharField(max_length=100, verbose_name="Фамилия")
    patronymic = models.CharField(max_length=100, default='', verbose_name="Отчество")
    birth_year = models.IntegerField(null=True, blank=True, verbose_name="Год рождения")
    
    class Meta:
        verbose_name = "Автор"
        verbose_name_plural = "Авторы"
        ordering = ['last_name', 'first_name']
        unique_together = [['first_name', 'last_name', 'patronymic']]
    
    def __str__(self):
        return f"{self.last_name} {self.first_name} {self.patronymic}"
    
    @property
    def full_name(self):
        return str(self)


class Reader(models.Model):
    """Читатель"""
    first_name = models.CharField(max_length=100, blank=True, verbose_name="Имя")
    last_name = models.CharField(max_length=100, blank=True, verbose_name="Фамилия")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    email = models.EmailField(blank=True, verbose_name="Email")
    library_card = models.CharField(max_length=20, unique=True, verbose_name="Номер читательского билета")
    # Дополнительные поля для совместимости с Django User
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reader_profile', verbose_name="Пользователь")
    address = models.TextField(blank=True, verbose_name="Адрес")
    registration_date = models.DateField(auto_now_add=True, verbose_name="Дата регистрации")
    
    class Meta:
        verbose_name = "Читатель"
        verbose_name_plural = "Читатели"
        ordering = ['library_card']
    
    def __str__(self):
        if self.user:
            return f"{self.library_card} - {self.user.get_full_name() or self.user.username}"
        return f"{self.library_card} - {self.last_name} {self.first_name}"
    
    def save(self, *args, **kwargs):
        # Автоматически генерируем номер билета, если его нет
        if not self.library_card:
            # Генерируем уникальный номер билета
            import random
            while True:
                card_number = f"R{random.randint(1000, 9999)}"
                if not Reader.objects.filter(library_card=card_number).exists():
                    self.library_card = card_number
                    break
        super().save(*args, **kwargs)


class Book(models.Model):
    """Книга"""
    title = models.CharField(max_length=300, verbose_name="Название")
    genre = models.ForeignKey(Genre, on_delete=models.PROTECT, related_name='books', verbose_name="Жанр", db_column='id_genre')
    author = models.ForeignKey(Author, on_delete=models.PROTECT, related_name='books', verbose_name="Автор", db_column='id_author', null=True, blank=True)
    publisher = models.ForeignKey(Publisher, on_delete=models.PROTECT, related_name='books', verbose_name="Издательство", db_column='id_publisher')
    publish_year = models.IntegerField(null=True, blank=True, verbose_name="Год издания")
    status = models.CharField(max_length=20, choices=BookStatus.choices, default=BookStatus.AVAILABLE, verbose_name="Статус")
    # Дополнительные поля для совместимости
    isbn = models.CharField(max_length=20, unique=True, blank=True, null=True, verbose_name="ISBN")
    authors = models.ManyToManyField(Author, related_name='books_m2m', blank=True, verbose_name="Авторы (множественные)")
    publication_year = models.IntegerField(null=True, blank=True, verbose_name="Год издания (старое)")
    pages = models.IntegerField(validators=[MinValueValidator(1)], null=True, blank=True, verbose_name="Количество страниц")
    total_copies = models.IntegerField(validators=[MinValueValidator(0)], default=1, verbose_name="Всего экземпляров")
    available_copies = models.IntegerField(validators=[MinValueValidator(0)], default=1, verbose_name="Доступно экземпляров")
    description = models.TextField(blank=True, verbose_name="Описание")
    
    class Meta:
        verbose_name = "Книга"
        verbose_name_plural = "Книги"
        ordering = ['title']
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        year = self.publish_year or self.publication_year or 'н/д'
        return f"{self.title} ({year})"
    
    def save(self, *args, **kwargs):
        # Синхронизация полей
        if self.publication_year and not self.publish_year:
            self.publish_year = self.publication_year
        elif self.publish_year and not self.publication_year:
            self.publication_year = self.publish_year
        # При создании книги, available_copies = total_copies
        if not self.pk:
            self.available_copies = self.total_copies
            if not self.status:
                self.status = BookStatus.AVAILABLE
        # Обновление статуса на основе доступности
        if self.available_copies > 0 and self.status == BookStatus.BORROWED:
            self.status = BookStatus.AVAILABLE
        elif self.available_copies == 0 and self.status == BookStatus.AVAILABLE:
            self.status = BookStatus.BORROWED
        super().save(*args, **kwargs)


class BookLoan(models.Model):
    """Выдача книги"""
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name='loans', verbose_name="Книга", db_column='id_book')
    reader = models.ForeignKey(Reader, on_delete=models.PROTECT, related_name='loans', verbose_name="Читатель", db_column='id_reader')
    loan_date = models.DateField(auto_now_add=True, verbose_name="Дата выдачи")
    return_date = models.DateField(null=True, blank=True, verbose_name="Дата возврата")
    status = models.CharField(max_length=20, choices=LoanStatus.choices, default=LoanStatus.ACTIVE, verbose_name="Статус")
    # Дополнительные поля для совместимости
    due_date = models.DateField(null=True, blank=True, verbose_name="Срок возврата")
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), 
                                     validators=[MinValueValidator(Decimal('0.00'))], verbose_name="Сумма штрафа")
    
    class Meta:
        verbose_name = "Выдача книги"
        verbose_name_plural = "Выдачи книг"
        ordering = ['-loan_date']
        indexes = [
            models.Index(fields=['reader', 'status']),
            models.Index(fields=['loan_date', 'status']),
        ]
    
    def __str__(self):
        return f"{self.book.title} → {self.reader} ({self.loan_date})"
    
    def calculate_fine(self):
        """Рассчитывает штраф за просрочку"""
        if self.status == LoanStatus.RETURNED and self.return_date and self.due_date:
            if self.return_date > self.due_date:
                days_overdue = (self.return_date - self.due_date).days
                fine = Decimal(days_overdue) * Decimal('10.00')
                return fine
        elif self.status == LoanStatus.OVERDUE and self.due_date:
            days_overdue = (date.today() - self.due_date).days
            fine = Decimal(days_overdue) * Decimal('10.00')
            return fine
        return Decimal('0.00')
    
    def save(self, *args, **kwargs):
        # Автоматическое обновление статуса
        if self.return_date:
            self.status = LoanStatus.RETURNED
        elif self.due_date and date.today() > self.due_date:
            self.status = LoanStatus.OVERDUE
        elif not self.return_date:
            self.status = LoanStatus.ACTIVE
        
        # Автоматический расчет штрафа при сохранении
        if self.status == LoanStatus.RETURNED or self.status == LoanStatus.OVERDUE:
            self.fine_amount = self.calculate_fine()
        super().save(*args, **kwargs)


class DataHistory(models.Model):
    """История изменений данных (для Пр.4)"""
    table_name = models.CharField(max_length=100, verbose_name="Название таблицы")
    record_id = models.IntegerField(verbose_name="ID записи")
    action = models.CharField(max_length=10, choices=[('INSERT', 'Вставка'), ('UPDATE', 'Обновление'), ('DELETE', 'Удаление')], 
                             verbose_name="Действие")
    old_values = models.JSONField(null=True, blank=True, verbose_name="Старые значения")
    new_values = models.JSONField(null=True, blank=True, verbose_name="Новые значения")
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Изменено пользователем")
    changed_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата изменения")
    
    class Meta:
        verbose_name = "История изменений"
        verbose_name_plural = "История изменений"
        ordering = ['-changed_at']
        indexes = [
            models.Index(fields=['table_name', 'record_id']),
        ]
    
    def __str__(self):
        return f"{self.table_name}.{self.record_id} - {self.action} ({self.changed_at})"

