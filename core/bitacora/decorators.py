# filepath: core/bitacora/decorators.py
"""
Decorador @RegistrarActividad

Registra automáticamente en la bitácora cada resolver de GraphQL decorado.
Captura automáticamente:
  - Estado ANTES y DESPUÉS en ediciones (via signals pre_save)
  - Estado del objeto ELIMINADO (via signals pre_delete)
  - Parámetros de entrada en creaciones
  - IP real del cliente
  - Estado exitoso o fallido

Uso:
    @strawberry.mutation
    @RequiereAutenticacion
    @RequierePermiso('mi_permiso')
    @RegistrarActividad                             # automático
    def editar_unidad(self, info, id, nombre): ...

    @RegistrarActividad("Aprobó trámites en lote")  # descripción manual
    def aprobar_masivo(self, info, ids): ...
"""
import functools
from typing import Optional

from .services import (
    generar_descripcion,
    es_mutacion,
    obtener_ip,
    registrar_en_bitacora,
)
from .serializers import serializar_kwargs


def RegistrarActividad(accion_nombre: Optional[str] = None):
    """
    Decorador de bitácora universal.

    Detecta automáticamente el tipo de operación y construye
    los detalles correctos según el caso:

      Creación  → { entrada: { ...kwargs } }
      Edición   → { antes: { ...estado_bd }, despues: { ...kwargs } }
      Eliminación → { eliminado: { ...estado_bd } }
      Consulta  → { parametros: { ...kwargs } }
      Fallo     → cualquiera de los anteriores + estado='fallido'
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # ----------------------------------------------------------------
            # 1. Localizar info (contexto GraphQL)
            # ----------------------------------------------------------------
            info = kwargs.get('info')
            if not info:
                for arg in args:
                    if hasattr(arg, 'context'):
                        info = arg
                        break

            # ----------------------------------------------------------------
            # 2. Datos del usuario y request (antes de ejecutar,
            #    por si la función falla antes de poner usuario en contexto)
            # ----------------------------------------------------------------
            usuario = getattr(info.context, 'usuario', None) if info else None
            request = getattr(info.context, 'request', None) if info else None
            ip = obtener_ip(request)

            tipo = 'mutacion' if es_mutacion(func.__name__) else 'consulta'

            if isinstance(accion_nombre, str) and accion_nombre:
                descripcion_base = accion_nombre
            else:
                descripcion_base = generar_descripcion(func.__name__)

            # ----------------------------------------------------------------
            # 3. Capturar ID del objeto a operar (para buscar snapshot)
            #    Busca kwargs comunes de identificación sin asumir nombres
            # ----------------------------------------------------------------
            id_objeto = _extraer_id(kwargs)

            # ----------------------------------------------------------------
            # 4. Ejecutar la función original
            # ----------------------------------------------------------------
            estado = 'exitoso'
            descripcion = descripcion_base

            try:
                resultado = func(*args, **kwargs)

            except Exception as exc:
                estado = 'fallido'
                # Convierte "Creó una unidad" → "Intentó crear una unidad, error: ..."
                razon = _limpiar_mensaje_error(str(exc))
                base = _pasado_a_infinitivo(descripcion_base)
                descripcion = f"Intentó {base}, error: {razon}" if razon else f"Intentó {base}"
                raise

            finally:
                if usuario:
                    usuario_id = str(usuario.get('id_usuario', 'desconocido'))
                    device_hash = str(usuario.get('device_hash', 'desconocido'))

                    detalles = _construir_detalles(
                        func_name=func.__name__,
                        kwargs=kwargs,
                        tipo=tipo,
                        id_objeto=id_objeto,
                        estado=estado,
                    )

                    registrar_en_bitacora(
                        usuario_id=usuario_id,
                        device_hash=device_hash,
                        ip=ip,
                        accion=descripcion,
                        tipo=tipo,
                        detalles=detalles,
                        estado=estado,
                    )

            return resultado

        return wrapper

    # Soportar uso sin paréntesis: @RegistrarActividad
    if callable(accion_nombre):
        func = accion_nombre
        accion_nombre = None
        return decorator(func)

    return decorator


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _extraer_id(kwargs: dict):
    """
    Extrae el identificador del objeto de los kwargs sin asumir nombres.
    Busca por prioridad: pk → id → cualquier kwarg que termine en '_id'.
    Retorna None si no encuentra nada.
    """
    # Prioridad explícita
    for nombre in ('pk', 'id', ):
        if nombre in kwargs and kwargs[nombre] is not None:
            return kwargs[nombre]

    # Cualquier kwarg que termine en _id (ej: unidad_id, tramite_id, usuario_id)
    for key, value in kwargs.items():
        if key not in ('info', 'self') and key.endswith('_id') and value is not None:
            return value

    return None


def _construir_detalles(func_name: str, kwargs: dict, tipo: str, id_objeto, estado: str) -> dict:
    """
    Construye el dict de detalles inteligentemente según el contexto:

    - Consulta         → { parametros: {...} }
    - Creación         → { entrada: {...} }
    - Edición exitosa  → { antes: {...}, despues: {...} }
    - Edición fallida  → { intento: {...}, antes: {...} }  (si hay snapshot)
    - Eliminación      → { eliminado: {...} }
    """
    # Serializar los kwargs de entrada (genérico, sin nombres hardcodeados)
    entrada = serializar_kwargs(kwargs)

    # Consultas: solo los parámetros
    if tipo == 'consulta':
        return {'parametros': entrada} if entrada else {}

    # Intentar recuperar snapshot del signal (edición o eliminación)
    snapshot = _recuperar_snapshot(func_name, id_objeto)

    if snapshot:
        tipo_op = snapshot.get('tipo_operacion')

        if tipo_op == 'eliminacion':
            return {'eliminado': snapshot.get('eliminado', {})}

        if tipo_op == 'edicion':
            antes = snapshot.get('antes', {})
            if estado == 'exitoso':
                return {
                    'antes': antes,
                    'despues': entrada,
                }
            else:
                return {
                    'intento': entrada,
                    'antes': antes,
                }

    # Sin snapshot: es una creación o una mutación sin modelo Django directo
    return {'entrada': entrada} if entrada else {}


def _recuperar_snapshot(func_name: str, id_objeto) -> dict:
    """
    Intenta recuperar el snapshot del signal para este request.
    Busca por el id_objeto si está disponible.
    Si no, toma el último snapshot disponible del thread-local
    (útil cuando la función no recibe el id directamente).
    """
    if id_objeto is None:
        return _tomar_ultimo_snapshot()

    try:
        from .signals import _obtener_store
        store = _obtener_store()

        # Buscar cualquier clave que termine con ese PK
        clave_buscada = str(id_objeto)
        for clave in list(store.keys()):
            if clave.endswith(f':{clave_buscada}'):
                return store.pop(clave)

    except Exception:
        pass

    return {}


def _tomar_ultimo_snapshot() -> dict:
    """
    Toma el snapshot más reciente del store si solo hay uno.
    Útil cuando la función recibe un objeto Input en lugar de un ID directo.
    """
    try:
        from .signals import _obtener_store
        store = _obtener_store()
        if len(store) == 1:
            clave = next(iter(store))
            return store.pop(clave)
    except Exception:
        pass
    return {}


# Mapa de verbos en pasado → infinitivo
# Permite convertir "Creó una unidad" → "crear una unidad"
_PASADO_A_INFINITIVO = {
    'creó': 'crear', 'agregó': 'agregar', 'registró': 'registrar',
    'insertó': 'insertar', 'guardó': 'guardar', 'actualizó': 'actualizar',
    'editó': 'editar', 'modificó': 'modificar', 'eliminó': 'eliminar',
    'envió': 'enviar', 'recibió': 'recibir', 'devolvió': 'devolver',
    'aprobó': 'aprobar', 'rechazó': 'rechazar', 'finalizó': 'finalizar',
    'asignó': 'asignar', 'procesó': 'procesar', 'distribuyó': 'distribuir',
    'subió': 'subir', 'descargó': 'descargar', 'activó': 'activar',
    'desactivó': 'desactivar', 'cambió': 'cambiar', 'reseteó': 'resetear',
    'consultó': 'consultar', 'listó': 'listar', 'buscó': 'buscar',
    'generó': 'generar', 'vio': 'ver', 'administró': 'administrar',
}


def _pasado_a_infinitivo(descripcion: str) -> str:
    """
    Convierte el primer verbo en pasado de una descripción a infinitivo.
    "Creó una unidad"  → "crear una unidad"
    "Envió un trámite" → "enviar un trámite"
    Si no encuentra el verbo, devuelve la descripción en minúsculas.
    """
    palabras = descripcion.split(' ', 1)
    if not palabras:
        return descripcion.lower()

    verbo_pasado = palabras[0].lower()
    infinitivo = _PASADO_A_INFINITIVO.get(verbo_pasado, verbo_pasado)

    resto = palabras[1] if len(palabras) > 1 else ''
    return f"{infinitivo} {resto}".strip()


def _limpiar_mensaje_error(mensaje: str) -> str:
    """
    Extrae la parte útil del mensaje de error para mostrar al auditor.
    Elimina trazas técnicas de PostgreSQL (DETAIL:, HINT:, stacktrace)
    y devuelve solo la primera línea legible.

    Ejemplos:
      "Error al crear unidad: llave duplicada...\\nDETAIL: Ya existe..."
        → "llave duplicada viola restricción de unicidad"
      "No existe una unidad con código 1023"
        → "No existe una unidad con código 1023"
    """
    if not mensaje:
        return ''

    # Tomar solo la primera línea (antes de \n)
    primera_linea = mensaje.split('\n')[0].strip()

    # Si empieza con "Error al XXXX: mensaje real" → tomar solo el mensaje real
    if ': ' in primera_linea:
        partes = primera_linea.split(': ', 1)
        # Si la primera parte parece un prefijo técnico (corto, sin espacios antes)
        if len(partes[0]) < 50:
            primera_linea = partes[1].strip()

    # Limitar longitud para no llenar el campo accion
    if len(primera_linea) > 150:
        primera_linea = primera_linea[:147] + '...'

    return primera_linea