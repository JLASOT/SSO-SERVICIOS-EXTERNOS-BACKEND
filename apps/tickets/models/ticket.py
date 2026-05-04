from django.db import models

class Ticket(models.Model):
    asunto = models.CharField(max_length=200)
    estado = models.CharField(max_length=20, default="ABIERTO")
    created_at = models.DateTimeField(auto_now_add=True)
