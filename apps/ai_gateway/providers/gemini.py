import base64
from decimal import Decimal
import json
import mimetypes
import time
import urllib.error
import urllib.request

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from apps.ai_gateway.base import BaseTryOnProvider, TryOnOutput, TryOnRequest

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

_MIME_TO_EXT = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/webp": "webp",
}


def _read_image_b64(storage_key: str, image_url: str) -> tuple[str, str] | None:
    """Load an image from storage or URL and return (mime_type, base64_data)."""
    if storage_key and default_storage.exists(storage_key):
        with default_storage.open(storage_key, "rb") as f:
            raw = f.read()
        mime, _ = mimetypes.guess_type(storage_key)
        return (mime or "image/jpeg"), base64.b64encode(raw).decode("ascii")

    if image_url:
        req = urllib.request.Request(image_url, headers={"User-Agent": "LookerAI/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read()
            mime = resp.headers.get_content_type() or "image/jpeg"
        return mime, base64.b64encode(raw).decode("ascii")

    return None


class GeminiTryOnProvider(BaseTryOnProvider):
    """Virtual Try-On provider powered by Google Gemini image generation API."""

    name = "gemini"

    def generate(self, req: TryOnRequest) -> TryOnOutput:
        api_key = getattr(settings, "GEMINI_API_KEY", "")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")

        model = getattr(settings, "GEMINI_TRYON_MODEL", "gemini-2.5-flash-image")
        person_img = _read_image_b64(req.user_image_storage_key, req.user_image_url)
        if person_img is None:
            raise RuntimeError("User image is required for Gemini Virtual Try-On.")

        garment_img = _read_image_b64(req.garment_image_storage_key, req.garment_image_url)
        garment_desc = req.product_name or req.category_code or "stylish garment"

        if garment_img is not None:
            prompt = (
                f"Virtual try-on task: Dress the person in the first image with the exact "
                f"garment ({garment_desc}) shown in the second image. Preserve the person's "
                f"face, identity, hair, pose, body proportions, and background realistically."
            )
            parts = [
                {"text": prompt},
                {"inlineData": {"mimeType": person_img[0], "data": person_img[1]}},
                {"inlineData": {"mimeType": garment_img[0], "data": garment_img[1]}},
            ]
        else:
            prompt = (
                f"Virtual try-on task: Edit the photo so the person is wearing a realistic "
                f"'{garment_desc}' (category: {req.category_code or 'apparel'}). Preserve the "
                f"person's face, identity, hair, pose, and background naturally."
            )
            parts = [
                {"text": prompt},
                {"inlineData": {"mimeType": person_img[0], "data": person_img[1]}},
            ]

        payload = json.dumps(
            {
                "contents": [{"parts": parts}],
                "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
            }
        ).encode("utf-8")

        url = f"{GEMINI_API_BASE}/{model}:generateContent"
        http_req = urllib.request.Request(
            url,
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
        )

        started = time.monotonic()
        try:
            with urllib.request.urlopen(http_req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Gemini API HTTP {exc.code}: {err_body}") from exc

        latency_ms = max(1, int((time.monotonic() - started) * 1000))

        image_b64 = None
        mime_type = "image/png"
        for cand in body.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                if "inlineData" in part:
                    image_b64 = part["inlineData"].get("data")
                    mime_type = part["inlineData"].get("mimeType", "image/png")
                    break
            if image_b64:
                break

        if not image_b64:
            raise RuntimeError(f"Gemini did not return an image: {json.dumps(body)[:400]}")

        ext = _MIME_TO_EXT.get(mime_type, "png")
        target_key = f"tenants/{req.tenant_id}/tryon_result/{req.job_id}.{ext}"
        saved_key = default_storage.save(target_key, ContentFile(base64.b64decode(image_b64)))

        return TryOnOutput(
            result_storage_key=saved_key,
            provider=self.name,
            model_name=model,
            latency_ms=latency_ms,
            cost_usd=Decimal("0.0390"),
            quality_score=0.95,
        )
