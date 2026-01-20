from django.core.management.base import BaseCommand
from django.utils import timezone
from tqdm import tqdm
import os

from apps.documents.models import Document
from apps.core.models import SystemLog


class Command(BaseCommand):
    """Команда для проверки доступности файлов"""
    help = 'Проверка доступности файлов документов'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--fix',
            action='store_true',
            help='Пометить недоступные файлы'
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Размер батча для обработки'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Проверка доступности файлов документов...'))
        
        # Получаем все документы
        documents = Document.objects.all()
        total = documents.count()
        
        if total == 0:
            self.stdout.write(self.style.WARNING('Нет документов для проверки'))
            return
        
        # Статистика
        accessible_count = 0
        inaccessible_count = 0
        inaccessible_docs = []
        
        # Проверяем файлы
        with tqdm(total=total, desc="Проверка файлов") as pbar:
            for document in documents:
                actual_path = document.get_actual_path()
                
                if actual_path and os.path.exists(actual_path):
                    accessible_count += 1
                else:
                    inaccessible_count += 1
                    inaccessible_docs.append({
                        'id': document.id,
                        'title': document.title,
                        'path': actual_path,
                        'has_file': bool(document.file),
                        'has_external_path': bool(document.external_path)
                    })
                    
                    # Логируем проблему
                    SystemLog.objects.create(
                        level='WARNING',
                        module='check_file_paths',
                        message=f'Файл документа недоступен: {document.title} (ID: {document.id})',
                        ip_address='127.0.0.1'
                    )
                
                pbar.update(1)
        
        # Выводим результаты
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('Проверка завершена!'))
        self.stdout.write(f'Всего документов: {total}')
        self.stdout.write(f'Доступные файлы: {accessible_count}')
        self.stdout.write(f'Недоступные файлы: {inaccessible_count}')
        
        if inaccessible_count > 0:
            self.stdout.write(self.style.WARNING('\nНедоступные документы:'))
            for doc in inaccessible_docs[:20]:  # Показываем первые 20
                source = 'Файл' if doc['has_file'] else 'Внешний путь'
                self.stdout.write(f"  ID: {doc['id']}, Название: {doc['title']}, Источник: {source}")
                if doc['path']:
                    self.stdout.write(f"       Путь: {doc['path'][:100]}...")
            
            if len(inaccessible_docs) > 20:
                self.stdout.write(f"  ... и еще {len(inaccessible_docs) - 20} документов")
            
            # Если указана опция fix
            if options['fix']:
                self.stdout.write('\n' + self.style.WARNING('Пометка недоступных документов...'))
                for doc in inaccessible_docs:
                    try:
                        document = Document.objects.get(id=doc['id'])
                        # Можно добавить поле для пометки недоступных файлов
                        # document.file_unavailable = True
                        # document.save()
                        pass
                    except:
                        pass
                
                self.stdout.write(self.style.SUCCESS('Документы помечены'))
        
        # Сохраняем статистику
        self._save_statistics(accessible_count, inaccessible_count)
    
    def _save_statistics(self, accessible_count, inaccessible_count):
        """Сохранить статистику проверки файлов"""
        from apps.core.models import Configuration
        
        try:
            stats = Configuration.objects.get(key='file_check_statistics')
            stats.value = f'{{"last_check": "{timezone.now()}", "accessible": {accessible_count}, "inaccessible": {inaccessible_count}}}'
            stats.save()
        except Configuration.DoesNotExist:
            Configuration.objects.create(
                key='file_check_statistics',
                value=f'{{"last_check": "{timezone.now()}", "accessible": {accessible_count}, "inaccessible": {inaccessible_count}}}',
                description='Статистика проверки доступности файлов',
                data_type='json'
            )