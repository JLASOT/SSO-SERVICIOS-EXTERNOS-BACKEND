from django.core.management.base import BaseCommand

from apps.auditoria.seals import generate_monthly_report


class Command(BaseCommand):
    help = "Genera reporte mensual contractual: jsonl.gz + sig + manifest."

    def add_arguments(self, parser):
        parser.add_argument("--period", dest="period", type=str, help="Periodo YYYY-MM")

    def handle(self, *args, **options):
        result = generate_monthly_report(target_period=options.get("period"))
        self.stdout.write(self.style.SUCCESS("Reporte mensual generado correctamente."))
        self.stdout.write(str(result))
