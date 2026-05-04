# auditoria/utils.py
import logging
import re
from typing import Optional
from django.http import HttpResponseForbidden

logger = logging.getLogger('auditoria')

# Campos que NUNCA deben guardarse en texto plano
CAMPOS_SENSIBLES = {
    'password', 'contrasena', 'contrasenia',
    'token', 'access_token', 'refresh_token',
    'secret', 'pin', 'cvv', 'cvc',
    'numero_ci', 'ci', 'carnet',          # Datos personales Bolivia
    'cuenta_bancaria', 'numero_cuenta',
    'telefono', 'celular',
}

# Operaciones que siempre son de alto riesgo
OPERACIONES_CRITICAS = {
    'eliminar', 'delete', 'borrar', 'remove',
    'desactivar', 'disable', 'bloquear',
}

HORARIO_LABORAL = range(7, 20)  # 7:00 AM a 8:00 PM


def sanitizar_variables(variables: Optional[dict]) -> Optional[dict]:
    """Elimina datos sensibles antes de guardar en el log"""
    if not variables:
        return variables

    resultado = {}
    for clave, valor in variables.items():
        clave_lower = clave.lower()
        if any(sensible in clave_lower for sensible in CAMPOS_SENSIBLES):
            resultado[clave] = '***REDACTADO***'
        elif isinstance(valor, dict):
            resultado[clave] = sanitizar_variables(valor)  # Recursivo para objetos anidados
        else:
            resultado[clave] = valor
    return resultado


def evaluar_nivel_riesgo(operacion: str, hora: int, usuario_autenticado: bool) -> int:
    """
    Retorna nivel de riesgo:
    1 = Informativo
    2 = Advertencia
    3 = Crítico
    """
    operacion_lower = operacion.lower() if operacion else ''

    # Crítico: operaciones destructivas
    if any(op in operacion_lower for op in OPERACIONES_CRITICAS):
        return 3

    # Crítico: acceso sin autenticación
    if not usuario_autenticado:
        return 3

    # Advertencia: fuera de horario laboral
    if hora not in HORARIO_LABORAL:
        return 2

    # Advertencia: mutations fuera de lo normal
    if 'mutation' in operacion_lower or 'crear' in operacion_lower or 'actualizar' in operacion_lower:
        return 2

    return 1


def manejar_bloqueo_axes(request, *args, **kwargs):
    """Callback de django-axes cuando bloquea una IP"""
    from apps.auditoria.models import LogAuditoria, NivelRiesgo, CategoriaEvento

    ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', ''))

    LogAuditoria.objects.create(
        ip_origen=ip,
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        url_referencia=request.META.get('HTTP_REFERER', ''),
        operacion_nombre='BLOQUEO_IP_FUERZA_BRUTA',
        nivel_riesgo=NivelRiesgo.CRITICO,
        categoria=CategoriaEvento.SEGURIDAD,
        tuvo_error=True,
        error_detalle=f'IP bloqueada por múltiples intentos fallidos de autenticación',
        requiere_revision=True,
    )

    logger.critical(f"[SEGURIDAD] IP bloqueada por fuerza bruta: {ip}")
    return HttpResponseForbidden("Acceso bloqueado temporalmente.")