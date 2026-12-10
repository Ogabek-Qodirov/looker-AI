import uuid

from django.core.files.storage import default_storage
from rest_framework import exceptions

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB

_IMAGE_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
)


def detect_image_format(header: bytes) -> tuple[str, str]:
    """Verify image magic bytes and return (content_type, extension)."""
    for prefix, content_type, ext in _IMAGE_SIGNATURES:
        if header.startswith(prefix):
            return content_type, ext
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp", "webp"
    raise exceptions.ValidationError("Unsupported image format. Allowed: JPEG, PNG, WEBP.")


def validate_and_store_image(uploaded_file, tenant_id, purpose: str) -> tuple[str, str, int]:
    """Validate an uploaded image and save it under a tenant-scoped storage key."""
    if uploaded_file.size > MAX_IMAGE_BYTES:
        raise exceptions.ValidationError(f"Image exceeds max size of {MAX_IMAGE_BYTES // (1024 * 1024)} MB.")

    header = uploaded_file.read(16)
    uploaded_file.seek(0)
    content_type, ext = detect_image_format(header)

    storage_key = f"tenants/{tenant_id}/{purpose}/{uuid.uuid4()}.{ext}"
    saved_key = default_storage.save(storage_key, uploaded_file)
    return saved_key, content_type, uploaded_file.size


def get_media_url(storage_key: str) -> str:
    """Return a URL for a stored asset (signed URL when using S3 storage)."""
    return default_storage.url(storage_key)
