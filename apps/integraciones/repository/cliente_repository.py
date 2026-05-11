

from datetime import timedelta
from django.utils import timezone
from ..models.clientes_remotos import ClienteRemoto
from ..models.codigos_autorizacion import CodigoAutorizacion
from apps.auditoria.security import hmac_user_id

class ClienteRepository:
    def obtener_por_api_key(self, api_key: str):
        try:
            return ClienteRemoto.objects.get(api_key=api_key, activo=True)
        except ClienteRemoto.DoesNotExist:
            return None

    def obtener_por_id(self, cliente_id: str):
        try:
            return ClienteRemoto.objects.get(id=cliente_id)
        except ClienteRemoto.DoesNotExist:
            return None

    def obtener_activo_por_id(self, cliente_id: str):
        try:
             return ClienteRemoto.objects.get(id=cliente_id, activo=True)
        except ClienteRemoto.DoesNotExist:
             return None

    def obtener_todos(self):
        return ClienteRemoto.objects.all().order_by('-creado_en')

    def crear_cliente(self, nombre, urls_callback, origenes, limite, descripcion=None, config_retorno=None, expira_en=None, requiere_vinculacion_unica=False):
        datos = {
            'nombre': nombre,
            'urls_devolucion_llamada': urls_callback,
            'origenes_permitidos': origenes,
            'limite_peticiones_hora': limite,
            'activo': True,
            'requiere_vinculacion_unica': requiere_vinculacion_unica, # <-- AÑADIR ESTO
        }
        if descripcion: datos['descripcion'] = descripcion
        if config_retorno: datos['configuracion_retorno'] = config_retorno
        if expira_en: datos['expira_en'] = expira_en 

        return ClienteRemoto.objects.create(**datos)

    def actualizar_cliente(self, id, **datos):
        if 'id' in datos: del datos['id']
        return ClienteRemoto.objects.filter(id=id).update(**datos, modificado_en=timezone.now())

    def crear_contacto(self, cliente, nombre, email, telefono):
        from ..models import ContactoExterno
        return ContactoExterno.objects.create(
            cliente_remoto=cliente,
            nombre=nombre,
            email=email,
            telefono=telefono
        )

    def crear_codigo(self, cliente, identificador_usuario, codigo, minutos_validez=1, usos=1, scopes=None):
        return CodigoAutorizacion.objects.create(
            cliente=cliente,
            usuario_hash=hmac_user_id(identificador_usuario),
            codigo=codigo,
            usos_permitidos=usos,
            scopes_aprobados=scopes or [],
            expira_en=timezone.now() + timedelta(minutes=minutos_validez)
        )

    def obtener_codigo_valido(self, codigo_str: str):
        try:
            return CodigoAutorizacion.objects.get(codigo=codigo_str, activo=True)
        except CodigoAutorizacion.DoesNotExist:
            return None
        
    def obtener_codigo_vigente(self, cliente, identificador_usuario):
        return CodigoAutorizacion.objects.filter(
            cliente=cliente,
            usuario_hash=hmac_user_id(identificador_usuario),
            activo=True,
            expira_en__gt=timezone.now()
        ).first()
    
    def verificar_usuario_ya_vinculado(self, cliente, identificador_usuario: str) -> bool:
        """
        Verifica si el estudiante ya tiene una entrada en la tabla de matrimonios.
        Se usa en la Fase 1 para bloquear el login si es vinculación única.
        """
        from ..models.clientes_remotos import VinculoSsoUsuario # Import local para evitar circular imports
        
        return VinculoSsoUsuario.objects.filter(
            cliente=cliente,
            usuario_hash=hmac_user_id(identificador_usuario)
        ).exists()
    
    def registrar_vinculo_usuario(self, cliente, identificador_usuario: str):
        """
        Crea el rastro oficial de que el estudiante usó esta aplicación.
        Se usa en la Fase 3 (Canjeo de ticket).
        Usamos get_or_create para que sea a prueba de duplicados.
        """
        from ..models.clientes_remotos import VinculoSsoUsuario
        
        VinculoSsoUsuario.objects.get_or_create(
            cliente=cliente,
            usuario_hash=hmac_user_id(identificador_usuario)
        )