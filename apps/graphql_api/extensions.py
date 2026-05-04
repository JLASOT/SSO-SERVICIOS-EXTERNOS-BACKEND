# graphql_api/extensions.py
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

    def _guardar_log(self):
        try:
            ctx = self.execution_context
            request = ctx.context.get('request')

            if not request:
                return

            audit_data = getattr(request, 'audit_data', {})
            tiempo_ms = (time.time() - self._tiempo_inicio) * 1000

            # Determinar si hubo errores
            errores = ctx.result.errors if ctx.result else None
            tuvo_error = bool(errores)
            detalle_error = str(errores[0]) if errores else ''

            # Detectar tipo de operación
            operacion_tipo = 'query'
            if ctx.query and 'mutation' in ctx.query.lower():
                operacion_tipo = 'mutation'

            # Evaluar riesgo
            hora_actual = __import__('datetime').datetime.now().hour
            nivel = evaluar_nivel_riesgo(
                operacion=ctx.operation_name or '',
                hora=hora_actual,
                usuario_autenticado=request.user.is_authenticated,
            )

            # Determinar categoría
            categoria = (
                CategoriaEvento.DATA_WRITE
                if operacion_tipo == 'mutation'
                else CategoriaEvento.DATA_READ
            )

            # Crear el log
            LogAuditoria.objects.create(
                usuario=request.user if request.user.is_authenticated else None,
                ip_origen=audit_data.get('ip') or None,
                user_agent=audit_data.get('user_agent', ''),
                session_id=audit_data.get('session_id', ''),
                url_referencia=audit_data.get('referer', ''),
                origin_header=audit_data.get('origin', ''),
                iframe_autorizado=audit_data.get('iframe_autorizado', False),
                operacion_nombre=ctx.operation_name or 'operacion_sin_nombre',
                operacion_tipo=operacion_tipo,
                query_graphql=ctx.query or '',
                variables_json=sanitizar_variables(ctx.variables),
                tiempo_ejecucion_ms=round(tiempo_ms, 2),
                tuvo_error=tuvo_error,
                error_detalle=detalle_error,
                nivel_riesgo=nivel,
                categoria=categoria,
                requiere_revision=(nivel == 3),  # Crítico siempre requiere revisión
            )

            if nivel == 3:
                logger.critical(
                    f"[CRÍTICO] Operación de alto riesgo: {ctx.operation_name} "
                    f"| Usuario: {request.user} | IP: {audit_data.get('ip')}"
                )

        except Exception as e:
            # El log nunca debe romper la aplicación
            logger.error(f"Error al guardar log de auditoría: {e}")