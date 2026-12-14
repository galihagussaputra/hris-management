from django.core.management.base import BaseCommand

from hris_movement.services import apply_due_movements


class Command(BaseCommand):
    help = "Apply approved employee movements whose effective date is due. Idempotent."

    def handle(self, *args, **options):
        result = apply_due_movements()
        self.stdout.write(self.style.SUCCESS(f"Applied: {len(result['applied'])}; Failed: {len(result['failed'])}"))
        for item in result["failed"]:
            self.stdout.write(self.style.WARNING(f"Failed movement {item['id']}: {item['error']}"))
