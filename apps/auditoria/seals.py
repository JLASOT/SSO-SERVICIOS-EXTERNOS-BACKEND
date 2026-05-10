import uuid

import gzip
import hashlib
import hmac
import json
from datetime import date, datetime, time, timedelta
from pathlib import Path
from apps.auditoria.utils import registrar_acceso_logs

from django.conf import settings
from django.forms.models import model_to_dict
from django.utils import timezone

from django.core.serializers.json import DjangoJSONEncoder

from apps.auditoria.models import LogAuditoria


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sign_bytes(payload: bytes) -> str:
    key = getattr(settings, "AUDIT_SEAL_SECRET", settings.SECRET_KEY)
    return hmac.new(key.encode("utf-8"), payload, digestmod=hashlib.sha256).hexdigest()


def _to_export_record(log: LogAuditoria) -> dict:
    record = model_to_dict(log)
    record["id"] = str(log.id)
    record["correlation_id"] = str(log.correlation_id)
    record["fecha_hora"] = log.fecha_hora.isoformat() if log.fecha_hora else None
    return record


def generate_daily_seal(target_date: date | None = None) -> dict:
    if target_date is None:
        target_date = timezone.localdate() - timedelta(days=1)

    start_dt = timezone.make_aware(datetime.combine(target_date, time.min))
    end_dt = timezone.make_aware(datetime.combine(target_date, time.max))

    logs = list(
        LogAuditoria.objects.filter(fecha_hora__gte=start_dt, fecha_hora__lte=end_dt).order_by("fecha_hora", "id")
    )

    exports_dir = Path(settings.LOGS_DIR) / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    base_name = f"auditoria-{target_date.isoformat()}"
    jsonl_gz_path = exports_dir / f"{base_name}.jsonl.gz"
    sig_path = exports_dir / f"{base_name}.sig"
    manifest_path = exports_dir / f"{base_name}.manifest.json"

    with gzip.open(jsonl_gz_path, "wt", encoding="utf-8", newline="\n") as gz_file:
        for log in logs:
            # gz_file.write(json.dumps(_to_export_record(log), ensure_ascii=True, sort_keys=True))
            gz_file.write(json.dumps(_to_export_record(log), cls=DjangoJSONEncoder, ensure_ascii=True, sort_keys=True))
            gz_file.write("\n")

    jsonl_hash = _sha256_file(jsonl_gz_path)
    signature = _sign_bytes(jsonl_hash.encode("utf-8"))
    sig_path.write_text(signature, encoding="utf-8")

    manifest = {
        "date": target_date.isoformat(),
        "generated_at": timezone.now().isoformat(),
        "records": len(logs),
        "files": {
            "jsonl_gz": jsonl_gz_path.name,
            "jsonl_gz_sha256": jsonl_hash,
            "signature_file": sig_path.name,
            "signature_algorithm": "HMAC-SHA256",
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")

    return {
        "date": target_date.isoformat(),
        "records": len(logs),
        "jsonl_gz_path": str(jsonl_gz_path),
        "sig_path": str(sig_path),
        "manifest_path": str(manifest_path),
    }


def _chain_integrity_verified(logs: list[LogAuditoria]) -> bool:
    previous_hash = None
    for row in logs:
        expected_hash = row.calcular_hash()
        if row.log_hash != expected_hash or row.hash_integridad != expected_hash:
            return False
        if previous_hash is not None and row.prev_log_hash != previous_hash:
            return False
        previous_hash = row.log_hash
    return True


def generate_monthly_report(target_period: str | None = None) -> dict:
    if target_period:
        year, month = [int(x) for x in target_period.split("-")]
        period_date = date(year, month, 1)
    else:
        today = timezone.localdate()
        first_of_month = date(today.year, today.month, 1)
        period_date = (first_of_month - timedelta(days=1)).replace(day=1)

    period_code = period_date.strftime("%Y%m")
    period_label = period_date.strftime("%Y-%m")
    month_start = timezone.make_aware(datetime.combine(period_date, time.min))
    if period_date.month == 12:
        next_month = date(period_date.year + 1, 1, 1)
    else:
        next_month = date(period_date.year, period_date.month + 1, 1)
    month_end = timezone.make_aware(datetime.combine(next_month, time.min)) - timedelta(microseconds=1)

    logs = list(
        LogAuditoria.objects.filter(fecha_hora__gte=month_start, fecha_hora__lte=month_end).order_by("fecha_hora", "id")
    )
    events_by_type = {}
    for item in logs:
        events_by_type[item.event_type] = events_by_type.get(item.event_type, 0) + 1

    exports_dir = Path(settings.LOGS_DIR) / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    base_name = f"logs_{period_code}_entidadexterna"
    jsonl_gz_path = exports_dir / f"{base_name}.jsonl.gz"
    sig_path = exports_dir / f"{base_name}.sig"
    manifest_path = exports_dir / f"logs_{period_code}_manifest.json"

    with gzip.open(jsonl_gz_path, "wt", encoding="utf-8", newline="\n") as gz_file:
        for log in logs:
            # gz_file.write(json.dumps(_to_export_record(log), ensure_ascii=True, sort_keys=True))
            gz_file.write(json.dumps(_to_export_record(log), cls=DjangoJSONEncoder, ensure_ascii=True, sort_keys=True))
            gz_file.write("\n")

    file_hash = _sha256_file(jsonl_gz_path)
    signature = _sign_bytes(file_hash.encode("utf-8"))
    sig_path.write_text(signature, encoding="utf-8")

    manifest = {
        "period": period_label,
        "generated_at_utc": timezone.now().isoformat(),
        "total_events": len(logs),
        "events_by_type": events_by_type,
        "chain_integrity_verified": _chain_integrity_verified(logs),
        "file_hash_sha256": file_hash,
        "digital_signature": signature,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")

    registrar_acceso_logs(
        correlation_id=uuid.uuid4(),
        accessor_id="SISTEMA_AUTOMATICO_CELERY", # Quién lo hizo
        accessor_role="SYSTEM_TASK",             # Qué rol tiene
        access_purpose="Generación automática de reporte mensual (Cumplimiento Institucional)", 
        records_accessed=len(logs),              # Cuántos logs extrajo
        export_format="JSONL.GZ"                 # En qué formato se los llevó
    )
    return {
        "period": period_label,
        "total_events": len(logs),
        "jsonl_gz_path": str(jsonl_gz_path),
        "sig_path": str(sig_path),
        "manifest_path": str(manifest_path),
    }
