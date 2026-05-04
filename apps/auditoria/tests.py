import uuid

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.auditoria.models import CategoriaEvento, EventoAuditoria, LogAuditoria, NivelRiesgo


class LogAuditoriaEvtValidationTests(TestCase):
    def test_evt03_requires_transfer_fields(self):
        with self.assertRaises(ValidationError):
            LogAuditoria.objects.create(
                event_type=EventoAuditoria.EVT_03_DATA_TRANSFER,
                correlation_id=uuid.uuid4(),
                operacion_nombre="TRANSFERENCIA",
                categoria=CategoriaEvento.DATA_READ,
            )

    def test_evt03_valid_when_required_fields_present(self):
        log = LogAuditoria.objects.create(
            event_type=EventoAuditoria.EVT_03_DATA_TRANSFER,
            correlation_id=uuid.uuid4(),
            operacion_nombre="TRANSFERENCIA",
            categoria=CategoriaEvento.DATA_READ,
            consent_reference="CONS-2026-0001",
            convention_clause="CLAUSULA-7A",
            variables_json={"ok": True},
        )
        self.assertTrue(bool(log.payload_hash))

    def test_evt04_requires_critical_level_and_error_detail(self):
        with self.assertRaises(ValidationError):
            LogAuditoria.objects.create(
                event_type=EventoAuditoria.EVT_04_SECURITY_ALERT,
                correlation_id=uuid.uuid4(),
                operacion_nombre="ALERTA",
                nivel_riesgo=NivelRiesgo.INFO,
                categoria=CategoriaEvento.SEGURIDAD,
                error_detalle="",
                alert_subtype="INVALID_ORIGIN",
                source_origin="http://x",
                expected_origin="http://y",
                raw_payload_hash="a" * 64,
                severity="CRITICAL",
                action_taken="ACCESS_BLOCKED",
            )

    def test_evt06_requires_access_custody_fields(self):
        with self.assertRaises(ValidationError):
            LogAuditoria.objects.create(
                event_type=EventoAuditoria.EVT_06_LOG_ACCESS,
                correlation_id=uuid.uuid4(),
                operacion_nombre="ACCESO_LOGS",
                categoria=CategoriaEvento.SEGURIDAD,
            )

        log = LogAuditoria.objects.create(
            event_type=EventoAuditoria.EVT_06_LOG_ACCESS,
            correlation_id=uuid.uuid4(),
            operacion_nombre="ACCESO_LOGS",
            categoria=CategoriaEvento.SEGURIDAD,
            accessor_id="admin-01",
            accessor_role="AUDITOR",
            access_purpose="Investigacion incidente",
            records_accessed=25,
            export_performed=False,
        )
        self.assertEqual(log.records_accessed, 25)
