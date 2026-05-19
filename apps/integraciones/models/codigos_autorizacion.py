
from django.db import models
from django.utils import timezone
from datetime import timedelta
import uuid

class CodigoAutorizacion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    codigo = models.CharField(max_length=64, unique=True, db_index=True)
    # registro_estudiante_hash = models.CharField(max_length=64, db_index=True)
    usuario_hash = models.CharField(max_length=64, db_index=True)

    scopes_aprobados = models.JSONField(
        default=list, 
        help_text="Lista de campos (scopes) que el usuario autorizó explícitamente."
    )

    cliente = models.ForeignKey('ClienteRemoto', on_delete=models.CASCADE)
    
    usos_permitidos = models.IntegerField(default=1)
    usos_actuales = models.IntegerField(default=0)
    
    # expira_en = models.DateTimeField()
    expira_en = models.DateTimeField(db_index=True)
    activo = models.BooleanField(default=True)
    
    
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'codigos_autorizacion_sso'
        verbose_name = 'Código de Autorización'
        verbose_name_plural = 'Códigos de Autorización'

    def __str__(self):
        # return f"{self.codigo} - {self.registro_estudiante_hash[:12]}"
        return f"{self.codigo} - {self.usuario_hash[:12]}"

    @property
    def es_valido(self):
        return (
            self.activo and 
            self.usos_actuales < self.usos_permitidos and 
            self.expira_en > timezone.now()
        )
