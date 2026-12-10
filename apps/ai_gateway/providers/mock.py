from decimal import Decimal
import struct
import time
import zlib

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from apps.ai_gateway.base import BaseTryOnProvider, TryOnOutput, TryOnRequest


def _make_placeholder_png(width: int = 240, height: int = 320) -> bytes:
    """Create a clean gradient PNG without external dependencies."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    rows = []
    for y in range(height):
        row = bytearray([0])  # filter type 0
        for x in range(width):
            r = 45 + (x * 90 // width)
            g = 75 + (y * 110 // height)
            b = 185
            row.extend((r, g, b))
        rows.append(bytes(row))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"".join(rows), level=6)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


class LocalMockTryOnProvider(BaseTryOnProvider):
    """Zero-cost local provider for MVP development and demos."""

    name = "local_mock"
    model_name = "lookerai-mock-v1"

    def generate(self, req: TryOnRequest) -> TryOnOutput:
        started = time.monotonic()

        if req.user_image_storage_key and default_storage.exists(req.user_image_storage_key):
            ext = req.user_image_storage_key.rsplit(".", 1)[-1]
            with default_storage.open(req.user_image_storage_key, "rb") as f:
                content = f.read()
        else:
            ext = "png"
            content = _make_placeholder_png()

        target_key = f"tenants/{req.tenant_id}/tryon_result/{req.job_id}.{ext}"
        saved_key = default_storage.save(target_key, ContentFile(content))
        latency_ms = max(1, int((time.monotonic() - started) * 1000))

        return TryOnOutput(
            result_storage_key=saved_key,
            provider=self.name,
            model_name=self.model_name,
            latency_ms=latency_ms,
            cost_usd=Decimal("0.0000"),
            quality_score=0.95,
        )
