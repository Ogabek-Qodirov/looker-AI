from django.contrib import admin

from .models import Tenant, TenantAPIKey


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(TenantAPIKey)
class TenantAPIKeyAdmin(admin.ModelAdmin):
    list_display = ("tenant", "name", "prefix", "expires_at", "revoked_at", "last_used_at")
    readonly_fields = ("prefix", "key_hash", "last_used_at")
    # Keys are issued via `manage.py create_tenant` / `issue_api_key`, not from the admin form.

    def has_add_permission(self, request):
        return False
