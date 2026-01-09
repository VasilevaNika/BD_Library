"""
URL конфигурация для приложения library
"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('books/', views.book_list, name='book_list'),
    path('books/<int:book_id>/', views.book_detail, name='book_detail'),
    path('books/<int:book_id>/borrow/', views.borrow_book, name='borrow_book'),
    path('books/<int:book_id>/issue/', views.issue_book, name='issue_book'),
    path('authors/', views.author_list, name='author_list'),
    path('authors/<int:author_id>/', views.author_detail, name='author_detail'),
    path('loans/<int:loan_id>/', views.loan_detail, name='loan_detail'),
    path('loans/<int:loan_id>/return/', views.return_book, name='return_book'),
    path('readers/', views.readers_list, name='readers_list'),
    path('readers/<int:reader_id>/books/', views.reader_books, name='reader_books'),
    path('readers/<int:reader_id>/history/', views.reading_history, name='reading_history'),
    path('reports/popular-author/', views.popular_author_month, name='popular_author_month'),
    path('reports/never-borrowed/', views.never_borrowed_books, name='never_borrowed_books'),
    path('history/', views.data_history, name='data_history'),
]

