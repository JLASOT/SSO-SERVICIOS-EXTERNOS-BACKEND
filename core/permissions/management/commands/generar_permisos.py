from django.core.management.base import BaseCommand
from core.permissions.services import PermisoService

class Command(BaseCommand):
    help = 'Genera permisos automáticamente escaneando las mutaciones y queries decoradas'

    def add_arguments(self, parser):
        parser.add_argument(
            '--silent',
            action='store_true',
            help='No muestra mensajes de progreso',
        )

    def handle(self, *args, **options):
        verbose = not options['silent']
        
        if verbose:
            self.stdout.write(self.style.SUCCESS('=' * 60))
            self.stdout.write(self.style.SUCCESS('  GENERADOR AUTOMÁTICO DE PERMISOS'))
            self.stdout.write(self.style.SUCCESS('=' * 60))
        
        PermisoService.escanear_y_generar_permisos(verbose=verbose)
        
        if verbose:
            self.stdout.write(self.style.SUCCESS('=' * 60))