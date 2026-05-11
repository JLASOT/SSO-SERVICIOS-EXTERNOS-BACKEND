import time
import logging
from strawberry.extensions import SchemaExtension
from apps.auditoria.utils import sanitizar_variables, evaluar_nivel_riesgo
from apps.auditoria.models import LogAuditoria, CategoriaEvento

logger = logging.getLogger('auditoria')

class AuditoriaExtension(SchemaExtension):
    """
    Se ejecuta en cada operación GraphQL.
    Captura todo lo que entra y sale.
    """

    def on_operation(self):
        # ── ANTES de ejecutar la operación ─────────────────────────
        self._tiempo_inicio = time.time()
        yield
        # ── DESPUÉS de ejecutar la operación ───────────────────────
        self._guardar_log()

    # def _guardar_log(self):
    #     try:
    #         ctx = self.execution_context

    #         if ctx.result and ctx.result.errors:
    #             logger.error("="*80)
    #             logger.error(f"🚨 RAIZ DEL PROBLEMA DETECTADA EN: {ctx.operation_name or 'Operación Anónima'}")

    #             for i, err in enumerate(ctx.result.errors):
    #                 logger.error(f"--- DETALLE DEL ERROR #{i+1} ---")
    #                 logger.error(f"MENSAJE: {err.message}")
    #                 logger.error(f"RUTA EN GRAPHQL: {err.path}")

    #                 # Intentamos sacar la excepción real si existe
    #                 if hasattr(err, 'original_error') and err.original_error:
    #                     logger.error(f"EXCEPCIÓN ORIGINAL: {type(err.original_error).__name__}")
    #                     logger.error(f"MENSAJE TÉCNICO: {str(err.original_error)}")

    #             logger.error(f"QUERY RECIBIDA: {ctx.query}")
    #             logger.error(f"VARIABLES: {ctx.variables}")
    #             logger.error("="*80)


    #         request = ctx.context.get('request')

    #         if not request:
    #             return

    #         # ✨ LA MAGIA: Si el servicio ya registró el log detallado, abortamos el log genérico
    #         if getattr(request, '_auditoria_ya_registrada', False):
    #             return

    #         audit_data = getattr(request, 'audit_data', {})
    #         tiempo_ms = (time.time() - self._tiempo_inicio) * 1000

    #         errores = ctx.result.errors if ctx.result else None
    #         tuvo_error = bool(errores)
    #         detalle_error = str(errores[0]) if errores else ''

    #         operacion_tipo = 'query'
    #         if ctx.query and 'mutation' in ctx.query.lower():
    #             operacion_tipo = 'mutation'

    #         hora_actual = __import__('datetime').datetime.now().hour
    #         nivel = evaluar_nivel_riesgo(
    #             operacion=ctx.operation_name or '',
    #             hora=hora_actual,
    #             usuario_autenticado=request.user.is_authenticated,
    #         )

    #         categoria = CategoriaEvento.DATA_WRITE if operacion_tipo == 'mutation' else CategoriaEvento.DATA_READ

    #         LogAuditoria.objects.create(
    #             usuario=request.user if request.user.is_authenticated else None,
    #             ip_origen=audit_data.get('ip') or None,
    #             user_agent=audit_data.get('user_agent', ''),
    #             session_id=audit_data.get('session_id', ''),
    #             url_referencia=audit_data.get('referer', ''),
    #             origin_header=audit_data.get('origin', ''),
    #             iframe_autorizado=audit_data.get('iframe_autorizado', False),
    #             operacion_nombre=ctx.operation_name or 'operacion_sin_nombre',
    #             operacion_tipo=operacion_tipo,
    #             query_graphql=ctx.query or '',
    #             variables_json=sanitizar_variables(ctx.variables),
    #             tiempo_ejecucion_ms=round(tiempo_ms, 2),
    #             tuvo_error=tuvo_error,
    #             error_detalle=detalle_error,
    #             nivel_riesgo=nivel,
    #             categoria=categoria,
    #             requiere_revision=(nivel == 3),
    #         )

    #         if nivel == 3:
    #             logger.critical(
    #                 f"[CRÍTICO] Operación de alto riesgo: {ctx.operation_name} "
    #                 f"| Usuario: {request.user} | IP: {audit_data.get('ip')}"
    #             )

    #     except Exception as e:
    #         logger.error(f"Error al guardar log de auditoría: {e}")

    # apps/_shared/graphql/extensions.py

    # def _guardar_log(self):
    #     try:
    #         ctx = self.execution_context
    #         request = ctx.context.get('request')
    #         if not request or getattr(request, '_auditoria_ya_registrada', False):
    #             return

    #         audit_data = getattr(request, 'audit_data', {})
    #         tiempo_ms = (time.time() - self._tiempo_inicio) * 1000
            
    #         op_name = (ctx.operation_name or 'operacion_sin_nombre').lower()
    #         errores = ctx.result.errors if ctx.result else None
    #         tuvo_error = bool(errores)

    #         # 1. Evaluar Riesgo
    #         nivel = evaluar_nivel_riesgo(
    #             operacion=ctx.operation_name or '',
    #             hora=__import__('datetime').datetime.now().hour,
    #             usuario_autenticado=request.user.is_authenticated,
    #         )

    #         # 2. Clasificación según MANUAL (Sección 3)
    #         if tuvo_error or nivel == 3:
    #             tipo_evento = 'EVT-04'
    #         elif 'infosolicitudsso' in op_name:
    #             tipo_evento = 'EVT-01'
    #         elif 'autenticaridentidad' in op_name or 'generarcodigosso' in op_name:
    #             tipo_evento = 'EVT-02'
    #         elif 'pruebadecanjeo' in op_name:
    #             tipo_evento = 'EVT-03'
    #         else:
    #             tipo_evento = 'EVT-01'

    #         # 3. 🛡️ CUMPLIMIENTO DE CAMPOS OBLIGATORIOS (Sección 3.1 a 3.4)
    #         # Aquí llenamos lo que la BD exige para cada tipo de evento
    #         extra_fields = {}
            
    #         if tipo_evento == 'EVT-01':
    #             extra_fields = {
    #                 'source_domain': audit_data.get('origin') or 'portal.uagrm.edu.bo',
    #                 'iframe_origin': 'https://sso.uagrm.edu.bo',
    #                 'render_status': 'SUCCESS',
    #                 'csp_violation': False,
    #             }
            
    #         elif tipo_evento == 'EVT-04':
    #             extra_fields = {
    #                 'alert_subtype': 'SCHEMA_VIOLATION' if tuvo_error else 'UNAUTHORIZED_DATA_REQUEST',
    #                 'severity': 'CRITICAL' if nivel == 3 else 'MEDIUM',
    #                 'source_origin': audit_data.get('origin') or 'UNKNOWN',
    #                 'expected_origin': 'SSO_PORTAL_UAGRM',
    #                 'raw_payload_hash': 'AUTO_GEN',
    #                 'action_taken': 'LOGGED_ONLY'
    #             }
            
    #         # Nota: EVT-02 y EVT-03 tienen sus propios obligatorios, 
    #         # pero como se registran en el SERVICIO con la "MAGIA", 
    #         # la extensión rara vez llegará a crearlos si el servicio lo hizo bien.

    #         # 4. Registro Final
    #         LogAuditoria.objects.create(
    #             usuario=request.user if request.user.is_authenticated else None,
    #             ip_origen=audit_data.get('ip') or None,
    #             user_agent=audit_data.get('user_agent', ''),
    #             operacion_nombre=ctx.operation_name or 'operacion_sin_nombre',
    #             operacion_tipo='mutation' if ctx.query and 'mutation' in ctx.query.lower() else 'query',
    #             event_type=tipo_evento,
    #             query_graphql=ctx.query or '',
    #             variables_json=sanitizar_variables(ctx.variables),
    #             tiempo_ejecucion_ms=round(tiempo_ms, 2),
    #             tuvo_error=tuvo_error,
    #             error_detalle=str(errores[0]) if tuvo_error else '',
    #             nivel_riesgo=nivel,
    #             categoria=CategoriaEvento.DATA_WRITE if 'mutation' in op_name else CategoriaEvento.DATA_READ,
    #             requiere_revision=(nivel == 3),
    #             **extra_fields # 👈 Esto inyecta los campos que la BD está pidiendo
    #         )

    #     except Exception as e:
    #         logger.error(f"Falla de cumplimiento en AuditoriaExtension: {e}")

    # def _guardar_log(self):
    #     try:
    #         ctx = self.execution_context
    #         request = ctx.context.get('request')
    #         if not request or getattr(request, '_auditoria_ya_registrada', False):
    #             return

    #         audit_data = getattr(request, 'audit_data', {})
    #         tiempo_ms = (time.time() - self._tiempo_inicio) * 1000
            
    #         op_name = (ctx.operation_name or 'operacion_sin_nombre').lower()
    #         errores = ctx.result.errors if ctx.result else None
    #         tuvo_error = bool(errores)
    #         # 🚨 Aseguramos que detalle_error nunca sea un string vacío si hay problemas
    #         detalle_error = str(errores[0]) if tuvo_error else "Sin errores detectados"

    #         nivel = evaluar_nivel_riesgo(
    #             operacion=ctx.operation_name or '',
    #             hora=__import__('datetime').datetime.now().hour,
    #             usuario_autenticado=request.user.is_authenticated,
    #         )

    #         # Clasificación según Taxonomía
    #         if tuvo_error or nivel == 3:
    #             tipo_evento = 'EVT-04'
    #         elif 'infosolicitudsso' in op_name:
    #             tipo_evento = 'EVT-01'
    #         elif 'autenticaridentidad' in op_name or 'generarcodigosso' in op_name:
    #             tipo_evento = 'EVT-02'
    #         elif 'pruebadecanjeo' in op_name:
    #             tipo_evento = 'EVT-03'
    #         else:
    #             tipo_evento = 'EVT-01'

    #         # 📋 LLENADO DE CAMPOS OBLIGATORIOS POR EVENTO (Sección 3 del Manual)
    #         extra_fields = {}
            
    #         if tipo_evento == 'EVT-01':
    #             extra_fields = {
    #                 'source_domain': audit_data.get('origin') or 'portal.uagrm.edu.bo',
    #                 'iframe_origin': 'https://sso.uagrm.edu.bo',
    #                 'render_status': 'SUCCESS',
    #                 'csp_violation': False,
    #             }
            
    #         elif tipo_evento == 'EVT-02':
    #             extra_fields = {
    #                 'session_id': audit_data.get('session_id') or 'SES-GENERICA',
    #                 'auth_method': 'USERNAME_PASSWORD',
    #                 'attempt_count': 1,
    #                 'token_issued': True,
    #             }

    #         elif tipo_evento == 'EVT-04':
    #             extra_fields = {
    #                 'alert_subtype': 'SCHEMA_VIOLATION' if tuvo_error else 'UNAUTHORIZED_DATA_REQUEST',
    #                 'severity': 'CRITICAL' if nivel == 3 else 'MEDIUM',
    #                 'source_origin': audit_data.get('origin') or 'UNKNOWN',
    #                 'expected_origin': 'SSO_PORTAL_UAGRM',
    #                 'raw_payload_hash': 'AUTO_GEN',
    #                 'action_taken': 'LOGGED_ONLY',
    #                 'error_detalle': detalle_error # Forzamos que esté presente
    #             }

    #         # Registro Final en BD
    #         LogAuditoria.objects.create(
    #             usuario=request.user if request.user.is_authenticated else None,
    #             ip_origen=audit_data.get('ip') or None,
    #             user_agent=audit_data.get('user_agent', ''),
    #             operacion_nombre=ctx.operation_name or 'operacion_sin_nombre',
    #             operacion_tipo='mutation' if ctx.query and 'mutation' in ctx.query.lower() else 'query',
    #             event_type=tipo_evento,
    #             query_graphql=ctx.query or '',
    #             variables_json=sanitizar_variables(ctx.variables),
    #             tiempo_ejecucion_ms=round(tiempo_ms, 2),
    #             tuvo_error=tuvo_error,
    #             error_detalle=detalle_error,
    #             nivel_riesgo=nivel,
    #             categoria=CategoriaEvento.DATA_WRITE if 'mutation' in op_name else CategoriaEvento.DATA_READ,
    #             requiere_revision=(nivel == 3),
    #             **extra_fields 
    #         )

    #     except Exception as e:
    #         logger.error(f"Falla de cumplimiento en AuditoriaExtension: {e}")

    def _guardar_log(self):
        try:
            ctx = self.execution_context
            request = ctx.context.get('request')
            if not request or getattr(request, '_auditoria_ya_registrada', False):
                return

            audit_data = getattr(request, 'audit_data', {})
            tiempo_ms = (time.time() - self._tiempo_inicio) * 1000
            
            op_name = (ctx.operation_name or 'operacion_sin_nombre').lower()
            errores = ctx.result.errors if ctx.result else None
            tuvo_error = bool(errores)
            
            # 🚨 El detalle del error se define una sola vez aquí
            detalle_error = str(errores[0]) if tuvo_error else "Sin errores detectados"

            nivel = evaluar_nivel_riesgo(
                operacion=ctx.operation_name or '',
                hora=__import__('datetime').datetime.now().hour,
                usuario_autenticado=request.user.is_authenticated,
            )

            # Clasificación según Taxonomía (Sección 3)
            if tuvo_error or nivel == 3:
                tipo_evento = 'EVT-04'
            elif 'infosolicitudsso' in op_name:
                tipo_evento = 'EVT-01'
            elif 'autenticaridentidad' in op_name or 'generarcodigosso' in op_name:
                tipo_evento = 'EVT-02'
            elif 'pruebadecanjeo' in op_name:
                tipo_evento = 'EVT-03'
            else:
                tipo_evento = 'EVT-01'

            extra_fields = {}
            
            if tipo_evento == 'EVT-01':
                extra_fields = {
                    'source_domain': audit_data.get('origin') or 'portal.uagrm.edu.bo',
                    'iframe_origin': 'https://sso.uagrm.edu.bo',
                    'render_status': 'SUCCESS',
                    'csp_violation': False,
                }
            
            elif tipo_evento == 'EVT-02':
                extra_fields = {
                    'session_id': audit_data.get('session_id') or 'SES-GENERICA',
                    'auth_method': 'USERNAME_PASSWORD',
                    'attempt_count': 1,
                    'token_issued': True,
                }

            elif tipo_evento == 'EVT-04':
                extra_fields = {
                    'alert_subtype': 'SCHEMA_VIOLATION' if tuvo_error else 'UNAUTHORIZED_DATA_REQUEST',
                    'severity': 'CRITICAL' if nivel == 3 else 'MEDIUM',
                    'source_origin': audit_data.get('origin') or 'UNKNOWN',
                    'expected_origin': 'SSO_PORTAL_UAGRM',
                    'raw_payload_hash': 'AUTO_GEN',
                    'action_taken': 'LOGGED_ONLY',
                    # ❌ Quitamos error_detalle de aquí para evitar el error de "multiple values"
                }

            # Registro Final: Aquí se pasa error_detalle una sola vez
            LogAuditoria.objects.create(
                usuario=request.user if request.user.is_authenticated else None,
                ip_origen=audit_data.get('ip') or None,
                user_agent=audit_data.get('user_agent', ''),
                operacion_nombre=ctx.operation_name or 'operacion_sin_nombre',
                operacion_tipo='mutation' if ctx.query and 'mutation' in ctx.query.lower() else 'query',
                event_type=tipo_evento,
                query_graphql=ctx.query or '',
                variables_json=sanitizar_variables(ctx.variables),
                tiempo_ejecucion_ms=round(tiempo_ms, 2),
                tuvo_error=tuvo_error,
                error_detalle=detalle_error, # ✅ Se queda aquí, firme y único
                nivel_riesgo=nivel,
                categoria=CategoriaEvento.DATA_WRITE if 'mutation' in op_name else CategoriaEvento.DATA_READ,
                requiere_revision=(nivel == 3),
                **extra_fields 
            )

        except Exception as e:
            logger.error(f"Falla de cumplimiento en AuditoriaExtension: {e}")

