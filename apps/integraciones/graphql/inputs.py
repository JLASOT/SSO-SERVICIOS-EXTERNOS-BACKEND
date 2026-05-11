
import strawberry
from typing import List, Optional
from strawberry.scalars import JSON

# --- INPUTS DE AUTENTICACIÓN SSO ---

@strawberry.input(description="Paso 1: Credenciales para autenticar al sujeto en el IdP")
class AutenticarIdentidadInput:
    client_id: str = strawberry.field(description="UUID del sistema solicitante")
    redirect_uri: str = strawberry.field(description="URL de retorno")
    identificador: str = strawberry.field(description="Registro o C.I.")
    password: str = strawberry.field(description="Contraseña institucional")
    cf_turnstile_response: str = strawberry.field(
        description="Token de verificación Cloudflare Turnstile"
    )

@strawberry.input(description="Paso 2: Datos para solicitar el código tras dar consentimiento")
class GenerarCodigoInput:
    client_id: str = strawberry.field(description="UUID del sistema solicitante")
    redirect_uri: str = strawberry.field(description="URL de retorno")
    consent_token: str = strawberry.field(description="Token temporal obtenido en la autenticación")

# --- INPUTS ADMINISTRATIVOS DE CLIENTES ---

@strawberry.input
class ContactoInput:
    nombre: str
    email: str
    telefono: str

@strawberry.input
class CrearClienteInput:
    nombre: str
    urls_devolucion_llamada: List[str]
    origenes_permitidos: Optional[List[str]] = None
    limite_peticiones: int = 10
    activo: bool = True
    descripcion: Optional[str] = None
    configuracion_retorno: Optional[JSON] = None  
    expira_en: Optional[str] = None  
    contacto: Optional[ContactoInput] = None
    requiere_vinculacion_unica: bool = False #

@strawberry.input
class ActualizarClienteInput:
    id: strawberry.ID
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    urls_devolucion_llamada: Optional[List[str]] = None
    origenes_permitidos: Optional[List[str]] = None
    limite_peticiones: Optional[int] = None
    activo: Optional[bool] = None
    configuracion_retorno: Optional[JSON] = None
    expira_en: Optional[str] = None
    requiere_vinculacion_unica: Optional[bool] = None

@strawberry.input(description="Datos para notificar el rechazo del consentimiento")
class RechazarConsentimientoInput:
    client_id: str = strawberry.field(description="UUID del sistema solicitante")
    consent_token: str = strawberry.field(description="Token temporal de la sesión actual")