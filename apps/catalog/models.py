from django.core.validators import FileExtensionValidator
from django.db import models

from common.models import BaseModel

_MODEL_3D_VALIDATORS = [FileExtensionValidator(allowed_extensions=["glb", "gltf"])]


class ProductCategory(BaseModel):
    """Normalized internal garment category hierarchy (Workflow B)."""

    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=100)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="children"
    )

    class Meta:
        verbose_name_plural = "product categories"

    def __str__(self):
        return self.code


class Product(BaseModel):
    """Tenant-scoped product synced from a partner marketplace or retail system."""

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="products")
    external_product_id = models.CharField(max_length=128)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.ForeignKey(
        ProductCategory, null=True, blank=True, on_delete=models.SET_NULL, related_name="products"
    )
    raw_category = models.CharField(max_length=120, blank=True)
    brand = models.CharField(max_length=120, blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="UZS")
    is_active = models.BooleanField(default=True)
    model_3d_url = models.URLField(max_length=1000, blank=True)
    model_3d = models.FileField(
        upload_to="catalog/3d_models/", blank=True, null=True, validators=_MODEL_3D_VALIDATORS
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "external_product_id"],
                name="uq_tenant_external_product",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "is_active"]),
            models.Index(fields=["tenant", "category"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.tenant.slug}:{self.external_product_id}"


class ProductVariant(BaseModel):
    """Size/color/SKU variant and inventory count for a Product."""

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="product_variants")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    sku = models.CharField(max_length=128)
    size = models.CharField(max_length=32, blank=True)
    color = models.CharField(max_length=64, blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    model_3d_url = models.URLField(max_length=1000, blank=True)
    model_3d = models.FileField(
        upload_to="catalog/3d_models/", blank=True, null=True, validators=_MODEL_3D_VALIDATORS
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["product", "sku"], name="uq_product_sku"),
        ]

    def __str__(self):
        return f"{self.product.external_product_id}:{self.sku}"


class ProductImage(BaseModel):
    """Product image reference (either uploaded storage_key or external source_url)."""

    class ImageType(models.TextChoices):
        FRONT = "front", "Front"
        BACK = "back", "Back"
        FLAT_LAY = "flat_lay", "Flat Lay"
        MODEL = "model", "On Model"
        OTHER = "other", "Other"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="product_images")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image_type = models.CharField(max_length=24, choices=ImageType.choices, default=ImageType.FRONT)
    storage_key = models.CharField(max_length=512, blank=True)
    source_url = models.URLField(max_length=1000, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "created_at"]


class ProductSyncLog(BaseModel):
    """Audit trail for bulk/incremental catalog sync operations."""

    class SyncType(models.TextChoices):
        BULK = "bulk", "Bulk Import"
        SYNC = "sync", "Incremental Sync"

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Partial"
        FAILED = "failed", "Failed"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="product_sync_logs")
    sync_type = models.CharField(max_length=20, choices=SyncType.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.COMPLETED)
    total_items = models.PositiveIntegerField(default=0)
    created_count = models.PositiveIntegerField(default=0)
    updated_count = models.PositiveIntegerField(default=0)
    errors = models.JSONField(default=list, blank=True)
