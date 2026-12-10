from django.db import models

from common.models import BaseModel


class MediaAsset(BaseModel):
    """Metadata for a tenant-scoped image stored in object/local storage."""

    class Purpose(models.TextChoices):
        PRODUCT = "product", "Product Image"
        AVATAR = "avatar", "User Avatar"
        TRYON_INPUT = "tryon_input", "Try-On Input"
        TRYON_RESULT = "tryon_result", "Try-On Result"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="media_assets")
    purpose = models.CharField(max_length=32, choices=Purpose.choices, default=Purpose.PRODUCT)
    storage_key = models.CharField(max_length=512, unique=True)
    content_type = models.CharField(max_length=64)
    size_bytes = models.PositiveIntegerField()
    original_filename = models.CharField(max_length=255, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["tenant", "purpose"]),
        ]

    def __str__(self):
        return self.storage_key
