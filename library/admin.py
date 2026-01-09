"""
Административный интерфейс Django
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.contrib.auth.models import User, Group
from .models import Book, Author, Reader, Genre, Publisher, BookLoan, DataHistory


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email']
    search_fields = ['name', 'email']


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ['last_name', 'first_name', 'patronymic', 'birth_year']
    search_fields = ['last_name', 'first_name']
    list_filter = ['birth_year']


@admin.register(Reader)
class ReaderAdmin(admin.ModelAdmin):
    list_display = ['library_card', 'user', 'phone', 'registration_date']
    search_fields = ['library_card', 'user__username', 'user__first_name', 'user__last_name']
    list_filter = ['registration_date']
    raw_id_fields = ['user']


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['title', 'isbn', 'publication_year', 'total_copies', 'available_copies', 'genre', 'publisher']
    search_fields = ['title', 'isbn']
    list_filter = ['genre', 'publisher', 'publication_year']
    filter_horizontal = ['authors']
    readonly_fields = ['available_copies']


@admin.register(BookLoan)
class BookLoanAdmin(admin.ModelAdmin):
    list_display = ['book', 'reader', 'loan_date', 'due_date', 'return_date', 'status', 'fine_amount']
    search_fields = ['book__title', 'reader__library_card', 'reader__user__username']
    list_filter = ['status', 'loan_date', 'due_date']
    raw_id_fields = ['book', 'reader']
    readonly_fields = ['fine_amount']
    date_hierarchy = 'loan_date'


@admin.register(DataHistory)
class DataHistoryAdmin(admin.ModelAdmin):
    list_display = ['table_name', 'record_id', 'action', 'changed_by', 'changed_at']
    list_filter = ['action', 'table_name', 'changed_at']
    search_fields = ['table_name', 'record_id']
    readonly_fields = ['table_name', 'record_id', 'action', 'old_values', 'new_values', 'changed_by', 'changed_at']
    date_hierarchy = 'changed_at'


# Настройка админ-панели для ролей (Groups)
# Группы уже доступны в Django admin, но улучшаем интерфейс
admin.site.unregister(Group)  # Отменяем стандартную регистрацию


@admin.register(Group)
class CustomGroupAdmin(GroupAdmin):
    """Кастомная админ-панель для управления ролями"""
    list_display = ['name', 'get_permissions_count', 'get_users_count']
    search_fields = ['name']
    filter_horizontal = ['permissions']
    
    def get_permissions_count(self, obj):
        """Количество прав у роли"""
        return obj.permissions.count()
    get_permissions_count.short_description = 'Количество прав'
    
    def get_users_count(self, obj):
        """Количество пользователей в роли"""
        return obj.user_set.count()
    get_users_count.short_description = 'Пользователей'
    
    def get_queryset(self, request):
        """Показываем только роли библиотеки"""
        qs = super().get_queryset(request)
        # Можно фильтровать только роли библиотеки, если нужно
        return qs