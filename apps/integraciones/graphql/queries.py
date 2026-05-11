
import strawberry
from typing import List, Optional
from graphql import GraphQLError

from .types import ClienteRemotoType, EstudianteExternoType, ClienteSsoType, UsuarioExternoDinamicoType
from ..services.cliente_service import ClienteService
from apps.integraciones.services.mock_informix import MOCK_USUARIOS_INFORMIX

# --- 1. QUERIES DE AUTENTICACIÓN Y FLUJO SSO ---

@strawberry.type
class SsoAuthQueries:
    
    @strawberry.field(description="Obtiene los datos públicos de un sistema para la pantalla de consentimiento")
    def info_solicitud_sso(self, client_id: str) -> ClienteSsoType:
        try:
            # 🛡️ Lógica delegada al servicio (Clean Architecture)
            return ClienteService().obtener_info_solicitud(client_id)
        except Exception as e:
            raise GraphQLError(str(e))

    # @strawberry.field(description="Consumo de datos vía Back-Channel para el sistema externo")
    # def consultar_estudiante_externo(self, info: strawberry.Info, codigo_autorizacion: str) -> Optional[EstudianteExternoType]:
    #     try:
    #         request = info.context.request
    #         auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            
    #         # 🛡️ Pasamos el request crudo. El servicio extrae la auditoría.
    #         datos = ClienteService().ejecutar_consulta_segura(auth_header, codigo_autorizacion, request=request)
    #         return EstudianteExternoType(**datos)
    #     except Exception as e:
    #         raise GraphQLError(str(e))
    @strawberry.field(description="Consumo de datos vía Back-Channel para el sistema externo")
    def consultar_usuario_externo(self, info: strawberry.Info, codigo_autorizacion: str) -> Optional[UsuarioExternoDinamicoType]:
        try:
            request = info.context.request
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            
            # El servicio ya funciona perfecto
            datos = ClienteService().ejecutar_consulta_segura(auth_header, codigo_autorizacion, request=request)
            
            # ✨ Devolvemos el tipo global
            return UsuarioExternoDinamicoType(datos_autorizados=datos)
        except Exception as e:
            raise GraphQLError(str(e))

    @strawberry.field(description="Valida si el estudiante existe en Informix (Simulado)")
    def validar_estudiante_informix(self, identificador: str, password: str) -> str:
        try:
            # En el futuro, esto también debería ir al ClienteService
            estudiante = MOCK_USUARIOS_INFORMIX.get(identificador)
            if not estudiante or estudiante["password"] != password:
                raise Exception("Registro o contraseña incorrectos.")
            return estudiante["nombre"]
        except Exception as e:
            raise GraphQLError(str(e))


# --- 2. QUERIES DE ADMINISTRACIÓN (Panel) ---

@strawberry.type
class SsoAdminQueries:
    
    @strawberry.field(description="Consulta para validar una API Key.")
    def validar_cliente(self, api_key: str) -> Optional[ClienteRemotoType]:
        try:
            cliente, error = ClienteService().validar_acceso(api_key)
            if error:
                raise Exception(error)
            return cliente
        except Exception as e:
            raise GraphQLError(str(e))

    @strawberry.field(description="Retorna la lista de todos los sistemas externos registrados")
    def clientes_externos(self) -> List[ClienteSsoType]:
        try:
            return ClienteService().listar_sistemas()
        except Exception as e:
            raise GraphQLError(str(e))

    @strawberry.field(description="Obtiene un sistema externo específico por su ID")
    def cliente_por_id(self, id: strawberry.ID) -> Optional[ClienteSsoType]:
        try:
            return ClienteService().obtener_cliente_por_id(id)
        except Exception as e:
            raise GraphQLError(str(e))


# --- 3. COMPOSICIÓN FINAL (El Embudo) ---

@strawberry.type
class IntegracionQuery(SsoAuthQueries, SsoAdminQueries):
    pass