"""
Módulo reutilizable para generación automática de permisos en Django + Strawberry GraphQL.

Uso:
1. Copiar la carpeta 'core/permissions' a tu proyecto
2. Agregar 'core.permissions' a INSTALLED_APPS
3. Configurar en settings.py:
   
   PERMISSIONS_CONFIG = {
       'apps_to_scan': ['apps.seguimiento', 'apps.admin'],
       'auto_generate': False,  # True para generar al iniciar
   }

4. Decorar tus clases Mutation/Query:
   
   @auto_permisos(recurso='tramite', escanear_metodos=True)
   class Mutation:
       ...

5. Ejecutar: python manage.py generar_permisos
"""

from .decorators import auto_permisos

# No importamos Permiso aquí para evitar problemas de inicialización
# Usa: from core.permissions.models import Permiso

__all__ = ['auto_permisos']

# Lazy import para cuando se necesite
def get_permiso_model():
    """Importación perezosa del modelo Permiso"""
    from .models import Permiso
    return Permiso