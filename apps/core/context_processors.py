from .models import ProjectInfo


def project_info(request):
    """Добавляет информацию о проекте в контекст шаблонов"""
    try:
        project_info = ProjectInfo.objects.first()
        if not project_info:
            project_info = ProjectInfo.objects.create(
                name='Цифровая платформа подстанции',
                version='1.0.0'
            )
    except:
        project_info = None
    
    return {
        'project_info': project_info,
        'project_name': 'Цифровая платформа Ирбинская',
        'project_version': '1.0.0',
    }