import logging
import re
import time
import uuid
from urllib.parse import urlparse

from django.conf import settings
from django.http import HttpResponseForbidden

from apps.auditoria.security import anonymize_ip, is_authorized_origin, stable_payload_hash

logger = logging.getLogger("auditoria")
INJECTION_PATTERN = re.compile(r"(\bunion\b|\bselect\b|\bdrop\b|\bor\s+1=1\b|<script\b)", re.IGNORECASE)


class IframeSecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.dominios_autorizados = getattr(settings, "IFRAME_DOMINIOS_AUTORIZADOS", [])

    def __call__(self, request):
        referer = request.META.get("HTTP_REFERER", "")
        origin = request.META.get("HTTP_ORIGIN", "")
        ip = self._obtener_ip_real(request)
        user_agent = request.META.get("HTTP_USER_AGENT", "")
        correlation_id = request.META.get("HTTP_X_CORRELATION_ID") or str(uuid.uuid4())

        es_iframe = request.META.get("HTTP_SEC_FETCH_DEST", "") == "iframe"
        iframe_autorizado = True

        if es_iframe or origin:
            iframe_autorizado = self._verificar_origen(origin or referer)
            if not iframe_autorizado:
                self._log_acceso_no_autorizado(ip, origin, referer, user_agent)
                return HttpResponseForbidden("Origen no autorizado. Este incidente ha sido registrado.")

        if self._detecta_inyeccion(request):
            self._log_injection_attempt(ip, origin, referer, user_agent)
            return HttpResponseForbidden("Solicitud bloqueada por patron malicioso.")

        if es_iframe or origin:
            self._log_iframe_init(request, ip, origin, referer, user_agent, correlation_id, iframe_autorizado)

        request.audit_data = {
            "ip": anonymize_ip(ip),
            "referer": referer,
            "origin": origin,
            "user_agent": user_agent,
            "iframe_autorizado": iframe_autorizado,
            "tiempo_inicio": time.time(),
            "session_id": request.session.session_key or "",
            "correlation_id": correlation_id,
        }

        return self.get_response(request)

    def _obtener_ip_real(self, request) -> str:
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")

    def _verificar_origen(self, origen: str) -> bool:
        return is_authorized_origin(origen, self.dominios_autorizados)

    def _log_iframe_init(self, request, ip, origin, referer, user_agent, correlation_id, iframe_autorizado):
        from apps.auditoria.models import CategoriaEvento, LogAuditoria, NivelRiesgo

        source_url = origin or referer
        parsed = urlparse(source_url) if source_url else None
        source_domain = parsed.hostname if parsed else ""
        iframe_origin = self.dominios_autorizados[0] if self.dominios_autorizados else ""

        LogAuditoria.objects.create(
            ip_origen=anonymize_ip(ip),
            correlation_id=correlation_id,
            user_agent=user_agent,
            origin_header=origin,
            url_referencia=referer,
            operacion_nombre="IFRAME_INIT",
            event_type="EVT-01",
            categoria=CategoriaEvento.IFRAME,
            nivel_riesgo=NivelRiesgo.INFO,
            source_domain=source_domain or "",
            iframe_origin=iframe_origin or "",
            render_status="SUCCESS" if iframe_autorizado else "BLOCKED",
            csp_violation=False,
            sandbox_attributes=[],
        )

    def _log_acceso_no_autorizado(self, ip, origin, referer, user_agent):
        from apps.auditoria.models import CategoriaEvento, LogAuditoria, NivelRiesgo

        LogAuditoria.objects.create(
            ip_origen=anonymize_ip(ip),
            correlation_id=uuid.uuid4(),
            user_agent=user_agent,
            url_referencia=referer,
            origin_header=origin,
            operacion_nombre="IFRAME_ORIGEN_NO_AUTORIZADO",
            event_type="EVT-04",
            alert_subtype="INVALID_ORIGIN",
            source_origin=origin or "",
            expected_origin=",".join(self.dominios_autorizados),
            raw_payload_hash=stable_payload_hash({"origin": origin, "referer": referer}),
            severity="CRITICAL",
            action_taken="ACCESS_BLOCKED",
            nivel_riesgo=NivelRiesgo.CRITICO,
            categoria=CategoriaEvento.SEGURIDAD,
            iframe_autorizado=False,
            tuvo_error=True,
            error_detalle=f"Intento de acceso desde origen no autorizado: {origin or referer}",
            requiere_revision=True,
        )
        logger.warning(f"[IFRAME] Acceso bloqueado desde origen: {origin or referer} | IP: {ip}")

    def _detecta_inyeccion(self, request) -> bool:
        inspected_values = list(request.GET.values()) + list(request.POST.values())
        return any(INJECTION_PATTERN.search(str(value or "")) for value in inspected_values)

    def _log_injection_attempt(self, ip, origin, referer, user_agent):
        from apps.auditoria.models import CategoriaEvento, LogAuditoria, NivelRiesgo

        LogAuditoria.objects.create(
            ip_origen=anonymize_ip(ip),
            correlation_id=uuid.uuid4(),
            user_agent=user_agent,
            url_referencia=referer,
            origin_header=origin,
            operacion_nombre="INJECTION_ATTEMPT_BLOQUEADO",
            event_type="EVT-04",
            alert_code="INJECTION_ATTEMPT",
            alert_subtype="INJECTION_ATTEMPT",
            source_origin=origin or "",
            expected_origin=",".join(self.dominios_autorizados),
            raw_payload_hash=stable_payload_hash({"referer": referer, "origin": origin}),
            severity="CRITICAL",
            action_taken="ACCESS_BLOCKED",
            nivel_riesgo=NivelRiesgo.CRITICO,
            categoria=CategoriaEvento.SEGURIDAD,
            iframe_autorizado=False,
            tuvo_error=True,
            error_detalle="Patron potencial de inyeccion detectado en payload HTTP.",
            requiere_revision=True,
        )
