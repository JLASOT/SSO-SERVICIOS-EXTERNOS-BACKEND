# filepath: core/bitacora/decorators.py
"""
Decorador @RegistrarActividad

Registra en la bitácora cada resolver de GraphQL decorado.
Solo admite uso con descripción manual:

    @RegistrarActividad("creacion y envio de tramite")
    def crear_y_distribuir_tramite(self, info, ...): ...

El decorador estampa el nombre de la acción en el atributo
`__bitacora_accion__` del wrapper para que los guards
(RequiereAutenticacion, RequierePermiso) puedan leerlo y
registrar el fallo con la misma descripción coherente.

Casos cubiertos:
  ✅ Exitoso           → accion = "creacion y envio de tramite"
  ❌ Error genérico    → accion = "intento de creacion y envio de tramite, error: ..."
  🔒 Sin permiso       → accion = "intento de creacion y envio de tramite, sin permiso"
  🔑 Sin token         → accion = "intento de creacion y envio de tramite, sin autenticacion"
  ⛔ Token inválido    → accion = "intento de creacion y envio de tramite, sin autorizacion"
"""
import functools

from .services import obtener_ip, registrar_en_bitacora, es_mutacion
from .serializers import serializar_kwargs


def RegistrarActividad(accion_nombre: str):
    """
    Decorador de bitácora. Requiere descripción manual obligatoria.

    Detalles guardados según el caso:
      - Exitoso (mutación) → { entrada: { ...kwargs } }
      - Fallido (mutación) → { intento: { ...kwargs } }
      - Consulta           → { parametros: { ...kwargs } }

    Los archivos Upload se serializan como metadata:
      { nombre: "...", tamaño: 123456, tipo: "application/pdf" }
    """
    if not isinstance(accion_nombre, str) or not accion_nombre.strip():
        raise ValueError(
            "@RegistrarActividad requiere una descripción manual. "
            "Ejemplo: @RegistrarActividad('creacion de tramite')"
        )

    accion_base = accion_nombre.strip()

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # ----------------------------------------------------------------
            # 1. Limpiar store de signals al inicio (evita contaminación
            #    de snapshots de requests anteriores en el mismo thread)
            # ----------------------------------------------------------------
            _limpiar_store()

            # ----------------------------------------------------------------
            # 2. Localizar info (contexto GraphQL)
            # ----------------------------------------------------------------
            info = kwargs.get('info')
            if not info:
                for arg in args:
                    if hasattr(arg, 'context'):
                        info = arg
                        break

            # ----------------------------------------------------------------
            # 3. Datos del usuario y request
            # ----------------------------------------------------------------
            usuario = getattr(info.context, 'usuario', None) if info else None
            request = getattr(info.context, 'request', None) if info else None
            ip = obtener_ip(request)
            tipo = 'mutacion' if es_mutacion(func.__name__) else 'consulta'

            # ----------------------------------------------------------------
            # 4. Ejecutar la función original
            # ----------------------------------------------------------------
            estado = 'exitoso'
            accion = accion_base

            try:
                resultado = func(*args, **kwargs)

            except Exception as exc:
                estado = 'fallido'
                razon = _limpiar_mensaje_error(str(exc))
                accion = (
                    f"intento de {accion_base}, error: {razon}"
                    if razon else
                    f"intento de {accion_base}"
                )
                raise

            finally:
                usuario_id = 'anonimo'
                device_hash = 'desconocido'
                nombre = 'anonimo'
                codigo_usuario = 'desconocido'
                profile_picture_url = ''
                detalles = {}

                if usuario:
                    usuario_id = str(usuario.get('id_usuario', 'desconocido'))
                    device_hash = str(usuario.get('device_hash', 'desconocido'))
                    nombre = str(usuario.get('nombre', 'anonimo'))
                    codigo_usuario = str(usuario.get('codigo_usuario', 'desconocido'))
                    profile_picture_url = str(usuario.get('profile_picture_url', ''))

                    entrada = serializar_kwargs(kwargs)

                    if tipo == 'consulta':
                        detalles = {'parametros': entrada} if entrada else {}
                    elif estado == 'exitoso':
                        detalles = {'entrada': entrada} if entrada else {}
                    else:
                        # estado == 'fallido'
                        detalles = {'intento': entrada} if entrada else {}

                # Limpiar store al finalizar (no dejar snapshots huérfanos)
                _limpiar_store()

                try:
                    registrar_en_bitacora(
                        usuario_id=usuario_id,
                        nombre=nombre,
                        codigo_usuario=codigo_usuario,
                        profile_picture_url=profile_picture_url,
                        device_hash=device_hash,
                        ip=ip,
                        accion=accion,
                        tipo=tipo,
                        detalles=detalles,
                        estado=estado,
                    )
                    print(f"[Bitácora] Evento registrado: {accion}")
                except Exception as e:
                    print(f"[Bitácora] Error al registrar evento: {str(e)}")

            return resultado

        # Estampar la acción para que los guards (RequiereAutenticacion,
        # RequierePermiso) la lean y registren el fallo con la misma
        # descripción, en lugar de generar una desde el nombre del método.
        wrapper.__bitacora_accion__ = accion_base
        return wrapper

    return decorator


# ---------------------------------------------------------------------------
# Helpers internos (usados también por los guards de autenticacion)
# ---------------------------------------------------------------------------

def _limpiar_store():
    """Limpia todos los snapshots del thread actual."""
    try:
        from .signals import limpiar_snapshots
        limpiar_snapshots()
    except Exception:
        pass


def _extraer_id(kwargs: dict):
    """
    Extrae el PK del objeto de los kwargs.
    Prioridad: pk → id → cualquier kwarg que termine en '_id'.
    """
    for nombre in ('pk', 'id'):
        if nombre in kwargs and kwargs[nombre] is not None:
            return kwargs[nombre]

    for key, value in kwargs.items():
        if key not in ('info', 'self') and key.endswith('_id') and value is not None:
            return value

    return None


def _limpiar_mensaje_error(mensaje: str) -> str:
    """
    Extrae la parte útil del mensaje de error.
    Elimina prefijos técnicos y trazas de PostgreSQL.
    """
    if not mensaje:
        return ''

    primera_linea = mensaje.split('\n')[0].strip()

    if ': ' in primera_linea:
        partes = primera_linea.split(': ', 1)
        if len(partes[0]) < 50:
            primera_linea = partes[1].strip()

    if len(primera_linea) > 150:
        primera_linea = primera_linea[:147] + '...'

    return primera_linea