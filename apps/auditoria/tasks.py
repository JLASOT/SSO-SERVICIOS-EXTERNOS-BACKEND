from celery import shared_task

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
