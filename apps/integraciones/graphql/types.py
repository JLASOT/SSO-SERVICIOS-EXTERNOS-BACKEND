
import strawberry
from typing import List, Optional
from strawberry.scalars import JSON
import uuid
from datetime import datetime

@strawberry.type
class ContactoExternoType:
    id: uuid.UUID
    nombre: str
    email: Optional[str]
    telefono: Optional[str]

    @strawberry.field
    def email(self, root, info) -> Optional[str]:
        cliente = root.cliente_remoto 
        config = cliente.configuracion_retorno.get("campos", [])
        if "email" in config:
            return root.email
        return None

    @strawberry.field
    def telefono(self, root, info) -> Optional[str]:
        cliente = root.cliente_remoto
        config = cliente.configuracion_retorno.get("campos", [])
        if "telefono" in config:
            return root.telefono
        return None

@strawberry.type
class ClienteRemotoType:
    id: uuid.UUID
    nombre: str
    descripcion: Optional[str]
    activo: bool
    expira_en: datetime
    configuracion_retorno: strawberry.scalars.JSON
    
    @strawberry.field
    def contactos(self) -> List[ContactoExternoType]:
        return self.contactos.all()

@strawberry.type
class EstudianteExternoType:
    numero_registro: Optional[str] = None
    nombre: Optional[str] = None
    apellido: Optional[str] = None
    carnet_identidad: Optional[str] = None
    estado_academico: Optional[str] = None
    fecha_nacimiento: Optional[str] = None
    direccion: Optional[str] = None
    sexo: Optional[str] = None
    carrera_id: Optional[str] = None
    facultad_id: Optional[str] = None
    plan_carrera: Optional[str] = None
    email: Optional[str] = None
    celular: Optional[str] = None
    promedio: Optional[str] = None

@strawberry.type
class ClienteSsoType:
    id: uuid.UUID
    nombre: str
    client_id: str
    client_secret: Optional[str] = None
    redirect_uris: List[str]
    origenes_permitidos: Optional[List[str]] = None
    limite_peticiones: int
    activo: bool
    fecha_creacion: datetime
    configuracion_retorno: strawberry.scalars.JSON
    expira_en: Optional[datetime] = None
    descripcion: Optional[str] = None
    requiere_vinculacion_unica: bool


@strawberry.type
class UsuarioExternoDinamicoType:
    datos_autorizados: JSON = strawberry.field(
        description="Paquete JSON dinámico que contiene estrictamente los campos autorizados por el usuario y el sistema."
    )