# filepath: core/bitacora/services.py
"""
Servicio centralizado para registrar actividad en la bitácora.

Responsabilidades:
  - Extraer IP real del cliente (soporta proxies y X-Forwarded-For)
  - Determinar si la operación es mutación o consulta
  - Publicar el evento a RabbitMQ
"""
import re
from typing import Optional
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Verbos de escritura — para clasificar tipo: mutacion / consulta
# ---------------------------------------------------------------------------
_VERBOS_ESCRITURA = {
    'crear', 'create', 'agregar', 'add', 'registrar', 'register',
    'insertar', 'insert', 'guardar', 'save', 'actualizar', 'update',
    'editar', 'edit', 'modificar', 'modify', 'eliminar', 'delete',
    'borrar', 'remove', 'enviar', 'send', 'recibir', 'receive',
    'devolver', 'return', 'aprobar', 'approve', 'rechazar', 'reject',
    'finalizar', 'finish', 'asignar', 'assign', 'procesar', 'process',
    'distribuir', 'distribute', 'subir', 'upload', 'activar', 'activate',
    'desactivar', 'deactivate', 'cambiar', 'change', 'resetear', 'reset',
    'confirmar', 'confirm', 'token', 'admin', 'generar', 'generate',
}


def es_mutacion(nombre_funcion: str) -> bool:
    """True si el método es una operación de escritura."""
    palabras = re.split(r'[_\s]+', nombre_funcion.lower())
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
    nombre: str,
    codigo_usuario: str,
    profile_picture_url: str,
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
            'nombre': str(nombre),
            'codigo_usuario': str(codigo_usuario),
            'profile_picture_url': str(profile_picture_url),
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
        import traceback
        traceback.print_exc()
        pass  # La bitácora NUNCA rompe el flujo principal