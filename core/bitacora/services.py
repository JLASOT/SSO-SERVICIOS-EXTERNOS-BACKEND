# filepath: core/bitacora/services.py
"""
Servicio centralizado para registrar actividad en la bitácora.

Responsabilidades:
  - Extraer IP real del cliente (soporta proxies y X-Forwarded-For)
  - Generar descripciones en lenguaje natural a partir del nombre del método
  - Determinar si la operación es mutación o consulta
  - Publicar el evento a RabbitMQ
"""
import re
from typing import Optional
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Verbos: nombre de método → pasado en lenguaje natural
# ---------------------------------------------------------------------------
_VERBOS = {
    'crear': 'Creó', 'create': 'Creó',
    'agregar': 'Agregó', 'add': 'Agregó',
    'registrar': 'Registró', 'register': 'Registró',
    'insertar': 'Insertó', 'insert': 'Insertó',
    'guardar': 'Guardó', 'save': 'Guardó',
    'actualizar': 'Actualizó', 'update': 'Actualizó',
    'editar': 'Editó', 'edit': 'Editó',
    'modificar': 'Modificó', 'modify': 'Modificó',
    'eliminar': 'Eliminó', 'delete': 'Eliminó',
    'borrar': 'Eliminó', 'remove': 'Eliminó',
    'enviar': 'Envió', 'send': 'Envió',
    'recibir': 'Recibió', 'receive': 'Recibió',
    'devolver': 'Devolvió', 'return': 'Devolvió',
    'aprobar': 'Aprobó', 'approve': 'Aprobó',
    'rechazar': 'Rechazó', 'reject': 'Rechazó',
    'finalizar': 'Finalizó', 'finish': 'Finalizó',
    'asignar': 'Asignó', 'assign': 'Asignó',
    'procesar': 'Procesó', 'process': 'Procesó',
    'distribuir': 'Distribuyó', 'distribute': 'Distribuyó',
    'subir': 'Subió', 'upload': 'Subió',
    'descargar': 'Descargó', 'download': 'Descargó',
    'activar': 'Activó', 'activate': 'Activó',
    'desactivar': 'Desactivó', 'deactivate': 'Desactivó',
    'cambiar': 'Cambió', 'change': 'Cambió',
    'resetear': 'Reseteó', 'reset': 'Reseteó',
    'obtener': 'Consultó', 'get': 'Consultó',
    'listar': 'Listó', 'list': 'Listó',
    'buscar': 'Buscó', 'search': 'Buscó',
    'ver': 'Consultó', 'view': 'Consultó',
    'mis': 'Consultó sus',
    'reporte': 'Generó reporte de', 'report': 'Generó reporte de',
    'timeline': 'Vio línea de tiempo de',
    'historial': 'Consultó historial de', 'history': 'Consultó historial de',
    'todos': 'Listó todos los', 'todas': 'Listó todas las',
    'admin': 'Administró',
}

_VERBOS_ESCRITURA = {
    'crear', 'create', 'agregar', 'add', 'registrar', 'register',
    'insertar', 'insert', 'guardar', 'save', 'actualizar', 'update',
    'editar', 'edit', 'modificar', 'modify', 'eliminar', 'delete',
    'borrar', 'remove', 'enviar', 'send', 'recibir', 'receive',
    'devolver', 'return', 'aprobar', 'approve', 'rechazar', 'reject',
    'finalizar', 'finish', 'asignar', 'assign', 'procesar', 'process',
    'distribuir', 'distribute', 'subir', 'upload', 'activar', 'activate',
    'desactivar', 'deactivate', 'cambiar', 'change', 'resetear', 'reset',
    'token', 'admin',
}


def _snake_to_words(name: str) -> list:
    return re.split(r'[_\s]+', name.lower())


def generar_descripcion(nombre_funcion: str) -> str:
    """Genera descripción en lenguaje natural desde el nombre del método."""
    palabras = _snake_to_words(nombre_funcion)
    if not palabras:
        return nombre_funcion.replace('_', ' ').title()

    verbo = _VERBOS.get(palabras[0], '')

    if not verbo and len(palabras) > 1:
        verbo = _VERBOS.get(palabras[1], '')
        if verbo:
            palabras = palabras[1:]

    if not verbo:
        return ' '.join(palabras).title()

    resto = palabras[1:]
    if not resto:
        return verbo

    objeto = ' '.join(resto)
    es_plural = objeto.endswith('s') and not objeto.endswith('és')
    es_lista = palabras[0] in ('listar', 'list', 'todos', 'todas', 'reporte', 'report', 'mis')

    if es_lista or es_plural:
        return f"{verbo} {objeto}"

    articulo = 'una' if objeto[-1] in ('a',) or objeto.endswith(('ión', 'ción', 'sión')) else 'un'
    return f"{verbo} {articulo} {objeto}"


def generar_infinitivo(nombre_funcion: str) -> str:
    """Genera frase en infinitivo: editar_unidad → 'editar una unidad'"""
    palabras = _snake_to_words(nombre_funcion)
    if not palabras:
        return nombre_funcion.replace('_', ' ')
    objeto = ' '.join(palabras[1:]) if len(palabras) > 1 else ''
    if not objeto:
        return palabras[0]
    articulo = 'una' if objeto[-1] in ('a',) or objeto.endswith(('ión', 'ción')) else 'un'
    return f"{palabras[0]} {articulo} {objeto}"


def es_mutacion(nombre_funcion: str) -> bool:
    """True si el método es una operación de escritura."""
    palabras = _snake_to_words(nombre_funcion)
    return bool(palabras) and palabras[0] in _VERBOS_ESCRITURA


def obtener_ip(request) -> Optional[str]:
    """Extrae IP real del cliente, soporta proxies."""
    if not request:
        return None
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        ip = xff.split(',')[0].strip()
        if ip:
            return ip
    x_real = request.META.get('HTTP_X_REAL_IP')
    if x_real:
        return x_real.strip()
    return request.META.get('REMOTE_ADDR')


# ---------------------------------------------------------------------------
# Cliente RabbitMQ (conexión lazy y reutilizable)
# ---------------------------------------------------------------------------
_rabbit_channel = None


def _obtener_canal_rabbit():
    global _rabbit_channel
    if _rabbit_channel is not None and _rabbit_channel.is_open:
        return _rabbit_channel

    import pika
    from django.conf import settings

    rabbit_url = getattr(settings, 'AUDITORIA_RABBIT_URL', None)
    rabbit_queue = getattr(settings, 'AUDITORIA_RABBIT_QUEUE', 'auditoria_queue')

    if not rabbit_url:
        raise ValueError(
            "AUDITORIA_RABBIT_URL no configurada en settings.py\n"
            "Agrega: AUDITORIA_RABBIT_URL = 'amqp://usuario:password@host:5672'"
        )

    parametros = pika.URLParameters(rabbit_url)
    parametros.heartbeat = 60
    parametros.blocked_connection_timeout = 5

    conexion = pika.BlockingConnection(parametros)
    _rabbit_channel = conexion.channel()
    _rabbit_channel.queue_declare(queue=rabbit_queue, durable=True)

    return _rabbit_channel


def registrar_en_bitacora(
    *,
    usuario_id: str,
    device_hash: str,
    ip: Optional[str],
    accion: str,
    tipo: str,
    detalles: dict,
    estado: str = 'exitoso',
) -> None:
    """
    Publica el evento a RabbitMQ. Silencioso ante errores — nunca interrumpe
    el flujo principal del sistema externo.
    """
    try:
        import json
        import pika
        from django.conf import settings

        rabbit_queue = getattr(settings, 'AUDITORIA_RABBIT_QUEUE', 'auditoria_queue')
        sistema_origen = getattr(settings, 'AUDITORIA_SISTEMA_ORIGEN', 'sistema_desconocido')

        payload = {
            'ip': ip,
            'usuario_id': str(usuario_id),
            'device_hash': str(device_hash),
            'sistema_origen': sistema_origen,
            'accion': accion,
            'tipo': tipo,
            'detalles': detalles,
            'estado': estado,
            'fecha': datetime.now(timezone.utc).isoformat(),
        }

        canal = _obtener_canal_rabbit()

        mensaje = {
            'pattern': 'bitacora.registrar',
            'data': payload,
        }

        canal.basic_publish(
            exchange='',
            routing_key=rabbit_queue,
            body=json.dumps(mensaje, ensure_ascii=False, default=str),
            properties=pika.BasicProperties(
                delivery_mode=2,
                content_type='application/json',
            ),
        )

    except Exception:
        pass  # La bitácora NUNCA rompe el flujo principal