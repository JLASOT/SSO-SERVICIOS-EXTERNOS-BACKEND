# auditoria/utils.py
import logging
from typing import Optional
from django.http import HttpResponseForbidden
from apps.auditoria.security import anonymize_ip, stable_payload_hash

logger = logging.getLogger('auditoria')

# Campos que NUNCA deben guardarse en texto plano
CAMPOS_SENSIBLES = {
    'password', 'contrasena', 'contrasenia',
    'token', 'access_token', 'refresh_token',
    'secret', 'pin', 'cvv', 'cvc',
    'numero_ci', 'ci', 'carnet',         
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

OPERACIONES_PUBLICAS = {
    'infosolicitudsso',             # Carga inicial del login
    'autenticaridentidad',          # El intento de poner la clave
    'generarcodigosso',             # Obtener el ticket
    'introspectionsquery'           # Consultas técnicas de herramientas
}

# def evaluar_nivel_riesgo(operacion: str, hora: int, usuario_autenticado: bool) -> int:
#     """
#     Retorna nivel de riesgo:
#     1 = Informativo
#     2 = Advertencia
#     3 = Crítico
#     """
#     operacion_lower = operacion.lower() if operacion else ''

#     # Crítico: operaciones destructivas
#     if any(op in operacion_lower for op in OPERACIONES_CRITICAS):
#         return 3

#     # # Crítico: acceso sin autenticación
#     # if not usuario_autenticado:
#     #     return 3
#     # B. Lógica para el Login (Usuarios Anónimos)
#     if not usuario_autenticado:
#         # ✅ SI ES PÚBLICA: Nivel 1 (Informativo, no pide campos extra)
#         if operacion_lower in OPERACIONES_PUBLICAS:
#             return 1
        
#         # ❌ SI NO ES PÚBLICA: Nivel 3 (Alguien intenta entrar a la fuerza)
#         return 3

#     # Advertencia: fuera de horario laboral
#     if hora not in HORARIO_LABORAL:
#         return 2

#     # Advertencia: mutations fuera de lo normal
#     if 'mutation' in operacion_lower or 'crear' in operacion_lower or 'actualizar' in operacion_lower:
#         return 2

#     return 1

# Basado estrictamente en la Sección 3 del Manual
def evaluar_nivel_riesgo(operacion: str, hora: int, usuario_autenticado: bool) -> int:
    """
    Retorna nivel de riesgo según el manual y el contexto horario.
    """
    operacion_lower = operacion.lower() if operacion else ''

    # 1. Crítico: Operaciones destructivas
    if any(op in operacion_lower for op in OPERACIONES_CRITICAS):
        return 3

    # 2. Manejo de Usuarios Anónimos (Sección 3.1 y 3.2)
    if not usuario_autenticado:
        if operacion_lower in OPERACIONES_PUBLICAS:
            return 1  # Riesgo bajo para el flujo normal de login
        return 3      # Riesgo crítico para intentos de acceso no autorizados

    # 3. Usuarios Autenticados - Riesgo por Horario (Sección de seguridad adicional)
    if hora not in HORARIO_LABORAL:
        return 2  # Advertencia por actividad fuera de oficina

    # 4. Advertencia por mutaciones de administración
    if 'mutation' in operacion_lower or 'actualizar' in operacion_lower:
        return 2

    return 1
def manejar_bloqueo_axes(request, *args, **kwargs):
    """Callback de django-axes cuando bloquea una IP"""
    from apps.auditoria.models import LogAuditoria, NivelRiesgo, CategoriaEvento

    raw_ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', ''))
    ip = anonymize_ip(raw_ip)

    origen_peticion = request.META.get('HTTP_ORIGIN', 'Desconocido')

    LogAuditoria.objects.create(
        ip_origen=ip,
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        url_referencia=request.META.get('HTTP_REFERER', ''),
        source_origin=request.META.get('HTTP_ORIGIN', ''),
        # expected_origin='',
        expected_origin=origen_peticion if origen_peticion != 'Desconocido' else 'http://localhost:5173',
        raw_payload_hash=stable_payload_hash({"ip": ip, "path": request.path}),
        operacion_nombre='BLOQUEO_IP_FUERZA_BRUTA',
        event_type='EVT-04',
        alert_subtype='RATE_LIMIT_EXCEEDED',
        severity='CRITICAL',
        action_taken='ACCESS_BLOCKED',
        nivel_riesgo=NivelRiesgo.CRITICO,
        categoria=CategoriaEvento.SEGURIDAD,
        tuvo_error=True,
        error_detalle=f'IP bloqueada por múltiples intentos fallidos de autenticación',
        requiere_revision=True,
    )

    logger.critical(f"[SEGURIDAD] IP bloqueada por fuerza bruta: {ip}")
    return HttpResponseForbidden("Acceso bloqueado temporalmente.")


def registrar_acceso_logs(*, correlation_id, accessor_id: str, accessor_role: str, access_purpose: str, records_accessed: int, access_filters: dict | None = None, export_format: str = ""):
    from apps.auditoria.models import LogAuditoria, NivelRiesgo, CategoriaEvento

    return LogAuditoria.objects.create(
        correlation_id=correlation_id,
        operacion_nombre="ACCESO_ADMIN_LOGS",
        operacion_tipo="query",
        event_type="EVT-06",
        nivel_riesgo=NivelRiesgo.ADVERTENCIA,
        categoria=CategoriaEvento.SEGURIDAD,
        accessor_id=accessor_id,
        accessor_role=accessor_role,
        access_purpose=access_purpose,
        records_accessed=records_accessed,
        access_filters=access_filters or {},
        export_format=export_format,
        export_performed=bool(export_format),
    )
