from django.db import models

from common.models import BaseModel


class TryOnJob(BaseModel):
    """Asynchronous Virtual Try-On job scoped to a tenant, user, and product."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="tryon_jobs")
    user = models.ForeignKey("accounts.EndUser", on_delete=models.CASCADE, related_name="tryon_jobs")
    avatar = models.ForeignKey(
        "avatars.Avatar", null=True, blank=True, on_delete=models.SET_NULL, related_name="tryon_jobs"
    )
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="tryon_jobs")
    variant = models.ForeignKey(
        "catalog.ProductVariant", null=True, blank=True, on_delete=models.SET_NULL, related_name="tryon_jobs"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    input_storage_key = models.CharField(max_length=512, blank=True)
    input_image_url = models.URLField(max_length=1000, blank=True)
    webhook_url = models.URLField(max_length=1000, blank=True)
    error_message = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "status"])]
        ordering = ["-created_at"]


class TryOnResult(BaseModel):
    """Generated output image for a completed TryOnJob."""

    job = models.OneToOneField(TryOnJob, on_delete=models.CASCADE, related_name="result")
    result_storage_key = models.CharField(max_length=512)
    model_3d_storage_key = models.CharField(max_length=512, blank=True)
    quality_score = models.FloatField(default=1.0)


class AIModelRun(BaseModel):
    """Telemetry and cost tracking for each AI provider invocation."""

    job = models.ForeignKey(TryOnJob, on_delete=models.CASCADE, related_name="model_runs")
    provider = models.CharField(max_length=64)
    model_name = models.CharField(max_length=100)
    latency_ms = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    status = models.CharField(max_length=20, default="completed")
