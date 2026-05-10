import strawberry
from typing import Optional
from .types import ClienteRemotoType, EstudianteExternoType, ClienteSsoType
from ..services.cliente_service import ClienteService
from typing import List
from apps.integraciones.services.mock_informix import MOCK_USUARIOS_INFORMIX

@strawberry.type
class IntegracionQuery:
    @strawberry.field
    def validar_cliente(self, api_key: str) -> Optional[ClienteRemotoType]:
        """
        Consulta para validar una API Key.
        Si es válida y no ha expirado, devuelve los datos del cliente.
        """
        service = ClienteService()
        cliente, error = service.validar_acceso(api_key)
        
        if error:

            raise Exception(error)
            
        return cliente
    
    @strawberry.field
    def consultar_estudiante_externo(self, info, codigo_autorizacion: str) -> Optional[EstudianteExternoType]:
        request = info.context.request
        
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')

        # audit_data = getattr(request, 'audit_data', {})
        base_audit = getattr(request, 'audit_data', {})
        audit_data = {
            **base_audit,
            'ip': request.META.get('REMOTE_ADDR'),
            'user_agent': request.META.get('HTTP_USER_AGENT'),
            'correlation_id': request.META.get('HTTP_X_CORRELATION_ID') # <--- NUEVO
        }
        
        service = ClienteService()
        datos = service.ejecutar_consulta_segura(auth_header, codigo_autorizacion, audit_data)
        
        return EstudianteExternoType(**datos)
    
    @strawberry.field(description="Retorna la lista de todos los sistemas externos registrados")
    def clientes_externos(self) -> List[ClienteSsoType]:
        service = ClienteService()
        return service.listar_sistemas()
    
    @strawberry.field(description="Obtiene los datos públicos de un sistema para la pantalla de consentimiento")
    def info_solicitud_sso(self, client_id: str) -> ClienteSsoType:
        service = ClienteService()
        cliente = service.repository.obtener_por_id(client_id)
        
        if not cliente or not cliente.activo:
            raise Exception("El sistema solicitante no existe o está desactivado.")
            
        return ClienteSsoType(
            id=cliente.id,
            nombre=cliente.nombre,
            client_id=str(cliente.id),
            redirect_uris=cliente.urls_devolucion_llamada,
            origenes_permitidos=cliente.origenes_permitidos,
            limite_peticiones=cliente.limite_peticiones_hora,
            activo=cliente.activo,
            fecha_creacion=cliente.creado_en,
            configuracion_retorno=cliente.configuracion_retorno 
        )
    
    @strawberry.field(description="Valida si el estudiante existe en Informix (Simulado)")
    def validar_estudiante_informix(self, identificador: str, password: str) -> str:
        
        estudiante = MOCK_USUARIOS_INFORMIX.get(identificador)
        
        if not estudiante or estudiante["password"] != password:
            raise Exception("Registro o contraseña incorrectos.")
        
        return estudiante["nombre"]
    
    @strawberry.field(description="Obtiene un sistema externo específico por su ID")
    def cliente_por_id(self, id: strawberry.ID) -> Optional[ClienteSsoType]:
        service = ClienteService()
        return service.obtener_cliente_por_id(id)

