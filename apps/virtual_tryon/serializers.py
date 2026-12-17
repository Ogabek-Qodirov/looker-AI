from rest_framework import serializers

from apps.media.storage import get_media_url

from .models import TryOnJob, TryOnResult


class TryOnJobCreateSerializer(serializers.Serializer):
    user_id = serializers.UUIDField(required=False)
    external_user_id = serializers.CharField(max_length=128, required=False)
    avatar_id = serializers.UUIDField(required=False)
    product_id = serializers.UUIDField()
    variant_id = serializers.UUIDField(required=False)
    input_storage_key = serializers.CharField(max_length=512, required=False, default="", allow_blank=True)
    input_image_url = serializers.URLField(max_length=1000, required=False, default="", allow_blank=True)
    webhook_url = serializers.URLField(max_length=1000, required=False, default="", allow_blank=True)

    def validate(self, attrs):
        if not attrs.get("user_id") and not attrs.get("external_user_id"):
            raise serializers.ValidationError("Provide either user_id or external_user_id.")
        if not any([attrs.get("avatar_id"), attrs.get("input_storage_key"), attrs.get("input_image_url")]):
            raise serializers.ValidationError("Provide avatar_id, input_storage_key, or input_image_url.")
        return attrs


class TryOnResultSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    model_3d_url = serializers.SerializerMethodField()

    class Meta:
        model = TryOnResult
        fields = (
            "result_storage_key",
            "image_url",
            "model_3d_storage_key",
            "model_3d_url",
            "quality_score",
            "created_at",
        )

    def get_image_url(self, obj):
        return get_media_url(obj.result_storage_key)

    def get_model_3d_url(self, obj):
        return get_media_url(obj.model_3d_storage_key) if obj.model_3d_storage_key else ""


class TryOnJobSerializer(serializers.ModelSerializer):
    result = TryOnResultSerializer(read_only=True)

    class Meta:
        model = TryOnJob
        fields = (
            "id",
            "user_id",
            "avatar_id",
            "product_id",
            "variant_id",
            "status",
            "error_message",
            "result",
            "created_at",
            "completed_at",
        )
