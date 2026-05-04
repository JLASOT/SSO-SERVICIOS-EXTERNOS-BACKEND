from django.contrib import admin

# Register your models here.
from .models.clientes_remotos import ClienteRemoto, ContactoExterno


class ContactoExternoInline(admin.StackedInline):
    model = ContactoExterno
    extra = 1

@admin.register(ClienteRemoto)
class ClienteRemotoAdmin(admin.ModelAdmin):
    # Lo que se ve en la tabla resumen
    list_display = ('nombre', 'activo', 'limite_peticiones_hora', 'expira_en', 'creado_en')
    
    # Filtros laterales
    list_filter = ('activo', 'creado_en')
    
    # Buscador
    search_fields = ('nombre', 'api_key')
    
    # Bloqueamos estos campos para que nadie los edite a mano y rompa la seguridad
    readonly_fields = ('id', 'api_key', 'creado_en', 'modificado_en')
    
    # Añadimos los contactos
    inlines = [ContactoExternoInline]