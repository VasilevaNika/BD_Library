"""
Команда для синхронизации ролей из bd.sql с Django
Проверяет, что все роли из базы данных доступны в Django
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import connection


class Command(BaseCommand):
    help = 'Синхронизирует роли из базы данных с Django Groups'

    def handle(self, *args, **options):
        self.stdout.write('Синхронизация ролей...')
        
        # Роли из bd.sql
        expected_roles = ['Библиотекарь', 'Читатель', 'Администратор']
        
        with connection.cursor() as cursor:
            # Проверяем роли в базе данных
            cursor.execute("SELECT name FROM auth_group WHERE name IN %s", (tuple(expected_roles),))
            db_roles = [row[0] for row in cursor.fetchall()]
            
            # Создаем отсутствующие роли в Django
            for role_name in expected_roles:
                if role_name not in db_roles:
                    Group.objects.create(name=role_name)
                    self.stdout.write(self.style.SUCCESS(f'Создана роль: {role_name}'))
                else:
                    # Убеждаемся, что роль существует в Django ORM
                    Group.objects.get_or_create(name=role_name)
                    self.stdout.write(self.style.SUCCESS(f'Роль "{role_name}" уже существует'))
        
        # Показываем статистику
        self.stdout.write('\nТекущие роли:')
        for group in Group.objects.all():
            users_count = group.user_set.count()
            perms_count = group.permissions.count()
            self.stdout.write(f'  - {group.name}: {users_count} пользователей, {perms_count} прав')
        
        self.stdout.write(self.style.SUCCESS('\nСинхронизация завершена!'))

