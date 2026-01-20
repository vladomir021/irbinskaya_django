from django.apps import AppConfig


class EquipmentConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.equipment'
    verbose_name = 'Оборудование'
    
    def ready(self):
        # Import signals
        import apps.equipment.signals