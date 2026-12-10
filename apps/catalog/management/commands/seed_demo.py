from django.core.management.base import BaseCommand

from apps.catalog.services import upsert_product
from apps.tenants.models import Tenant, TenantAPIKey

DEMO_PRODUCTS = [
    {
        "external_product_id": "demo-tee-01",
        "name": "Oq paxtali futbolka",
        "category": "футболка",
        "brand": "LookerBasics",
        "price": "199000",
        "variants": [
            {"sku": "demo-tee-01-M", "size": "M", "color": "Oq", "stock_quantity": 25},
            {"sku": "demo-tee-01-L", "size": "L", "color": "Oq", "stock_quantity": 18},
        ],
    },
    {
        "external_product_id": "demo-jeans-02",
        "name": "Qora slim jinsi shim",
        "category": "jeans",
        "brand": "UrbanDenim",
        "price": "349000",
        "variants": [
            {"sku": "demo-jeans-02-32", "size": "32", "color": "Qora", "stock_quantity": 14},
            {"sku": "demo-jeans-02-34", "size": "34", "color": "Qora", "stock_quantity": 9},
        ],
    },
    {
        "external_product_id": "demo-shirt-03",
        "name": "Ko‘k klassik ko‘ylak",
        "category": "shirt",
        "brand": "SilkRoad",
        "price": "279000",
        "variants": [
            {"sku": "demo-shirt-03-M", "size": "M", "color": "Ko‘k", "stock_quantity": 12},
            {"sku": "demo-shirt-03-L", "size": "L", "color": "Ko‘k", "stock_quantity": 15},
        ],
    },
    {
        "external_product_id": "demo-hoodie-04",
        "name": "Kulrang oversize xudi",
        "category": "hoodie",
        "brand": "StreetLab",
        "price": "320000",
        "variants": [
            {"sku": "demo-hoodie-04-L", "size": "L", "color": "Kulrang", "stock_quantity": 20},
        ],
    },
    {
        "external_product_id": "demo-jacket-05",
        "name": "Qora kurtka",
        "category": "jacket",
        "brand": "NorthLine",
        "price": "590000",
        "variants": [
            {"sku": "demo-jacket-05-M", "size": "M", "color": "Qora", "stock_quantity": 8},
        ],
    },
]


class Command(BaseCommand):
    help = "Create/reuse an active demo tenant, seed 5 demo products, and print a fresh API key."

    def handle(self, *args, **options):
        tenant, _ = Tenant.objects.get_or_create(
            slug="demo-marketplace",
            defaults={"name": "Demo Marketplace", "status": Tenant.Status.ACTIVE},
        )
        if tenant.status != Tenant.Status.ACTIVE:
            tenant.status = Tenant.Status.ACTIVE
            tenant.save(update_fields=["status", "updated_at"])

        _, raw_key = TenantAPIKey.issue(tenant, name="demo-console")

        created_count = 0
        for item in DEMO_PRODUCTS:
            _, created = upsert_product(tenant, dict(item))
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f"Demo tenant: {tenant.name} ({tenant.slug})"))
        self.stdout.write(self.style.SUCCESS(f"Demo mahsulotlar: {len(DEMO_PRODUCTS)} ta tayyor ({created_count} ta yangi)."))
        self.stdout.write(f"API kalitingiz (0-bosqichga qo'ying):\n{raw_key}")
