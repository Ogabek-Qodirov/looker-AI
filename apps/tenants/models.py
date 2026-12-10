import hashlib
import hmac
import secrets

from django.db import models
from django.utils import timezone

from common.models import BaseModel

KEY_PREFIX_LEN = 8


class Tenant(BaseModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending verification"
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=80, unique=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    def __str__(self):
        return self.name

    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE


def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


class TenantAPIKey(BaseModel):
    """Only the hash of a key is stored. The raw key is shown once, at creation."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="api_keys")
    name = models.CharField(max_length=100, blank=True)
    prefix = models.CharField(max_length=KEY_PREFIX_LEN, db_index=True)
    key_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.tenant.slug}:{self.prefix}…"

    @classmethod
    def issue(cls, tenant, name="", expires_at=None):
        """Create a key; returns (instance, raw_key). raw_key cannot be recovered later."""
        prefix = secrets.token_hex(KEY_PREFIX_LEN // 2)
        raw_key = f"lk_{prefix}_{secrets.token_urlsafe(32)}"
        obj = cls.objects.create(
            tenant=tenant, name=name, prefix=prefix,
            key_hash=hash_key(raw_key), expires_at=expires_at,
        )
        return obj, raw_key

    def matches(self, raw_key: str) -> bool:
        return hmac.compare_digest(self.key_hash, hash_key(raw_key))

    @property
    def is_usable(self):
        if self.revoked_at is not None:
            return False
        return self.expires_at is None or self.expires_at > timezone.now()
