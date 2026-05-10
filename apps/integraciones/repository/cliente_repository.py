# from datetime import timedelta
# from django.utils import timezone
# from ..models.clientes_remotos import ClienteRemoto
# from ..models.codigos_autorizacion import CodigoAutorizacion
# from apps.auditoria.security import hmac_student_id
# class ClienteRepository:
#     def obtener_por_api_key(self, api_key: str):
#         """Busca un cliente activo por API key."""
#         try:
#             return ClienteRemoto.objects.get(api_key=api_key, activo=True)
#         except ClienteRemoto.DoesNotExist:
#             return None

#     def obtener_por_id(self, cliente_id: str):
#         """Uso administrativo: Trae el cliente sin importar si está activo o no."""
#         try:
#             return ClienteRemoto.objects.get(id=cliente_id)
#         except ClienteRemoto.DoesNotExist:
#             return None

#     def crear_codigo(self, cliente, registro, codigo, minutos_validez=1, usos=1):
#         return CodigoAutorizacion.objects.create(
#             cliente=cliente,
#             registro_estudiante_hash=hmac_student_id(registro),
#             codigo=codigo,
#             usos_permitidos=usos,
#             expira_en=timezone.now() + timedelta(minutes=minutos_validez)
#         )

#     def obtener_codigo_valido(self, codigo_str: str):
#         try:
#             return CodigoAutorizacion.objects.get(codigo=codigo_str, activo=True)
#         except CodigoAutorizacion.DoesNotExist:
#             return None
        
#     def obtener_codigo_vigente(self, cliente, registro):
#         """
#         DevSecOps (Anti-Spam): Busca si este estudiante ya generó un código para 
#         este sistema que siga activo. Evita duplicidad en la base de datos.
#         """
#         return CodigoAutorizacion.objects.filter(
#             cliente=cliente,
#             registro_estudiante_hash=hmac_student_id(registro),
#             activo=True,
#             expira_en__gt=timezone.now()
#         ).first()
        

#     def crear_cliente(self, nombre, urls_callback, origenes, limite, descripcion=None, config_retorno=None, expira_en=None):
#         """Inserta el cliente principal en la DB"""
        
#         datos = {
#             'nombre': nombre,
#             'urls_devolucion_llamada': urls_callback,
#             'origenes_permitidos': origenes,
#             'limite_peticiones_hora': limite,
#             'activo': True,
#         }
        
#         if descripcion:
#             datos['descripcion'] = descripcion
#         if config_retorno:
#             datos['configuracion_retorno'] = config_retorno
#         if expira_en:
#             datos['expira_en'] = expira_en 

#         return ClienteRemoto.objects.create(**datos)

#     def crear_contacto(self, cliente, nombre, email, telefono):
#         """Inserta el contacto técnico vinculado al cliente"""
#         from ..models import ContactoExterno
        
#         return ContactoExterno.objects.create(
#             cliente_remoto=cliente,
#             nombre=nombre,
#             email=email,
#             telefono=telefono
#         )
    

#     def obtener_todos(self):
#         """Obtiene todos los sistemas registrados para el panel admin"""
#         return ClienteRemoto.objects.all().order_by('-creado_en')
    

#     def actualizar_cliente(self, id, **datos):
#         """Actualiza un cliente existente con los campos proporcionados"""
#         if 'id' in datos: del datos['id']
    
#         return ClienteRemoto.objects.filter(id=id).update(**datos, modificado_en=timezone.now())
    
#     def obtener_activo_por_id(self, cliente_id: str):
#          """Busca un cliente SOLO si está operativo/activo."""
#          try:
#              return ClienteRemoto.objects.get(id=cliente_id, activo=True)
#          except ClienteRemoto.DoesNotExist:
#              return None


from datetime import timedelta
from django.utils import timezone
from ..models.clientes_remotos import ClienteRemoto
from ..models.codigos_autorizacion import CodigoAutorizacion
from apps.auditoria.security import hmac_user_id # 🚨 CAMBIO AQUÍ

class ClienteRepository:
    def obtener_por_api_key(self, api_key: str):
        """Busca un cliente activo por API key."""
        try:
            return ClienteRemoto.objects.get(api_key=api_key, activo=True)
        except ClienteRemoto.DoesNotExist:
            return None

    def obtener_por_id(self, cliente_id: str):
        """Uso administrativo: Trae el cliente sin importar si está activo o no."""
        try:
            return ClienteRemoto.objects.get(id=cliente_id)
        except ClienteRemoto.DoesNotExist:
            return None

    def crear_codigo(self, cliente, identificador_usuario, codigo, minutos_validez=1, usos=1): # 🚨 CAMBIO AQUÍ
        return CodigoAutorizacion.objects.create(
            cliente=cliente,
            usuario_hash=hmac_user_id(identificador_usuario), # 🚨 Asegúrate que tu modelo codigos_autorizacion se llame así
            codigo=codigo,
            usos_permitidos=usos,
            expira_en=timezone.now() + timedelta(minutes=minutos_validez)
        )

    def obtener_codigo_valido(self, codigo_str: str):
        try:
            return CodigoAutorizacion.objects.get(codigo=codigo_str, activo=True)
        except CodigoAutorizacion.DoesNotExist:
            return None
        
    def obtener_codigo_vigente(self, cliente, identificador_usuario): # 🚨 CAMBIO AQUÍ
        """
        DevSecOps (Anti-Spam): Busca si este usuario ya generó un código para 
        este sistema que siga activo. Evita duplicidad en la base de datos.
        """
        return CodigoAutorizacion.objects.filter(
            cliente=cliente,
            usuario_hash=hmac_user_id(identificador_usuario), # 🚨 Asegúrate que tu modelo codigos_autorizacion se llame así
            activo=True,
            expira_en__gt=timezone.now()
        ).first()
        

    def crear_cliente(self, nombre, urls_callback, origenes, limite, descripcion=None, config_retorno=None, expira_en=None):
        """Inserta el cliente principal en la DB"""
        
        datos = {
            'nombre': nombre,
            'urls_devolucion_llamada': urls_callback,
            'origenes_permitidos': origenes,
            'limite_peticiones_hora': limite,
            'activo': True,
        }
        
        if descripcion:
            datos['descripcion'] = descripcion
        if config_retorno:
            datos['configuracion_retorno'] = config_retorno
        if expira_en:
            datos['expira_en'] = expira_en 

        return ClienteRemoto.objects.create(**datos)

    def crear_contacto(self, cliente, nombre, email, telefono):
        """Inserta el contacto técnico vinculado al cliente"""
        from ..models import ContactoExterno
        
        return ContactoExterno.objects.create(
            cliente_remoto=cliente,
            nombre=nombre,
            email=email,
            telefono=telefono
        )
    

    def obtener_todos(self):
        """Obtiene todos los sistemas registrados para el panel admin"""
        return ClienteRemoto.objects.all().order_by('-creado_en')
    

    def actualizar_cliente(self, id, **datos):
        """Actualiza un cliente existente con los campos proporcionados"""
        if 'id' in datos: del datos['id']
    
        return ClienteRemoto.objects.filter(id=id).update(**datos, modificado_en=timezone.now())
    
    def obtener_activo_por_id(self, cliente_id: str):
         """Busca un cliente SOLO si está operativo/activo."""
         try:
             return ClienteRemoto.objects.get(id=cliente_id, activo=True)
         except ClienteRemoto.DoesNotExist:
             return None