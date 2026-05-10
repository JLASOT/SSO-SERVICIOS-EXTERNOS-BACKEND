

# import strawberry
# from strawberry.types import Info
# from ..services.cliente_service import ClienteService
# from .inputs import ActualizarClienteInput, GenerarCodigoInput, CrearClienteInput
# from .types import ClienteSsoType

# from .inputs import GenerarCodigoInput 

# @strawberry.type
# class IntegracionMutation:

#     @strawberry.mutation(description="Genera un ticket de un solo uso vinculado al estudiante y al sistema solicitante")
#     def generar_codigo_sso(self, info: Info,input: GenerarCodigoInput) -> str:
#         service = ClienteService()
        
#         request = info.context["request"]
#         audit_data = {
#             'ip': request.META.get('REMOTE_ADDR'),
#             'user_agent': request.META.get('HTTP_USER_AGENT'),
#             'origin': request.META.get('HTTP_ORIGIN'),
#             'referer': request.META.get('HTTP_REFERER'),
#         }

#         service.validar_solicitud_sso(input.client_id, input.redirect_uri)

#         ticket = service.generar_ticket_autorizacion(
#             client_id=input.client_id, 
#             registro=input.registro, 
#             password=input.password,
#             audit_data=audit_data
#         )
        
#         return ticket
    

#     @strawberry.mutation(description="Registra un nuevo sistema externo (IdP)")
#     def crear_cliente_externo(self, input: CrearClienteInput) -> ClienteSsoType:
#         service = ClienteService()
        
#         nuevo_cliente = service.crear_nuevo_cliente(input)
        
#         return ClienteSsoType(
#             id=nuevo_cliente.id,
#             nombre=nuevo_cliente.nombre,
#             descripcion=nuevo_cliente.descripcion,
#             client_id=str(nuevo_cliente.id),
#             client_secret=nuevo_cliente.api_key, 
#             redirect_uris=nuevo_cliente.urls_devolucion_llamada,
#             origenes_permitidos=nuevo_cliente.origenes_permitidos,
#             limite_peticiones=nuevo_cliente.limite_peticiones_hora,
#             activo=nuevo_cliente.activo,
#             fecha_creacion=nuevo_cliente.creado_en,
#             configuracion_retorno=nuevo_cliente.configuracion_retorno,
#         )
    
#     @strawberry.mutation(description="Actualiza la configuración de un sistema externo")
#     def actualizar_cliente_externo(self, input: ActualizarClienteInput) -> bool:
#         service = ClienteService()
#         return service.actualizar_sistema_externo(input)


import strawberry
from strawberry.types import Info
from ..services.cliente_service import ClienteService
from .inputs import ActualizarClienteInput, AutenticarIdentidadInput, GenerarCodigoInput, CrearClienteInput
from .types import ClienteSsoType

from .inputs import GenerarCodigoInput 

@strawberry.type
class IntegracionMutation:

    @strawberry.mutation(description="[OAuth2] Fase 1: Verifica credenciales y devuelve un Consent Token.")
    def autenticar_identidad_institucional(self, info: Info, input: AutenticarIdentidadInput) -> str:
        service = ClienteService()
        request = info.context["request"]

        audit_data = {
            'ip': request.META.get('REMOTE_ADDR'),
            'user_agent': request.META.get('HTTP_USER_AGENT'),
            'correlation_id': request.META.get('HTTP_X_CORRELATION_ID')
        }

        # Devuelve el CONSENT-token
        return service.autenticar_identidad_local(
            client_id=input.client_id,
            redirect_uri=input.redirect_uri,
            identificador_usuario=input.identificador,
            password=input.password,
            audit_data=audit_data
        )

    @strawberry.mutation(description="[OAuth2] Fase 2: Genera el ticket de un solo uso recibiendo el Consent Token")
    def generar_codigo_sso(self, info: Info, input: GenerarCodigoInput) -> str:
        service = ClienteService()
        request = info.context["request"]
        audit_data = {
            'ip': request.META.get('REMOTE_ADDR'),
            'user_agent': request.META.get('HTTP_USER_AGENT'),
            'correlation_id': request.META.get('HTTP_X_CORRELATION_ID')
        }

        service.validar_solicitud_sso(input.client_id, input.redirect_uri)

        # 🛡️ Solo recibe el consent_token, ni rastro del password
        ticket = service.generar_ticket_autorizacion(
            client_id=input.client_id, 
            consent_token=input.consent_token,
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
    def actualizar_cliente_externo(self, info: Info, input: ActualizarClienteInput) -> bool:
        service = ClienteService()
        request = info.context["request"]
        audit_data = {
            'ip': request.META.get('REMOTE_ADDR'),
            'user_agent': request.META.get('HTTP_USER_AGENT'),
        }
        return service.actualizar_sistema_externo(input, audit_data)
    
    @strawberry.mutation(description="Regenera el API Key (Client Secret) de un sistema externo. ACCIÓN DESTRUCTIVA.")
    def regenerar_api_key_cliente(self, info: Info, cliente_id: str) -> str:
        service = ClienteService()
        
        request = info.context["request"]
        audit_data = {
            'ip': request.META.get('REMOTE_ADDR'),
            'user_agent': request.META.get('HTTP_USER_AGENT'),
        }

        # Esto devolverá la nueva llave en texto plano una sola vez
        nueva_llave = service.regenerar_api_key(cliente_id, audit_data)
        return nueva_llave