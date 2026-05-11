
import strawberry
from strawberry.types import Info
from graphql import GraphQLError

from ..services.cliente_service import ClienteService
from .inputs import ActualizarClienteInput, AutenticarIdentidadInput, GenerarCodigoInput, CrearClienteInput, RechazarConsentimientoInput
from .types import ClienteSsoType
from apps.integraciones.services.turnstile_service import TurnstileService


@strawberry.type
class SsoAuthMutations:
    
    @strawberry.mutation(description="[OAuth2] Fase 1: Verifica credenciales y devuelve un Consent Token.")
    def autenticar_identidad_institucional(self, info: Info, input: AutenticarIdentidadInput) -> str:
        try:
            
            request = info.context["request"]
            ip = request.META.get("REMOTE_ADDR", "")

            # ① Validación Turnstile ANTES de cualquier lógica de negocio
            TurnstileService().verificar_token(
                token=input.cf_turnstile_response,
                ip_remota=ip
            )


            # 🛡️ Desglosamos el input para que encaje con la firma del Servicio
            return ClienteService().autenticar_identidad_local(
                client_id=input.client_id,
                redirect_uri=input.redirect_uri,
                identificador_usuario=input.identificador,
                password=input.password,
                request=info.context["request"]
            )
        except Exception as e:
            raise GraphQLError(str(e))

    @strawberry.mutation(description="[OAuth2] Fase 2: Genera el ticket de un solo uso recibiendo el Consent Token")
    def generar_codigo_sso(self, info: Info, input: GenerarCodigoInput) -> str:
        try:
            # 🛡️ Desglosamos el input
            return ClienteService().generar_ticket_autorizacion(
                client_id=input.client_id, 
                consent_token=input.consent_token,
                request=info.context["request"]
            )
        except Exception as e:
            raise GraphQLError(str(e))


@strawberry.type
class SsoAdminMutations:
    # 💡 Podrías agregar tus decoradores aquí si los tienes, ej: @RequierePermiso('admin_sso')
    
    @strawberry.mutation(description="Registra un nuevo sistema externo (IdP)")
    def crear_cliente_externo(self, info: Info, input: CrearClienteInput) -> ClienteSsoType:
        try:
            # Aquí el servicio SÍ espera el objeto 'input_data' entero, así que se lo pasamos directo
            return ClienteService().crear_nuevo_cliente(
                input_data=input, 
                request=info.context["request"]
            )
        except Exception as e:
            raise GraphQLError(str(e))

    @strawberry.mutation(description="Actualiza la configuración de un sistema externo")
    def actualizar_cliente_externo(self, info: Info, input: ActualizarClienteInput) -> bool:
        try:
            return ClienteService().actualizar_sistema_externo(
                input_data=input, 
                request=info.context["request"]
            )
        except Exception as e:
            raise GraphQLError(str(e))

    @strawberry.mutation(description="Regenera el API Key. ACCIÓN DESTRUCTIVA.")
    def regenerar_api_key_cliente(self, info: Info, cliente_id: str) -> str:
        try:
            return ClienteService().regenerar_api_key(
                cliente_id=cliente_id, 
                request=info.context["request"]
            )
        except Exception as e:
            raise GraphQLError(str(e))
        
    @strawberry.mutation(description="[OAuth2] Registra que el usuario rechazó compartir sus datos")
    def rechazar_consentimiento_sso(self, info: Info, input: RechazarConsentimientoInput) -> bool:
        try:
            return ClienteService().rechazar_autorizacion(
                client_id=input.client_id,
                consent_token=input.consent_token,
                request=info.context["request"]
            )
        except Exception as e:
            raise GraphQLError(str(e))

# Composición Final (El Embudo)
@strawberry.type
class IntegracionMutation(SsoAuthMutations, SsoAdminMutations):
    pass