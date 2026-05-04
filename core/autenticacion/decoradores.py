
"""
Guards de autenticación y permisos con registro automático de fallos en bitácora.

Orden correcto de decoradores:
    @strawberry.mutation
    @RequiereAutenticacion
    @RequierePermiso('codigo_permiso')
    @RegistrarActividad("descripcion de la accion")
    def mi_resolutor(self, info, ...): ...

Si el método NO tiene @RegistrarActividad, los guards no registran nada
en bitácora — el paquete nunca adivina ni transforma nombres de métodos.

Casos registrados solo cuando hay @RegistrarActividad:
  🔑 Sin token        → "Intento de <accion> sin autenticacion"
  ⛔ Token inválido   → "Intento de <accion> sin autorizacion"
  🔒 Sin permiso      → "Intento de <accion> sin permiso"
"""
import functools
from typing import Callable, Optional

import strawberry
from graphql import GraphQLError

from .autenticacion import GuardAutenticacion
from .permisos import GuardPermisos


def _extraer_info(*args, **kwargs):
    info = kwargs.get('info')
    if not info:
        for arg in args:
            if isinstance(arg, strawberry.Info):
                return arg
    return info


def _obtener_accion_bitacora(func, sufijo: str) -> Optional[str]:
    """
    Lee func.__bitacora_accion__ estampado por @RegistrarActividad.
    Si no existe, retorna None — el método no está decorado, no se registra.
    """
    accion_base = getattr(func, '__bitacora_accion__', None)
    if not accion_base:
        return None
    return f"Intento de {accion_base} {sufijo}"


def _registrar_fallo_guard(info, func, accion: Optional[str], kwargs: dict = None) -> None:
    """
    Registra un intento fallido en bitácora.
    Si accion es None (método sin @RegistrarActividad), no hace nada.
    """
    if not accion:
        return

    try:
        from core.bitacora.services import es_mutacion, obtener_ip, registrar_en_bitacora
        from core.bitacora.serializers import serializar_kwargs

        nombre_funcion = func.__name__ if callable(func) else str(func)
        usuario = getattr(info.context, 'usuario', None)
        request = getattr(info.context, 'request', None)

        detalles = {}
        if kwargs:
            entrada = serializar_kwargs(kwargs)
            detalles = {'intento': entrada} if entrada else {}

        registrar_en_bitacora(
            usuario_id=str(usuario.get('id_usuario', 'anonimo')) if usuario else 'anonimo',
            device_hash=str(usuario.get('device_hash', 'desconocido')) if usuario else 'desconocido',
            nombre=str(usuario.get('nombre', 'anonimo')) if usuario else 'anonimo',
            codigo_usuario=str(usuario.get('codigo_usuario', 'desconocido')) if usuario else 'desconocido',
            profile_picture_url=str(usuario.get('profile_picture_url', '')) if usuario else '',
            ip=obtener_ip(request),
            accion=accion,
            tipo='mutacion' if es_mutacion(nombre_funcion) else 'consulta',
            detalles=detalles,
            estado='fallido',
        )
    except Exception:
        pass


def _clasificar_error_autenticacion(exc: GraphQLError) -> str:
    """
    Distingue entre token ausente y token inválido/expirado.

    sin autenticacion → no había token
    sin autorizacion  → había token pero era inválido o expiró

    Los mensajes provienen de DecodificadorJWT en jwt.py:
      "Token expirado.", "Token inválido: ...", "Error al validar token: ..."
    """
    mensaje = str(exc).lower()
    indicadores = ('expirado', 'inválido', 'invalido', 'invalid', 'expired', 'error al validar')
    if any(frase in mensaje for frase in indicadores):
        return 'sin autorizacion'
    return 'sin autenticacion'


def RequiereAutenticacion(func: Callable) -> Callable:
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        info = _extraer_info(*args, **kwargs)
        if not info:
            raise GraphQLError("El resolver debe tener un parámetro 'info: strawberry.Info'")
        try:
            GuardAutenticacion.autenticar(info)
        except GraphQLError as exc:
            sufijo = _clasificar_error_autenticacion(exc)
            accion = _obtener_accion_bitacora(func, sufijo)
            _registrar_fallo_guard(info, func, accion, kwargs)
            raise
        return func(*args, **kwargs)
    return wrapper


def RequierePermiso(permiso: str) -> Callable:
    def decorador(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            info = _extraer_info(*args, **kwargs)
            if not info:
                raise GraphQLError("El resolver debe tener un parámetro 'info: strawberry.Info'")
            try:
                GuardPermisos.verificar_permiso(info, permiso)
            except GraphQLError:
                accion = _obtener_accion_bitacora(func, 'sin permiso')
                _registrar_fallo_guard(info, func, accion, kwargs)
                raise
            return func(*args, **kwargs)
        return wrapper
    return decorador


def RequiereAlgunPermiso(*permisos: str) -> Callable:
    def decorador(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            info = _extraer_info(*args, **kwargs)
            if not info:
                raise GraphQLError("El resolver debe tener un parámetro 'info: strawberry.Info'")
            try:
                GuardPermisos.verificar_algun_permiso(info, list(permisos))
            except GraphQLError:
                accion = _obtener_accion_bitacora(func, 'sin permiso')
                _registrar_fallo_guard(info, func, accion, kwargs)
                raise
            return func(*args, **kwargs)
        return wrapper
    return decorador


def RequiereTodosPermisos(*permisos: str) -> Callable:
    def decorador(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            info = _extraer_info(*args, **kwargs)
            if not info:
                raise GraphQLError("El resolver debe tener un parámetro 'info: strawberry.Info'")
            try:
                GuardPermisos.verificar_todos_permisos(info, list(permisos))
            except GraphQLError:
                accion = _obtener_accion_bitacora(func, 'sin permiso')
                _registrar_fallo_guard(info, func, accion, kwargs)
                raise
            return func(*args, **kwargs)
        return wrapper
    return decorador