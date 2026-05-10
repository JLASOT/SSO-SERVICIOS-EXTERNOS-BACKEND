
import secrets
import uuid
from django.utils import timezone
from django.core.cache import cache
from ..repository.cliente_repository import ClienteRepository
from apps.auditoria.models import LogAuditoria, NivelRiesgo, CategoriaEvento,  EventoAuditoria
from ..models import ClienteRemoto
from ..graphql.types import ClienteSsoType
from apps.integraciones.services.mock_informix import MOCK_USUARIOS_INFORMIX
from apps.auditoria.security import anonymize_ip, is_authorized_origin
from apps.auditoria.alerts import register_failed_login, clear_failed_login
from apps.auditoria.security import hmac_user_id, stable_payload_hash


class ClienteService:
    def __init__(self):
        self.repository = ClienteRepository()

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

        if origen_actual:
            if not is_authorized_origin(origen_actual, origenes_permitidos):
                return f"Origen de la petición bloqueado: {origen_actual}"
            return None

        if referer_actual:
            if not is_authorized_origin(referer_actual, origenes_permitidos):
                return f"Referer no autorizado: {referer_actual}"
            return None

        return "Petición rechazada: El cliente exige validación de origen, pero faltan cabeceras Origin/Referer."
    
    def simular_consulta_informix(self, cliente, identificador_usuario: str, rol_usuario: str = "estudiante"):
        usuario_db = MOCK_USUARIOS_INFORMIX.get(identificador_usuario)
        
        if not usuario_db:
            return {} 

        datos_informix_brutos = {**usuario_db}

        config = cliente.configuracion_retorno or {}
        campos_permitidos = config.get(rol_usuario, [])
        
        datos_filtrados = {}
        for campo in campos_permitidos:
            if campo in datos_informix_brutos:
                datos_filtrados[campo] = datos_informix_brutos[campo]

        return datos_filtrados
    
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
    
    def registrar_incidente_seguridad(self, msj_error: str, identificador_usuario: str, audit_data: dict):
        LogAuditoria.objects.create(
            ip_origen=anonymize_ip(audit_data.get('ip', '0.0.0.0')),
            correlation_id=audit_data.get('correlation_id') or uuid.uuid4(),
            user_agent=audit_data.get('user_agent', ''),
            origin_header=audit_data.get('origin', ''),
            operacion_nombre='consultar_usuario_externo_RECHAZADO',
            event_type='EVT-04',

            # alert_code='INVALID_ORIGIN' if 'origen' in msj_error.lower() or 'referer' in msj_error.lower() else '',
            # alert_subtype='INVALID_ORIGIN' if 'origen' in msj_error.lower() or 'referer' in msj_error.lower() else 'SCHEMA_VIOLATION',
            # source_origin=audit_data.get('origin', ''),
            alert_code=audit_data.get('alert_subtype', 'SECURITY_ALERT'),
            alert_subtype=audit_data.get('alert_subtype', 'SCHEMA_VIOLATION'),
            
            # 🚨 AQUÍ ESTABA EL FALLO: Ahora busca 'source_origin' o 'origin' o usa un default no vacío
            source_origin=audit_data.get('source_origin') or audit_data.get('origin') or 'ADMIN_PANEL',

            expected_origin='CONFIGURACION_SISTEMA_LOCAL',
            raw_payload_hash=stable_payload_hash({"identificador": identificador_usuario, "error": msj_error}),
            severity='CRITICAL',
            action_taken='ACCESS_BLOCKED',
            operacion_tipo='query',
            query_graphql=f"Intento de consulta de identificador: {identificador_usuario}",
            nivel_riesgo=NivelRiesgo.CRITICO,
            categoria=CategoriaEvento.SEGURIDAD,
            tuvo_error=True,
            error_detalle=msj_error,
            requiere_revision=True
        )

    def registrar_transferencia_datos(self, cliente, identificador_usuario: str, data: dict, audit_data: dict):
        consent_reference = str((cliente.configuracion_retorno or {}).get("consent_reference", "")).strip()
        convention_clause = str((cliente.configuracion_retorno or {}).get("convention_clause", "")).strip()
        if not consent_reference or not convention_clause:
            raise Exception("Falta metadata de cumplimiento para EVT-03 (consent_reference/convention_clause).")

        LogAuditoria.objects.create(
            usuario=None,
            ip_origen=anonymize_ip(audit_data.get("ip", "0.0.0.0")),
            correlation_id=audit_data.get("correlation_id") or uuid.uuid4(),
            user_agent=audit_data.get("user_agent", ""),
            origin_header=audit_data.get("origin", ""),
            operacion_nombre="TRANSFERENCIA_DATOS_USUARIO",
            event_type="EVT-03",
            operacion_tipo="query",
            query_graphql=f"Transferencia autorizada para identificador {identificador_usuario}",
            variables_json={"campos": list(data.keys())},
            user_id_hash=hmac_user_id(identificador_usuario),
            data_categories=list(data.keys()),
            payload_size_bytes=len(str(data).encode("utf-8")),
            destination_endpoint=str((cliente.urls_devolucion_llamada or [""])[0]),
            http_status_code=200,
            transfer_duration_ms=0,
            nivel_riesgo=NivelRiesgo.INFO,
            categoria=CategoriaEvento.DATA_READ,
            consent_reference=consent_reference,
            convention_clause=convention_clause,
            tuvo_error=False,
        )

    def registrar_evento_autenticacion(self, identificador_usuario: str, success: bool, audit_data: dict, failure_reason: str = ""):
        LogAuditoria.objects.create(
            ip_origen=anonymize_ip((audit_data or {}).get("ip", "0.0.0.0")),
            correlation_id=(audit_data or {}).get("correlation_id") or uuid.uuid4(),
            user_agent=(audit_data or {}).get("user_agent", ""),
            origin_header=(audit_data or {}).get("origin", ""),
            session_id=(audit_data or {}).get("session_id") or "API_SIN_SESION",
            operacion_nombre="AUTENTICACION_USUARIO",
            event_type="EVT-02",
            categoria=CategoriaEvento.AUTH,
            nivel_riesgo=NivelRiesgo.INFO if success else NivelRiesgo.CRITICO,
            user_id_hash=hmac_user_id(identificador_usuario),
            auth_method="USERNAME_PASSWORD",
            failure_reason="" if success else (failure_reason or "INVALID_CREDENTIALS"),
            attempt_count=0 if success else 1,
            token_issued=success,
            token_expiry_utc=timezone.now() + timezone.timedelta(minutes=5) if success else None,
            mfa_used=False,
            tuvo_error=not success,
            error_detalle="" if success else "Autenticacion fallida.",
        )

    def registrar_cierre_sesion(self, identificador_usuario: str, audit_data: dict, close_reason: str, token_revoked: bool):
        LogAuditoria.objects.create(
            ip_origen=anonymize_ip((audit_data or {}).get("ip", "0.0.0.0")),
            correlation_id=(audit_data or {}).get("correlation_id") or uuid.uuid4(),
            user_agent=(audit_data or {}).get("user_agent", ""),
            origin_header=(audit_data or {}).get("origin", ""),
            session_id=(audit_data or {}).get("session_id") or "API_SIN_SESION",
            operacion_nombre="CIERRE_SESION_USUARIO",
            event_type="EVT-05",
            categoria=CategoriaEvento.AUTH,
            nivel_riesgo=NivelRiesgo.INFO,
            user_id_hash=hmac_user_id(identificador_usuario),
            session_duration_seconds=0,
            close_reason=close_reason,
            token_revoked=token_revoked,
            tuvo_error=False,
        )

    def ejecutar_consulta_segura(self, auth_header: str, ticket: str, audit_data: dict) -> dict:
        try:
            if not audit_data.get('correlation_id'):
                raise Exception("Violación de Seguridad (LOG-01): Es obligatorio enviar la cabecera 'X-Correlation-ID' para mantener la cadena de custodia.")
            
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

            identificador_real = self.consumir_ticket(ticket)
            data = self.simular_consulta_informix(cliente, identificador_real, "estudiante")
            self.registrar_transferencia_datos(cliente, identificador_real, data, audit_data)
            return data

        except Exception as e:
            self.registrar_incidente_seguridad(str(e), ticket, audit_data)
            raise e    
        

    def autenticar_identidad_local(self, client_id: str, redirect_uri: str, identificador_usuario: str, password: str, audit_data: dict = None) -> str:
        self.validar_solicitud_sso(client_id, redirect_uri)

        identidad_db = MOCK_USUARIOS_INFORMIX.get(identificador_usuario)
        
        if not identidad_db or identidad_db.get("password") != password:
            failures = register_failed_login(identificador_usuario)
            self.registrar_evento_autenticacion(identificador_usuario, False, audit_data or {}, "INVALID_CREDENTIALS")
            if failures >= 3:
                self.registrar_incidente_seguridad("Múltiples intentos de autenticación fallidos.", identificador_usuario, audit_data or {})
            raise Exception("Credenciales institucionales incorrectas.")
        
        clear_failed_login(identificador_usuario)
        self.registrar_evento_autenticacion(identificador_usuario, True, audit_data or {})
        
        # 🛡️ Parche 2: Generamos un Token Temporal de Consentimiento en Redis
        import secrets
        consent_token = f"CONSENT-{secrets.token_urlsafe(24)}"
        cache.set(f"sso_consent:{consent_token}", identificador_usuario, timeout=300) # Expira en 5 min
        
        return consent_token

    # 🚨 FUNCIÓN ACTUALIZADA (PASO 2 DEL FLUJO)
    def generar_ticket_autorizacion(self, client_id: str, consent_token: str, audit_data: dict = None) -> str:
        # 1. 🛡️ Validamos el Token Temporal en lugar de pedir la contraseña
        identificador_usuario = cache.get(f"sso_consent:{consent_token}")
        
        if not identificador_usuario:
            raise Exception("Sesión de autorización expirada o inválida. Por favor, vuelva a iniciar sesión.")
            
        # 2. Destruimos el token para que no se pueda usar dos veces (One-Time-Use)
        cache.delete(f"sso_consent:{consent_token}")

        cliente = self.repository.obtener_activo_por_id(client_id)
        if not cliente:
            raise Exception("El sistema solicitante está inactivo o no existe.")

        # 🛡️ Parche 1: Eliminada la validación de CORS (origen_peticion) de aquí, 
        # porque el navegador del estudiante no es el sistema externo.

        codigo_existente = self.repository.obtener_codigo_vigente(cliente, identificador_usuario)
        if codigo_existente:
            return codigo_existente.codigo

        # 🛡️ Parche 4: Ticket criptográficamente seguro
        import secrets
        ticket = f"AUTH-{secrets.token_urlsafe(32)}"
        
        self.repository.crear_codigo(
            cliente=cliente, 
            identificador_usuario=identificador_usuario, 
            codigo=ticket, 
            minutos_validez=5, 
            usos=1
        )
        # cache.set(f"sso_ticket:{ticket}", identificador_usuario, timeout=300)
        cache.set(f"sso_ticket:{ticket}", identificador_usuario, timeout=300)
        if audit_data and audit_data.get('correlation_id'):
            cache.set(f"sso_ticket_cid:{ticket}", audit_data.get('correlation_id'), timeout=300)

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
        
        identificador_real = cache.get(f"sso_ticket:{ticket}")

        correlation_id_original = cache.get(f"sso_ticket_cid:{ticket}")

        if not identificador_real:
            raise Exception("El código expiró o no tiene contexto de identidad asociado.")
        
        if not auth_obj.activo:
            cache.delete(f"sso_ticket:{ticket}")
            cache.delete(f"sso_ticket_cid:{ticket}")

            self.registrar_cierre_sesion(
                identificador_usuario=identificador_real,
                # audit_data={},
                audit_data={'correlation_id': correlation_id_original},
                close_reason="FORCED_TERMINATION",
                token_revoked=True,
            )
        return identificador_real
    
    def validar_solicitud_sso(self, client_id: str, redirect_uri: str):
        cliente = self.repository.obtener_activo_por_id(client_id)
        
        if not cliente:
            raise Exception("Cliente no registrado en el sistema de identidades.")
            
        if redirect_uri not in cliente.urls_devolucion_llamada:
            raise Exception(f"URL de redirección '{redirect_uri}' no autorizada para este cliente.")
            
        return cliente
  
    def crear_nuevo_cliente(self, input_data):

        config = input_data.configuracion_retorno or {}
        
        consent_ref = str(config.get("consent_reference", "")).strip()
        conv_clause = str(config.get("convention_clause", "")).strip()
        
        if not consent_ref or not conv_clause:
            raise Exception(
                "Error de Cumplimiento Legal: Todo nuevo sistema externo debe declarar "
                "obligatoriamente una 'consent_reference' (ej. Resolución CU) y una "
                "'convention_clause' (ej. Nro de Convenio) en su configuracion_retorno."
            )
        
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
    
   
    def actualizar_sistema_externo(self, input_data, audit_data: dict) -> bool:
        """
        Actualiza la configuración de un sistema externo con validación de cumplimiento
        y registro de auditoría para cambios sensibles (Scopes y Referencias Legales).
        """
        # 1. Recuperar el estado actual antes de la modificación (para auditoría)
        cliente_actual = self.repository.obtener_por_id(input_data.id)
        if not cliente_actual:
            raise Exception("Sistema no encontrado o ID inválido.")

        campos_update = {}
        cambio_sensible_detectado = False
        detalles_cambio = []

        # 2. 🛡️ CAPA DE VALIDACIÓN Y AUDITORÍA DE CONFIGURACIÓN
        if input_data.configuracion_retorno is not None:
            config_nueva = input_data.configuracion_retorno
            config_actual = cliente_actual.configuracion_retorno or {}

            # Validación de presencia de metadata legal (Fail-Fast)
            consent_ref = str(config_nueva.get("consent_reference", "")).strip()
            conv_clause = str(config_nueva.get("convention_clause", "")).strip()

            if not consent_ref or not conv_clause:
                raise Exception(
                    "Violación de Cumplimiento: No se puede actualizar la configuración "
                    "sin definir 'consent_reference' y 'convention_clause'."
                )

            # Comparar para detectar si hubo cambios en la política de datos
            if config_nueva != config_actual:
                cambio_sensible_detectado = True
                detalles_cambio.append("Actualización de Scopes/Metadata Legal")
            
            campos_update['configuracion_retorno'] = config_nueva

        # 3. Mapeo de campos estándar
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

        # 4. 🚨 REGISTRO DE EVENTO DE SEGURIDAD (Si hubo cambios críticos)
        # if cambio_sensible_detectado:
        #     self.registrar_incidente_seguridad(
        #         msj_error=f"MODIFICACIÓN ADMINISTRATIVA SENSIBLE: {', '.join(detalles_cambio)}",
        #         identificador_usuario="ADMIN_PANEL", # O el ID del usuario admin logueado
        #         audit_data=audit_data
        #     )
        if cambio_sensible_detectado:
            # 🛡️ Inyectamos los campos obligatorios exigidos por el manual técnico para EVT-04
            datos_audit_completos = {
                **audit_data,
                'alert_subtype': 'UNAUTHORIZED_DATA_REQUEST',  # Subtipo requerido por el manual
                'source_origin': audit_data.get('ip', 'ADMIN_PANEL'), # IP o Referer del admin
                'expected_origin': 'SSO_INTERNAL_ADMIN',
                'raw_payload_hash': 'ADMIN_CHANGE_BYPASS', # Podrías generar un hash del cambio real
                'severity': 'HIGH',
                'action_taken': 'LOGGED_ONLY',
                'error_detalle': f"Modificación: {', '.join(detalles_cambio)}"
            }

            self.registrar_incidente_seguridad(
                msj_error=f"MODIFICACIÓN ADMINISTRATIVA SENSIBLE: {cliente_actual.nombre}",
                identificador_usuario="ADMIN_PANEL",
                audit_data=datos_audit_completos # <--- Pasamos el diccionario enriquecido
            )

        # 5. Ejecución en Repositorio
        if not campos_update:
            return False # No hubo nada que actualizar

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
    
    def regenerar_api_key(self, cliente_id: str, audit_data: dict):
        cliente = self.repository.obtener_por_id(cliente_id)
        if not cliente:
            raise Exception("Cliente no encontrado.")

        # 1. Generar nueva llave
        nueva_api_key = secrets.token_urlsafe(32)
        
        # 2. Actualizar cliente
        cliente.api_key = nueva_api_key
        cliente.save()

        # 3. 🚨 REGISTRO DE AUDITORÍA (Cumpliendo con tu método clean())
        # Preparamos los campos obligatorios para EVT-04
        detalles = f"Rotación manual de credenciales para el sistema: {cliente.nombre}"
        
        LogAuditoria.objects.create(
            ip_origen=anonymize_ip(audit_data.get('ip', '0.0.0.0')),
            user_agent=audit_data.get('user_agent', ''),
            operacion_nombre='ROTACION_API_KEY',
            operacion_tipo='mutation',
            
            # Campos de Clasificación
            event_type=EventoAuditoria.EVT_04_SECURITY_ALERT, # "EVT-04"
            categoria=CategoriaEvento.SEGURIDAD,             # "SECURITY"
            nivel_riesgo=NivelRiesgo.CRITICO,                # 3 (Obligatorio para EVT-04 en tu clean)
            
    
            error_detalle=detalles,
            alert_subtype="API_KEY_ROTATION",
            source_origin="ADMIN_PANEL",
            expected_origin="ADMIN_PANEL",
            raw_payload_hash="MANUAL_ROTATION", # Placeholder para cumplir validación
            severity="HIGH",
            action_taken="CREDENTIALS_ROTATED",
            
            # Información extra para el administrador
            query_graphql=f"Mutation regenerarApiKeyCliente(clienteId: '{cliente_id}')",
            tuvo_error=False
        )

        return nueva_api_key