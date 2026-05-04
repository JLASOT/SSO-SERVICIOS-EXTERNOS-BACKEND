import jwt
from typing import Optional, Dict, Any
from django.conf import settings
from graphql import GraphQLError

class DecodificadorJWT:
    """Decodificador de JWT con verificación asimétrica (RSA)"""
    
    @staticmethod
    def obtener_llave_publica() -> str:
        """Obtiene la llave pública desde settings y la formatea correctamente"""
        llave_publica = getattr(settings, 'JWT_LLAVE_PUBLICA', None)
        
        if not llave_publica:
            raise ValueError(
                "JWT_LLAVE_PUBLICA no configurada. "
                "Agrega JWT_LLAVE_PUBLICA en .env"
            )
        
        # Reemplaza \n literales por saltos de línea reales
        llave_publica = llave_publica.replace('\\n', '\n')
        
        return llave_publica
    
    @staticmethod
    def decodificar_token(token: str) -> Dict[str, Any]:
        """
        Decodifica y valida un JWT usando la llave pública.
        
        Args:
            token: Token JWT a decodificar
            
        Returns:
            Dict con los datos decodificados del token
            
        Raises:
            GraphQLError: Si el token es inválido o expiró
        """
        try:
            llave_publica = DecodificadorJWT.obtener_llave_publica()
            
            # Decodificamos con algoritmo RS256 (asimétrico)
            decodificado = jwt.decode(
                token,
                llave_publica,
                algorithms=['RS256'],
                options={
                    'verify_signature': True,
                    'verify_exp': True,
                    'verify_iat': True,
                }
            )
            
            return decodificado
            
        except jwt.ExpiredSignatureError:
            raise GraphQLError("Token expirado. Por favor, inicia sesión nuevamente.")
            
        except jwt.InvalidTokenError as e:
            raise GraphQLError(f"Token inválido: {str(e)}")
            
        except Exception as e:
            raise GraphQLError(f"Error al validar token: {str(e)}")
    
    

    @staticmethod
    def extraer_datos_usuario(token_decodificado: Dict[str, Any]) -> Dict[str, Any]:
        usuario = token_decodificado.get('usuario', {})
        

        roles = usuario.get('roles', [])
        cargo_principal = roles[0].get('nombre', 'Funcionario') if roles else 'Funcionario'

        profile_picture = usuario.get('profile_picture')
        profile_picture_url = profile_picture.get('url') if isinstance(profile_picture, dict) else None


        return {
            'id_usuario': token_decodificado.get('user_id'),
            'nombre_usuario': usuario.get('username'),
            'codigo_usuario': usuario.get('codigo_administrativo'),
            'nombre': usuario.get('nombre'),
            'apellido': '',
            'correo': usuario.get('correo'), 
            'unidad_codigo': usuario.get('codigo_unidad'),
            'cargo': cargo_principal,
            'permisos': DecodificadorJWT._extraer_permisos(usuario),
            'device_hash': token_decodificado.get('device_hash', None),  # <-- agrega esto
            'profile_picture_url': profile_picture_url,
        }

    @staticmethod
    def _extraer_permisos(usuario: Dict[str, Any]) -> set:
        permisos = set()
        for rol in usuario.get('roles', []):
            for aplicacion in rol.get('aplicaciones', []):
                if aplicacion.get('nombre') in ['seguimiento-tramites', 'sistema-seguimiento']:
                    for permiso in aplicacion.get('permisos', []):
                        codigo = permiso.get('codigo')
                        if codigo:
                            permisos.add(codigo)
        return permisos