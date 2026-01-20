from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.db.models import Q
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import Equipment, EquipmentType, MaintenanceRecord
from .forms import EquipmentForm, EquipmentSearchForm
from apps.documents.models import Document


class EquipmentListView(LoginRequiredMixin, ListView):
    """Список оборудования"""
    model = Equipment
    template_name = 'equipment/equipment_list.html'
    context_object_name = 'equipment_list'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Equipment.objects.filter(is_active=True).select_related(
            'equipment_type', 'backup_equipment', 'created_by'
        ).prefetch_related('parameters')
        
        # Поиск
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(inventory_number__icontains=search_query) |
                Q(serial_number__icontains=search_query) |
                Q(manufacturer__icontains=search_query) |
                Q(description__icontains=search_query)
            )
        
        # Фильтрация по типу
        equipment_type = self.request.GET.get('type')
        if equipment_type:
            queryset = queryset.filter(equipment_type_id=equipment_type)
        
        # Фильтрация по статусу
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Фильтрация по КРУ
        bay = self.request.GET.get('bay')
        if bay:
            queryset = queryset.filter(bay=bay)
        
        # Сортировка
        sort_by = self.request.GET.get('sort', 'bay')
        if sort_by in ['name', 'inventory_number', 'bay', 'cell', 'position', 'status', 'installation_date']:
            if sort_by.startswith('-'):
                field = sort_by[1:]
                queryset = queryset.order_by(f'-{field}')
            else:
                queryset = queryset.order_by(sort_by)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['equipment_types'] = EquipmentType.objects.all()
        context['status_choices'] = Equipment.STATUS_CHOICES
        context['bays'] = Equipment.objects.filter(bay__isnull=False).values_list('bay', flat=True).distinct()
        context['total_count'] = Equipment.objects.filter(is_active=True).count()
        
        # Статистика по статусам
        status_stats = {}
        for status_code, status_name in Equipment.STATUS_CHOICES:
            count = Equipment.objects.filter(status=status_code, is_active=True).count()
            if count > 0:
                status_stats[status_code] = {
                    'name': status_name,
                    'count': count,
                    'class': self._get_status_class(status_code)
                }
        context['status_stats'] = status_stats
        
        return context
    
    def _get_status_class(self, status_code):
        """Получить CSS класс для статуса"""
        classes = {
            'operational': 'success',
            'reserve': 'info',
            'repair': 'warning',
            'decommissioned': 'danger',
            'project': 'secondary',
        }
        return classes.get(status_code, 'secondary')


class EquipmentDetailView(LoginRequiredMixin, DetailView):
    """Детальная информация об оборудовании"""
    model = Equipment
    template_name = 'equipment/equipment_detail.html'
    context_object_name = 'equipment'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Получаем связанные документы
        context['documents'] = Document.objects.filter(equipment=self.object).select_related('category')
        
        # Получаем записи ТО
        context['maintenance_records'] = MaintenanceRecord.objects.filter(
            equipment=self.object
        ).order_by('-date')[:10]
        
        # Получаем параметры
        context['important_parameters'] = self.object.parameters.filter(is_important=True)
        context['other_parameters'] = self.object.parameters.filter(is_important=False)
        
        # Проверяем, требуется ли ТО
        context['needs_maintenance'] = self.object.needs_maintenance()
        
        return context


class EquipmentCreateView(LoginRequiredMixin, CreateView):
    """Создание нового оборудования"""
    model = Equipment
    form_class = EquipmentForm
    template_name = 'equipment/equipment_form.html'
    success_url = reverse_lazy('equipment:list')
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.updated_by = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, f'Оборудование "{form.instance.name}" успешно создано')
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Добавление нового оборудования'
        return context


class EquipmentUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование оборудования"""
    model = Equipment
    form_class = EquipmentForm
    template_name = 'equipment/equipment_form.html'
    
    def get_success_url(self):
        return reverse_lazy('equipment:detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, f'Оборудование "{form.instance.name}" успешно обновлено')
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Редактирование оборудования: {self.object.name}'
        return context


class EquipmentDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление оборудования"""
    model = Equipment
    template_name = 'equipment/equipment_confirm_delete.html'
    success_url = reverse_lazy('equipment:list')
    
    def delete(self, request, *args, **kwargs):
        response = super().delete(request, *args, **kwargs)
        messages.success(request, 'Оборудование успешно удалено')
        return response


def equipment_statistics(request):
    """Статистика по оборудованию"""
    from django.db.models import Count, Q
    from datetime import date
    
    stats = {
        'total': Equipment.objects.filter(is_active=True).count(),
        'by_status': {},
        'by_type': {},
        'needs_maintenance': 0,
        'recently_installed': 0,
    }
    
    # Статистика по статусам
    for status_code, status_name in Equipment.STATUS_CHOICES:
        count = Equipment.objects.filter(status=status_code, is_active=True).count()
        if count > 0:
            stats['by_status'][status_code] = {
                'name': status_name,
                'count': count,
                'percentage': round((count / stats['total'] * 100), 1) if stats['total'] > 0 else 0
            }
    
    # Статистика по типам
    type_stats = Equipment.objects.filter(
        is_active=True, equipment_type__isnull=False
    ).values('equipment_type__name').annotate(
        count=Count('id')
    ).order_by('-count')[:10]
    
    stats['by_type'] = list(type_stats)
    
    # Оборудование, требующее ТО
    today = date.today()
    stats['needs_maintenance'] = Equipment.objects.filter(
        Q(next_maintenance__lte=today) | Q(next_maintenance__isnull=True),
        is_active=True,
        status__in=['operational', 'reserve']
    ).count()
    
    # Недавно установленное оборудование (последние 2 года)
    two_years_ago = date(today.year - 2, today.month, today.day)
    stats['recently_installed'] = Equipment.objects.filter(
        installation_date__gte=two_years_ago,
        is_active=True
    ).count()
    
    # Оборудование по КРУ
    bay_stats = Equipment.objects.filter(
        is_active=True, bay__isnull=False
    ).values('bay').annotate(
        count=Count('id')
    ).order_by('-count')[:10]
    
    stats['by_bay'] = list(bay_stats)
    
    return JsonResponse(stats)


@require_POST
def update_maintenance(request, pk):
    """Обновить дату ТО для оборудования"""
    equipment = get_object_or_404(Equipment, pk=pk)
    
    try:
        from datetime import date
        maintenance_date = date.fromisoformat(request.POST.get('date'))
        
        # Создаем запись ТО
        MaintenanceRecord.objects.create(
            equipment=equipment,
            maintenance_type='scheduled',
            date=maintenance_date,
            performed_by=request.user.get_full_name() or request.user.username,
            description='Плановое техническое обслуживание',
            created_by=request.user
        )
        
        # Обновляем оборудование
        equipment.last_maintenance = maintenance_date
        equipment.next_maintenance = equipment.calculate_next_maintenance()
        equipment.save()
        
        return JsonResponse({
            'status': 'success',
            'message': 'Дата ТО обновлена',
            'last_maintenance': equipment.last_maintenance.isoformat() if equipment.last_maintenance else None,
            'next_maintenance': equipment.next_maintenance.isoformat() if equipment.next_maintenance else None
        })
    
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Ошибка: {str(e)}'
        }, status=400)


def equipment_documents(request, pk):
    """Получить документы для оборудования"""
    equipment = get_object_or_404(Equipment, pk=pk)
    documents = Document.objects.filter(equipment=equipment).values(
        'id', 'title', 'doc_number', 'doc_type', 'upload_date', 'is_indexed'
    )
    
    return JsonResponse({
        'equipment_id': equipment.id,
        'equipment_name': equipment.name,
        'documents': list(documents)
    })