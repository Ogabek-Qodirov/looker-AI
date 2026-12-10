from rest_framework.permissions import BasePermission


class IsTenantAuthenticated(BasePermission):
    """Allows access only to requests authenticated with a valid tenant API key."""

    def has_permission(self, request, view):
        return bool(getattr(request, "tenant", None))
