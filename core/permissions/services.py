import inspect
from django.utils.text import slugify
from .models import Permiso
from .scanner import PermissionScanner

class PermisoService:
    """Servicio para generar permisos automáticamente"""
    SISTEMA_PREFIJO = "sistema_seguimiento"  # <--- Agrega esto arriba

    @staticmethod
    def escanear_y_generar_permisos(verbose: bool = True):
        """
        Escanea las mutaciones y queries decoradas y genera permisos.
        Elimina permisos obsoletos que ya no existen en el código.
        
        Args:
            verbose: Si True, imprime el progreso
        """
        if verbose:
            print("\n🔍 Iniciando escaneo de permisos...\n")
        
        permisos_creados = 0
        permisos_actualizados = 0
        permisos_eliminados = 0
        
        # Set para trackear los códigos de permisos que SÍ existen en el código
        codigos_activos = set()
        
        # Buscamos todas las clases decoradas
        clases_decoradas = PermissionScanner.find_decorated_classes()
        
        if not clases_decoradas:
            if verbose:
                print("⚠️  No se encontraron clases decoradas con @auto_permisos")
            return
        
        for nombre_clase, clase in clases_decoradas:
            if verbose:
                print(f"📋 Escaneando {nombre_clase}...")
            
            metadata_clase = clase._auto_permiso_metadata
            recurso_base = metadata_clase.get('recurso', 'general')
            escanear = metadata_clase.get('escanear_metodos', True)
            
            if not escanear:
                continue
            
            # Escaneamos todos los métodos
            for nombre_metodo, metodo in inspect.getmembers(clase, predicate=inspect.isfunction):
                # Ignoramos métodos privados y especiales
                if nombre_metodo.startswith('_'):
                    continue
                
                # Ignoramos token_auth (es de autenticación)
                if nombre_metodo == 'token_auth':
                    continue
                
                # Determinamos el recurso y operación
                if hasattr(metodo, '_auto_permiso_metadata'):
                    metadata = metodo._auto_permiso_metadata
                    recurso = metadata['recurso']
                    operacion = metadata['operacion']
                    descripcion = metadata.get('descripcion')
                else:
                    recurso = recurso_base
                    operacion = nombre_metodo
                    descripcion = None
                
                # Generamos el código único  codigo = f"{PermisoService.SISTEMA_PREFIJO}_{recurso}_{slugify(operacion)}"
                codigo = f"{PermisoService.SISTEMA_PREFIJO}_{slugify(operacion)}"
                
                # Agregamos al set de códigos activos
                codigos_activos.add(codigo)
                
                # Generamos el nombre legible
                nombre_limpio = operacion.replace('_', ' ').title()
                nombre = f"{nombre_limpio} de {recurso}"
                
                # Descripción por defecto
                if not descripcion:
                    tipo_op = "consultar" if 'Query' in nombre_clase else "ejecutar"
                    descripcion = f"Permite {tipo_op} la operación {operacion} en {recurso}"
                
                # Creamos o actualizamos el permiso
                try:
                    permiso, created = Permiso.objects.update_or_create(
                        codigo=codigo,
                        defaults={
                            'nombre': nombre,
                            'descripcion': descripcion,
                            'recurso': recurso,
                            'operacion': operacion,
                            'activo': True
                        }
                    )
                    
                    if created:
                        permisos_creados += 1
                        if verbose:
                            print(f'  ✓ Creado: {codigo}')
                    else:
                        permisos_actualizados += 1
                        if verbose:
                            print(f'  ↻ Actualizado: {codigo}')
                        
                except Exception as e:
                    if verbose:
                        print(f'  ✗ Error en {codigo}: {e}')
        
        # 🗑️ ELIMINAMOS PERMISOS OBSOLETOS
        if verbose:
            print(f"\n🧹 Limpiando permisos obsoletos...")
        
        # Obtenemos todos los permisos de la BD
        permisos_bd = Permiso.objects.all()
        
        for permiso in permisos_bd:
            # Si el código NO está en el set de códigos activos, lo eliminamos
            if permiso.codigo not in codigos_activos:
                if verbose:
                    print(f'  🗑️  Eliminado: {permiso.codigo} (ya no existe en el código)')
                permiso.delete()
                permisos_eliminados += 1
        
        if verbose:
            print(f'\n✅ Proceso completado:')
            print(f'   • {permisos_creados} permisos creados')
            print(f'   • {permisos_actualizados} permisos actualizados')
            print(f'   • {permisos_eliminados} permisos eliminados')
            print()