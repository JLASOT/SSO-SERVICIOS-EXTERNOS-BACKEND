# apps/integraciones/services/turnstile_service.py
import requests
import logging
from django.conf import settings

logger = logging.getLogger('auditoria')

class TurnstileService:
    VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"

    def verificar_token(self, token: str, ip_remota: str = None) -> bool:
        """
        Valida el token Turnstile contra la API de Cloudflare server-side.
        Lanza Exception si el token es inválido o hay error de red.
        """
        if not token:
            raise Exception("Verificación de seguridad requerida. Por favor recarga la página.")

        secret = getattr(settings, "TURNSTILE_SECRET_KEY", None)
        if not secret:
            logger.warning("TURNSTILE_SECRET_KEY no configurada. Saltando validación.")
            # En desarrollo puedes retornar True para no bloquear.
            # En producción esto debería ser un error duro.
            return True

        payload = {
            "secret": secret,
            "response": token,
        }
        # Enviar IP es opcional pero mejora la detección de fraude
        if ip_remota:
            payload["remoteip"] = ip_remota

        try:
            resp = requests.post(self.VERIFY_URL, data=payload, timeout=5)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            logger.error(f"Error de red al verificar Turnstile: {e}")
            raise Exception("No se pudo verificar la seguridad. Intenta de nuevo.")

        if not data.get("success"):
            error_codes = data.get("error-codes", [])
            logger.warning(f"Turnstile rechazó el token. Códigos: {error_codes}")
            raise Exception("Verificación de seguridad fallida. Por favor recarga la página.")

        return True