# import os
# from django.core.asgi import get_asgi_application

# os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

# application = get_asgi_application()


import os
from django.core.asgi import get_asgi_application

# 1. Priorizamos la variable de entorno que definimos en el Docker (DJANGO_SETTINGS_MODULE)
# Si no existe, por defecto usa .local
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

# 2. Inicializamos la aplicación ASGI de Django
django_asgi_app = get_asgi_application()

# 3. Definimos la aplicación final. 
# Por ahora es simple, pero esta estructura te permite añadir WebSockets (ProtocolTypeRouter) 
# fácilmente si en el futuro necesitas tiempo real en tu sistema de trámites.
application = django_asgi_app