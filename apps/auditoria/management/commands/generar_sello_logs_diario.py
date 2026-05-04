from datetime import date

from django.core.management.base import BaseCommand

from apps.auditoria.seals import generate_daily_seal


class Command(BaseCommand):
    help = "Genera paquete diario de auditoria: .jsonl.gz + .sig + .manifest.json"

    def add_arguments(self, parser):
        parser.add_argument("--date", dest="date_str", type=str, help="Fecha objetivo YYYY-MM-DD")

    def handle(self, *args, **options):
        target_date = date.fromisoformat(options["date_str"]) if options.get("date_str") else None
        result = generate_daily_seal(target_date=target_date)
        self.stdout.write(self.style.SUCCESS("Sello diario generado correctamente."))
        self.stdout.write(str(result))
