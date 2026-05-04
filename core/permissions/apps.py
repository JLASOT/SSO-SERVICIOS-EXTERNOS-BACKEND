from django.apps import AppConfig
from django.conf import settings

class PermissionsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core.permissions'
    verbose_name = 'Sistema de Permisos Automático'

    def ready(self):
        """Se ejecuta cuando Django inicia"""
        import sys
        
        # Verificamos si está habilitado en settings
        config = getattr(settings, 'PERMISSIONS_CONFIG', {})
        auto_generate = config.get('auto_generate', False)
        
        if not auto_generate:
            return
        
        # Solo ejecutamos en runserver
        if 'runserver' in sys.argv or 'gunicorn' in sys.argv[0]:
            from django.db import connection
            from django.db.utils import OperationalError, ProgrammingError
            
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT 1 FROM information_schema.tables WHERE table_name='permisos'"
                    )
                    if cursor.fetchone():
                        from .services import PermisoService
                        PermisoService.escanear_y_generar_permisos(verbose=False)
                        
            except (OperationalError, ProgrammingError):
                pass
            except Exception:
                pass


# Para Django < 3.2
default_app_config = 'core.permissions.apps.PermissionsConfig'