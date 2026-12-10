from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import MediaAsset
from .serializers import MediaAssetSerializer, MediaUploadSerializer
from .storage import validate_and_store_image


class MediaUploadView(APIView):
    """POST /v1/media/upload — validate and store a tenant-scoped image."""

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        ser = MediaUploadSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        uploaded = ser.validated_data["file"]
        purpose = ser.validated_data["purpose"]
        storage_key, content_type, size_bytes = validate_and_store_image(
            uploaded, request.tenant.id, purpose
        )

        asset = MediaAsset.objects.create(
            tenant=request.tenant,
            purpose=purpose,
            storage_key=storage_key,
            content_type=content_type,
            size_bytes=size_bytes,
            original_filename=(uploaded.name or "")[:255],
        )
        return Response(MediaAssetSerializer(asset).data, status=status.HTTP_201_CREATED)
