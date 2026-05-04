import functools
import strawberry
from typing import Callable, List
from .autenticacion import GuardAutenticacion
from .permisos import GuardPermisos

def RequiereAutenticacion(func: Callable) -> Callable:
    """
    Decorador que valida si el usuario está autenticado.
    
    Uso:
        @strawberry.mutation
        @RequiereAutenticacion
        def mi_mutacion(self, info: strawberry.Info, ...):
            ...
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # Buscamos el parámetro 'info'
        info = None
        for arg in args:
            if isinstance(arg, strawberry.Info):
                info = arg
                break
        
        if not info:
            info = kwargs.get('info')
        
        if not info:
            from graphql import GraphQLError
            raise GraphQLError(
                "El resolver debe tener un parámetro 'info: strawberry.Info'"
            )
        
        # Validamos autenticación
        GuardAutenticacion.autenticar(info)
        
        # Ejecutamos la función original
        return func(*args, **kwargs)
    
    return wrapper


def RequierePermiso(permiso: str) -> Callable:
    """
    Decorador que valida si el usuario tiene un permiso específico.
    
    Uso:
        @strawberry.mutation
        @RequiereAutenticacion
        @RequierePermiso('tramite_crear_unidad')
        def crear_unidad(self, info: strawberry.Info, ...):
            ...
    """
    def decorador(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Buscamos el parámetro 'info'
            info = None
            for arg in args:
                if isinstance(arg, strawberry.Info):
                    info = arg
                    break
            
            if not info:
                info = kwargs.get('info')
            
            if not info:
                from graphql import GraphQLError
                raise GraphQLError(
                    "El resolver debe tener un parámetro 'info: strawberry.Info'"
                )
            
            # Validamos el permiso
            GuardPermisos.verificar_permiso(info, permiso)
            
            # Ejecutamos la función original
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorador


def RequiereAlgunPermiso(*permisos: str) -> Callable:
    """
    Decorador que valida si el usuario tiene AL MENOS UNO de los permisos.
    
    Uso:
        @strawberry.mutation
        @RequiereAutenticacion
        @RequiereAlgunPermiso('tramite_crear', 'tramite_editar')
        def gestionar_tramite(self, info: strawberry.Info, ...):
            ...
    """
    def decorador(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            info = None
            for arg in args:
                if isinstance(arg, strawberry.Info):
                    info = arg
                    break
            
            if not info:
                info = kwargs.get('info')
            
            if not info:
                from graphql import GraphQLError
                raise GraphQLError(
                    "El resolver debe tener un parámetro 'info: strawberry.Info'"
                )
            
            # Validamos que tenga al menos uno de los permisos
            GuardPermisos.verificar_algun_permiso(info, list(permisos))
            
            # Ejecutamos la función original
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorador


def RequiereTodosPermisos(*permisos: str) -> Callable:
    """
    Decorador que valida si el usuario tiene TODOS los permisos.
    
    Uso:
        @strawberry.mutation
        @RequiereAutenticacion
        @RequiereTodosPermisos('tramite_crear', 'tramite_aprobar')
        def crear_y_aprobar(self, info: strawberry.Info, ...):
            ...
    """
    def decorador(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            info = None
            for arg in args:
                if isinstance(arg, strawberry.Info):
                    info = arg
                    break
            
            if not info:
                info = kwargs.get('info')
            
            if not info:
                from graphql import GraphQLError
                raise GraphQLError(
                    "El resolver debe tener un parámetro 'info: strawberry.Info'"
                )
            
            # Validamos que tenga todos los permisos
            GuardPermisos.verificar_todos_permisos(info, list(permisos))
            
            # Ejecutamos la función original
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorador