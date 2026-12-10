from django.utils import timezone
from rest_framework import authentication, exceptions

from .models import KEY_PREFIX_LEN, TenantAPIKey


class TenantPrincipal:
    """Lightweight request.user for server-to-server (partner) calls."""

    is_authenticated = True
    is_anonymous = False

    def __init__(self, tenant):
        self.tenant = tenant

    def __str__(self):
        return f"tenant:{self.tenant.slug}"


class TenantAPIKeyAuthentication(authentication.BaseAuthentication):
    """
    Authorization: Bearer lk_<prefix>_<secret>   (or X-API-Key header)
    Resolves the tenant from the key and sets request.tenant.
    """

    keyword = "Bearer"

    def authenticate(self, request):
        raw = self._extract(request)
        if raw is None:
            return None
        parts = raw.split("_", 2)
        if len(parts) != 3 or parts[0] != "lk" or len(parts[1]) != KEY_PREFIX_LEN:
            raise exceptions.AuthenticationFailed("Invalid API key.")

        candidates = TenantAPIKey.objects.select_related("tenant").filter(prefix=parts[1])
        key = next((k for k in candidates if k.matches(raw)), None)
        if key is None or not key.is_usable:
            raise exceptions.AuthenticationFailed("Invalid API key.")
        if not key.tenant.is_active:
            raise exceptions.PermissionDenied("Tenant is not active.")

        TenantAPIKey.objects.filter(pk=key.pk).update(last_used_at=timezone.now())
        request._request.tenant = key.tenant   # visible to middleware/logging too
        request.tenant = key.tenant
        return TenantPrincipal(key.tenant), key

    def authenticate_header(self, request):
        return self.keyword

    def _extract(self, request):
        header = authentication.get_authorization_header(request).split()
        if header and header[0].lower() == self.keyword.lower().encode():
            if len(header) != 2:
                raise exceptions.AuthenticationFailed("Invalid Authorization header.")
            return header[1].decode()
        return request.headers.get("X-API-Key")
