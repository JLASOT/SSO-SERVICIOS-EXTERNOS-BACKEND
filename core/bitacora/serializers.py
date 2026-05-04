# filepath: core/bitacora/serializers.py
"""
Serialización genérica de instancias Django.

No importa ni conoce ningún modelo específico.
Funciona con cualquier modelo de cualquier app usando
la introspección de Django (model_to_dict, _meta API).

Convierte automáticamente tipos no serializables a primitivas JSON-safe.
"""
from typing import Any


def instancia_a_dict(instance) -> dict:
    """
    Convierte cualquier instancia de modelo Django a un dict plano JSON-safe.

    Estrategia:
    1. Usa _meta.fields para obtener todos los campos del modelo
    2. Excluye campos internos de Django (_state, etc.)
    3. Convierte tipos complejos (datetime, Decimal, FK) a primitivas
    """
    resultado = {}

    try:
        for field in instance._meta.fields:
            nombre = field.name
            valor = getattr(instance, nombre, None)
            resultado[nombre] = _serializar_valor(valor, field)
    except Exception:
        # Fallback: usar __dict__ directo si _meta falla
        resultado = {
            k: _serializar_valor(v)
            for k, v in instance.__dict__.items()
            if not k.startswith('_')
        }

    return resultado


def _serializar_valor(valor: Any, field=None) -> Any:
    """
    Convierte un valor a un tipo serializable en JSON.
    Maneja los tipos más comunes de Django automáticamente.
    """
    if valor is None:
        return None

    # Tipos primitivos — pasan directo
    if isinstance(valor, (bool, int, float, str)):
        return valor

    # Fechas y tiempos → ISO string
    try:
        from datetime import datetime, date, time
        if isinstance(valor, (datetime, date, time)):
            return valor.isoformat()
    except ImportError:
        pass

    # Decimal → float
    try:
        from decimal import Decimal
        if isinstance(valor, Decimal):
            return float(valor)
    except ImportError:
        pass

    # UUID → string
    try:
        import uuid
        if isinstance(valor, uuid.UUID):
            return str(valor)
    except ImportError:
        pass

    # ForeignKey — guardar solo el ID, no el objeto completo
    # (evita recursión y queries innecesarias)
    if field is not None and hasattr(field, 'related_model') and field.related_model:
        # Es un FK — el valor es el ID directo
        return valor

    # Cualquier objeto con __str__ → string
    try:
        return str(valor)
    except Exception:
        return repr(valor)


def serializar_kwargs(kwargs: dict) -> dict:
    """
    Serializa los kwargs de entrada de un resolver GraphQL/Django.
    Genérico — no asume ningún nombre de campo.

    Convierte:
    - Objetos Input de Strawberry → dict de sus atributos
    - Valores primitivos → directo
    - Objetos con __dict__ → dict de sus atributos públicos
    - None → excluido
    """
    resultado = {}

    for key, value in kwargs.items():
        if key in ('info', 'self'):
            continue
        if value is None:
            continue

        resultado[key] = _serializar_input(value)

    return resultado


def _serializar_input(value: Any) -> Any:
    """Serializa un valor de input, incluyendo objetos Input de Strawberry."""
    if value is None:
        return None

    if isinstance(value, (bool, int, float, str)):
        return value

    # Objeto Input de Strawberry u objeto con __dict__
    if hasattr(value, '__dict__'):
        return {
            k: _serializar_input(v)
            for k, v in value.__dict__.items()
            if not k.startswith('_') and v is not None
        }

    # Lista o tupla
    if isinstance(value, (list, tuple)):
        return [_serializar_input(item) for item in value]

    # Fechas
    try:
        from datetime import datetime, date
        if isinstance(value, (datetime, date)):
            return value.isoformat()
    except ImportError:
        pass

    return str(value)