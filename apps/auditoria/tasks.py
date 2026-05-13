from celery import shared_task
from django.db import transaction
from apps.auditoria.models import LogAuditoria
from apps.auditoria.compliance import execute_compliance_audit
from apps.auditoria.seals import generate_daily_seal, generate_monthly_report


@shared_task(name="auditoria.verificar_cumplimiento_logs_diario")
def verificar_cumplimiento_logs_diario():
    checks, failed = execute_compliance_audit()
    return {
        "total_checks": len(checks),
        "failed_checks": [item.code for item in failed],
    }


@shared_task(name="auditoria.generar_sello_logs_diario")
def generar_sello_logs_diario():
    return generate_daily_seal()


@shared_task(name="auditoria.generar_reporte_logs_mensual")
def generar_reporte_logs_mensual():
    return generate_monthly_report()

@shared_task(name="auditoria.guardar_log_asincrono", bind=True, max_retries=3)
def tarea_guardar_log_auditoria(self, datos_log: dict):
    """
    Worker asíncrono. Saca el JSON de RabbitMQ y lo guarda en PostgreSQL.
    Si hay un bloqueo temporal en la BD, reintenta hasta 3 veces.
    """
    try:
        with transaction.atomic():
            LogAuditoria.objects.create(**datos_log)
    except Exception as exc:
        import logging
        logger = logging.getLogger('auditoria')
        logger.error(f"Error asíncrono guardando auditoría. Reintentando... {str(exc)}")
        # Reintenta en 5 segundos si falla
        raise self.retry(exc=exc, countdown=5)