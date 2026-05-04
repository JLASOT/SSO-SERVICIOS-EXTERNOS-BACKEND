import json
from django.core.cache import caches

# Usa el cache "resiliencia" que ya tienes configurado en settings
cache = caches["resiliencia"]

def get_con_stale(key: str, fetch_fn, ttl_normal=600, ttl_stale=86400):
    stale_key = f"{key}:stale"

    # 1. Dato fresco
    cached = cache.get(key)
    if cached is not None:
        return cached

    # 2. Expiró, intentar refrescar
    try:
        data = fetch_fn()
        cache.set(key, data, timeout=ttl_normal)
        cache.set(stale_key, data, timeout=ttl_stale)
        return data
    except Exception:
        # 3. Servicio caído, servir dato viejo
        stale = cache.get(stale_key)
        if stale is not None:
            return stale
        raise