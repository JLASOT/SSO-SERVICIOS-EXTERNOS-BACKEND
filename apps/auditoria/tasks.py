from celery import shared_task
from django.db import transaction
from celery.exceptions import Reject, MaxRetriesExceededError
import logging
from django.utils import timezone
# imports de apps
from apps.auditoria.models import LogAuditoria
from apps.auditoria.compliance import execute_compliance_audit
from apps.auditoria.seals import generate_daily_seal, generate_monthly_report
from apps.integraciones.repository.cliente_repository import ClienteRepository
from apps.integraciones.models.codigos_autorizacion import CodigoAutorizacion
from django.db.utils import IntegrityError, DataError
from django.core.exceptions import ValidationError

logger = logging.getLogger('auditoria')


# FUNCIÓN AUXILIAR: EL ENRUTADOR MANUAL

def enviar_a_dlq_manual(task_instance, exchange_name, routing_key, payload, error_msg):
    """
    Publica un mensaje directamente en un Exchange específico de RabbitMQ,
    añadiendo cabeceras de trazabilidad para la auditoría y el Redrive.
    """
    with task_instance.app.producer_or_acquire(None) as producer:
        producer.publish(
            payload,
            exchange=exchange_name,
            routing_key=routing_key,
            serializer='json',
            headers={
                'x-original-task': task_instance.name,
                'x-original-id': task_instance.request.id,
                'x-error-reason': str(error_msg),
                'x-redrive-count': 0 
            }
        )


# TAREAS DE AUDITORÍA BÁSICAS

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


@shared_task(name="auditoria.guardar_log_asincrono", bind=True, max_retries=3, acks_late=True, reject_on_worker_lost=True)
def tarea_guardar_log_auditoria(self, datos_log: dict):
    try:
        with transaction.atomic():
            LogAuditoria.objects.create(**datos_log)
            
  
    # ERRORES PERMANENTES (Datos malformados, esquema inválido)
  
    except (ValueError, TypeError, KeyError, IntegrityError, DataError, ValidationError) as exc:
        logger.error(f"Fallo PERMANENTE guardando log de auditoría. A Cuarentena. Motivo: {str(exc)}")
        enviar_a_dlq_manual(self, 'dlq_permanent_exchange', 'permanent_error', datos_log, str(exc))
        raise Reject(reason=str(exc), requeue=False)

  
    # ERRORES TRANSITORIOS (Caída de red, base de datos bloqueada)

    except Exception as exc:
        try:
            logger.warning(f"Error TRANSITORIO guardando auditoría. Reintentando... Motivo: {str(exc)}")
            raise self.retry(exc=exc, countdown=5)
        except MaxRetriesExceededError:
            logger.critical("Fallo definitivo guardando log tras reintentos. A Sala de Espera (Transitoria).")
            enviar_a_dlq_manual(self, 'dlq_transient_exchange', 'transient_error', datos_log, str(exc))
            raise Reject(reason="Max retries exceeded", requeue=False)


@shared_task(
    name="sso.procesar_actualizacion_asincrona",
    bind=True,
    max_retries=3,              
    acks_late=True,              
    reject_on_worker_lost=True,  
)
def tarea_procesar_actualizacion_sso(self, payload: dict):
    COUNTDOWN = 5
    ticket_str = payload.get("ticket")
    cliente_id = payload.get("cliente_id")
    identificador_usuario = payload.get("identificador_usuario")
    bloquear_fraude = payload.get("bloquear", False)

    # FILTRO DE ERRORES PERMANENTES (Payload Malformado)
    if not ticket_str:
        error_msg = "El payload no contiene un 'ticket' válido."
        logger.error(f"Fallo PERMANENTE en SSO: {error_msg}")
        enviar_a_dlq_manual(self, 'dlq_permanent_exchange', 'permanent_error', payload, error_msg)
        raise Reject(reason=error_msg, requeue=False)

    try:
        # from apps.sso.repository.cliente_repository import ClienteRepository
        repo = ClienteRepository()

        with transaction.atomic():
            auth_obj = repo.obtener_codigo_valido(ticket_str)
            
            # IDEMPOTENCIA
            # Si obtener_codigo_valido retorna None, asumimos que el ticket ya se usó o no existe.
            if not auth_obj:
                logger.info(f"Ticket {ticket_str} ya procesado o inexistente. Ignorando evento.")
                return "Ignorado (Idempotencia)"

            if bloquear_fraude:
                auth_obj.activo = False
            else:
                auth_obj.usos_actuales += 1
                if auth_obj.usos_actuales >= auth_obj.usos_permitidos:
                    auth_obj.activo = False
            auth_obj.save()

        if cliente_id and identificador_usuario and not bloquear_fraude:
            cliente = repo.obtener_por_id(cliente_id)
            if cliente:
                repo.registrar_vinculo_usuario(cliente, identificador_usuario)
                
        return "SSO Procesado Exitosamente"

    #  CLASIFICACIÓN DE ERRORES PERMANENTES (Código roto o lógica)
    # except (ValueError, TypeError, KeyError, ImportError) as exc:
    except (ValueError, TypeError, KeyError, ImportError, IntegrityError, DataError, ValidationError) as exc:
        logger.error(f"FALLO PERMANENTE en SSO. A Cuarentena. Error: {str(exc)}")
        enviar_a_dlq_manual(self, 'dlq_permanent_exchange', 'permanent_error', payload, str(exc))
        raise Reject(reason=str(exc), requeue=False)

    # CLASIFICACIÓN DE ERRORES TRANSITORIOS (Base de datos, red, locks)
    except Exception as exc:
        try:
            logger.warning(f"Error TRANSITORIO en SSO. Reintentando... Error: {str(exc)}")
            # Delegate el reintento a Celery
            raise self.retry(exc=exc, countdown=COUNTDOWN)
        except MaxRetriesExceededError:
            logger.critical(f"FALLO DEFINITIVO SSO tras {self.max_retries} reintentos. A Sala de Espera (Transitoria).")
            enviar_a_dlq_manual(self, 'dlq_transient_exchange', 'transient_error', payload, str(exc))
            raise Reject(reason="Max retries exceeded", requeue=False)
        

        
@shared_task(name="sso.limpiar_tickets_zombis")
def limpiar_tickets_zombis():
    """
    Tarea programada (Cron Job).
    Busca en PostgreSQL los códigos de autorización que ya superaron 
    su fecha de expiración pero que por algún motivo siguen como activo=True.
    """
    ahora = timezone.now()
    
    # Buscamos los que están vivos pero su fecha de expiración ya pasó
    tickets_zombis = CodigoAutorizacion.objects.filter(
        activo=True, 
        expira_en__lt=ahora
    )
    
    # Ejecutamos un UPDATE masivo directo en base de datos (muy eficiente)
    cantidad_quemados = tickets_zombis.update(activo=False)
    
    if cantidad_quemados > 0:
        logger.info(f"🧹 Limpieza automática SSO: Se quemaron {cantidad_quemados} códigos de autorización expirados.")
    
    return f"Limpieza finalizada. {cantidad_quemados} afectados."