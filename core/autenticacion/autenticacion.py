
import jwt
import strawberry
from graphql import GraphQLError
from django.utils import timezone
from .estructura import UsuarioExterno


from .jwt import DecodificadorJWT

class GuardAutenticacion:
    
    @staticmethod
    def obtener_token(info: strawberry.Info) -> str:
        request = info.context.request
        # 1. Buscar en Cookie
        token = request.COOKIES.get('sso_access_token') 
        if token: return token
        
        # 2. Buscar en Header (Backup)
        auth = request.headers.get('Authorization', '')
        if auth.startswith('Bearer '):
            return auth.split(' ')[1]
        return None

    @staticmethod
    def autenticar(info: strawberry.Info) -> dict:
        """Valida el token y retorna los datos del usuario."""
        token = GuardAutenticacion.obtener_token(info)
        
        if not token:
            raise GraphQLError("No autenticado. Proporciona un token válido.")
        
        try:

            token_decodificado = DecodificadorJWT.decodificar_token(token)
            
            datos_usuario = DecodificadorJWT.extraer_datos_usuario(token_decodificado)
            
            usuario_obj = UsuarioExterno.desde_dict(datos_usuario)
            
            info.context.usuario = datos_usuario
            info.context.request.user = usuario_obj
            
            return datos_usuario

        except Exception as e:
            raise GraphQLError(f"Error de autenticación: {str(e)}")
