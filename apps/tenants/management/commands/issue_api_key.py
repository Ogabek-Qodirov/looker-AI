from django.core.management.base import BaseCommand, CommandError

from apps.tenants.models import Tenant, TenantAPIKey


class Command(BaseCommand):
    help = "Issue an additional API key for a tenant."

    def add_arguments(self, parser):
        parser.add_argument("slug")
        parser.add_argument("--name", default="")

    def handle(self, *args, **opts):
        try:
            tenant = Tenant.objects.get(slug=opts["slug"])
        except Tenant.DoesNotExist:
            raise CommandError("Tenant not found")
        _, raw = TenantAPIKey.issue(tenant, name=opts["name"])
        self.stdout.write(f"API key (shown once):\n{raw}")
