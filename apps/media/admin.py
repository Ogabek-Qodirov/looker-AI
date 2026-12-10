from django.contrib import admin

from .models import MediaAsset


@admin.register(MediaAsset)
class MediaAssetAdmin(admin.ModelAdmin):
    list_display = ("tenant", "purpose", "storage_key", "content_type", "size_bytes", "created_at")
    list_filter = ("tenant", "purpose", "content_type")
