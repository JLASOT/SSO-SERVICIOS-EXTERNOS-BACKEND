# import strawberry
# from functools import wraps
# from graphql import GraphQLError

# def tiene_permiso(permiso_codename: str):
#     def decorator(f):
#         @wraps(f)
#         def wrapper(*args, **kwargs):
#             # En Strawberry, el objeto 'info' suele estar en los kwargs o como segundo argumento
#             info = kwargs.get('info') or args[1] 
#             user = info.context.request.user
            
#             if not user.is_authenticated:
#                 raise GraphQLError("No estás autenticado.")
            
#             if not user.has_perm(permiso_codename):
#                 raise GraphQLError(f"Privilegios insuficientes: falta {permiso_codename}")
            
#             return f(*args, **kwargs)
#         return wrapper
#     return decorator


# import strawberry
# import base64
# from functools import wraps
# from graphql import GraphQLError
# from django.contrib.auth.models import User

# def tiene_permiso(permiso_codename: str):
#     def decorator(f):
#         @wraps(f)
#         def wrapper(*args, **kwargs):
#             info = next((arg for arg in args if isinstance(arg, strawberry.Info)), None)
#             request = info.context.request
            
#             user = None
#             auth_header = request.headers.get("Authorization")

#             # LEER EL TOKEN DEL HEADER
#             if auth_header and auth_header.startswith("Bearer "):
#                 try:
#                     token = auth_header.split(" ")[1]
#                     # Decodificamos tu token (username:id)
#                     decoded = base64.b64decode(token).decode().split(":")
#                     user_id = decoded[1]
#                     user = User.objects.get(id=user_id)
#                 except:
#                     user = None

#             if not user or not user.is_active:
#                 raise GraphQLError("No estás autenticado. Sesión inválida.")

#             if not user.has_perm(permiso_codename):
#                 raise GraphQLError(f"No tienes permiso para: {permiso_codename}")

#             # IMPORTANTE: Inyectamos el usuario en el request para que la mutación lo use
#             request.user = user
#             return f(*args, **kwargs)
#         return wrapper
#     return decorator


import strawberry
import base64
from functools import wraps
from graphql import GraphQLError
from django.contrib.auth.models import User

def tiene_permiso(permiso_codename: str):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            # 1. Búsqueda exhaustiva del objeto 'info'
            info = kwargs.get("info")
            if not info:
                # Buscamos en los argumentos posicionales cualquier instancia de strawberry.Info
                for arg in args:
                    if isinstance(arg, strawberry.Info):
                        info = arg
                        break

            # 2. Validación crítica de info
            if info is None:
                raise GraphQLError("Error interno: No se pudo obtener el contexto de la mutación (info is None).")

            request = info.context.request
            user = request.user

            # 3. Lógica de recuperación de Usuario (Header o Sesión)
            # if not user or not user.is_authenticated:
            #     auth_header = request.headers.get("Authorization")
            #     if auth_header and auth_header.startswith("Bearer "):
            #         try:
            #             token = auth_header.split(" ")[1]
            #             # Decodificación segura de tu token Base64
            #             decoded = base64.b64decode(token).decode().split(":")
            #             user_id = decoded[1]
            #             user = User.objects.get(id=user_id)
            #         except Exception:
            #             user = None
            # 3. Lógica de recuperación de Usuario (Prioridad al TOKEN para pruebas reales)
            auth_header = request.headers.get("Authorization")

            if auth_header and auth_header.startswith("Bearer "):
                try:
                    token = auth_header.split(" ")[1]
                    decoded = base64.b64decode(token).decode().split(":")
                    user_id = decoded[1]
                    user = User.objects.get(id=user_id)
                    # Forzamos que el usuario sea el del token, incluso si hay sesión de admin
                except Exception:
                    pass 

            # Si no hubo token o falló, recién ahí usamos la sesión del navegador
            if not user or not user.is_authenticated:
                user = request.user

            # 4. Verificación final de identidad y permisos
            if not user or not user.is_active:
                raise GraphQLError("No autorizado: Debes iniciar sesión.")

            if not user.has_perm(permiso_codename):
                raise GraphQLError(f"Permiso denegado: Se requiere '{permiso_codename}'.")

            # Importante: Sincronizar el usuario con el request para la lógica de la mutación
            request.user = user
            return f(*args, **kwargs)
        return wrapper
    return decorator