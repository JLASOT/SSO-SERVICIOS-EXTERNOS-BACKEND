import uuid
from django.utils import timezone
from django.core.cache import cache
from ..repository.cliente_repository import ClienteRepository
from apps.auditoria.models import LogAuditoria, NivelRiesgo, CategoriaEvento
from ..models import ClienteRemoto
from ..graphql.types import ClienteSsoType
from apps.integraciones.services.mock_informix import MOCK_ESTUDIANTES


class ClienteService:
    def __init__(self):
        self.repository = ClienteRepository()

    def validar_acceso(self, api_key: str):
        """
        Valida si el cliente puede entrar. 
        Retorna (Cliente, None) si es válido, o (None, Error) si falló.
        """
        cliente = self.repository.obtener_por_api_key(api_key)

        if not cliente:
            return None, "API Key inválida o cliente inactivo."

        if cliente.expira_en < timezone.now():
            return None, "La API Key ha expirado."

        return cliente, None
    def validar_origen_peticion(self, cliente, audit_data: dict):
        """
        DevSecOps: Valida la cabecera HTTP_ORIGIN o HTTP_REFERER.
        Si la lista origenes_permitidos es NULL, se permite todo.
        """
        origenes_permitidos = cliente.origenes_permitidos
        
        if not origenes_permitidos:
            return None
        origen_actual = audit_data.get('origin') or ''
        referer_actual = audit_data.get('referer') or ''

        origenes_limpios = [str(o).strip().rstrip('/') for o in origenes_permitidos]
        origen_peticion = origen_actual.rstrip('/')

        if origen_peticion:
            if origen_peticion not in origenes_limpios:
                return f"Origen de la petición bloqueado: {origen_peticion}"
            return None

        if referer_actual:
            if not any(referer_actual.startswith(o) for o in origenes_limpios):
                return f"Referer no autorizado: {referer_actual}"
            return None

        return "Petición rechazada: El cliente exige validación de origen, pero faltan cabeceras Origin/Referer."
    
    def simular_consulta_informix(self, cliente, registro_solicitado):
        estudiante_db = MOCK_ESTUDIANTES.get(registro_solicitado)
        
        if not estudiante_db:
            return {} 

        datos_informix_brutos = {
            "registro": registro_solicitado,
            "nombre": estudiante_db["nombre"],
            "carrera": estudiante_db["carrera"],
            "email": estudiante_db["email"],
            "promedio": estudiante_db["promedio"]
        }

        config = cliente.configuracion_retorno or {}
        
        campos_permitidos = config.get("estudiante", [])
        
        datos_filtrados = {}
        for campo in campos_permitidos:
            if campo in datos_informix_brutos:
                datos_filtrados[campo] = datos_informix_brutos[campo]

        return datos_filtrados
    
    def verificar_cuota_redis(self, cliente):
        """
        Control de tráfico ultra rápido con Redis.
        """
        key = f"rate_limit:{cliente.id}"
        
        peticiones_actuales = cache.get(key, 0)

        if peticiones_actuales >= cliente.limite_peticiones_hora:
            return False, peticiones_actuales

        if peticiones_actuales == 0:
            cache.set(key, 1, timeout=3600)
        else:
            try:
                cache.incr(key)
            except ValueError:
                cache.set(key, 1, timeout=3600)

        return True, peticiones_actuales + 1
    
    def registrar_incidente_seguridad(self, msj_error: str, registro: str, audit_data: dict):
        """Repository logic delegada para mantener el Clean Code"""
        LogAuditoria.objects.create(
            ip_origen=audit_data.get('ip', '0.0.0.0'),
            user_agent=audit_data.get('user_agent', ''),
            origin_header=audit_data.get('origin', ''),
            operacion_nombre='consultar_estudiante_externo_RECHAZADO',
            operacion_tipo='query',
            query_graphql=f"Intento de consulta de registro: {registro}",
            nivel_riesgo=NivelRiesgo.CRITICO,
            categoria=CategoriaEvento.SEGURIDAD,
            tuvo_error=True,
            error_detalle=msj_error,
            requiere_revision=True
        )

    def ejecutar_consulta_segura(self, auth_header: str, ticket: str, audit_data: dict) -> dict:
        """
        Orquestador de nivel profesional: 
        Valida API-Key -> Valida Rate Limit -> Consume Ticket -> Retorna Data
        """
        try:

            if not auth_header.startswith('Api-Key '):
                raise Exception("Acceso Denegado: Formato de cabecera inválido.")
            
            api_key = auth_header.split(' ')[1]
            cliente, error = self.validar_acceso(api_key)
            if error: 
                raise Exception(f"Error de Autenticación: {error}")
            
            error_origen = self.validar_origen_peticion(cliente, audit_data)
            if error_origen:
                raise Exception(f"Bloqueo de Seguridad (CORS): {error_origen}")
            
            permitido, consumo = self.verificar_cuota_redis(cliente)
            if not permitido:
                raise Exception(f"Límite excedido: {consumo}/{cliente.limite_peticiones_hora} peticiones/hora.")

            registro_real = self.consumir_ticket(ticket)
    
            return self.simular_consulta_informix(cliente, registro_real)

        except Exception as e:
            self.registrar_incidente_seguridad(str(e), ticket, audit_data)
            raise e    

    
    def generar_ticket_autorizacion(self, client_id: str, registro: str, password: str, audit_data: dict = None) -> str:
        """FRONT-CHANNEL: Valida al estudiante y genera un código persistente en Postgres."""
        
        estudiante = MOCK_ESTUDIANTES.get(registro)
        
        if not estudiante or estudiante["password"] != password:
            raise Exception("Credenciales universitarias incorrectas.")
        
        cliente = self.repository.obtener_activo_por_id(client_id)
        if not cliente:
            raise Exception("El sistema solicitante está inactivo o no existe.")

        cliente = self.repository.obtener_por_id(client_id)
        if not cliente:
            raise Exception("El sistema solicitante no está registrado.")
        
        if audit_data:
            error_origen = self.validar_origen_peticion(cliente, audit_data)
            if error_origen:
                self.registrar_incidente_seguridad(f"Intento de Login desde origen no autorizado: {error_origen}", registro, audit_data)
                raise Exception(f"Seguridad: {error_origen}")
            
            
        
        codigo_existente = self.repository.obtener_codigo_vigente(cliente, registro)
        if codigo_existente:
            return codigo_existente.codigo


        ticket = f"AUTH-{uuid.uuid4().hex[:16]}"
        self.repository.crear_codigo(
            cliente=cliente, 
            registro=registro, 
            codigo=ticket, 
            minutos_validez=5, 
            usos=1
        )

        return ticket

    def consumir_ticket(self, ticket: str) -> str:
        """BACK-CHANNEL: Verifica si el ticket en BD es válido y gestiona sus usos."""
        
        auth_obj = self.repository.obtener_codigo_valido(ticket)
        
        if not auth_obj or not auth_obj.es_valido:
            raise Exception("El código de autorización es inválido, superó su límite de usos o expiró.")
            
        auth_obj.usos_actuales += 1
        
        if auth_obj.usos_actuales >= auth_obj.usos_permitidos:
            auth_obj.activo = False
            
        auth_obj.save()
        
        return auth_obj.registro_estudiante
    
    def validar_solicitud_sso(self, client_id: str, redirect_uri: str):
        """
        Verifica que el cliente externo existe y que la URL de redirección
        está en su lista blanca (White-list).
        """
        # cliente = self.repository.obtener_por_id(client_id)
        cliente = self.repository.obtener_activo_por_id(client_id)
        
        if not cliente:
            raise Exception("Cliente no registrado en el sistema de identidades.")
            
        if redirect_uri not in cliente.urls_devolucion_llamada:
            raise Exception(f"URL de redirección '{redirect_uri}' no autorizada para este cliente.")
            
        return cliente
  
    def crear_nuevo_cliente(self, input_data):
        """Lógica de negocio para registrar un sistema con todos sus detalles"""
        
        cliente = self.repository.crear_cliente(
            nombre=input_data.nombre,
            urls_callback=input_data.urls_devolucion_llamada,
            origenes=input_data.origenes_permitidos or [],
            limite=input_data.limite_peticiones,
            descripcion=input_data.descripcion,
            config_retorno=input_data.configuracion_retorno or {},
            expira_en=input_data.expira_en
        )

        if input_data.contacto:
            self.repository.crear_contacto(
                cliente=cliente,
                nombre=input_data.contacto.nombre,
                email=input_data.contacto.email,
                telefono=input_data.contacto.telefono
            )

        return cliente

    def listar_sistemas(self):
        """
        Obtiene todos los clientes del repository y los mapea al tipo de GraphQL
        """
        objetos_db = self.repository.obtener_todos()
        
        return [
            ClienteSsoType(
                id=cliente.id,
                nombre=cliente.nombre,
                client_id=str(cliente.id),
                client_secret=None,
                redirect_uris=cliente.urls_devolucion_llamada,
                origenes_permitidos=cliente.origenes_permitidos,
                limite_peticiones=cliente.limite_peticiones_hora,
                activo=cliente.activo,
                fecha_creacion=cliente.creado_en,
                configuracion_retorno=cliente.configuracion_retorno,
                expira_en=cliente.expira_en
            )
            for cliente in objetos_db
        ]
    

    def actualizar_sistema_externo(self, input_data) -> bool:
        """Procesa la actualización de un sistema validando tipos de datos"""
    
        campos_update = {}
        
        if input_data.nombre is not None: campos_update['nombre'] = input_data.nombre
        if input_data.descripcion is not None: campos_update['descripcion'] = input_data.descripcion
        if input_data.urls_devolucion_llamada is not None: campos_update['urls_devolucion_llamada'] = input_data.urls_devolucion_llamada
        if input_data.origenes_permitidos is not None: campos_update['origenes_permitidos'] = input_data.origenes_permitidos
        if input_data.limite_peticiones is not None: campos_update['limite_peticiones_hora'] = input_data.limite_peticiones
        if input_data.activo is not None: campos_update['activo'] = input_data.activo
        if input_data.configuracion_retorno is not None: campos_update['configuracion_retorno'] = input_data.configuracion_retorno
        if input_data.expira_en is not None: campos_update['expira_en'] = input_data.expira_en
        if input_data.configuracion_retorno is not None: 
            campos_update['configuracion_retorno'] = input_data.configuracion_retorno

        filas_afectadas = self.repository.actualizar_cliente(input_data.id, **campos_update)
        return filas_afectadas > 0
    
    def obtener_cliente_por_id(self, id_uuid: str):
        cliente = self.repository.obtener_por_id(id_uuid)
        if not cliente:
            return None
            
        return ClienteSsoType(
            id=cliente.id,
            nombre=cliente.nombre,
            descripcion=cliente.descripcion,
            client_id=str(cliente.id),
            redirect_uris=cliente.urls_devolucion_llamada,
            origenes_permitidos=cliente.origenes_permitidos,
            limite_peticiones=cliente.limite_peticiones_hora,
            activo=cliente.activo,
            fecha_creacion=cliente.creado_en,
            configuracion_retorno=cliente.configuracion_retorno,
            expira_en=cliente.expira_en
        )
    
    def obtener_cliente_admin(self, cliente_id: str):
        return self.repository.obtener_por_id(cliente_id)