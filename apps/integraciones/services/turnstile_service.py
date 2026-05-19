import requests
import logging
from django.conf import settings
from django.core.exceptions import ValidationError

logger = logging.getLogger('auditoria')

class TurnstileService:
    VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"

    def verificar_token(self, token: str, ip_remota: str = None) -> bool:
        """
        Valida el token Turnstile contra la API de Cloudflare server-side.
        """
        if not token:
            raise ValidationError("Verificación de seguridad requerida. Por favor recarga la página.")

        secret = getattr(settings, "TURNSTILE_SECRET_KEY", None)
        
        # 1. PREVENCIÓN FAIL-OPEN: Comportamiento según el entorno
        if not secret:
            if getattr(settings, "DEBUG", False):
                logger.warning("MODO DEV: TURNSTILE_SECRET_KEY no configurada. Saltando validación.")
                return True
            else:
                logger.critical("PRODUCCIÓN: Falta TURNSTILE_SECRET_KEY. Bloqueando tráfico por seguridad (Fail-Closed).")
                raise ValidationError("Error interno de configuración de seguridad.")

        payload = {
            "secret": secret,
            "response": token,
        }
        
        if ip_remota:
            payload["remoteip"] = ip_remota

        try:
            # 2. PROTECCIÓN CONTRA SATURACIÓN DE WORKERS (Timeout dividido)
            # 2s para establecer conexión tcp/tls, 3s máximo esperando el JSON
            resp = requests.post(self.VERIFY_URL, data=payload, timeout=(2.0, 3.0))
            resp.raise_for_status()
            data = resp.json()
            
        except requests.Timeout:
            logger.error(f"Timeout al verificar Turnstile (IP: {ip_remota}). Cloudflare está lento o inalcanzable.")
            raise ValidationError("El servicio de seguridad está demorado. Por favor intenta de nuevo.")
            
        except requests.RequestException as e:
            logger.error(f"Error de red verificando Turnstile (IP: {ip_remota}): {e}")
            raise ValidationError("No se pudo verificar la seguridad de la conexión. Intenta de nuevo.")

        if not data.get("success"):
            error_codes = data.get("error-codes", [])
            # 3. AUDITORÍA MEJORADA: Incluimos la IP para poder rastrear ataques en los logs
            logger.warning(f"Turnstile rechazó el token. IP: {ip_remota} | Códigos: {error_codes}")
            
            # Mensajes personalizados según el código de Cloudflare (Opcional, mejora UX)
            if "timeout-or-duplicate" in error_codes:
                raise ValidationError("El desafío de seguridad ha expirado o ya fue usado. Recarga la página.")
                
            raise ValidationError("Verificación de seguridad fallida. Eres sospechoso de ser un bot.")

        return True