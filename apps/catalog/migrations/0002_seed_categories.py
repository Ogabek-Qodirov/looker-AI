from django.db import migrations

from apps.catalog.services import CATEGORY_TREE


def seed_categories(apps, schema_editor):
    ProductCategory = apps.get_model("catalog", "ProductCategory")
    for parent_code, children in CATEGORY_TREE.items():
        parent, _ = ProductCategory.objects.get_or_create(
            code=parent_code,
            defaults={"name": parent_code.replace("_", " ").title()},
        )
        for child_code in children:
            ProductCategory.objects.get_or_create(
                code=child_code,
                defaults={
                    "name": child_code.replace("_", " ").title(),
                    "parent": parent,
                },
            )


def unseed_categories(apps, schema_editor):
    ProductCategory = apps.get_model("catalog", "ProductCategory")
    all_codes = list(CATEGORY_TREE.keys()) + [c for cs in CATEGORY_TREE.values() for c in cs]
    ProductCategory.objects.filter(code__in=all_codes).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_categories, reverse_code=unseed_categories),
    ]
