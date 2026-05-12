# filepath: core/bitacora/serializers.py
"""
Serialización genérica de instancias Django y kwargs de resolvers GraphQL.

No importa ni conoce ningún modelo específico.
Funciona con cualquier modelo de cualquier app usando
la introspección de Django (model_to_dict, _meta API).

Convierte automáticamente tipos no serializables a primitivas JSON-safe.

Archivos Upload (InMemoryUploadedFile / TemporaryUploadedFile):
  Solo se guarda metadata → { nombre, tamaño, tipo }
  Nunca se intenta serializar el contenido binario.
"""
from typing import Any


def instancia_a_dict(instance) -> dict:
    """
    Convierte cualquier instancia de modelo Django a un dict plano JSON-safe.

    Estrategia:
    1. Usa _meta.fields para obtener todos los campos del modelo
    2. Excluye campos internos de Django (_state, etc.)
    3. Convierte tipos complejos (datetime, Decimal, FK, FileField) a primitivas
    """
    resultado = {}

    try:
        for field in instance._meta.fields:
            nombre = field.name
            valor = getattr(instance, nombre, None)
            resultado[nombre] = _serializar_valor(valor, field)
    except Exception:
        resultado = {
            k: _serializar_valor(v)
            for k, v in instance.__dict__.items()
            if not k.startswith('_')
        }

    return resultado


def _serializar_valor(valor: Any, field=None) -> Any:
    """
    Convierte un valor de campo de modelo a un tipo serializable en JSON.
    """
    if valor is None:
        return None

    # Primitivos — pasan directo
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

    # FileField guardado (FieldFile de Django) → ruta relativa
    try:
        from django.db.models.fields.files import FieldFile
        if isinstance(valor, FieldFile):
            return valor.name if valor.name else None
    except ImportError:
        pass

    # ForeignKey — guardar solo el ID
    if field is not None and hasattr(field, 'related_model') and field.related_model:
        return valor

    try:
        return str(valor)
    except Exception:
        return repr(valor)


def serializar_kwargs(kwargs: dict) -> dict:
    """
    Serializa los kwargs de entrada de un resolver GraphQL.
    Genérico — no asume ningún nombre de campo.

    Convierte:
    - Objetos Input de Strawberry  → dict de sus atributos
    - Archivos Upload              → { nombre, tamaño, tipo }
    - Valores primitivos           → directo
    - None                         → excluido
    """
    resultado = {}

    for key, value in kwargs.items():
        if key in ('info', 'self'):
            continue
        if value is None:
            continue

        resultado[key] = _serializar_input(value)

    return resultado


def _es_archivo_upload(value: Any) -> bool:
    """
    Detecta si un valor es un archivo subido (Django o Strawberry Upload).
    Comprueba por duck typing: tiene read(), name y size.
    """
    return (
        callable(getattr(value, 'read', None))
        and hasattr(value, 'name')
        and hasattr(value, 'size')
    )


def _serializar_archivo(value: Any) -> dict:
    """
    Serializa un archivo subido como metadata JSON-safe.
    Nunca toca el contenido binario.

    Resultado: { "nombre": "informe.pdf", "tamaño": 732774, "tipo": "application/pdf" }
    """
    nombre = getattr(value, 'name', None) or ''
    # Quedarse solo con el nombre de archivo, sin la ruta temporal
    import os
    nombre = os.path.basename(nombre) if nombre else ''

    return {
        'nombre': nombre,
        'tamaño': getattr(value, 'size', None),
        'tipo': getattr(value, 'content_type', None),
    }


def _serializar_input(value: Any) -> Any:
    """
    Serializa un valor de input, incluyendo:
    - Objetos Input de Strawberry
    - Archivos Upload
    - Primitivos
    - Listas
    - Fechas
    """
    if value is None:
        return None

    if isinstance(value, (bool, int, float, str)):
        return value

    # Archivo Upload → solo metadata
    if _es_archivo_upload(value):
        return _serializar_archivo(value)

    # Fechas
    try:
        from datetime import datetime, date
        if isinstance(value, (datetime, date)):
            return value.isoformat()
    except ImportError:
        pass

    # UUID → string
    try:
        import uuid
        if isinstance(value, uuid.UUID):
            return str(value)
    except ImportError:
        pass

    # Lista o tupla
    if isinstance(value, (list, tuple)):
        return [_serializar_input(item) for item in value]

    # Objeto Input de Strawberry u objeto con __dict__
    if hasattr(value, '__dict__'):
        return {
            k: _serializar_input(v)
            for k, v in value.__dict__.items()
            if not k.startswith('_') and v is not None
        }

    return str(value)