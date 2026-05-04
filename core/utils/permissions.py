import strawberry
from strawberry.types import Info
from functools import wraps

def tiene_permiso(permiso_codename: str):
    """
    Verifica si el usuario autenticado tiene un permiso específico.
    Formato: 'app_label.codename' (ej: 'seguimiento.add_tramite')
    """
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            info: Info = args[1] # En mutaciones, 'info' es el segundo argumento
            user = info.context.get("request").user
            
            if not user.is_authenticated:
                raise Exception("No autenticado")
            
            if not user.has_perm(permiso_codename):
                raise Exception(f"No tienes permiso para realizar esta acción: {permiso_codename}")
            
            return f(*args, **kwargs)
        return wrapper
    return decorator