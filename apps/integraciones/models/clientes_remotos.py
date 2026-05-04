from django.db import models
import uuid
import secrets
from django.utils import timezone
from datetime import timedelta

def calcular_expiracion_segura():
    """Calcula la expiración a 30 días (Estándar de seguridad fuerte)"""
    return timezone.now() + timedelta(days=30)

class ClienteRemoto(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    api_key = models.CharField(max_length=255, unique=True)
    urls_devolucion_llamada = models.JSONField()
    origenes_permitidos = models.JSONField(null=True, blank=True)
    configuracion_retorno = models.JSONField(default=dict)
    limite_peticiones_hora = models.IntegerField(default=100)
    activo = models.BooleanField(default=True)
    entregado_en = models.DateTimeField(null=True, blank=True)
    # expira_en = models.DateTimeField()
    expira_en = models.DateTimeField(
        default=calcular_expiracion_segura,
        help_text="Se asignan 30 días de vigencia por seguridad. Modificable si es necesario."
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    modificado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'clientes_remotos'
        verbose_name = 'Cliente Remoto'
        verbose_name_plural = 'Clientes Remotos'
    def __str__(self):
            return self.nombre
    
    def save(self, *args, **kwargs):
        if not self.api_key:

            self.api_key = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)


class ContactoExterno(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=255)
    email = models.EmailField()
    telefono = models.CharField(max_length=20)
    
    cliente_remoto = models.ForeignKey(
        ClienteRemoto, 
        on_delete=models.CASCADE, 
        related_name='contactos'
    )

    class Meta:
        db_table = 'contactos'
        verbose_name = 'Contacto Externo'
        verbose_name_plural = 'Contactos Externos'

    def __str__(self):
        return f"{self.nombre} ({self.cliente_remoto.nombre})"
    