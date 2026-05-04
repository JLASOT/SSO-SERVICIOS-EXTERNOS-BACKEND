
import strawberry
from graphql import GraphQLError
from typing import List

class GuardPermisos:
    """
    Guard que valida permisos usando el objeto User de Django.
    Aprovecha la caché en memoria (_perm_cache) inyectada en autenticacion.py
    y respeta automáticamente a los Superusuarios.
    """
    
    @staticmethod
    def verificar_permiso(info: strawberry.Info, permiso_requerido: str) -> bool:

        usuario = info.context.request.user
        

        if not usuario.is_authenticated:
            raise GraphQLError("Usuario no autenticado. Inicia sesión primero.")
        

        if usuario.has_perm(permiso_requerido):
            return True
            
        # raise GraphQLError(f"Permiso denegado. Se requiere: {permiso_requerido}")
        raise GraphQLError("Acceso denegado. No tienes privilegios para realizar esta acción.")

    @staticmethod
    def verificar_algun_permiso(info: strawberry.Info, permisos_requeridos: list) -> bool:
        usuario = info.context.request.user
        
        if not usuario.is_authenticated:
            raise GraphQLError("Usuario no autenticado.")

        # Optimización: Si es superuser, pasa directo sin iterar
        if usuario.is_superuser:
            return True
        
        # Iteramos usando el mecanismo nativo
        for permiso in permisos_requeridos:
            if usuario.has_perm(permiso):
                return True
                
        raise GraphQLError(
            f"Permiso denegado. Se requiere al menos uno de: {', '.join(permisos_requeridos)}"
        )
    
    @staticmethod
    def verificar_todos_permisos(info: strawberry.Info, permisos_requeridos: list) -> bool:
        usuario = info.context.request.user
        
        if not usuario.is_authenticated:
            raise GraphQLError("Usuario no autenticado.")
            
        if usuario.is_superuser:
            return True

        # Verificamos que tenga TODOS
        for permiso in permisos_requeridos:
            if not usuario.has_perm(permiso):
                raise GraphQLError(f"Permiso denegado. Falta el permiso: {permiso}")
        
        return True