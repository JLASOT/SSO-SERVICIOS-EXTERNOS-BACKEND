from django.db import models

# Create your models here.
# auditoria/models.py
import uuid
import hashlib
import json
from django.db import models
from django.contrib.auth import get_user_model

Usuario = get_user_model()

class NivelRiesgo(models.IntegerChoices):
    INFO      = 1, 'Informativo'
    ADVERTENCIA = 2, 'Advertencia'
    CRITICO   = 3, 'Crítico'

class CategoriaEvento(models.TextChoices):
    AUTH        = 'AUTH',       'Autenticación'
    DATA_READ   = 'DATA_READ',  'Lectura de Datos'
    DATA_WRITE  = 'DATA_WRITE', 'Escritura de Datos'
    SEGURIDAD   = 'SECURITY',   'Evento de Seguridad'
    IFRAME      = 'IFRAME',     'Evento de IFRAME'

class LogAuditoria(models.Model):
    # ── Identificación ─────────────────────────────────────────────
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fecha_hora = models.DateTimeField(auto_now_add=True, db_index=True)

    # ── Actor ──────────────────────────────────────────────────────
    usuario = models.ForeignKey(
        Usuario,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='logs_auditoria'
    )
    usuario_nombre = models.CharField(max_length=150, blank=True)  # Snapshot del nombre
    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    session_id = models.CharField(max_length=255, blank=True)

    # ── Contexto del IFRAME ────────────────────────────────────────
    url_referencia = models.TextField(blank=True)   # HTTP_REFERER
    origin_header = models.TextField(blank=True)    # HTTP_ORIGIN (más confiable)
    iframe_autorizado = models.BooleanField(default=False)

    # ── GraphQL ────────────────────────────────────────────────────
    operacion_nombre = models.CharField(max_length=255, blank=True)
    operacion_tipo = models.CharField(
        max_length=20,
        choices=[('query', 'Query'), ('mutation', 'Mutation'), ('subscription', 'Subscription')],
        blank=True
    )
    query_graphql = models.TextField(blank=True)
    variables_json = models.JSONField(null=True, blank=True)  # Ya sanitizado

    # ── Respuesta ──────────────────────────────────────────────────
    estado_http = models.IntegerField(null=True, blank=True)
    tiempo_ejecucion_ms = models.FloatField(null=True, blank=True)
    tuvo_error = models.BooleanField(default=False)
    error_detalle = models.TextField(blank=True)

    # ── Clasificación ──────────────────────────────────────────────
    nivel_riesgo = models.IntegerField(
        choices=NivelRiesgo.choices,
        default=NivelRiesgo.INFO
    )
    categoria = models.CharField(
        max_length=20,
        choices=CategoriaEvento.choices,
        default=CategoriaEvento.DATA_READ
    )
    requiere_revision = models.BooleanField(default=False)

    # ── Integridad ─────────────────────────────────────────────────
    hash_integridad = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = 'logs_auditoria_sistema'
        ordering = ['-fecha_hora']
        # Los logs NUNCA se deben modificar ni borrar desde la app
        # Esto se refuerza en la base de datos (ver FASE 3.2)

    def calcular_hash(self):
        """Genera un hash SHA-256 del contenido del registro para detectar tampering"""
        contenido = f"{self.id}{self.fecha_hora}{self.usuario_id}{self.ip_origen}{self.operacion_nombre}{self.query_graphql}"
        return hashlib.sha256(contenido.encode()).hexdigest()

    def save(self, *args, **kwargs):
        # Guardar snapshot del nombre de usuario
        if self.usuario and not self.usuario_nombre:
            self.usuario_nombre = self.usuario.get_full_name() or self.usuario.username
        # Calcular hash antes de guardar
        if not self.hash_integridad:
            self.hash_integridad = self.calcular_hash()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.get_nivel_riesgo_display()}] {self.operacion_nombre} — {self.fecha_hora}"