
from dataclasses import dataclass, field
from typing import Set, Optional

@dataclass
class UsuarioExterno:
    user_id: str
    username: str
    nombre_completo: str
    email: str
    codigo_funcionario: str
    codigo_unidad: str
    cargo: str
    permisos: Set[str] = field(default_factory=set)
    is_authenticated: bool = True
    is_superuser: bool = False 

    @classmethod
    def desde_dict(cls, datos: dict) -> 'UsuarioExterno':
        """Mapea los datos del JWT al objeto de estructura."""
        return cls(
            user_id=datos.get('id_usuario'),
            username=datos.get('nombre_usuario'),
            nombre_completo=datos.get('nombre'),
            email=datos.get('correo'),
            codigo_funcionario=datos.get('codigo_usuario'),
            codigo_unidad=datos.get('unidad_codigo'),
            cargo=datos.get('cargo'),
            permisos=datos.get('permisos', set())
        )

    def has_perm(self, perm):
        return perm in self.permisos or self.is_superuser

    @property
    def is_anonymous(self):
        return not self.is_authenticated