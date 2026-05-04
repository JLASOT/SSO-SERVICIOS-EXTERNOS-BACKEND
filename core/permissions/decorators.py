import functools
from typing import Callable, Optional

def auto_permisos(
    recurso: str,
    escanear_metodos: bool = True,
    operacion: Optional[str] = None,
    descripcion: Optional[str] = None
):
    """
    Decorador para marcar clases o métodos que deben generar permisos automáticamente.
    
    Uso en clase (escanea todos los métodos):
        @auto_permisos(recurso='tramite', escanear_metodos=True)
        class Mutation:
            def crear_tramite(self, ...): ...
            def enviar_tramite(self, ...): ...
    
    Uso en método individual (sobrescribe el recurso de la clase):
        @auto_permisos(recurso='unidad', operacion='crear')
        def crear_unidad(self, ...): ...
    
    Args:
        recurso: Nombre del recurso/entidad (ej: 'tramite', 'usuario')
        escanear_metodos: Si True, escanea todos los métodos de la clase
        operacion: Nombre de la operación (por defecto usa el nombre del método)
        descripcion: Descripción personalizada del permiso
    """
    def decorator(target):
        # Si es una clase
        if isinstance(target, type):
            # Guardamos metadata en la clase
            target._auto_permiso_metadata = {
                'recurso': recurso,
                'escanear_metodos': escanear_metodos
            }
            return target
        
        # Si es una función/método
        else:
            # Guardamos metadata en el método
            target._auto_permiso_metadata = {
                'recurso': recurso,
                'operacion': operacion or target.__name__,
                'descripcion': descripcion,
                'nombre_funcion': target.__name__
            }
            
            @functools.wraps(target)
            def wrapper(*args, **kwargs):
                return target(*args, **kwargs)
            
            return wrapper
    
    return decorator