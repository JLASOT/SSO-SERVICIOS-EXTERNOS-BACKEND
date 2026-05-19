# import time
# import logging
# from strawberry.extensions import SchemaExtension
# from apps.auditoria.utils import sanitizar_variables, evaluar_nivel_riesgo
# from apps.auditoria.models import LogAuditoria, CategoriaEvento

# logger = logging.getLogger('auditoria')

# class AuditoriaExtension(SchemaExtension):
#     """
#     Se ejecuta en cada operación GraphQL.
#     Captura todo lo que entra y sale.
#     """

#     def on_operation(self):
#         # ── ANTES de ejecutar la operación ─────────────────────────
#         self._tiempo_inicio = time.time()
#         yield
#         # ── DESPUÉS de ejecutar la operación ───────────────────────
#         self._guardar_log()

#     def _guardar_log(self):
#         try:
#             ctx = self.execution_context
#             request = ctx.context.get('request')
#             if not request or getattr(request, '_auditoria_ya_registrada', False):
#                 return

#             audit_data = getattr(request, 'audit_data', {})
#             tiempo_ms = (time.time() - self._tiempo_inicio) * 1000
            
#             op_name = (ctx.operation_name or 'operacion_sin_nombre').lower()
#             errores = ctx.result.errors if ctx.result else None
#             tuvo_error = bool(errores)
            
#             # 🚨 El detalle del error se define una sola vez aquí
#             detalle_error = str(errores[0]) if tuvo_error else "Sin errores detectados"

#             nivel = evaluar_nivel_riesgo(
#                 operacion=ctx.operation_name or '',
#                 hora=__import__('datetime').datetime.now().hour,
#                 usuario_autenticado=request.user.is_authenticated,
#             )

#             # Clasificación según Taxonomía (Sección 3)
#             if tuvo_error or nivel == 3:
#                 tipo_evento = 'EVT-04'
#             elif 'infosolicitudsso' in op_name:
#                 tipo_evento = 'EVT-01'
#             elif 'autenticaridentidad' in op_name or 'generarcodigosso' in op_name:
#                 tipo_evento = 'EVT-02'
#             elif 'pruebadecanjeo' in op_name:
#                 tipo_evento = 'EVT-03'
#             else:
#                 tipo_evento = 'EVT-01'

#             extra_fields = {}
            
#             if tipo_evento == 'EVT-01':
#                 extra_fields = {
#                     'source_domain': audit_data.get('origin') or 'portal.uagrm.edu.bo',
#                     'iframe_origin': 'https://sso.uagrm.edu.bo',
#                     'render_status': 'SUCCESS',
#                     'csp_violation': False,
#                 }
            
#             elif tipo_evento == 'EVT-02':
#                 extra_fields = {
#                     'session_id': audit_data.get('session_id') or 'SES-GENERICA',
#                     'auth_method': 'USERNAME_PASSWORD',
#                     'attempt_count': 1,
#                     'token_issued': True,
#                 }

#             elif tipo_evento == 'EVT-04':
#                 extra_fields = {
#                     'alert_subtype': 'SCHEMA_VIOLATION' if tuvo_error else 'UNAUTHORIZED_DATA_REQUEST',
#                     'severity': 'CRITICAL' if nivel == 3 else 'MEDIUM',
#                     'source_origin': audit_data.get('origin') or 'UNKNOWN',
#                     'expected_origin': 'SSO_PORTAL_UAGRM',
#                     'raw_payload_hash': 'AUTO_GEN',
#                     'action_taken': 'LOGGED_ONLY',
#                     # ❌ Quitamos error_detalle de aquí para evitar el error de "multiple values"
#                 }

#             # Registro Final: Aquí se pasa error_detalle una sola vez
#             LogAuditoria.objects.create(
#                 usuario=request.user if request.user.is_authenticated else None,
#                 ip_origen=audit_data.get('ip') or None,
#                 user_agent=audit_data.get('user_agent', ''),
#                 operacion_nombre=ctx.operation_name or 'operacion_sin_nombre',
#                 operacion_tipo='mutation' if ctx.query and 'mutation' in ctx.query.lower() else 'query',
#                 event_type=tipo_evento,
#                 query_graphql=ctx.query or '',
#                 variables_json=sanitizar_variables(ctx.variables),
#                 tiempo_ejecucion_ms=round(tiempo_ms, 2),
#                 tuvo_error=tuvo_error,
#                 error_detalle=detalle_error, # ✅ Se queda aquí, firme y único
#                 nivel_riesgo=nivel,
#                 categoria=CategoriaEvento.DATA_WRITE if 'mutation' in op_name else CategoriaEvento.DATA_READ,
#                 requiere_revision=(nivel == 3),
#                 **extra_fields 
#             )

#         except Exception as e:
#             logger.error(f"Falla de cumplimiento en AuditoriaExtension: {e}")



# import time
# import logging
# import uuid
# from strawberry.extensions import SchemaExtension
# from django.db import transaction
# from django.conf import settings

# # ✅ Importamos la tarea asíncrona y la seguridad
# from apps.auditoria.tasks import tarea_guardar_log_auditoria
# from apps.auditoria.security import anonymize_ip
# from apps.auditoria.utils import sanitizar_variables, evaluar_nivel_riesgo

# # ✅ Importamos todos los Enums para erradicar los Magic Strings
# from apps.auditoria.models import (
#     CategoriaEvento, EventoAuditoria, RenderStatusIframe, SeveridadAlerta, AccionTomadaAlerta, MetodoAutenticacion, SubtipoAlerta
# )

# logger = logging.getLogger('auditoria')

# class AuditoriaExtension(SchemaExtension):
#     """
#     Se ejecuta en cada operación GraphQL.
#     Captura todo lo que entra y sale de forma ASÍNCRONA.
#     """

#     def on_operation(self):
#         # ── ANTES de ejecutar la operación ─────────────────────────
#         self._tiempo_inicio = time.time()
#         yield
#         # ── DESPUÉS de ejecutar la operación ───────────────────────
#         self._guardar_log()

#     def _guardar_log(self):
#         try:
#             ctx = self.execution_context
#             request = ctx.context.get('request')
#             if not request or getattr(request, '_auditoria_ya_registrada', False):
#                 return

#             audit_data = getattr(request, 'audit_data', {})
#             tiempo_ms = (time.time() - self._tiempo_inicio) * 1000
            
#             op_name = (ctx.operation_name or 'operacion_sin_nombre').lower()
#             es_mutacion = bool(ctx.query and 'mutation' in ctx.query.lower())
            
#             errores = ctx.result.errors if ctx.result else None
#             tuvo_error = bool(errores)
            
#             # El detalle del error se define una sola vez aquí
#             detalle_error = str(errores[0]) if tuvo_error else "Sin errores detectados"

#             # Retorna un entero (1, 2, 3)
#             nivel = evaluar_nivel_riesgo(
#                 operacion=ctx.operation_name or '',
#                 hora=__import__('datetime').datetime.now().hour,
#                 usuario_autenticado=bool(request.user and request.user.is_authenticated),
#             )

#             # ✅ 1. Clasificación usando Enums (Clean Code)
#             # if tuvo_error or nivel == 3:
#             #     tipo_evento = EventoAuditoria.EVT_04_SECURITY_ALERT.value
#             # elif 'infosolicitudsso' in op_name:
#             #     tipo_evento = EventoAuditoria.EVT_01_IFRAME_LOAD.value
#             # elif 'autenticaridentidad' in op_name or 'generarcodigosso' in op_name:
#             #     tipo_evento = EventoAuditoria.EVT_02_LOGIN_SUCCESS.value
#             # elif 'pruebadecanjeo' in op_name:
#             #     tipo_evento = EventoAuditoria.EVT_03_DATA_TRANSFER.value
#             # else:
#             #     tipo_evento = EventoAuditoria.EVT_01_IFRAME_LOAD.value
#             # ✅ 1. Clasificación usando Enums (Clean Code)
#             if tuvo_error or nivel == 3:
#                 tipo_evento = EventoAuditoria.EVT_04_SECURITY_ALERT.value
#             elif 'infosolicitudsso' in op_name:
#                 tipo_evento = EventoAuditoria.EVT_01_IFRAME_LOAD.value
#             elif 'autenticaridentidad' in op_name or 'generarcodigosso' in op_name:
#                 tipo_evento = EventoAuditoria.EVT_02_LOGIN_SUCCESS.value
#             else:
#                 # ✅ DEUDA 2 RESUELTA: Sin 'pruebadecanjeo'. 
#                 # El resto de consultas son accesos genéricos.
#                 tipo_evento = EventoAuditoria.EVT_06_LOG_ACCESS.value

#             extra_fields = {}
            
#             # ✅ 2. Uso estricto de Enums para campos adicionales
#             if tipo_evento == EventoAuditoria.EVT_01_IFRAME_LOAD.value:
#                 extra_fields = {
#                     'source_domain': audit_data.get('origin') or settings.DEFAULT_PORTAL_DOMAIN, # ✅ Dinámico
#                     'iframe_origin': settings.SSO_IFRAME_ORIGIN, # ✅ Dinámico
#                     # 'render_status': 'SUCCESS', 
#                     'render_status': RenderStatusIframe.SUCCESS.value,
#                     'csp_violation': False,
#                 }
            
#             elif tipo_evento == EventoAuditoria.EVT_02_LOGIN_SUCCESS.value:
#                 extra_fields = {
#                     'session_id': audit_data.get('session_id') or 'NO_SESSION',
#                     'auth_method': MetodoAutenticacion.USERNAME_PASSWORD.value, # ✅ Enum
#                     'attempt_count': 1,
#                     'token_issued': True,
#                 }

#             elif tipo_evento == EventoAuditoria.EVT_04_SECURITY_ALERT.value:
#                 extra_fields = {
#                     # ✅ Enums estrictos del documento de especificaciones
#                     'alert_subtype': SubtipoAlerta.SCHEMA_VIOLATION.value if tuvo_error else SubtipoAlerta.UNAUTHORIZED_DATA_REQUEST.value,
#                     'severity': SeveridadAlerta.CRITICAL.value if nivel == 3 else SeveridadAlerta.MEDIUM.value,
#                     'source_origin': audit_data.get('origin') or 'UNKNOWN_ORIGIN',
#                     'expected_origin': settings.DEFAULT_PORTAL_DOMAIN, # ✅ Desacoplado de la UAGRM
#                     'raw_payload_hash': 'NO_PAYLOAD_GENERATED',
#                     'action_taken': AccionTomadaAlerta.LOGGED_ONLY.value,
#                 }
#             # ✅ 3. Empaquetado de JSON Seguro para RabbitMQ
#             paquete_graphql = {
#                 "usuario_id": request.user.id if request.user and request.user.is_authenticated else None,
#                 "ip_origen": anonymize_ip(audit_data.get('ip', '0.0.0.0')), # IP protegida
#                 "correlation_id": str(audit_data.get('correlation_id') or uuid.uuid4()), # UUID a string
#                 "user_agent": audit_data.get('user_agent', ''),
#                 "origin_header": audit_data.get("origin", ""),
#                 "operacion_nombre": ctx.operation_name or 'operacion_sin_nombre',
#                 "operacion_tipo": 'mutation' if es_mutacion else 'query',
#                 "event_type": tipo_evento,
#                 "query_graphql": ctx.query or '',
#                 "variables_json": sanitizar_variables(ctx.variables),
#                 "tiempo_ejecucion_ms": round(tiempo_ms, 2),
#                 "tuvo_error": tuvo_error,
#                 "error_detalle": detalle_error,
#                 "nivel_riesgo": nivel,
#                 "categoria": CategoriaEvento.DATA_WRITE.value if es_mutacion else CategoriaEvento.DATA_READ.value,
#                 "requiere_revision": (nivel == 3),
#             }
            
#             # Mezclamos los campos adicionales
#             paquete_graphql.update(extra_fields)

#             # ✅ 4. Disparo Asíncrono Definitivo
#             transaction.on_commit(
#                 lambda: tarea_guardar_log_auditoria.delay(paquete_graphql)
#             )

#         except Exception as e:
#             logger.error(f"Falla de cumplimiento en AuditoriaExtension: {e}")



import time
import logging
import uuid
import datetime  # ✅ Importación correcta y limpia en la cabecera

from strawberry.extensions import SchemaExtension
from django.db import transaction
from django.conf import settings

from apps.auditoria.tasks import tarea_guardar_log_auditoria
from apps.auditoria.security import anonymize_ip
from apps.auditoria.utils import sanitizar_variables, evaluar_nivel_riesgo
from apps.auditoria.models import (
    CategoriaEvento, EventoAuditoria, RenderStatusIframe, 
    SeveridadAlerta, AccionTomadaAlerta, MetodoAutenticacion, SubtipoAlerta
)

logger = logging.getLogger('auditoria')

class AuditoriaExtension(SchemaExtension):
    """
    Se ejecuta en cada operación GraphQL.
    Captura todo lo que entra y sale de forma ASÍNCRONA para no bloquear el hilo principal.
    """

    def on_operation(self):
        self._tiempo_inicio = time.time()
        yield
        self._guardar_log()

    def _guardar_log(self):
        try:
            ctx = self.execution_context
            request = ctx.context.get('request')
            if not request or getattr(request, '_auditoria_ya_registrada', False):
                return

            audit_data = getattr(request, 'audit_data', {})
            tiempo_ms = (time.time() - self._tiempo_inicio) * 1000
            
            op_name = (ctx.operation_name or 'operacion_sin_nombre').lower()
            es_mutacion = bool(ctx.query and 'mutation' in ctx.query.lower())
            
            errores = ctx.result.errors if ctx.result else None
            tuvo_error = bool(errores)
            detalle_error = str(errores[0]) if tuvo_error else "Sin errores detectados"

            nivel = evaluar_nivel_riesgo(
                operacion=ctx.operation_name or '',
                hora=datetime.datetime.now().hour,  # ✅ Uso limpio de la librería
                usuario_autenticado=bool(request.user and request.user.is_authenticated),
            )

            # ✅ 1. Clasificación Estratégica
            
            # if tuvo_error or nivel == 3:
            #     tipo_evento = EventoAuditoria.EVT_04_SECURITY_ALERT.value
            if tuvo_error or nivel == 3:
                tipo_evento = EventoAuditoria.EVT_04_SECURITY_ALERT.value
                # 👇 ESTA ES LA LÍNEA MÁGICA QUE ARREGLA EL ERROR DE CELERY
                from apps.auditoria.models import NivelRiesgo # Import local para evitar ciclos
                nivel = NivelRiesgo.CRITICO.value
                
            elif 'infosolicitudsso' in op_name:
                tipo_evento = EventoAuditoria.EVT_01_IFRAME_LOAD.value
            elif 'autenticaridentidad' in op_name or 'generarcodigosso' in op_name:
                tipo_evento = EventoAuditoria.EVT_02_LOGIN_SUCCESS.value
            else:
                # Cualquier otra consulta de GraphQL es tráfico genérico
                tipo_evento = EventoAuditoria.EVT_06_LOG_ACCESS.value

            extra_fields = {}
            
            # ✅ 2. Generación de Metadata según el Evento
            if tipo_evento == EventoAuditoria.EVT_01_IFRAME_LOAD.value:
                extra_fields = {
                    # 'source_domain': audit_data.get('origin') or settings.DEFAULT_PORTAL_DOMAIN,
                    'source_domain': audit_data.get('origin') or 'ORIGEN_DESCONOCIDO',
                    'iframe_origin': settings.SSO_IFRAME_ORIGIN,
                    'render_status': RenderStatusIframe.SUCCESS.value,
                    'csp_violation': False,
                }
            
            elif tipo_evento == EventoAuditoria.EVT_02_LOGIN_SUCCESS.value:
                extra_fields = {
                    'session_id': audit_data.get('session_id') or 'NO_SESSION',
                    'auth_method': MetodoAutenticacion.USERNAME_PASSWORD.value,
                    'attempt_count': 1,
                    'token_issued': True,
                }

            elif tipo_evento == EventoAuditoria.EVT_04_SECURITY_ALERT.value:
                extra_fields = {
                    'alert_subtype': SubtipoAlerta.SCHEMA_VIOLATION.value if tuvo_error else SubtipoAlerta.UNAUTHORIZED_DATA_REQUEST.value,
                    'severity': SeveridadAlerta.CRITICAL.value if nivel == 3 else SeveridadAlerta.MEDIUM.value,
                    'source_origin': audit_data.get('origin') or 'UNKNOWN_ORIGIN',
                    # 'expected_origin': settings.DEFAULT_PORTAL_DOMAIN,
                    'expected_origin': 'DOMINIO_DEL_CLIENTE_AUTORIZADO',
                    'raw_payload_hash': 'NO_PAYLOAD_GENERATED',
                    'action_taken': AccionTomadaAlerta.LOGGED_ONLY.value,
                }

            # ✅ 3. Armado del Paquete Asíncrono
            paquete_graphql = {
                "usuario_id": request.user.id if request.user and request.user.is_authenticated else None,
                "ip_origen": anonymize_ip(audit_data.get('ip', '0.0.0.0')),
                "correlation_id": str(audit_data.get('correlation_id') or uuid.uuid4()),
                "user_agent": audit_data.get('user_agent', ''),
                "origin_header": audit_data.get("origin", ""),
                "operacion_nombre": ctx.operation_name or 'operacion_sin_nombre',
                "operacion_tipo": 'mutation' if es_mutacion else 'query',
                "event_type": tipo_evento,
                "query_graphql": ctx.query or '',
                "variables_json": sanitizar_variables(ctx.variables),
                "tiempo_ejecucion_ms": round(tiempo_ms, 2),
                "tuvo_error": tuvo_error,
                "error_detalle": detalle_error,
                "nivel_riesgo": nivel,
                "categoria": CategoriaEvento.DATA_WRITE.value if es_mutacion else CategoriaEvento.DATA_READ.value,
                "requiere_revision": (nivel == 3),
            }
            
            paquete_graphql.update(extra_fields)

            # ✅ 4. Delegación a Celery y RabbitMQ
            transaction.on_commit(
                lambda: tarea_guardar_log_auditoria.delay(paquete_graphql)
            )

        except Exception as e:
            logger.error(f"Falla de cumplimiento en AuditoriaExtension: {e}")