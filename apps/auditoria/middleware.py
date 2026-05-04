# auditoria/middleware.py
import logging
import time
from django.conf import settings
from django.http import HttpResponseForbidden

logger = logging.getLogger('auditoria')


class IframeSecurityMiddleware:
    """
    Middleware que:
    1. Verifica que el IFRAME venga de un dominio autorizado
    2. Bloquea activamente los no autorizados
    3. Adjunta datos de auditoría al objeto request
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.dominios_autorizados = getattr(settings, 'IFRAME_DOMINIOS_AUTORIZADOS', [])

    def __call__(self, request):
        # ── Capturar metadatos ──────────────────────────────────────
        referer = request.META.get('HTTP_REFERER', '')
        origin = request.META.get('HTTP_ORIGIN', '')
        ip = self._obtener_ip_real(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')

        # ── Verificar si la request viene de un IFRAME ─────────────
        # Las requests de IFRAME siempre tienen el header Sec-Fetch-Dest: iframe
        es_iframe = request.META.get('HTTP_SEC_FETCH_DEST', '') == 'iframe'
        iframe_autorizado = True  # Por defecto, no es IFRAME o no requiere verificación

        if es_iframe or origin:
            iframe_autorizado = self._verificar_origen(origin or referer)

            if not iframe_autorizado:
                # Registrar el intento no autorizado
                self._log_acceso_no_autorizado(ip, origin, referer, user_agent)
                return HttpResponseForbidden(
                    "Origen no autorizado. Este incidente ha sido registrado."
                )

        # ── Adjuntar datos al request para uso en GraphQL ──────────
        request.audit_data = {
            'ip': ip,
            'referer': referer,
            'origin': origin,
            'user_agent': user_agent,
            'iframe_autorizado': iframe_autorizado,
            'tiempo_inicio': time.time(),
            'session_id': request.session.session_key or '',
        }

        response = self.get_response(request)
        return response

    def _obtener_ip_real(self, request) -> str:
        """Obtiene la IP real considerando proxys y balanceadores de carga"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            # El primer IP de la lista es el cliente real
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')

    def _verificar_origen(self, origen: str) -> bool:
        """Verifica si el origen está en la lista blanca"""
        if not origen:
            return False
        return any(origen.startswith(dominio) for dominio in self.dominios_autorizados)

    def _log_acceso_no_autorizado(self, ip, origin, referer, user_agent):
        from apps.auditoria.models import LogAuditoria, NivelRiesgo, CategoriaEvento
        LogAuditoria.objects.create(
            ip_origen=ip or None,
            user_agent=user_agent,
            url_referencia=referer,
            origin_header=origin,
            operacion_nombre='IFRAME_ORIGEN_NO_AUTORIZADO',
            nivel_riesgo=NivelRiesgo.CRITICO,
            categoria=CategoriaEvento.SEGURIDAD,
            iframe_autorizado=False,
            tuvo_error=True,
            error_detalle=f'Intento de acceso desde origen no autorizado: {origin or referer}',
            requiere_revision=True,
        )
        logger.warning(f"[IFRAME] Acceso bloqueado desde origen: {origin or referer} | IP: {ip}")