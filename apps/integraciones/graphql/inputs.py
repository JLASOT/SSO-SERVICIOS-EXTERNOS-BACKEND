

import strawberry
from typing import List, Optional
from strawberry.scalars import JSON


@strawberry.input(description="Datos necesarios para solicitar un código de autorización SSO")
class GenerarCodigoInput:
    client_id: str = strawberry.field(description="UUID del sistema que solicita el acceso (ej. FICCT)")
    redirect_uri: str = strawberry.field(description="URL a la que se redirigirá al estudiante tras autorizar")
    registro: str = strawberry.field(description="Número de registro universitario del estudiante")
    password: str = strawberry.field(description="Contraseña de la cuenta universitaria")

@strawberry.input
class ContactoInput:
    nombre: str
    email: str
    telefono: str

@strawberry.input
class CrearClienteInput:
    nombre: str
    # redirect_uris: List[str]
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