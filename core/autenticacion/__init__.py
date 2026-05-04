"""
Módulo de autenticación y autorización con JWT asimétrico.

Uso:
1. Configurar la llave pública en settings.py:
   JWT_LLAVE_PUBLICA = "-----BEGIN PUBLIC KEY-----..."

2. Decorar tus resolvers:
   @RequiereAutenticacion
   @RequierePermiso('tramite_crear_unidad')
   def crear_unidad(self, info: strawberry.Info, ...):
       usuario = info.context.usuario
       ...
"""

from .decoradores import (
    RequiereAutenticacion,
    RequierePermiso,
    RequiereAlgunPermiso,
    RequiereTodosPermisos
)
from .jwt import DecodificadorJWT
from .autenticacion import GuardAutenticacion
from .permisos import GuardPermisos

__all__ = [
    'RequiereAutenticacion',
    'RequierePermiso',
    'RequiereAlgunPermiso',
    'RequiereTodosPermisos',
    'DecodificadorJWT',
    'GuardAutenticacion',
    'GuardPermisos',
]