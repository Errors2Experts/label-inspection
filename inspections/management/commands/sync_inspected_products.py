from django.core.management.base import BaseCommand

from inspections.models import VerifiedInspectionData
from inspections.product_sync import sync_product_from_inspection


class Command(BaseCommand):
    help = 'Add already-verified inspections to the Product Catalogue (safe to run more than once).'

    def handle(self, *args, **options):
        done = 0
        for verified in VerifiedInspectionData.objects.filter(is_verified=True).select_related('inspection'):
            try:
                if sync_product_from_inspection(verified.inspection, verified):
                    done += 1
            except Exception as exc:  # noqa: BLE001
                self.stderr.write(f'{verified.inspection.inspection_number}: {exc}')
        self.stdout.write(self.style.SUCCESS(f'{done} inspection(s) linked to catalogue products.'))
