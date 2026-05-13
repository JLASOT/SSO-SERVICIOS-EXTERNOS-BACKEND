# import hashlib
# import uuid

# from django.contrib.auth import get_user_model
# from django.core.exceptions import ValidationError
# from django.db import models

# from apps.auditoria.security import stable_payload_hash

# Usuario = get_user_model()


# class NivelRiesgo(models.IntegerChoices):
#     INFO = 1, "Informativo"
#     ADVERTENCIA = 2, "Advertencia"
#     CRITICO = 3, "Critico"


# class CategoriaEvento(models.TextChoices):
#     AUTH = "AUTH", "Autenticacion"
#     DATA_READ = "DATA_READ", "Lectura de Datos"
#     DATA_WRITE = "DATA_WRITE", "Escritura de Datos"
#     SEGURIDAD = "SECURITY", "Evento de Seguridad"
#     IFRAME = "IFRAME", "Evento de IFRAME"


# class EventoAuditoria(models.TextChoices):
#     EVT_01_IFRAME_LOAD = "EVT-01", "IFRAME_LOAD"
#     EVT_02_LOGIN_SUCCESS = "EVT-02", "LOGIN_SUCCESS"
#     EVT_03_DATA_TRANSFER = "EVT-03", "DATA_TRANSFER"
#     EVT_04_SECURITY_ALERT = "EVT-04", "SECURITY_ALERT"
#     EVT_05_SESSION_END = "EVT-05", "SESSION_END"
#     EVT_06_LOG_ACCESS = "EVT-06", "LOG_ACCESS"


# class LogAuditoria(models.Model):
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     fecha_hora = models.DateTimeField(auto_now_add=True, db_index=True)
#     usuario = models.ForeignKey(
#         Usuario,
#         null=True,
#         blank=True,
#         on_delete=models.SET_NULL,
#         related_name="logs_auditoria",
#     )
#     usuario_nombre = models.CharField(max_length=150, blank=True)
#     ip_origen = models.GenericIPAddressField(null=True, blank=True)
#     client_ip_anonymized = models.BooleanField(default=False)
#     client_ip_note = models.CharField(max_length=16, blank=True)
#     user_agent = models.TextField(blank=True)
#     session_id = models.CharField(max_length=255, blank=True)
#     correlation_id = models.UUIDField(default=uuid.uuid4, db_index=True, editable=False)
#     url_referencia = models.TextField(blank=True)
#     origin_header = models.TextField(blank=True)
#     iframe_autorizado = models.BooleanField(default=False)
#     operacion_nombre = models.CharField(max_length=255, blank=True)
#     operacion_tipo = models.CharField(
#         max_length=20,
#         choices=[("query", "Query"), ("mutation", "Mutation"), ("subscription", "Subscription")],
#         blank=True,
#     )
#     query_graphql = models.TextField(blank=True)
#     variables_json = models.JSONField(null=True, blank=True)
#     estado_http = models.IntegerField(null=True, blank=True)
#     tiempo_ejecucion_ms = models.FloatField(null=True, blank=True)
#     tuvo_error = models.BooleanField(default=False)
#     error_detalle = models.TextField(blank=True)
#     nivel_riesgo = models.IntegerField(choices=NivelRiesgo.choices, default=NivelRiesgo.INFO)
#     categoria = models.CharField(max_length=20, choices=CategoriaEvento.choices, default=CategoriaEvento.DATA_READ)
#     requiere_revision = models.BooleanField(default=False)
#     event_type = models.CharField(max_length=8, choices=EventoAuditoria.choices, default=EventoAuditoria.EVT_04_SECURITY_ALERT)
#     prev_log_hash = models.CharField(max_length=64, blank=True)
#     log_hash = models.CharField(max_length=64, blank=True)
#     hash_integridad = models.CharField(max_length=64, blank=True)
#     payload_hash = models.CharField(max_length=64, blank=True)
#     consent_reference = models.CharField(max_length=128, blank=True)
#     convention_clause = models.CharField(max_length=128, blank=True)
#     accessor_id = models.CharField(max_length=128, blank=True)
#     accessor_role = models.CharField(max_length=64, blank=True)
#     access_purpose = models.CharField(max_length=255, blank=True)
#     records_accessed = models.IntegerField(null=True, blank=True)
#     access_filters = models.JSONField(null=True, blank=True)
#     export_format = models.CharField(max_length=32, blank=True)
#     alert_code = models.CharField(max_length=64, blank=True)
#     event_id = models.UUIDField(default=uuid.uuid4, db_index=True, editable=False)
#     timestamp_utc = models.DateTimeField(null=True, blank=True)
#     source_domain = models.CharField(max_length=255, blank=True)
#     iframe_origin = models.CharField(max_length=255, blank=True)
#     render_status = models.CharField(max_length=32, blank=True)
#     csp_violation = models.BooleanField(null=True, blank=True)
#     sandbox_attributes = models.JSONField(null=True, blank=True)
#     student_id_hash = models.CharField(max_length=64, blank=True)
#     auth_method = models.CharField(max_length=64, blank=True)
#     failure_reason = models.CharField(max_length=64, blank=True)
#     attempt_count = models.IntegerField(null=True, blank=True)
#     token_issued = models.BooleanField(null=True, blank=True)
#     token_expiry_utc = models.DateTimeField(null=True, blank=True)
#     mfa_used = models.BooleanField(null=True, blank=True)
#     risk_score = models.FloatField(null=True, blank=True)
#     data_categories = models.JSONField(null=True, blank=True)
#     payload_size_bytes = models.IntegerField(null=True, blank=True)
#     destination_endpoint = models.CharField(max_length=512, blank=True)
#     http_status_code = models.IntegerField(null=True, blank=True)
#     transfer_duration_ms = models.IntegerField(null=True, blank=True)
#     alert_subtype = models.CharField(max_length=64, blank=True)
#     source_origin = models.CharField(max_length=255, blank=True)
#     expected_origin = models.CharField(max_length=255, blank=True)
#     raw_payload_hash = models.CharField(max_length=64, blank=True)
#     severity = models.CharField(max_length=16, blank=True)
#     action_taken = models.CharField(max_length=64, blank=True)
#     notified_at_utc = models.DateTimeField(null=True, blank=True)
#     session_duration_seconds = models.IntegerField(null=True, blank=True)
#     close_reason = models.CharField(max_length=64, blank=True)
#     token_revoked = models.BooleanField(null=True, blank=True)
#     export_performed = models.BooleanField(null=True, blank=True)

#     class Meta:
#         db_table = "logs_auditoria_sistema"
#         ordering = ["-fecha_hora"]

#     def calcular_hash(self) -> str:
#         contenido = (
#             f"{self.id}{self.fecha_hora}{self.usuario_id}{self.ip_origen}"
#             f"{self.operacion_nombre}{self.query_graphql}{self.correlation_id}"
#             f"{self.event_type}{self.prev_log_hash}{self.payload_hash}"
#         )
#         return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

#     def clean(self):
#         missing_fields = []

#         if not self.correlation_id:
#             missing_fields.append("correlation_id")

#         if self.event_type == EventoAuditoria.EVT_01_IFRAME_LOAD:
#             if not self.source_domain:
#                 missing_fields.append("source_domain")
#             if not self.iframe_origin:
#                 missing_fields.append("iframe_origin")
#             if not self.render_status:
#                 missing_fields.append("render_status")
#             if self.csp_violation is None:
#                 missing_fields.append("csp_violation")

#         elif self.event_type == EventoAuditoria.EVT_02_LOGIN_SUCCESS:
#             if not self.session_id:
#                 missing_fields.append("session_id")
#             if not self.auth_method:
#                 missing_fields.append("auth_method")
#             if self.attempt_count is None:
#                 missing_fields.append("attempt_count")
#             if self.token_issued is None:
#                 missing_fields.append("token_issued")

#         elif self.event_type == EventoAuditoria.EVT_03_DATA_TRANSFER:
#             if not self.payload_hash:
#                 missing_fields.append("payload_hash")
#             if not self.consent_reference:
#                 missing_fields.append("consent_reference")
#             if not self.convention_clause:
#                 missing_fields.append("convention_clause")
#             if not self.student_id_hash:
#                 missing_fields.append("student_id_hash")
#             if not self.data_categories:
#                 missing_fields.append("data_categories")
#             if self.payload_size_bytes is None:
#                 missing_fields.append("payload_size_bytes")
#             if not self.destination_endpoint:
#                 missing_fields.append("destination_endpoint")
#             if self.http_status_code is None:
#                 missing_fields.append("http_status_code")

#         elif self.event_type == EventoAuditoria.EVT_04_SECURITY_ALERT:
#             if self.nivel_riesgo != NivelRiesgo.CRITICO:
#                 raise ValidationError({"nivel_riesgo": "EVT-04 requiere nivel CRITICO."})
#             if not self.error_detalle:
#                 missing_fields.append("error_detalle")
#             if not self.alert_subtype:
#                 missing_fields.append("alert_subtype")
#             if not self.source_origin:
#                 missing_fields.append("source_origin")
#             if not self.expected_origin:
#                 missing_fields.append("expected_origin")
#             if not self.raw_payload_hash:
#                 missing_fields.append("raw_payload_hash")
#             if not self.severity:
#                 missing_fields.append("severity")
#             if not self.action_taken:
#                 missing_fields.append("action_taken")

#         elif self.event_type == EventoAuditoria.EVT_05_SESSION_END:
#             if not self.session_id:
#                 missing_fields.append("session_id")
#             if self.session_duration_seconds is None:
#                 missing_fields.append("session_duration_seconds")
#             if not self.close_reason:
#                 missing_fields.append("close_reason")
#             if self.token_revoked is None:
#                 missing_fields.append("token_revoked")

#         elif self.event_type == EventoAuditoria.EVT_06_LOG_ACCESS:
#             if not self.accessor_id:
#                 missing_fields.append("accessor_id")
#             if not self.access_purpose:
#                 missing_fields.append("access_purpose")
#             if self.records_accessed is None:
#                 missing_fields.append("records_accessed")
#             if self.export_performed is None:
#                 missing_fields.append("export_performed")

#         if missing_fields:
#             raise ValidationError({"event_type": f"Campos obligatorios faltantes para {self.event_type}: {', '.join(missing_fields)}"})

#     def save(self, *args, **kwargs):
#         if self.usuario and not self.usuario_nombre:
#             self.usuario_nombre = self.usuario.get_full_name() or self.usuario.username

#         if not self.payload_hash:
#             payload = {
#                 "operacion_nombre": self.operacion_nombre,
#                 "operacion_tipo": self.operacion_tipo,
#                 "variables_json": self.variables_json,
#                 "query_graphql": self.query_graphql,
#                 "estado_http": self.estado_http,
#                 "tuvo_error": self.tuvo_error,
#             }
#             self.payload_hash = stable_payload_hash(payload)

#         if not self.prev_log_hash:
#             last_entry = LogAuditoria.objects.order_by("-fecha_hora").only("log_hash").first()
#             self.prev_log_hash = (last_entry.log_hash if last_entry else "") or ("0" * 64)

#         if not self.hash_integridad:
#             self.hash_integridad = self.calcular_hash()

#         if not self.log_hash:
#             self.log_hash = self.hash_integridad
#         if not self.timestamp_utc:
#             from django.utils import timezone
#             self.timestamp_utc = timezone.now()
#         if self.ip_origen:
#             self.client_ip_anonymized = True
#             if not self.client_ip_note:
#                 self.client_ip_note = "/anon"

#         self.full_clean()
#         super().save(*args, **kwargs)

#     def __str__(self):
#         return f"[{self.get_nivel_riesgo_display()}] {self.operacion_nombre} - {self.fecha_hora}"
import hashlib
import uuid

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models

from apps.auditoria.security import stable_payload_hash

Usuario = get_user_model()


class NivelRiesgo(models.IntegerChoices):
    INFO = 1, "Informativo"
    ADVERTENCIA = 2, "Advertencia"
    CRITICO = 3, "Critico"


class CategoriaEvento(models.TextChoices):
    AUTH = "AUTH", "Autenticacion"
    DATA_READ = "DATA_READ", "Lectura de Datos"
    DATA_WRITE = "DATA_WRITE", "Escritura de Datos"
    SEGURIDAD = "SECURITY", "Evento de Seguridad"
    IFRAME = "IFRAME", "Evento de IFRAME"


class EventoAuditoria(models.TextChoices):
    EVT_01_IFRAME_LOAD = "EVT-01", "IFRAME_LOAD"
    EVT_02_LOGIN_SUCCESS = "EVT-02", "LOGIN_SUCCESS"
    EVT_03_DATA_TRANSFER = "EVT-03", "DATA_TRANSFER"
    EVT_04_SECURITY_ALERT = "EVT-04", "SECURITY_ALERT"
    EVT_05_SESSION_END = "EVT-05", "SESSION_END"
    EVT_06_LOG_ACCESS = "EVT-06", "LOG_ACCESS"

class MotivoFalloAuth(models.TextChoices):
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS", "Credenciales Inválidas"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED", "Cuenta Bloqueada"
    TOKEN_EXPIRED = "TOKEN_EXPIRED", "Token Expirado"
    ACCOUNT_ALREADY_LINKED = "ACCOUNT_ALREADY_LINKED", "Cuenta ya vinculada a otro usuario"
    UNKNOWN = "UNKNOWN", "Desconocido"

class MotivoCierreSesion(models.TextChoices):
    USER_LOGOUT = "USER_LOGOUT", "Cierre por el usuario"
    SESSION_TIMEOUT = "SESSION_TIMEOUT", "Expiración de tiempo"
    FORCED_TERMINATION = "FORCED_TERMINATION", "Cierre forzado"
    ERROR = "ERROR", "Error de sistema"

class SeveridadAlerta(models.TextChoices):
    LOW = "LOW", "Baja"
    MEDIUM = "MEDIUM", "Media"
    HIGH = "HIGH", "Alta"
    CRITICAL = "CRITICAL", "Crítica"

class AccionTomadaAlerta(models.TextChoices):
    LOGGED_ONLY = "LOGGED_ONLY", "Solo registrado"
    MESSAGE_DISCARDED = "MESSAGE_DISCARDED", "Mensaje descartado"
    SESSION_TERMINATED = "SESSION_TERMINATED", "Sesión terminada"
    ACCESS_BLOCKED = "ACCESS_BLOCKED", "Acceso bloqueado"
    NOTIFIED_SECURITY_TEAM = "NOTIFIED_SECURITY_TEAM", "Equipo de seguridad notificado"

class RenderStatusIframe(models.TextChoices):
    SUCCESS = "SUCCESS", "Éxito"
    BLOCKED = "BLOCKED", "Bloqueado"
    ERROR = "ERROR", "Error"

class MetodoAutenticacion(models.TextChoices):
    USERNAME_PASSWORD = "USERNAME_PASSWORD", "Usuario y Contraseña"
    SSO_TOKEN = "SSO_TOKEN", "Token SSO"

class SubtipoAlerta(models.TextChoices):
    INVALID_ORIGIN = "INVALID_ORIGIN", "Origen Inválido"
    MALFORMED_PAYLOAD = "MALFORMED_PAYLOAD", "Payload Malformado"
    INJECTION_ATTEMPT = "INJECTION_ATTEMPT", "Intento de Inyección"
    REPLAY_ATTACK = "REPLAY_ATTACK", "Ataque de Replay"
    SCHEMA_VIOLATION = "SCHEMA_VIOLATION", "Violación de Esquema"
    UNAUTHORIZED_DATA_REQUEST = "UNAUTHORIZED_DATA_REQUEST", "Petición No Autorizada"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED", "Límite de Peticiones Excedido"
    RESOURCE_DUPLICATION_ATTEMPT = "RESOURCE_DUPLICATION_ATTEMPT", "Intento de Duplicación"

class LogAuditoria(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fecha_hora = models.DateTimeField(auto_now_add=True, db_index=True)
    usuario = models.ForeignKey(
        Usuario,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="logs_auditoria",
    )
    usuario_nombre = models.CharField(max_length=150, blank=True)
    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    client_ip_anonymized = models.BooleanField(default=False)
    client_ip_note = models.CharField(max_length=16, blank=True)
    user_agent = models.TextField(blank=True)
    session_id = models.CharField(max_length=255, blank=True)
    correlation_id = models.UUIDField(default=uuid.uuid4, db_index=True, editable=False)
    url_referencia = models.TextField(blank=True)
    origin_header = models.TextField(blank=True)
    iframe_autorizado = models.BooleanField(default=False)
    operacion_nombre = models.CharField(max_length=255, blank=True)
    operacion_tipo = models.CharField(
        max_length=20,
        choices=[("query", "Query"), ("mutation", "Mutation"), ("subscription", "Subscription")],
        blank=True,
    )
    query_graphql = models.TextField(blank=True)
    variables_json = models.JSONField(null=True, blank=True)
    estado_http = models.IntegerField(null=True, blank=True)
    tiempo_ejecucion_ms = models.FloatField(null=True, blank=True)
    tuvo_error = models.BooleanField(default=False)
    error_detalle = models.TextField(blank=True)
    nivel_riesgo = models.IntegerField(choices=NivelRiesgo.choices, default=NivelRiesgo.INFO)
    categoria = models.CharField(max_length=20, choices=CategoriaEvento.choices, default=CategoriaEvento.DATA_READ)
    requiere_revision = models.BooleanField(default=False)
    event_type = models.CharField(max_length=8, choices=EventoAuditoria.choices, default=EventoAuditoria.EVT_04_SECURITY_ALERT)
    prev_log_hash = models.CharField(max_length=64, blank=True)
    log_hash = models.CharField(max_length=64, blank=True)
    hash_integridad = models.CharField(max_length=64, blank=True)
    payload_hash = models.CharField(max_length=64, blank=True)
    consent_reference = models.CharField(max_length=128, blank=True)
    convention_clause = models.CharField(max_length=128, blank=True)
    accessor_id = models.CharField(max_length=128, blank=True)
    accessor_role = models.CharField(max_length=64, blank=True)
    access_purpose = models.CharField(max_length=255, blank=True)
    records_accessed = models.IntegerField(null=True, blank=True)
    access_filters = models.JSONField(null=True, blank=True)
    export_format = models.CharField(max_length=32, blank=True)
    alert_code = models.CharField(max_length=64, blank=True)
    event_id = models.UUIDField(default=uuid.uuid4, db_index=True, editable=False)
    timestamp_utc = models.DateTimeField(null=True, blank=True)
    source_domain = models.CharField(max_length=255, blank=True)
    iframe_origin = models.CharField(max_length=255, blank=True)
    render_status = models.CharField(max_length=32, blank=True)
    csp_violation = models.BooleanField(null=True, blank=True)
    sandbox_attributes = models.JSONField(null=True, blank=True)
    user_id_hash = models.CharField(max_length=64, blank=True) # 🚨 CAMBIO AQUÍ
    auth_method = models.CharField(max_length=64, blank=True)
    failure_reason = models.CharField(max_length=64, blank=True)
    attempt_count = models.IntegerField(null=True, blank=True)
    token_issued = models.BooleanField(null=True, blank=True)
    token_expiry_utc = models.DateTimeField(null=True, blank=True)
    mfa_used = models.BooleanField(null=True, blank=True)
    risk_score = models.FloatField(null=True, blank=True)
    data_categories = models.JSONField(null=True, blank=True)
    payload_size_bytes = models.IntegerField(null=True, blank=True)
    destination_endpoint = models.CharField(max_length=512, blank=True)
    http_status_code = models.IntegerField(null=True, blank=True)
    transfer_duration_ms = models.IntegerField(null=True, blank=True)
    alert_subtype = models.CharField(max_length=64, blank=True)
    source_origin = models.CharField(max_length=255, blank=True)
    expected_origin = models.CharField(max_length=255, blank=True)
    raw_payload_hash = models.CharField(max_length=64, blank=True)
    severity = models.CharField(max_length=16, blank=True)
    action_taken = models.CharField(max_length=64, blank=True)
    notified_at_utc = models.DateTimeField(null=True, blank=True)
    session_duration_seconds = models.IntegerField(null=True, blank=True)
    close_reason = models.CharField(max_length=64, blank=True)
    token_revoked = models.BooleanField(null=True, blank=True)
    export_performed = models.BooleanField(null=True, blank=True)

    class Meta:
        db_table = "logs_auditoria_sistema"
        ordering = ["-fecha_hora"]

    def calcular_hash(self) -> str:
        contenido = (
            f"{self.id}{self.fecha_hora}{self.usuario_id}{self.ip_origen}"
            f"{self.operacion_nombre}{self.query_graphql}{self.correlation_id}"
            f"{self.event_type}{self.prev_log_hash}{self.payload_hash}"
        )
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

    def clean(self):
        missing_fields = []

        if not self.correlation_id:
            missing_fields.append("correlation_id")

        if self.event_type == EventoAuditoria.EVT_01_IFRAME_LOAD:
            if not self.source_domain:
                missing_fields.append("source_domain")
            if not self.iframe_origin:
                missing_fields.append("iframe_origin")
            if not self.render_status:
                missing_fields.append("render_status")
            if self.csp_violation is None:
                missing_fields.append("csp_violation")

        elif self.event_type == EventoAuditoria.EVT_02_LOGIN_SUCCESS:
            if not self.session_id:
                missing_fields.append("session_id")
            if not self.auth_method:
                missing_fields.append("auth_method")
            if self.attempt_count is None:
                missing_fields.append("attempt_count")
            if self.token_issued is None:
                missing_fields.append("token_issued")

        elif self.event_type == EventoAuditoria.EVT_03_DATA_TRANSFER:
            if not self.payload_hash:
                missing_fields.append("payload_hash")
            if not self.consent_reference:
                missing_fields.append("consent_reference")
            if not self.convention_clause:
                missing_fields.append("convention_clause")
            if not self.user_id_hash: # 🚨 CAMBIO AQUÍ
                missing_fields.append("user_id_hash")
            if not self.data_categories:
                missing_fields.append("data_categories")
            if self.payload_size_bytes is None:
                missing_fields.append("payload_size_bytes")
            if not self.destination_endpoint:
                missing_fields.append("destination_endpoint")
            if self.http_status_code is None:
                missing_fields.append("http_status_code")

        elif self.event_type == EventoAuditoria.EVT_04_SECURITY_ALERT:
            if self.nivel_riesgo != NivelRiesgo.CRITICO:
                raise ValidationError({"nivel_riesgo": "EVT-04 requiere nivel CRITICO."})
            if not self.error_detalle:
                missing_fields.append("error_detalle")
            if not self.alert_subtype:
                missing_fields.append("alert_subtype")
            if not self.source_origin:
                missing_fields.append("source_origin")
            if not self.expected_origin:
                missing_fields.append("expected_origin")
            if not self.raw_payload_hash:
                missing_fields.append("raw_payload_hash")
            if not self.severity:
                missing_fields.append("severity")
            if not self.action_taken:
                missing_fields.append("action_taken")

        elif self.event_type == EventoAuditoria.EVT_05_SESSION_END:
            if not self.session_id:
                missing_fields.append("session_id")
            if self.session_duration_seconds is None:
                missing_fields.append("session_duration_seconds")
            if not self.close_reason:
                missing_fields.append("close_reason")
            if self.token_revoked is None:
                missing_fields.append("token_revoked")

        elif self.event_type == EventoAuditoria.EVT_06_LOG_ACCESS:
            if not self.accessor_id:
                missing_fields.append("accessor_id")
            if not self.access_purpose:
                missing_fields.append("access_purpose")
            if self.records_accessed is None:
                missing_fields.append("records_accessed")
            if self.export_performed is None:
                missing_fields.append("export_performed")

        if missing_fields:
            raise ValidationError({"event_type": f"Campos obligatorios faltantes para {self.event_type}: {', '.join(missing_fields)}"})

    def save(self, *args, **kwargs):
        if self.usuario and not self.usuario_nombre:
            self.usuario_nombre = self.usuario.get_full_name() or self.usuario.username

        if not self.payload_hash:
            payload = {
                "operacion_nombre": self.operacion_nombre,
                "operacion_tipo": self.operacion_tipo,
                "variables_json": self.variables_json,
                "query_graphql": self.query_graphql,
                "estado_http": self.estado_http,
                "tuvo_error": self.tuvo_error,
            }
            self.payload_hash = stable_payload_hash(payload)

        if not self.prev_log_hash:
            last_entry = LogAuditoria.objects.order_by("-fecha_hora").only("log_hash").first()
            self.prev_log_hash = (last_entry.log_hash if last_entry else "") or ("0" * 64)

        if not self.hash_integridad:
            self.hash_integridad = self.calcular_hash()

        if not self.log_hash:
            self.log_hash = self.hash_integridad
        if not self.timestamp_utc:
            from django.utils import timezone
            self.timestamp_utc = timezone.now()
        if self.ip_origen:
            self.client_ip_anonymized = True
            if not self.client_ip_note:
                self.client_ip_note = "/anon"

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.get_nivel_riesgo_display()}] {self.operacion_nombre} - {self.fecha_hora}"