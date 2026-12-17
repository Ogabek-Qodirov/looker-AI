from rest_framework import serializers

from apps.media.storage import get_media_url

from .models import Product, ProductCategory, ProductImage, ProductVariant


def _resolve_model_3d_url(obj) -> str:
    """Return uploaded 3D model URL when present, otherwise external model_3d_url."""
    if obj.model_3d:
        return get_media_url(obj.model_3d.name)
    return obj.model_3d_url


class ProductVariantInputSerializer(serializers.Serializer):
    sku = serializers.CharField(max_length=128)
    size = serializers.CharField(max_length=32, required=False, default="", allow_blank=True)
    color = serializers.CharField(max_length=64, required=False, default="", allow_blank=True)
    price = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True)
    stock_quantity = serializers.IntegerField(min_value=0, required=False, default=0)
    is_active = serializers.BooleanField(required=False, default=True)
    model_3d_url = serializers.URLField(max_length=1000, required=False, default="", allow_blank=True)


class ProductImageInputSerializer(serializers.Serializer):
    image_type = serializers.ChoiceField(
        choices=ProductImage.ImageType.choices, default=ProductImage.ImageType.FRONT
    )
    storage_key = serializers.CharField(max_length=512, required=False, default="", allow_blank=True)
    source_url = serializers.URLField(max_length=1000, required=False, default="", allow_blank=True)
    sort_order = serializers.IntegerField(min_value=0, required=False)

    def validate(self, attrs):
        if not attrs.get("storage_key") and not attrs.get("source_url"):
            raise serializers.ValidationError("Provide either storage_key or source_url.")
        return attrs


class ProductUpsertSerializer(serializers.Serializer):
    external_product_id = serializers.CharField(max_length=128)
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, default="", allow_blank=True)
    category = serializers.CharField(max_length=120, required=False, default="", allow_blank=True)
    brand = serializers.CharField(max_length=120, required=False, default="", allow_blank=True)
    price = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, default=0)
    currency = serializers.CharField(max_length=3, required=False, default="UZS")
    is_active = serializers.BooleanField(required=False, default=True)
    model_3d_url = serializers.URLField(max_length=1000, required=False, default="", allow_blank=True)
    metadata = serializers.JSONField(required=False, default=dict)
    variants = ProductVariantInputSerializer(many=True, required=False)
    images = ProductImageInputSerializer(many=True, required=False)


class ProductPatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ("name", "description", "brand", "price", "currency", "is_active", "model_3d_url", "metadata")


class ProductVariantSerializer(serializers.ModelSerializer):
    model_3d_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = ("id", "sku", "size", "color", "price", "stock_quantity", "is_active", "model_3d_url")

    def get_model_3d_url(self, obj):
        return _resolve_model_3d_url(obj)


class ProductImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ("id", "image_type", "storage_key", "source_url", "url", "sort_order")

    def get_url(self, obj):
        if obj.storage_key:
            return get_media_url(obj.storage_key)
        return obj.source_url


class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = ("code", "name")


class ProductSerializer(serializers.ModelSerializer):
    category = ProductCategorySerializer(read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    model_3d_url = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "external_product_id",
            "name",
            "description",
            "category",
            "raw_category",
            "brand",
            "price",
            "currency",
            "is_active",
            "model_3d_url",
            "metadata",
            "variants",
            "images",
            "created_at",
            "updated_at",
        )

    def get_model_3d_url(self, obj):
        return _resolve_model_3d_url(obj)
