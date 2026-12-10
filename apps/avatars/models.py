from django.db import models

from common.models import BaseModel


class Avatar(BaseModel):
    """User avatar (photo-based for MVP, measurement-ready for future 3D)."""

    class AvatarType(models.TextChoices):
        PHOTO = "photo", "Photo-based"
        MEASUREMENT = "measurement", "Measurement-based"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        READY = "ready", "Ready"
        FAILED = "failed", "Failed"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="avatars")
    user = models.ForeignKey("accounts.EndUser", on_delete=models.CASCADE, related_name="avatars")
    avatar_type = models.CharField(max_length=20, choices=AvatarType.choices, default=AvatarType.PHOTO)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.READY)
    height_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    weight_kg = models.PositiveSmallIntegerField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "user"])]
        ordering = ["-created_at"]


class AvatarAsset(BaseModel):
    """Image or generated asset belonging to an Avatar."""

    class AssetType(models.TextChoices):
        FRONT_PHOTO = "front_photo", "Front Photo"
        PROCESSED = "processed", "Processed"

    avatar = models.ForeignKey(Avatar, on_delete=models.CASCADE, related_name="assets")
    asset_type = models.CharField(max_length=24, choices=AssetType.choices, default=AssetType.FRONT_PHOTO)
    storage_key = models.CharField(max_length=512, blank=True)
    source_url = models.URLField(max_length=1000, blank=True)
