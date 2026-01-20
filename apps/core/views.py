from django.shortcuts import render
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from datetime import datetime, timedelta

from apps.documents.models import Document
from apps.equipment.models import Equipment


class DashboardView(LoginRequiredMixin, TemplateView):
    """Главная страница с дашбордом"""
    template_name = 'core/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Базовая статистика
        context['total_documents'] = Document.objects.count()
        context['total_equipment'] = Equipment.objects.count()
        context['indexed_documents'] = Document.objects.filter(is_indexed=True).count()
        
        # Документы по типам
        document_types = Document.objects.values('doc_type').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        context['document_types'] = document_types
        
        # Последние документы
        context['recent_documents'] = Document.objects.order_by('-upload_date')[:10]
        
        # Активность за последние 7 дней
        last_week = datetime.now() - timedelta(days=7)
        recent_activity = Document.objects.filter(
            upload_date__gte=last_week
        ).values('upload_date__date').annotate(
            count=Count('id')
        ).order_by('upload_date__date')
        context['recent_activity'] = recent_activity
        
        # Процент индексированных документов
        if context['total_documents'] > 0:
            context['indexed_percentage'] = round(
                (context['indexed_documents'] / context['total_documents']) * 100, 1
            )
        else:
            context['indexed_percentage'] = 0
        
        return context


class HomeView(TemplateView):
    """Домашняя страница для неавторизованных пользователей"""
    template_name = 'core/home.html'
    
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            from django.shortcuts import redirect
            return redirect('core:dashboard')
        return super().dispatch(request, *args, **kwargs)


class AboutView(TemplateView):
    """Страница о проекте"""
    template_name = 'core/about.html'