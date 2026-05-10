import hashlib
import hmac
import ipaddress
import json
from typing import Any
from urllib.parse import urlparse

from django.conf import settings


def canonical_origin(value: str) -> str:
    if not value:
        return ""
    parsed = urlparse(value.strip())
    if not parsed.scheme or not parsed.hostname:
        return ""
    port = parsed.port
    if port is None:
        port = 443 if parsed.scheme == "https" else 80
    return f"{parsed.scheme.lower()}://{parsed.hostname.lower()}:{port}"


def is_authorized_origin(candidate: str, allowed_origins: list[str]) -> bool:
    normalized_candidate = canonical_origin(candidate)
    if not normalized_candidate:
        return False
    normalized_allowed = {canonical_origin(origin) for origin in allowed_origins}
    return normalized_candidate in normalized_allowed


def anonymize_ip(raw_ip: str | None) -> str | None:
    if not raw_ip:
        return None
    try:
        ip_obj = ipaddress.ip_address(raw_ip.strip())
    except ValueError:
        return None

    if ip_obj.version == 4:
        octets = ip_obj.exploded.split(".")
        return f"{octets[0]}.{octets[1]}.{octets[2]}.0"

    network = ipaddress.ip_network(f"{ip_obj.exploded}/48", strict=False)
    return network.network_address.compressed


def stable_payload_hash(payload: Any) -> str:
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def hmac_user_id(user_id: str) -> str:
    # 🚨 NOTA: Si también quieres refactorizar tu variable de entorno en settings.py,
    # deberías cambiar "STUDENT_HASH_SECRET" por "USER_HASH_SECRET".
    # Por ahora lo dejaremos como está para no romper tu .env
    # key = getattr(settings, "STUDENT_HASH_SECRET", settings.SECRET_KEY)
    key = getattr(settings, "USER_HASH_SECRET", settings.SECRET_KEY)
    digest = hmac.new(
        key=key.encode("utf-8"),
        # 🚨 CAMBIO AQUÍ: student_id -> user_id
        msg=user_id.strip().encode("utf-8"),
        digestmod=hashlib.sha256,
    )
    return digest.hexdigest()
