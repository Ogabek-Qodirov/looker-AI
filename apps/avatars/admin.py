from django.contrib import admin

from .models import Avatar, AvatarAsset


@admin.register(Avatar)
class AvatarAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "user", "avatar_type", "status", "created_at")
    list_filter = ("tenant", "avatar_type", "status")


@admin.register(AvatarAsset)
class AvatarAssetAdmin(admin.ModelAdmin):
    list_display = ("avatar", "asset_type", "storage_key")
