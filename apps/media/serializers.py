from rest_framework import serializers

from .models import MediaAsset
from .storage import get_media_url


class MediaUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    purpose = serializers.ChoiceField(
        choices=MediaAsset.Purpose.choices,
        default=MediaAsset.Purpose.PRODUCT,
    )


class MediaAssetSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = MediaAsset
        fields = ("id", "purpose", "storage_key", "content_type", "size_bytes", "url", "created_at")

    def get_url(self, obj):
        return get_media_url(obj.storage_key)
