from django.contrib import admin

from .models import EndUser, UserConsent, UserTenantLink


@admin.register(EndUser)
class EndUserAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at")


@admin.register(UserTenantLink)
class UserTenantLinkAdmin(admin.ModelAdmin):
    list_display = ("tenant", "external_user_id", "user", "created_at")
    list_filter = ("tenant",)
    search_fields = ("external_user_id",)


@admin.register(UserConsent)
class UserConsentAdmin(admin.ModelAdmin):
    list_display = ("tenant", "user", "consent_type", "granted_at", "revoked_at")
    list_filter = ("tenant", "consent_type")
