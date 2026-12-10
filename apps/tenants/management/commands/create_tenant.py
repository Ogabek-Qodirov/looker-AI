from django.core.management.base import BaseCommand
from django.utils.text import slugify

from apps.tenants.models import Tenant, TenantAPIKey


class Command(BaseCommand):
    help = "Create a partner tenant and print its first API key (shown only once)."

    def add_arguments(self, parser):
        parser.add_argument("name")
        parser.add_argument("--slug")
        parser.add_argument("--active", action="store_true", help="Activate immediately")

    def handle(self, *args, **opts):
        tenant = Tenant.objects.create(
            name=opts["name"],
            slug=opts["slug"] or slugify(opts["name"]),
            status=Tenant.Status.ACTIVE if opts["active"] else Tenant.Status.PENDING,
        )
        _, raw = TenantAPIKey.issue(tenant, name="default")
        self.stdout.write(self.style.SUCCESS(f"Tenant created: {tenant.slug} ({tenant.status})"))
        self.stdout.write(f"API key (save it now, it will not be shown again):\n{raw}")
