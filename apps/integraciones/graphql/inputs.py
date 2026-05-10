

# import strawberry
# from typing import List, Optional
# from strawberry.scalars import JSON


# @strawberry.input(description="Datos necesarios para solicitar un código de autorización SSO")
# class GenerarCodigoInput:
#     client_id: str = strawberry.field(description="UUID del sistema que solicita el acceso (ej. FICCT)")
#     redirect_uri: str = strawberry.field(description="URL a la que se redirigirá al estudiante tras autorizar")
#     registro: str = strawberry.field(description="Número de registro universitario del estudiante")
#     password: str = strawberry.field(description="Contraseña de la cuenta universitaria")

# @strawberry.input
# class ContactoInput:
#     nombre: str
#     email: str
#     telefono: str

# @strawberry.input
# class CrearClienteInput:
#     nombre: str
#     # redirect_uris: List[str]
#     urls_devolucion_llamada: List[str]
#     origenes_permitidos: Optional[List[str]] = None
#     limite_peticiones: int = 10
#     activo: bool = True
#     descripcion: Optional[str] = None
#     configuracion_retorno: Optional[JSON] = None  
#     expira_en: Optional[str] = None  
#     contacto: Optional[ContactoInput] = None

# @strawberry.input
# class ActualizarClienteInput:
#     id: strawberry.ID
#     nombre: Optional[str] = None
#     descripcion: Optional[str] = None
#     urls_devolucion_llamada: Optional[List[str]] = None
#     origenes_permitidos: Optional[List[str]] = None
#     limite_peticiones: Optional[int] = None
#     activo: Optional[bool] = None
#     configuracion_retorno: Optional[strawberry.scalars.JSON] = None
#     expira_en: Optional[str] = None 

import strawberry
from typing import List, Optional
from strawberry.scalars import JSON


# @strawberry.input(description="Datos necesarios para solicitar un código de autorización SSO")
# class GenerarCodigoInput:
#     client_id: str = strawberry.field(description="UUID del sistema que solicita el acceso (ej. FICCT)")
#     redirect_uri: str = strawberry.field(description="URL a la que se redirigirá al usuario tras autorizar")
#     identificador: str = strawberry.field(description="Identificador único del usuario (registro, file, etc.)") # 🚨 CAMBIO AQUÍ
#     password: str = strawberry.field(description="Contraseña de la cuenta universitaria")

@strawberry.input(description="Paso 1: Credenciales para autenticar al sujeto en el IdP")
class AutenticarIdentidadInput:
    client_id: str = strawberry.field(description="UUID del sistema solicitante")
    redirect_uri: str = strawberry.field(description="URL de retorno")
    identificador: str = strawberry.field(description="Registro o C.I.")
    password: str = strawberry.field(description="Contraseña institucional")

@strawberry.input(description="Paso 2: Datos para solicitar el código tras dar consentimiento")
class GenerarCodigoInput:
    client_id: str = strawberry.field(description="UUID del sistema solicitante")
    redirect_uri: str = strawberry.field(description="URL de retorno")
    consent_token: str = strawberry.field(description="Token temporal obtenido en la autenticación")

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

@strawberry.input
class ActualizarClienteInput:
    id: strawberry.ID
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    urls_devolucion_llamada: Optional[List[str]] = None
    origenes_permitidos: Optional[List[str]] = None
    limite_peticiones: Optional[int] = None
    activo: Optional[bool] = None
    configuracion_retorno: Optional[strawberry.scalars.JSON] = None
    expira_en: Optional[str] = None