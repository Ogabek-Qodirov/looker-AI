from rest_framework import serializers

from apps.media.storage import get_media_url

from .models import Avatar, AvatarAsset


class AvatarAssetSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = AvatarAsset
        fields = ("id", "asset_type", "storage_key", "source_url", "url")

    def get_url(self, obj):
        return get_media_url(obj.storage_key) if obj.storage_key else obj.source_url


class AvatarSerializer(serializers.ModelSerializer):
    assets = AvatarAssetSerializer(many=True, read_only=True)

    class Meta:
        model = Avatar
        fields = (
            "id",
            "user_id",
            "avatar_type",
            "status",
            "height_cm",
            "weight_kg",
            "metadata",
            "assets",
            "created_at",
        )


class AvatarCreateSerializer(serializers.Serializer):
    user_id = serializers.UUIDField(required=False)
    external_user_id = serializers.CharField(max_length=128, required=False)
    avatar_type = serializers.ChoiceField(choices=Avatar.AvatarType.choices, default=Avatar.AvatarType.PHOTO)
    storage_key = serializers.CharField(max_length=512, required=False, default="", allow_blank=True)
    source_url = serializers.URLField(max_length=1000, required=False, default="", allow_blank=True)
    height_cm = serializers.IntegerField(min_value=50, max_value=260, required=False, allow_null=True)
    weight_kg = serializers.IntegerField(min_value=20, max_value=300, required=False, allow_null=True)
    metadata = serializers.JSONField(required=False, default=dict)

    def validate(self, attrs):
        if not attrs.get("user_id") and not attrs.get("external_user_id"):
            raise serializers.ValidationError("Provide either user_id or external_user_id.")
        if attrs["avatar_type"] == Avatar.AvatarType.PHOTO and not (
            attrs.get("storage_key") or attrs.get("source_url")
        ):
            raise serializers.ValidationError("Photo avatar requires storage_key or source_url.")
        return attrs
