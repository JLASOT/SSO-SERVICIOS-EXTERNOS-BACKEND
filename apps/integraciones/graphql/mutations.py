

import strawberry
from strawberry.types import Info
from ..services.cliente_service import ClienteService
from .inputs import ActualizarClienteInput, GenerarCodigoInput, CrearClienteInput
from .types import ClienteSsoType

from .inputs import GenerarCodigoInput 

@strawberry.type
class IntegracionMutation:

    @strawberry.mutation(description="Genera un ticket de un solo uso vinculado al estudiante y al sistema solicitante")
    def generar_codigo_sso(self, info: Info,input: GenerarCodigoInput) -> str:
        service = ClienteService()
        
        request = info.context["request"]
        audit_data = {
            'ip': request.META.get('REMOTE_ADDR'),
            'user_agent': request.META.get('HTTP_USER_AGENT'),
            'origin': request.META.get('HTTP_ORIGIN'),
            'referer': request.META.get('HTTP_REFERER'),
        }

        service.validar_solicitud_sso(input.client_id, input.redirect_uri)

        ticket = service.generar_ticket_autorizacion(
            client_id=input.client_id, 
            registro=input.registro, 
            password=input.password,
            audit_data=audit_data
        )
        
        return ticket
    

    @strawberry.mutation(description="Registra un nuevo sistema externo (IdP)")
    def crear_cliente_externo(self, input: CrearClienteInput) -> ClienteSsoType:
        service = ClienteService()
        
        nuevo_cliente = service.crear_nuevo_cliente(input)
        
        return ClienteSsoType(
            id=nuevo_cliente.id,
            nombre=nuevo_cliente.nombre,
            descripcion=nuevo_cliente.descripcion,
            client_id=str(nuevo_cliente.id),
            client_secret=nuevo_cliente.api_key, 
            redirect_uris=nuevo_cliente.urls_devolucion_llamada,
            origenes_permitidos=nuevo_cliente.origenes_permitidos,
            limite_peticiones=nuevo_cliente.limite_peticiones_hora,
            activo=nuevo_cliente.activo,
            fecha_creacion=nuevo_cliente.creado_en,
            configuracion_retorno=nuevo_cliente.configuracion_retorno,
        )
    
    @strawberry.mutation(description="Actualiza la configuración de un sistema externo")
    def actualizar_cliente_externo(self, input: ActualizarClienteInput) -> bool:
        service = ClienteService()
        return service.actualizar_sistema_externo(input)
