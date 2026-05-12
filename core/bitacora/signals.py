# filepath: core/bitacora/signals.py
"""
Signals de Django para capturar el estado de los modelos
ANTES de que sean modificados o eliminados.

Usa threading.local() para almacenar el snapshot por request,
garantizando aislamiento entre requests concurrentes.

No requiere modificar los modelos del proyecto.
"""
import threading
from .serializers import instancia_a_dict

# Almacén thread-local — cada request tiene su propio espacio aislado
_estado_local = threading.local()


def _obtener_store() -> dict:
    """Retorna el dict de snapshots del thread actual."""
    if not hasattr(_estado_local, 'snapshots'):
        _estado_local.snapshots = {}
    return _estado_local.snapshots


def capturar_estado_antes(sender, instance, **kwargs):
    """
    Signal pre_save — captura el estado actual del objeto en BD
    antes de que sea sobreescrito por el save().

    Solo actúa si el objeto ya existe (tiene PK) → es una edición.
    Creaciones no tienen 'antes' que capturar.
    """
    if not instance.pk:
        return  # Es una creación — no hay estado previo

    try:
        estado_antes = sender.objects.get(pk=instance.pk)
        clave = _clave(sender, instance.pk)
        _obtener_store()[clave] = {
            'tipo_operacion': 'edicion',
            'antes': instancia_a_dict(estado_antes),
            'modelo_clase': sender,  # Guardamos el modelo para usarlo en el decorador
        }

    except sender.DoesNotExist:
        pass  # Raza entre pre_save y delete — ignorar


def capturar_eliminado(sender, instance, **kwargs):
    """
    Signal pre_delete — captura el objeto completo antes de eliminarlo.
    """
    clave = _clave(sender, instance.pk)
    _obtener_store()[clave] = {
        'tipo_operacion': 'eliminacion',
        'eliminado': instancia_a_dict(instance),
    }


def obtener_snapshot(sender, pk) -> dict:
    """
    Recupera y elimina el snapshot capturado para este modelo+pk.
    Llamado por el decorador al momento de serializar los detalles.
    """
    clave = _clave(sender, pk)
    return _obtener_store().pop(clave, {})


def limpiar_snapshots():
    """Limpia todos los snapshots del thread actual. Útil en tests."""
    _estado_local.snapshots = {}


def _clave(sender, pk) -> str:
    return f"{sender.__name__}:{pk}"