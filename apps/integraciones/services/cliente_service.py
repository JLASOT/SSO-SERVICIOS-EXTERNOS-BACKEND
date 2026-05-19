import time

import secrets
from apps.auditoria.tasks import tarea_guardar_log_auditoria, tarea_procesar_actualizacion_sso
import uuid
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings
from ..repository.cliente_repository import ClienteRepository
from apps.auditoria.models import LogAuditoria, NivelRiesgo, CategoriaEvento, EventoAuditoria, MotivoFalloAuth, MotivoCierreSesion, SeveridadAlerta, AccionTomadaAlerta
from ..graphql.types import ClienteSsoType
from apps.integraciones.services.mock_informix import MOCK_USUARIOS_INFORMIX
from apps.auditoria.security import anonymize_ip, is_authorized_origin, hmac_user_id, stable_payload_hash
from apps.auditoria.alerts import register_failed_login, clear_failed_login
from django.db import transaction
from django.db import IntegrityError
# from django.contrib.auth.signals import user_login_failed
from django.contrib.auth.signals import user_login_failed, user_logged_in
from ..repository.identidad_repository import get_identidad_repository
from apps.auditoria.utils import obtener_ip_cliente_axes




class ClienteService:

    def __init__(self, repository=None, identidad_repo=None):
        self.repository = repository or ClienteRepository()
        self.identidad_repo = identidad_repo or get_identidad_repository()

    # --- MÉTODO PRIVADO (CLEAN CODE) ---
    
    # def _extraer_auditoria(self, request) -> dict:
    #     """Centraliza la extracción de datos HTTP de forma segura para no ensuciar GraphQL"""
    #     if not request:
    #         return {}
            
    #     meta = getattr(request, 'META', {})
    #     return {
    #         'ip': meta.get('REMOTE_ADDR', '0.0.0.0'),
    #         'user_agent': meta.get('HTTP_USER_AGENT', ''),
    #         'correlation_id': meta.get('HTTP_X_CORRELATION_ID'),
    #         'origin': meta.get('HTTP_ORIGIN', ''),
    #         'referer': meta.get('HTTP_REFERER', '')
    #     }
    def _extraer_auditoria(self, request) -> dict:
        """Centraliza la extracción de datos HTTP reflejando la verdad absoluta. Sin datos por defecto."""
        if not request:
            return {}
            
        meta = getattr(request, 'META', {})
        
        origen_real = meta.get('HTTP_ORIGIN') or meta.get('HTTP_REFERER') or ''
        
        origen_final = origen_real

        if not origen_real:
            try:
                import json
                from urllib.parse import urlparse
                
                body = json.loads(request.body)
                variables = body.get('variables', {})
                input_data = variables.get('input', {})
                
                redirect_uri = input_data.get('redirectUri') or variables.get('redirectUri', '')
                
                if redirect_uri:
                    parsed_uri = urlparse(redirect_uri)
                    if parsed_uri.netloc:
                
                        origen_final = f"{parsed_uri.scheme}://{parsed_uri.netloc} (Extraído de redirectUri)"
            except Exception:
                pass
                
        if not origen_final:
            origen_final = "ORIGEN_NO_PROPORCIONADO"
        
        ip_real = obtener_ip_cliente_axes(request) if request else '0.0.0.0'

        return {
            # 'ip': meta.get('REMOTE_ADDR', '0.0.0.0'),
            'ip': ip_real,
            'user_agent': meta.get('HTTP_USER_AGENT', ''),
            'correlation_id': meta.get('HTTP_X_CORRELATION_ID'),
            'origin': origen_final,
            'referer': meta.get('HTTP_REFERER', '')
        }
    
    def _manejar_error_duplicado(self, nombre_sistema: str, request) -> str:
        """Centraliza el registro de auditoría cuando se intenta duplicar un sistema (DRY)"""
        audit_data = self._extraer_auditoria(request)

        audit_data.update({
            'alert_subtype': 'RESOURCE_DUPLICATION_ATTEMPT',
            'source_origin': audit_data.get('ip', '0.0.0.0'), 
            'expected_origin': 'ADMIN_PANEL',
            'raw_payload_hash': 'UNIQUE_CONSTRAINT_VIOLATION',
            'severity': SeveridadAlerta.MEDIUM.value,
            'action_taken': AccionTomadaAlerta.LOGGED_ONLY.value
        })
        
        mensaje_error = f"Ya existe un cliente registrado con el nombre '{nombre_sistema}'. Por favor, use uno diferente."

        self.registrar_incidente_seguridad(mensaje_error, "ADMIN_SYSTEM", audit_data, request)

        if request:
            request._auditoria_ya_registrada = True
        
        return mensaje_error

    # --- LÓGICA CORE SSO ---


    def autenticar_identidad_local(self, client_id: str, redirect_uri: str, identificador_usuario: str, password: str, request=None) -> str:
           audit_data = self._extraer_auditoria(request)
           cliente = self.validar_solicitud_sso(client_id, redirect_uri) 
           
        
           valido, tipo_user, desc_tipo, msg_ifx = self.identidad_repo.validar_usuario_sso(
               identificador_usuario, 
               password
           )
           
           
           if valido == 'F':
               failures = register_failed_login(identificador_usuario)
           
               self.registrar_evento_autenticacion(identificador_usuario, False, audit_data, MotivoFalloAuth.INVALID_CREDENTIALS.value, request)
               
               if request:
                   user_login_failed.send(sender=__name__, credentials={'username': identificador_usuario}, request=request)
    
     
               if failures >= settings.SSO_MAX_LOGIN_ATTEMPTS:
                   self.registrar_incidente_seguridad("Múltiples intentos de autenticación fallidos.", identificador_usuario, audit_data, request)
                   raise Exception("Tu cuenta ha sido bloqueada temporalmente por seguridad. Intenta en 5 minutos.")
               
               raise Exception(f"Acceso denegado: {msg_ifx}")
           
         
           clear_failed_login(identificador_usuario) 
    
           if cliente.requiere_vinculacion_unica:
               if self.repository.verificar_usuario_ya_vinculado(cliente, identificador_usuario):
                   self.registrar_evento_autenticacion(
                       identificador_usuario, 
                       False, 
                       audit_data, 
  
                       MotivoFalloAuth.ACCOUNT_ALREADY_LINKED.value,
                       request
                   )
                   raise Exception("ERROR_USER_ALREADY_LINKED")
           
           self.registrar_evento_autenticacion(identificador_usuario, True, audit_data, "", request)
           
           consent_token = f"CONSENT-{secrets.token_urlsafe(24)}"
           
           cache.set(f"sso_consent_user:{consent_token}", identificador_usuario, timeout=settings.SSO_CONSENT_TIMEOUT_SECONDS) 
    
           cache.set(f"sso_consent_rol:{consent_token}", desc_tipo or "invitado", timeout=settings.SSO_CONSENT_TIMEOUT_SECONDS)
           cache.set(f"sso_consent_start:{consent_token}", time.time(), timeout=settings.SSO_CONSENT_TIMEOUT_SECONDS)

          
           if audit_data.get('correlation_id'):
               cache.set(f"sso_consent_cid:{consent_token}", audit_data.get('correlation_id'), timeout=settings.SSO_CONSENT_TIMEOUT_SECONDS)

           return consent_token
    
    def generar_ticket_autorizacion(self, client_id: str, consent_token: str, campos_aprobados: list = None, request=None) -> str:
        audit_data = self._extraer_auditoria(request)

        identificador_usuario = cache.get(f"sso_consent_user:{consent_token}")
        rol_usuario = cache.get(f"sso_consent_rol:{consent_token}")

  
        tiempo_inicio_sesion = cache.get(f"sso_consent_start:{consent_token}") or time.time()
        
        if not identificador_usuario:
            raise Exception("Sesión de autorización expirada o inválida. Por favor, vuelva a iniciar sesión.")
            
        # cache.delete(f"sso_consent:{consent_token}")
        cache.delete(f"sso_consent_user:{consent_token}")
        cache.delete(f"sso_consent_rol:{consent_token}")

        cliente = self.repository.obtener_activo_por_id(client_id)

        if not campos_aprobados:

            config = cliente.configuracion_retorno or {}
            campos_aprobados = config.get(rol_usuario, [])

        if not cliente:
            raise Exception("El sistema solicitante está inactivo o no existe.")

        codigo_existente = self.repository.obtener_codigo_vigente(cliente, identificador_usuario)
        if codigo_existente:
            return codigo_existente.codigo

        ticket = f"AUTH-{secrets.token_urlsafe(32)}"
        self.repository.crear_codigo(
            cliente=cliente, 
            identificador_usuario=identificador_usuario, 
            codigo=ticket, 
            # minutos_validez=5, 
            minutos_validez=settings.SSO_TICKET_LIFETIME_MINUTES,
            scopes=campos_aprobados,
            usos=1
        )
        
  
        tiempo_cache = settings.SSO_TICKET_LIFETIME_MINUTES * 60
        cache.set(f"sso_ticket:{ticket}", identificador_usuario, timeout=tiempo_cache)
        cache.set(f"sso_ticket_start:{ticket}", tiempo_inicio_sesion, timeout=tiempo_cache)

        

        if audit_data.get('correlation_id'):
            cache.set(f"sso_ticket_cid:{ticket}", audit_data.get('correlation_id'), timeout=tiempo_cache)

        cache.set(f"sso_ticket_scopes:{ticket}", campos_aprobados, timeout=tiempo_cache)

        # LogAuditoria.objects.create(
        #     ip_origen=anonymize_ip(audit_data.get("ip", "0.0.0.0")),
        #     correlation_id=audit_data.get("correlation_id") or uuid.uuid4(),
        #     user_agent=audit_data.get("user_agent", ""),
        #     origin_header=audit_data.get("origin", ""),
        #     session_id=audit_data.get("session_id") or "API_SIN_SESION",
        #     operacion_nombre="GENERACION_TICKET_SSO",
        #     event_type="EVT-02",
        #     categoria=CategoriaEvento.AUTH,
        #     nivel_riesgo=NivelRiesgo.INFO,
        #     user_id_hash=hmac_user_id(identificador_usuario),
        #     auth_method="SSO_TOKEN",
        #     attempt_count=0,
        #     token_issued=True,
        #     token_expiry_utc=timezone.now() + timezone.timedelta(minutes=5),
        #     tuvo_error=False
        # )
        paquete_ticket = {
            "usuario_id": None,
            "ip_origen": anonymize_ip(audit_data.get("ip", "0.0.0.0")),
            "correlation_id": str(audit_data.get("correlation_id") or uuid.uuid4()),
            "user_agent": audit_data.get("user_agent", ""),
            "origin_header": audit_data.get("origin", ""),
            "session_id": audit_data.get("session_id") or "API_SIN_SESION",
            "operacion_nombre": "GENERACION_TICKET_SSO",
            "event_type": EventoAuditoria.EVT_02_LOGIN_SUCCESS.value,
            "categoria": CategoriaEvento.AUTH.value,
            "nivel_riesgo": NivelRiesgo.INFO.value, 
            "user_id_hash": hmac_user_id(identificador_usuario),
            "auth_method": "SSO_TOKEN",
            "attempt_count": 0,
            "token_issued": True,
            "token_expiry_utc": (timezone.now() + timezone.timedelta(minutes=settings.SSO_TICKET_LIFETIME_MINUTES)).isoformat(),
            "tuvo_error": False
        }

        transaction.on_commit(
            lambda: tarea_guardar_log_auditoria.delay(paquete_ticket)
        )

        if request:
            request._auditoria_ya_registrada = True

        return ticket

    def ejecutar_consulta_segura(self, auth_header: str, ticket: str, request=None) -> dict:
        audit_data = self._extraer_auditoria(request)
        try:
            if not audit_data.get('correlation_id'):
                raise Exception("Violación de Seguridad (LOG-01): Es obligatorio enviar la cabecera 'X-Correlation-ID'.")
            if not auth_header.startswith('Api-Key '):
                raise Exception("Acceso Denegado: Formato de cabecera inválido.")
            
            api_key = auth_header.split(' ')[1]
            cliente, error = self.validar_acceso(api_key)
            if error: 
                raise Exception(f"Error de Autenticación: {error}")
            
            
            permitido, consumo = self.verificar_cuota_redis(cliente)
            if not permitido:
                raise Exception(f"Límite excedido: {consumo}/{cliente.limite_peticiones_hora} peticiones/hora.")

           
            identificador_real, scopes = self.consumir_ticket(ticket, cliente=cliente, audit_data=audit_data)

            
            tiempo_inicio = time.time()

            data = self.simular_consulta_informix(cliente, identificador_real, scopes)

            
            tiempo_fin = time.time()
            duracion_real_ms = int((tiempo_fin - tiempo_inicio) * 1000)

            
           
            self.registrar_transferencia_datos(cliente, identificador_real, data, audit_data, request, duracion_ms=duracion_real_ms)

            return data

        except Exception as e:
            self.registrar_incidente_seguridad(str(e), ticket, audit_data, request)
            raise e    


    def consumir_ticket(self, ticket: str, cliente=None, audit_data: dict = None) -> tuple:
        auth_obj = self.repository.obtener_codigo_valido(ticket)
        if not auth_obj or not auth_obj.es_valido:
            raise Exception("El código de autorización es inválido, superó su límite de usos o expiró.")
            
        # if cliente and auth_obj.cliente_id != cliente.id:
        #     # Alguien intenta canjear un ticket que le pertenece a otro sistema
        #     raise Exception("Violación de Seguridad: El ticket no pertenece a este cliente.")
         
        if cliente and auth_obj.cliente_id != cliente.id:
            identificador_comprometido = cache.get(f"sso_ticket:{ticket}")
            
            cache.delete(f"sso_ticket:{ticket}")
            cache.delete(f"sso_ticket_cid:{ticket}")
            cache.delete(f"sso_ticket_scopes:{ticket}")
            cache.delete(f"sso_ticket_start:{ticket}")
            
            transaction.on_commit(
                lambda: tarea_procesar_actualizacion_sso.delay({
                    "ticket": ticket, 
                    "bloquear": True  
                })
            )
            
           
            if identificador_comprometido:
                self.registrar_cierre_sesion(
                    identificador_usuario=identificador_comprometido,
                    audit_data=audit_data, 
                    close_reason=MotivoCierreSesion.FORCED_TERMINATION.value,
                    token_revoked=True,
                    duracion_segundos=0
                )
                
            raise Exception("Violación de Seguridad: Intento de cruce de clientes. El token ha sido revocado y la sesión cerrada.")

        identificador_real = cache.get(f"sso_ticket:{ticket}")
        correlation_id_original = cache.get(f"sso_ticket_cid:{ticket}")
        scopes_aprobados = cache.get(f"sso_ticket_scopes:{ticket}")


        if not identificador_real or scopes_aprobados is None:
            
            transaction.on_commit(
                lambda: tarea_procesar_actualizacion_sso.delay({
                    "ticket": ticket, 
                    "bloquear": True  
                })
            )
            raise Exception("El código expiró en caché o no tiene contexto de identidad asociado.")
        

        correlation_header = audit_data.get('correlation_id') if audit_data else None

        if not correlation_header or str(correlation_header) != str(correlation_id_original):

            cache.delete(f"sso_ticket:{ticket}")
            cache.delete(f"sso_ticket_cid:{ticket}")
            cache.delete(f"sso_ticket_scopes:{ticket}")
            cache.delete(f"sso_ticket_start:{ticket}")
            
            self.registrar_cierre_sesion(
                identificador_usuario=identificador_real,
                audit_data=audit_data, 
                close_reason=MotivoCierreSesion.FORCED_TERMINATION.value,
                token_revoked=True,
                duracion_segundos=0
            )
            
           
            transaction.on_commit(
                lambda: tarea_procesar_actualizacion_sso.delay({"ticket": ticket, "bloquear": True})
            )
            raise Exception("Violación de Seguridad (LOG-01): El Correlation-ID enviado falta o no coincide.")

    
        cache.delete(f"sso_ticket:{ticket}")
        cache.delete(f"sso_ticket_cid:{ticket}")
        cache.delete(f"sso_ticket_scopes:{ticket}")
        
        tiempo_inicio_sesion = cache.get(f"sso_ticket_start:{ticket}")
        duracion = int(time.time() - tiempo_inicio_sesion) if tiempo_inicio_sesion else 0
        cache.delete(f"sso_ticket_start:{ticket}")

        self.registrar_cierre_sesion(
            identificador_usuario=identificador_real,
            audit_data=audit_data,
            close_reason=MotivoCierreSesion.FORCED_TERMINATION.value,
            token_revoked=True,
            duracion_segundos=duracion
        )

       
        paquete_actualizacion = {
            "ticket": ticket,
            "cliente_id": str(cliente.id) if cliente else None,
            "identificador_usuario": identificador_real,
            "bloquear": False
        }
        
        transaction.on_commit(
            lambda: tarea_procesar_actualizacion_sso.delay(paquete_actualizacion)
        )
        
        
        return identificador_real, scopes_aprobados

    # --- LÓGICA DE VALIDACIÓN ---

    def validar_solicitud_sso(self, client_id: str, redirect_uri: str):
        cliente = self.repository.obtener_activo_por_id(client_id)
        if not cliente:
            raise Exception("Cliente no registrado en el sistema de identidades.")
        if redirect_uri not in cliente.urls_devolucion_llamada:
            raise Exception(f"URL de redirección '{redirect_uri}' no autorizada para este cliente.")
        return cliente

    def validar_acceso(self, api_key: str):
        cliente = self.repository.obtener_por_api_key(api_key)
        if not cliente:
            return None, "API Key inválida o cliente inactivo."
        if cliente.expira_en < timezone.now():
            return None, "La API Key ha expirado."
        return cliente, None

    def validar_origen_peticion(self, cliente, audit_data: dict):
        origenes_permitidos = cliente.origenes_permitidos
        if not origenes_permitidos:
            return None
            
        origen_actual = audit_data.get('origin') or ''
        referer_actual = audit_data.get('referer') or ''

        if origen_actual and not is_authorized_origin(origen_actual, origenes_permitidos):
            return f"Origen de la petición bloqueado: {origen_actual}"
        if referer_actual and not is_authorized_origin(referer_actual, origenes_permitidos):
            return f"Referer no autorizado: {referer_actual}"
            
        return "Petición rechazada: Faltan cabeceras Origin/Referer."

    def verificar_cuota_redis(self, cliente):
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

    
    def simular_consulta_informix(self, cliente, identificador_usuario: str, campos_permitidos: list):
        
        if not campos_permitidos:
            return {} 
            
        datos_reales = self.identidad_repo.obtener_datos_perfil(identificador_usuario, campos_permitidos)
        
        return datos_reales
    
    # --- LÓGICA ADMINISTRATIVA ---

    def crear_nuevo_cliente(self, input_data, request=None):
        config = input_data.configuracion_retorno or {}
        consent_ref = str(config.get("consent_reference", "")).strip()
        conv_clause = str(config.get("convention_clause", "")).strip()
        
        if not consent_ref or not conv_clause:
            raise Exception("Error de Cumplimiento Legal: Todo nuevo sistema debe declarar 'consent_reference' y 'convention_clause'.")
        
        try:
            with transaction.atomic():
                cliente = self.repository.crear_cliente(
                    nombre=input_data.nombre,
                    urls_callback=input_data.urls_devolucion_llamada,
                    origenes=input_data.origenes_permitidos or [],
                    limite=input_data.limite_peticiones,
                    descripcion=input_data.descripcion,
                    config_retorno=input_data.configuracion_retorno or {},
                    expira_en=input_data.expira_en,
                    requiere_vinculacion_unica=getattr(input_data, 'requiere_vinculacion_unica', False) 
                )

                if input_data.contacto:
                    self.repository.crear_contacto(
                        cliente=cliente,
                        nombre=input_data.contacto.nombre,
                        email=input_data.contacto.email,
                        telefono=input_data.contacto.telefono
                    )
                # return cliente
                return ClienteSsoType(
                    id=cliente.id, 
                    nombre=cliente.nombre, 
                    descripcion=cliente.descripcion,
                    client_id=str(cliente.id),         
                    client_secret=cliente.api_key,  
                    redirect_uris=cliente.urls_devolucion_llamada,
                    origenes_permitidos=cliente.origenes_permitidos, 
                    limite_peticiones=cliente.limite_peticiones_hora, 
                    activo=cliente.activo,
                    fecha_creacion=cliente.creado_en, 
                    configuracion_retorno=cliente.configuracion_retorno, 
                    expira_en=cliente.expira_en,
                    requiere_vinculacion_unica=getattr(cliente, 'requiere_vinculacion_unica', False)
                )
        except IntegrityError:
            # raise Exception(f"Ya existe un cliente registrado con el nombre '{input_data.nombre}'. Por favor, use uno diferente.")
            mensaje = self._manejar_error_duplicado(input_data.nombre, request)
            raise Exception(mensaje)
        
    def listar_sistemas(self):
        return [
            ClienteSsoType(
                id=c.id, nombre=c.nombre, client_id=str(c.id), client_secret=None,
                redirect_uris=c.urls_devolucion_llamada, origenes_permitidos=c.origenes_permitidos,
                limite_peticiones=c.limite_peticiones_hora, activo=c.activo,
                fecha_creacion=c.creado_en, configuracion_retorno=c.configuracion_retorno, expira_en=c.expira_en,
                requiere_vinculacion_unica=c.requiere_vinculacion_unica #
            ) for c in self.repository.obtener_todos()
        ]

    def actualizar_sistema_externo(self, input_data, request=None) -> bool:
        audit_data = self._extraer_auditoria(request)
        cliente_actual = self.repository.obtener_por_id(input_data.id)
        
        if not cliente_actual:
            raise Exception("Sistema no encontrado o ID inválido.")
        try:
            with transaction.atomic():
                campos_update = {}
                cambio_sensible_detectado = False
                detalles_cambio = []

                if input_data.configuracion_retorno is not None:
                    config_nueva = input_data.configuracion_retorno
                    consent_ref = str(config_nueva.get("consent_reference", "")).strip()
                    conv_clause = str(config_nueva.get("convention_clause", "")).strip()

                    if not consent_ref or not conv_clause:
                        raise Exception("Violación de Cumplimiento: Falta 'consent_reference' o 'convention_clause'.")

                    if config_nueva != (cliente_actual.configuracion_retorno or {}):
                        cambio_sensible_detectado = True
                        detalles_cambio.append("Actualización de Scopes/Metadata Legal")
                    campos_update['configuracion_retorno'] = config_nueva

                if input_data.nombre is not None: 
                    if input_data.nombre != cliente_actual.nombre:
                        detalles_cambio.append(f"Nombre: {cliente_actual.nombre} -> {input_data.nombre}")
                    campos_update['nombre'] = input_data.nombre

                if input_data.descripcion is not None: campos_update['descripcion'] = input_data.descripcion
                if input_data.urls_devolucion_llamada is not None: campos_update['urls_devolucion_llamada'] = input_data.urls_devolucion_llamada
                if input_data.origenes_permitidos is not None: campos_update['origenes_permitidos'] = input_data.origenes_permitidos
                if input_data.limite_peticiones is not None: campos_update['limite_peticiones_hora'] = input_data.limite_peticiones
                if input_data.activo is not None: 
                    if input_data.activo != cliente_actual.activo:
                        cambio_sensible_detectado = True
                        detalles_cambio.append(f"Estado Activo: {cliente_actual.activo} -> {input_data.activo}")
                    campos_update['activo'] = input_data.activo
                if input_data.expira_en is not None: campos_update['expira_en'] = input_data.expira_en

                
                if hasattr(input_data, 'requiere_vinculacion_unica') and input_data.requiere_vinculacion_unica is not None:
                    if input_data.requiere_vinculacion_unica != cliente_actual.requiere_vinculacion_unica:
                        cambio_sensible_detectado = True
                        detalles_cambio.append(f"Vinculación Única: {cliente_actual.requiere_vinculacion_unica} -> {input_data.requiere_vinculacion_unica}")
                    campos_update['requiere_vinculacion_unica'] = input_data.requiere_vinculacion_unica

                if cambio_sensible_detectado:
                    datos_audit = {
                        **audit_data,
                        'alert_subtype': 'UNAUTHORIZED_DATA_REQUEST',
                        'source_origin': audit_data.get('ip', 'ADMIN_PANEL'),
                        'expected_origin': 'SSO_INTERNAL_ADMIN',
                        'raw_payload_hash': 'ADMIN_CHANGE_BYPASS',
                        # 'severity': 'HIGH',
                        # 'action_taken': 'LOGGED_ONLY',
                        'severity': SeveridadAlerta.HIGH.value,
                        'action_taken': AccionTomadaAlerta.LOGGED_ONLY.value,
                        'error_detalle': f"Modificación: {', '.join(detalles_cambio)}"
                    }
                    # self.registrar_incidente_seguridad(f"MODIFICACIÓN ADMINISTRATIVA SENSIBLE: {cliente_actual.nombre}", "ADMIN_PANEL", datos_audit)
                    self.registrar_incidente_seguridad(f"MODIFICACIÓN ADMINISTRATIVA SENSIBLE: {cliente_actual.nombre}", "ADMIN_PANEL", datos_audit, request)
                if not campos_update:
                    return False

                return self.repository.actualizar_cliente(input_data.id, **campos_update) > 0
        except IntegrityError:
            
            mensaje = self._manejar_error_duplicado(input_data.nombre, request)
            raise Exception(mensaje)
        
    def obtener_cliente_por_id(self, id_uuid: str):
        cliente = self.repository.obtener_por_id(id_uuid)
        if not cliente:
            return None
        return ClienteSsoType(
            id=cliente.id, nombre=cliente.nombre, descripcion=cliente.descripcion,
            client_id=str(cliente.id), redirect_uris=cliente.urls_devolucion_llamada,
            origenes_permitidos=cliente.origenes_permitidos, limite_peticiones=cliente.limite_peticiones_hora,
            activo=cliente.activo, fecha_creacion=cliente.creado_en,
            configuracion_retorno=cliente.configuracion_retorno, expira_en=cliente.expira_en,
            requiere_vinculacion_unica=cliente.requiere_vinculacion_unica
        )

    def regenerar_api_key(self, cliente_id: str, request=None):
        audit_data = self._extraer_auditoria(request)
        cliente = self.repository.obtener_por_id(cliente_id)
        
        if not cliente:
            raise Exception("Cliente no encontrado.")
        with transaction.atomic():
            nueva_api_key = secrets.token_urlsafe(32)
            cliente.api_key = nueva_api_key
            cliente.save()

            # LogAuditoria.objects.create(
            #     ip_origen=anonymize_ip(audit_data.get('ip', '0.0.0.0')),
            #     user_agent=audit_data.get('user_agent', ''),
            #     operacion_nombre='ROTACION_API_KEY',
            #     operacion_tipo='mutation',
            #     event_type=EventoAuditoria.EVT_04_SECURITY_ALERT,
            #     categoria=CategoriaEvento.SEGURIDAD,
            #     nivel_riesgo=NivelRiesgo.CRITICO,
            #     error_detalle=f"Rotación manual de credenciales para el sistema: {cliente.nombre}",
            #     alert_subtype="API_KEY_ROTATION",
            #     source_origin="ADMIN_PANEL",
            #     expected_origin="ADMIN_PANEL",
            #     raw_payload_hash="MANUAL_ROTATION",
            #     severity="HIGH",
            #     action_taken="CREDENTIALS_ROTATED",
            #     query_graphql=f"Mutation regenerarApiKeyCliente(clienteId: '{cliente_id}')",
            #     tuvo_error=False
            # )
            paquete_rotacion = {
                "usuario_id": None,
                "ip_origen": anonymize_ip(audit_data.get('ip', '0.0.0.0')),
                "correlation_id": str(audit_data.get('correlation_id') or uuid.uuid4()),
                "user_agent": audit_data.get('user_agent', ''),
                "origin_header": audit_data.get('origin', ''),
                "operacion_nombre": 'ROTACION_API_KEY',
                "operacion_tipo": 'mutation',
                "event_type": EventoAuditoria.EVT_04_SECURITY_ALERT.value,
                "categoria": CategoriaEvento.SEGURIDAD.value,
                "nivel_riesgo": NivelRiesgo.CRITICO.value,
                "error_detalle": f"Rotación manual de credenciales para el sistema: {cliente.nombre}",
                "alert_subtype": "API_KEY_ROTATION",
                "source_origin": "ADMIN_PANEL",
                "expected_origin": "ADMIN_PANEL",
                "raw_payload_hash": "MANUAL_ROTATION",
                "severity": SeveridadAlerta.HIGH.value, 
                "action_taken": AccionTomadaAlerta.LOGGED_ONLY.value,
                "query_graphql": f"Mutation regenerarApiKeyCliente(clienteId: '{cliente_id}')",
                "tuvo_error": False
            }

            transaction.on_commit(
                lambda: tarea_guardar_log_auditoria.delay(paquete_rotacion)
            )

            if request:
                request._auditoria_ya_registrada = True
            return nueva_api_key

    def obtener_info_solicitud(self, client_id: str) -> ClienteSsoType:
        """Extrae la información pública del cliente para mostrarla en la pantalla de consentimiento de React"""
        cliente = self.repository.obtener_por_id(client_id)
        
        if not cliente or not cliente.activo:
            raise Exception("El sistema solicitante no existe o está desactivado.")
            
        return ClienteSsoType(
            id=cliente.id,
            nombre=cliente.nombre,
            client_id=str(cliente.id),
            redirect_uris=cliente.urls_devolucion_llamada,
            origenes_permitidos=cliente.origenes_permitidos,
            limite_peticiones=cliente.limite_peticiones_hora,
            activo=cliente.activo,
            fecha_creacion=cliente.creado_en,
            configuracion_retorno=cliente.configuracion_retorno ,
            requiere_vinculacion_unica=cliente.requiere_vinculacion_unica #
        )

    # --- MÉTODOS DE AUDITORÍA (Encapsulados) ---

    def registrar_incidente_seguridad(self, msj_error: str, identificador_usuario: str, audit_data: dict, request=None):
        # LogAuditoria.objects.create(
        #     ip_origen=anonymize_ip(audit_data.get('ip', '0.0.0.0')),
        #     correlation_id=audit_data.get('correlation_id') or uuid.uuid4(),
        #     user_agent=audit_data.get('user_agent', ''),
        #     origin_header=audit_data.get('origin', ''),
        #     operacion_nombre='consultar_usuario_externo_RECHAZADO',
        #     event_type='EVT-04',
        #     alert_code=audit_data.get('alert_subtype', 'SECURITY_ALERT'),
        #     alert_subtype=audit_data.get('alert_subtype', 'SCHEMA_VIOLATION'),
        #     source_origin=audit_data.get('source_origin') or audit_data.get('origin') or 'ADMIN_PANEL',
        #     expected_origin='CONFIGURACION_SISTEMA_LOCAL',
        #     raw_payload_hash=stable_payload_hash({"identificador": identificador_usuario, "error": msj_error}),
        #     severity='CRITICAL',
        #     action_taken='ACCESS_BLOCKED',
        #     operacion_tipo='query',
        #     query_graphql=f"Intento de consulta de identificador: {identificador_usuario}",
        #     nivel_riesgo=NivelRiesgo.CRITICO,
        #     categoria=CategoriaEvento.SEGURIDAD,
        #     tuvo_error=True,
        #     error_detalle=msj_error,
        #     requiere_revision=True
        # )
        paquete_incidente = {
            "usuario_id": None,
            "ip_origen": anonymize_ip(audit_data.get('ip', '0.0.0.0')),
            "correlation_id": str(audit_data.get('correlation_id') or uuid.uuid4()),
            "user_agent": audit_data.get('user_agent', ''),
            "origin_header": audit_data.get('origin', ''),
            "operacion_nombre": 'CONSULTA_EXTERNA_RECHAZADA',
            "event_type": EventoAuditoria.EVT_04_SECURITY_ALERT.value, 
            "alert_code": audit_data.get('alert_subtype', 'SECURITY_ALERT'),
            "alert_subtype": audit_data.get('alert_subtype', 'SCHEMA_VIOLATION'),
            "source_origin": audit_data.get('source_origin') or audit_data.get('origin') or 'ADMIN_PANEL',
            "expected_origin": 'CONFIGURACION_SISTEMA_LOCAL',
            "raw_payload_hash": stable_payload_hash({"identificador": identificador_usuario, "error": msj_error}),
            "severity": SeveridadAlerta.CRITICAL.value, 
            "action_taken": AccionTomadaAlerta.ACCESS_BLOCKED.value, 
            "operacion_tipo": 'query',
            "query_graphql": f"Intento de consulta de identificador: {identificador_usuario}",
            "nivel_riesgo": NivelRiesgo.CRITICO.value, 
            "categoria": CategoriaEvento.SEGURIDAD.value, 
            "tuvo_error": True,
            "error_detalle": msj_error,
            "requiere_revision": True
        }
        transaction.on_commit(
            lambda: tarea_guardar_log_auditoria.delay(paquete_incidente)
        )

        if request:
            request._auditoria_ya_registrada = True

    # def registrar_transferencia_datos(self, cliente, identificador_usuario: str, data: dict, audit_data: dict):
    def registrar_transferencia_datos(self, cliente, identificador_usuario: str, data: dict, audit_data: dict, request=None, duracion_ms: int = 0):
        config = cliente.configuracion_retorno or {}
        # LogAuditoria.objects.create(
        #     usuario=None,
        #     ip_origen=anonymize_ip(audit_data.get("ip", "0.0.0.0")),
        #     correlation_id=audit_data.get("correlation_id") or uuid.uuid4(),
        #     user_agent=audit_data.get("user_agent", ""),
        #     origin_header=audit_data.get("origin", ""),
        #     operacion_nombre="TRANSFERENCIA_DATOS_USUARIO",
        #     event_type="EVT-03",
        #     operacion_tipo="query",
        #     query_graphql=f"Transferencia autorizada para {identificador_usuario}",
        #     variables_json={"campos": list(data.keys())},
        #     user_id_hash=hmac_user_id(identificador_usuario),
        #     data_categories=list(data.keys()),
        #     payload_size_bytes=len(str(data).encode("utf-8")),
        #     destination_endpoint=str((cliente.urls_devolucion_llamada or [""])[0]),
        #     http_status_code=200,
        #     transfer_duration_ms=0,
        #     nivel_riesgo=NivelRiesgo.INFO,
        #     categoria=CategoriaEvento.DATA_READ,
        #     consent_reference=str(config.get("consent_reference", "")),
        #     convention_clause=str(config.get("convention_clause", "")),
        #     tuvo_error=False,
        # )
        
        paquete_auditoria = {
            "usuario_id": None,
            "ip_origen": anonymize_ip(audit_data.get("ip", "0.0.0.0")),
            "correlation_id": str(audit_data.get("correlation_id") or uuid.uuid4()),
            "user_agent": audit_data.get("user_agent", ""),
            "origin_header": audit_data.get("origin", ""),
            "operacion_nombre": "TRANSFERENCIA_DATOS_USUARIO",
            "event_type": "EVT-03",
            "operacion_tipo": "query",
            "query_graphql": f"Transferencia autorizada para {identificador_usuario}",
            "variables_json": {"campos": list(data.keys())},
            "user_id_hash": hmac_user_id(identificador_usuario),
            "data_categories": list(data.keys()),
            "payload_size_bytes": len(str(data).encode("utf-8")),
            "destination_endpoint": str((cliente.urls_devolucion_llamada or [""])[0]),
            "http_status_code": 200,
            "transfer_duration_ms": duracion_ms,
            "nivel_riesgo": NivelRiesgo.INFO.value, 
            "categoria": CategoriaEvento.DATA_READ.value, 
            "consent_reference": str(config.get("consent_reference", "")),
            "convention_clause": str(config.get("convention_clause", "")),
            "tuvo_error": False,
        }

        # tarea_guardar_log_auditoria.delay(paquete_auditoria)
        transaction.on_commit(
            lambda: tarea_guardar_log_auditoria.delay(paquete_auditoria)
        )

        if request:
            request._auditoria_ya_registrada = True

    # def registrar_evento_autenticacion(self, identificador_usuario: str, success: bool, audit_data: dict, failure_reason: str = ""):
    def registrar_evento_autenticacion(self, identificador_usuario: str, success: bool, audit_data: dict, failure_reason: str = "", request=None):
        expiracion = (timezone.now() + timezone.timedelta(minutes=settings.SSO_TICKET_LIFETIME_MINUTES)).isoformat() if success else None

        # LogAuditoria.objects.create(
        #     ip_origen=anonymize_ip(audit_data.get("ip", "0.0.0.0")),
        #     correlation_id=audit_data.get("correlation_id") or uuid.uuid4(),
        #     user_agent=audit_data.get("user_agent", ""),
        #     origin_header=audit_data.get("origin", ""),
        #     session_id=audit_data.get("session_id") or "API_SIN_SESION",
        #     operacion_nombre="AUTENTICACION_USUARIO",
        #     event_type="EVT-02",
        #     categoria=CategoriaEvento.AUTH,
        #     nivel_riesgo=NivelRiesgo.INFO if success else NivelRiesgo.CRITICO,
        #     user_id_hash=hmac_user_id(identificador_usuario),
        #     auth_method="USERNAME_PASSWORD",
        #     failure_reason="" if success else (failure_reason or "INVALID_CREDENTIALS"),
        #     attempt_count=0 if success else 1,
        #     token_issued=success,
        #     token_expiry_utc=timezone.now() + timezone.timedelta(minutes=5) if success else None,
        #     mfa_used=False,
        #     tuvo_error=not success,
        #     error_detalle="" if success else "Autenticación fallida."
        # )
        paquete_auth = {
            "usuario_id": None,
            "ip_origen": anonymize_ip(audit_data.get("ip", "0.0.0.0")),
            "correlation_id": str(audit_data.get("correlation_id") or uuid.uuid4()),
            "user_agent": audit_data.get("user_agent", ""),
            "origin_header": audit_data.get("origin", ""),
            "session_id": audit_data.get("session_id") or "API_SIN_SESION",
            "operacion_nombre": "AUTENTICACION_USUARIO",
            "event_type": EventoAuditoria.EVT_02_LOGIN_SUCCESS.value, 
            "categoria": CategoriaEvento.AUTH.value, 
            "nivel_riesgo": NivelRiesgo.INFO.value if success else NivelRiesgo.CRITICO.value, 
            "user_id_hash": hmac_user_id(identificador_usuario),
            "auth_method": "USERNAME_PASSWORD",
            "failure_reason": "" if success else (failure_reason or MotivoFalloAuth.INVALID_CREDENTIALS.value), 
            "attempt_count": 0 if success else 1,
            "token_issued": success,
            "token_expiry_utc": expiracion,
            "mfa_used": False,
            "tuvo_error": not success,
            "error_detalle": "" if success else "Autenticación fallida."
        }

        transaction.on_commit(
            lambda: tarea_guardar_log_auditoria.delay(paquete_auth)
        )

        if request:
            request._auditoria_ya_registrada = True

    # def registrar_cierre_sesion(self, identificador_usuario: str, audit_data: dict, close_reason: str, token_revoked: bool):
    def registrar_cierre_sesion(self, identificador_usuario: str, audit_data: dict, close_reason: str, token_revoked: bool, request=None, duracion_segundos: int = 0):
        # LogAuditoria.objects.create(
        #     ip_origen=anonymize_ip(audit_data.get("ip", "0.0.0.0")),
        #     correlation_id=audit_data.get("correlation_id") or uuid.uuid4(),
        #     user_agent=audit_data.get("user_agent", ""),
        #     origin_header=audit_data.get("origin", ""),
        #     session_id=audit_data.get("session_id") or "API_SIN_SESION",
        #     operacion_nombre="CIERRE_SESION_USUARIO",
        #     event_type="EVT-05",
        #     categoria=CategoriaEvento.AUTH,
        #     nivel_riesgo=NivelRiesgo.INFO,
        #     user_id_hash=hmac_user_id(identificador_usuario),
        #     session_duration_seconds=0,
        #     close_reason=close_reason,
        #     token_revoked=token_revoked,
        #     tuvo_error=False
        # )
        paquete_cierre = {
            "usuario_id": None,
            "ip_origen": anonymize_ip(audit_data.get("ip", "0.0.0.0")),
            "correlation_id": str(audit_data.get("correlation_id") or uuid.uuid4()),
            "user_agent": audit_data.get("user_agent", ""),
            "origin_header": audit_data.get("origin", ""),
            "session_id": audit_data.get("session_id") or "API_SIN_SESION",
            "operacion_nombre": "CIERRE_SESION_USUARIO",
            "event_type": EventoAuditoria.EVT_05_SESSION_END.value, 
            "categoria": CategoriaEvento.AUTH.value, 
            "nivel_riesgo": NivelRiesgo.INFO.value, 
            "user_id_hash": hmac_user_id(identificador_usuario),
            # "session_duration_seconds": 0,
            "session_duration_seconds": duracion_segundos,
            "close_reason": close_reason,
            "token_revoked": token_revoked,
            "tuvo_error": False
        }
        transaction.on_commit(
            lambda: tarea_guardar_log_auditoria.delay(paquete_cierre)
        )
        if request:
            request._auditoria_ya_registrada = True

    def rechazar_autorizacion(self, client_id: str, consent_token: str, request=None) -> bool:
        audit_data = self._extraer_auditoria(request)
        # identificador_usuario = cache.get(f"sso_consent:{consent_token}")
        identificador_usuario = cache.get(f"sso_consent_user:{consent_token}")

        correlation_id_original = cache.get(f"sso_consent_cid:{consent_token}")
        
        tiempo_inicio_sesion = cache.get(f"sso_consent_start:{consent_token}")
        duracion = int(time.time() - tiempo_inicio_sesion) if tiempo_inicio_sesion else 0

        # Revocación activa del token (Exigencia del EVT-05)
        if identificador_usuario:
            cache.delete(f"sso_consent_user:{consent_token}")
            cache.delete(f"sso_consent_rol:{consent_token}")
            cache.delete(f"sso_consent_cid:{consent_token}") 
            cache.delete(f"sso_consent_start:{consent_token}") 



        user_id_hash = hmac_user_id(identificador_usuario) if identificador_usuario else "0000000000000000000000000000000000000000000000000000000000000000"
        
        # CUMPLIMIENTO ESTRICTO DE SECCIÓN 3.5 (EVT-05)
        # LogAuditoria.objects.create(
        #     ip_origen=anonymize_ip(audit_data.get("ip", "0.0.0.0")),
        #     correlation_id=audit_data.get("correlation_id") or uuid.uuid4(),
        #     user_agent=audit_data.get("user_agent", ""),
        #     origin_header=audit_data.get("origin", ""),
        #     session_id=audit_data.get("session_id") or "API_SIN_SESION",
        #     operacion_nombre="SESSION_END", 
        #     event_type="EVT-05", 
        #     categoria=CategoriaEvento.AUTH,
        #     nivel_riesgo=NivelRiesgo.INFO,
        #     user_id_hash=user_id_hash,
        #     session_duration_seconds=0, 
        #     close_reason="USER_LOGOUT", 
        #     token_revoked=True,        
        #     tuvo_error=False
        # )
        paquete_rechazo = {
            "usuario_id": None,
            "ip_origen": anonymize_ip(audit_data.get("ip", "0.0.0.0")),
            # "correlation_id": str(audit_data.get("correlation_id") or uuid.uuid4()),
            "correlation_id": str(correlation_id_original or audit_data.get("correlation_id") or uuid.uuid4()),
            "user_agent": audit_data.get("user_agent", ""),
            "origin_header": audit_data.get("origin", ""),
            "session_id": audit_data.get("session_id") or "API_SIN_SESION",
            "operacion_nombre": "SESSION_END", 
            "event_type": EventoAuditoria.EVT_05_SESSION_END.value,
            "categoria": CategoriaEvento.AUTH.value, 
            "nivel_riesgo": NivelRiesgo.INFO.value, 
            "user_id_hash": user_id_hash,
            # "session_duration_seconds": 0, 
            "session_duration_seconds": duracion,
            "close_reason": MotivoCierreSesion.USER_LOGOUT.value, 
            "token_revoked": True,        
            "tuvo_error": False
        }

        transaction.on_commit(
            lambda: tarea_guardar_log_auditoria.delay(paquete_rechazo)
        )

        if request:
            request._auditoria_ya_registrada = True

        return True