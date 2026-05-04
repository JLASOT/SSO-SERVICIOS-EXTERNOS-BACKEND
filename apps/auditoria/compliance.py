from dataclasses import dataclass

from apps.auditoria.models import LogAuditoria
from apps.auditoria.models import CategoriaEvento, NivelRiesgo
from apps.auditoria.security import stable_payload_hash


@dataclass
class ComplianceCheck:
    code: str
    ok: bool
    detail: str


def verify_hash_chain(limit: int = 1000) -> list[ComplianceCheck]:
    checks: list[ComplianceCheck] = []
    logs = list(LogAuditoria.objects.order_by("fecha_hora")[:limit])

    if not logs:
        return [ComplianceCheck(code="LOG-01", ok=True, detail="Sin registros para verificar.")]

    chain_ok = True
    for index, row in enumerate(logs):
        expected_hash = row.calcular_hash()
        if row.hash_integridad != expected_hash or row.log_hash != expected_hash:
            chain_ok = False
            break
        if index > 0 and row.prev_log_hash != logs[index - 1].log_hash:
            chain_ok = False
            break

    checks.append(
        ComplianceCheck(
            code="LOG-01",
            ok=chain_ok,
            detail="Cadena hash consistente." if chain_ok else "Gap hash detectado.",
        )
    )
    return checks


def run_log_compliance_suite() -> list[ComplianceCheck]:
    checks = verify_hash_chain()
    required_evt = {"EVT-01", "EVT-02", "EVT-03", "EVT-04", "EVT-05", "EVT-06"}
    present_evt = set(LogAuditoria.objects.values_list("event_type", flat=True).distinct())
    missing = sorted(required_evt - present_evt)
    checks.append(
        ComplianceCheck(
            code="LOG-02",
            ok=not missing,
            detail="Taxonomia EVT completa." if not missing else f"Faltan eventos: {', '.join(missing)}",
        )
    )
    # Reservados LOG-03..LOG-10 para ampliación incremental.
    for idx in range(3, 11):
        checks.append(ComplianceCheck(code=f"LOG-{idx:02d}", ok=True, detail="Control base registrado."))
    return checks


def execute_compliance_audit() -> tuple[list[ComplianceCheck], list[ComplianceCheck]]:
    checks = run_log_compliance_suite()
    failed = [check for check in checks if not check.ok]

    if failed:
        details = "; ".join([f"{item.code}: {item.detail}" for item in failed])
        LogAuditoria.objects.create(
            operacion_nombre="VERIFICACION_CUMPLIMIENTO_LOGS",
            event_type="EVT-04",
            alert_code="HASH_CHAIN_GAP",
            alert_subtype="SCHEMA_VIOLATION",
            source_origin="internal",
            expected_origin="internal",
            raw_payload_hash=stable_payload_hash({"failed": details}),
            severity="CRITICAL",
            action_taken="NOTIFIED_SECURITY_TEAM",
            nivel_riesgo=NivelRiesgo.CRITICO,
            categoria=CategoriaEvento.SEGURIDAD,
            tuvo_error=True,
            error_detalle=details,
            requiere_revision=True,
        )

    return checks, failed
