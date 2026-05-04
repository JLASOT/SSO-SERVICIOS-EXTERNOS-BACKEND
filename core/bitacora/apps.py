from django.apps import AppConfig


class BitacoraConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core.bitacora'
    verbose_name = 'Bitácora de Actividades'

    def ready(self):
        """
        Se ejecuta cuando Django termina de cargar.
        Conecta automáticamente los signals a los modelos de las apps
        configuradas en AUDITORIA_APPS_MODELOS en settings.py.

        Ejemplo de configuración en settings.py:
            AUDITORIA_APPS_MODELOS = ['seguimiento', 'rrhh', 'finanzas']
        """
        from django.conf import settings
        from django.apps import apps as django_apps
        from .signals import capturar_estado_antes, capturar_eliminado
        from django.db.models.signals import pre_save, pre_delete

        apps_a_auditar = getattr(settings, 'AUDITORIA_APPS_MODELOS', [])

        for app_label in apps_a_auditar:
            try:
                app_config = django_apps.get_app_config(app_label)
                for model in app_config.get_models():
                    pre_save.connect(capturar_estado_antes, sender=model)
                    pre_delete.connect(capturar_eliminado, sender=model)
            except LookupError:
                pass  # App no encontrada — ignorar silenciosamente