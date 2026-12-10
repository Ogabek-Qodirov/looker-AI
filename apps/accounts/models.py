from django.db import models
from django.utils import timezone

from common.models import BaseModel


class EndUser(BaseModel):
    """Internal LookerAI user identity linked to one or more partner tenants."""

    def __str__(self):
        return f"user:{self.id}"


class UserTenantLink(BaseModel):
    """Maps a partner's external_user_id to an internal EndUser."""

    user = models.ForeignKey(EndUser, on_delete=models.CASCADE, related_name="tenant_links")
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="user_links")
    external_user_id = models.CharField(max_length=128)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "external_user_id"],
                name="uq_tenant_external_user",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "external_user_id"]),
        ]

    def __str__(self):
        return f"{self.tenant.slug}:{self.external_user_id}"


class UserConsent(BaseModel):
    """Tracks explicit user privacy consents scoped to a tenant."""

    class ConsentType(models.TextChoices):
        VIRTUAL_TRYON = "virtual_tryon", "Virtual Try-On"
        AVATAR_SHARING = "avatar_sharing", "Cross-Partner Avatar Sharing"

    user = models.ForeignKey(EndUser, on_delete=models.CASCADE, related_name="consents")
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="user_consents")
    consent_type = models.CharField(max_length=32, choices=ConsentType.choices)
    granted_at = models.DateTimeField(default=timezone.now)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "user", "consent_type"],
                name="uq_tenant_user_consent",
            ),
        ]

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None
