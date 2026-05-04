import inspect
import importlib
from typing import List, Tuple, Type
from django.conf import settings

class PermissionScanner:
    """Escanea módulos de GraphQL buscando clases decoradas con @auto_permisos"""
    
    @staticmethod
    def get_apps_to_scan() -> List[str]:
        """Obtiene la lista de apps a escanear desde settings"""
        config = getattr(settings, 'PERMISSIONS_CONFIG', {})
        return config.get('apps_to_scan', [])
    
    @staticmethod
    def find_decorated_classes() -> List[Tuple[str, Type]]:
        """
        Busca todas las clases decoradas con @auto_permisos en los módulos configurados.
        
        Returns:
            Lista de tuplas (nombre_clase, clase)
        """
        clases_encontradas = []
        apps = PermissionScanner.get_apps_to_scan()
        
        for app_name in apps:
            # Intentamos importar mutations.py
            try:
                mutations_module = importlib.import_module(f"{app_name}.graphql.mutations")
                clases_encontradas.extend(
                    PermissionScanner._extract_classes_from_module(mutations_module, 'Mutation')
                )
            except (ImportError, AttributeError) as e:
                print(f"  ⚠️  No se pudo importar {app_name}.graphql.mutations: {e}")
            
            # Intentamos importar queries.py
            try:
                queries_module = importlib.import_module(f"{app_name}.graphql.queries")
                clases_encontradas.extend(
                    PermissionScanner._extract_classes_from_module(queries_module, 'Query')
                )
            except (ImportError, AttributeError) as e:
                print(f"  ⚠️  No se pudo importar {app_name}.graphql.queries: {e}")
        
        return clases_encontradas
    
    @staticmethod
    def _extract_classes_from_module(module, prefix: str) -> List[Tuple[str, Type]]:
        """Extrae clases decoradas de un módulo"""
        clases = []
        
        for name, obj in inspect.getmembers(module, predicate=inspect.isclass):
            # Verificamos que tenga el decorador
            if hasattr(obj, '_auto_permiso_metadata'):
                clases.append((f"{prefix} ({name})", obj))
        
        return clases