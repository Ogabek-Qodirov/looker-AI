from django.db import transaction

from .models import Product, ProductCategory, ProductImage, ProductVariant

CATEGORY_TREE = {
    "TOPS": ["T_SHIRT", "SHIRT", "POLO", "SWEATER"],
    "BOTTOMS": ["JEANS", "TROUSERS", "SHORTS", "SKIRT"],
    "OUTERWEAR": ["JACKET", "COAT", "HOODIE"],
    "FOOTWEAR": ["SNEAKERS", "BOOTS", "SHOES"],
}

CATEGORY_ALIASES = {
    "t-shirt": "T_SHIRT",
    "tshirt": "T_SHIRT",
    "tee": "T_SHIRT",
    "футболка": "T_SHIRT",
    "shirt": "SHIRT",
    "рубашка": "SHIRT",
    "polo": "POLO",
    "поло": "POLO",
    "sweater": "SWEATER",
    "свитер": "SWEATER",
    "jeans": "JEANS",
    "джинсы": "JEANS",
    "trousers": "TROUSERS",
    "pants": "TROUSERS",
    "брюки": "TROUSERS",
    "shorts": "SHORTS",
    "шорты": "SHORTS",
    "skirt": "SKIRT",
    "юбка": "SKIRT",
    "jacket": "JACKET",
    "куртка": "JACKET",
    "coat": "COAT",
    "пальто": "COAT",
    "hoodie": "HOODIE",
    "худи": "HOODIE",
    "sneakers": "SNEAKERS",
    "кроссовки": "SNEAKERS",
    "boots": "BOOTS",
    "ботинки": "BOOTS",
    "shoes": "SHOES",
    "туфли": "SHOES",
}


def resolve_category(raw_category: str | None) -> ProductCategory | None:
    """Map a partner category string to a normalized ProductCategory if known."""
    if not raw_category:
        return None
    normalized = raw_category.strip().lower()
    code = CATEGORY_ALIASES.get(normalized)
    if code is None:
        candidate = normalized.upper().replace("-", "_").replace(" ", "_")
        code = candidate
    return ProductCategory.objects.filter(code=code).first()


@transaction.atomic
def upsert_product(tenant, data: dict) -> tuple[Product, bool]:
    """Create or update a Product with its variants and images for a tenant."""
    variants_data = data.pop("variants", None)
    images_data = data.pop("images", None)
    raw_category = data.pop("category", data.get("raw_category", ""))

    defaults = {
        "name": data["name"],
        "description": data.get("description", ""),
        "raw_category": raw_category,
        "category": resolve_category(raw_category),
        "brand": data.get("brand", ""),
        "price": data.get("price", 0),
        "currency": data.get("currency", "UZS"),
        "is_active": data.get("is_active", True),
        "model_3d_url": data.get("model_3d_url", ""),
        "metadata": data.get("metadata", {}),
    }

    product, created = Product.objects.update_or_create(
        tenant=tenant,
        external_product_id=data["external_product_id"],
        defaults=defaults,
    )

    if variants_data is not None:
        for v in variants_data:
            ProductVariant.objects.update_or_create(
                product=product,
                sku=v["sku"],
                defaults={
                    "tenant": tenant,
                    "size": v.get("size", ""),
                    "color": v.get("color", ""),
                    "price": v.get("price"),
                    "stock_quantity": v.get("stock_quantity", 0),
                    "is_active": v.get("is_active", True),
                    "model_3d_url": v.get("model_3d_url", ""),
                },
            )

    if images_data is not None:
        product.images.all().delete()
        ProductImage.objects.bulk_create(
            [
                ProductImage(
                    tenant=tenant,
                    product=product,
                    image_type=img.get("image_type", ProductImage.ImageType.FRONT),
                    storage_key=img.get("storage_key", ""),
                    source_url=img.get("source_url", ""),
                    sort_order=img.get("sort_order", idx),
                )
                for idx, img in enumerate(images_data)
            ]
        )

    return product, created
