
import uuid
import logging
from typing import Optional
from django.http import HttpResponseForbidden
from apps.auditoria.security import anonymize_ip, stable_payload_hash

# from apps.auditoria.tasks import tarea_guardar_log_auditoria

logger = logging.getLogger('auditoria')


CAMPOS_SENSIBLES = {
    'password', 'contrasena', 'contrasenia',
    'token', 'access_token', 'refresh_token',
    'secret', 'pin', 'cvv', 'cvc',
    'numero_ci', 'ci', 'carnet',         
    'cuenta_bancaria', 'numero_cuenta',
    'telefono', 'celular',
}


OPERACIONES_CRITICAS = {
    'eliminar', 'delete', 'borrar', 'remove',
    'desactivar', 'disable', 'bloquear',
}

HORARIO_LABORAL = range(7, 20)  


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
            resultado[clave] = sanitizar_variables(valor) 
        else:
            resultado[clave] = valor
    return resultado

OPERACIONES_PUBLICAS = {
    'infosolicitudsso',        
    'autenticaridentidad',       
    'generarcodigosso',         
    'introspectionsquery'      
}


def evaluar_nivel_riesgo(operacion: str, hora: int, usuario_autenticado: bool) -> int:
    """
    Retorna nivel de riesgo según el manual y el contexto horario.
    """
    operacion_lower = operacion.lower() if operacion else ''

    if any(op in operacion_lower for op in OPERACIONES_CRITICAS):
        return 3

    if not usuario_autenticado:
        if operacion_lower in OPERACIONES_PUBLICAS:
            return 1  
        return 3    

    if hora not in HORARIO_LABORAL:
        return 2 


    if 'mutation' in operacion_lower or 'actualizar' in operacion_lower:
        return 2

    return 1
def manejar_bloqueo_axes(request, *args, **kwargs):
    """Callback de django-axes cuando bloquea una IP"""
    from apps.auditoria.models import (
        LogAuditoria, NivelRiesgo, CategoriaEvento, EventoAuditoria, 
        SubtipoAlerta, SeveridadAlerta, AccionTomadaAlerta
    )

    from apps.auditoria.tasks import tarea_guardar_log_auditoria

    from apps.auditoria.security import anonymize_ip, stable_payload_hash
    # Importamos la función que ya creamos para no repetir código
    from apps.auditoria.utils import obtener_ip_cliente_axes

    # raw_ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', ''))
    # ip = anonymize_ip(raw_ip)
    ip_real = obtener_ip_cliente_axes(request)
    
    # 2. ANONIMIZAR (Ahora sí funcionará porque recibe una sola IP limpia)
    ip = anonymize_ip(ip_real)

    origen_peticion = request.META.get('HTTP_ORIGIN', 'Desconocido')

    # LogAuditoria.objects.create(
    #     ip_origen=ip,
    #     user_agent=request.META.get('HTTP_USER_AGENT', ''),
    #     url_referencia=request.META.get('HTTP_REFERER', ''),
    #     source_origin=request.META.get('HTTP_ORIGIN', ''),
    #     # expected_origin='',
    #     expected_origin=origen_peticion if origen_peticion != 'Desconocido' else 'http://localhost:5173',
    #     raw_payload_hash=stable_payload_hash({"ip": ip, "path": request.path}),
    #     operacion_nombre='BLOQUEO_IP_FUERZA_BRUTA',
    #     event_type=EventoAuditoria.EVT_04_SECURITY_ALERT.value,
    #     alert_subtype=SubtipoAlerta.RATE_LIMIT_EXCEEDED.value,
    #     severity=SeveridadAlerta.CRITICAL.value,
    #     action_taken=AccionTomadaAlerta.ACCESS_BLOCKED.value,
    #     nivel_riesgo=NivelRiesgo.CRITICO.value,
    #     categoria=CategoriaEvento.SEGURIDAD.value,
    #     tuvo_error=True,
    #     error_detalle=f'IP bloqueada por múltiples intentos fallidos de autenticación',
    #     requiere_revision=True,
    # )
    paquete_bloqueo = {
        "usuario_id": None,
        "ip_origen": ip,
        "correlation_id": str(request.META.get('HTTP_X_CORRELATION_ID') or uuid.uuid4()),
        "user_agent": request.META.get('HTTP_USER_AGENT', ''),
        "url_referencia": request.META.get('HTTP_REFERER', ''),
        "source_origin": request.META.get('HTTP_ORIGIN', ''),
        "expected_origin": origen_peticion if origen_peticion != 'Desconocido' else 'DOMINIO_DEL_CLIENTE_AUTORIZADO',
        "raw_payload_hash": stable_payload_hash({"ip": ip, "path": request.path}),
        "operacion_nombre": 'BLOQUEO_IP_FUERZA_BRUTA',
        "event_type": EventoAuditoria.EVT_04_SECURITY_ALERT.value,
        "alert_subtype": SubtipoAlerta.RATE_LIMIT_EXCEEDED.value,
        "severity": SeveridadAlerta.CRITICAL.value,
        "action_taken": AccionTomadaAlerta.ACCESS_BLOCKED.value,
        "nivel_riesgo": NivelRiesgo.CRITICO.value,
        "categoria": CategoriaEvento.SEGURIDAD.value,
        "tuvo_error": True,
        # "error_detalle": 'IP bloqueada por múltiples intentos fallidos de autenticación',
        "error_detalle": f'IP {ip_real} bloqueada por múltiples intentos fallidos de autenticación',
        "requiere_revision": True,
    }

    tarea_guardar_log_auditoria.delay(paquete_bloqueo)

    logger.critical(f"[SEGURIDAD] IP bloqueada por fuerza bruta: {ip_real}| IP Anónima: {ip}")
    return HttpResponseForbidden("Acceso bloqueado temporalmente.")


def registrar_acceso_logs(*, correlation_id, accessor_id: str, accessor_role: str, access_purpose: str, records_accessed: int, access_filters: dict | None = None, export_format: str = ""):
    from apps.auditoria.models import LogAuditoria, NivelRiesgo, CategoriaEvento, EventoAuditoria
    

    return LogAuditoria.objects.create(
        correlation_id=correlation_id,
        operacion_nombre="ACCESO_ADMIN_LOGS",
        operacion_tipo="query",

        event_type=EventoAuditoria.EVT_06_LOG_ACCESS.value,
        nivel_riesgo=NivelRiesgo.ADVERTENCIA.value,
        categoria=CategoriaEvento.SEGURIDAD.value,

        accessor_id=accessor_id,
        accessor_role=accessor_role,
        access_purpose=access_purpose,
        records_accessed=records_accessed,
        access_filters=access_filters or {},
        export_format=export_format,
        export_performed=bool(export_format),
    )

# def obtener_ip_cliente_axes(request):
#     """
#     Extrae la IP real del cliente.
#     Con uvicorn --proxy-headers activado, Django ya procesa
#     X-Forwarded-For correctamente en REMOTE_ADDR solo si hay
#     1 proxy de confianza. Para múltiples proxies tomamos el primero.
#     """
#     x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
#     if x_forwarded_for:
#         # El primero (izquierda) es siempre el cliente real
#         ip = x_forwarded_for.split(',')[0].strip()
#         return ip
#     return request.META.get('REMOTE_ADDR')
def obtener_ip_cliente_axes(request):
    # 1. Capturamos los datos crudos
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    remote = request.META.get('REMOTE_ADDR')
    real_ip = request.META.get('HTTP_X_REAL_IP')

    # 2. LOGS DE DIAGNÓSTICO (Esto saldrá en tu consola de Docker)
    print("\n" + "🚀" * 10 + " [DEBUG DE RED AXES] " + "🚀" * 10)
    print(f"CABECERA X-Forwarded-For: {xff}")
    print(f"CABECERA X-Real-IP:       {real_ip}")
    print(f"REMOTE_ADDR (Directo):    {remote}")

    if xff:
        # 3. Intentamos extraer la IP del estudiante (la primera)
        lista_ips = [ip.strip() for ip in xff.split(',')]
        ip_estudiante = lista_ips[0]
        
        print(f"✅ DETECTADO XFF. Lista completa: {lista_ips}")
        print(f"🎯 IP SELECCIONADA PARA BLOQUEO: {ip_estudiante}")
        print("🚀" * 25 + "\n")
        return ip_estudiante

    # 4. Fallback si no hay proxies
    print(f"⚠️ NO HAY XFF. Usando Remote Addr: {remote}")
    print("🚀" * 25 + "\n")
    return remote