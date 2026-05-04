from django.core.management.base import BaseCommand

from apps.auditoria.compliance import execute_compliance_audit


class Command(BaseCommand):
    help = "Verifica cumplimiento LOG-01..LOG-10 y genera alerta EVT-04 si encuentra gap hash."

    def handle(self, *args, **options):
        checks, failed = execute_compliance_audit()
        for check in checks:
            self.stdout.write(f"{check.code}: {'OK' if check.ok else 'FAIL'} - {check.detail}")

        if failed:
            self.stderr.write(self.style.ERROR("Se detectaron incumplimientos en logs."))
        else:
            self.stdout.write(self.style.SUCCESS("Cumplimiento de logs sin hallazgos críticos."))
