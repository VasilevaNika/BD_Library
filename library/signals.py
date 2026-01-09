"""
Сигналы Django для истории изменений данных (Пр.4)
"""
from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Book, Author, Reader, Genre, Publisher, BookLoan, DataHistory
import json


def get_model_fields_dict(instance):
    """Получает словарь полей модели"""
    fields = {}
    for field in instance._meta.fields:
        try:
            value = getattr(instance, field.name)
            # Преобразуем даты и другие типы в строки для JSON
            if hasattr(value, 'isoformat'):
                fields[field.name] = value.isoformat()
            elif isinstance(value, (int, float, str, bool)) or value is None:
                fields[field.name] = value
            else:
                fields[field.name] = str(value) if value is not None else None
        except:
            pass
    return fields


@receiver(post_save, sender=Book)
@receiver(post_save, sender=Author)
@receiver(post_save, sender=Reader)
@receiver(post_save, sender=Genre)
@receiver(post_save, sender=Publisher)
@receiver(post_save, sender=BookLoan)
def log_model_changes(sender, instance, created, **kwargs):
    """Логирует изменения в модели"""
    action = 'INSERT' if created else 'UPDATE'
    new_values = get_model_fields_dict(instance)
    
    # Получаем пользователя из текущего запроса (если доступен)
    user = None
    try:
        from threading import local
        thread_local = local()
        if hasattr(thread_local, 'user'):
            user = thread_local.user
    except:
        pass
    
    DataHistory.objects.create(
        table_name=sender._meta.db_table,
        record_id=instance.pk,
        action=action,
        new_values=new_values,
        changed_by=user
    )


@receiver(post_delete, sender=Book)
@receiver(post_delete, sender=Author)
@receiver(post_delete, sender=Reader)
@receiver(post_delete, sender=Genre)
@receiver(post_delete, sender=Publisher)
@receiver(post_delete, sender=BookLoan)
def log_model_deletion(sender, instance, **kwargs):
    """Логирует удаление модели"""
    old_values = get_model_fields_dict(instance)
    
    # Получаем пользователя из текущего запроса (если доступен)
    user = None
    try:
        from threading import local
        thread_local = local()
        if hasattr(thread_local, 'user'):
            user = thread_local.user
    except:
        pass
    
    DataHistory.objects.create(
        table_name=sender._meta.db_table,
        record_id=instance.pk,
        action='DELETE',
        old_values=old_values,
        changed_by=user
    )

