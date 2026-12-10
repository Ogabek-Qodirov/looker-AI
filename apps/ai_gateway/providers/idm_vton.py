from decimal import Decimal
import os
import tempfile
import time
import urllib.request

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from apps.ai_gateway.base import BaseTryOnProvider, TryOnOutput, TryOnRequest


def _materialize_image(storage_key: str, image_url: str, tmp_dir: str, prefix: str) -> str:
    """Write a storage_key or URL image to a temp file path for gradio_client."""
    if storage_key and default_storage.exists(storage_key):
        ext = storage_key.rsplit(".", 1)[-1] if "." in storage_key else "png"
        path = os.path.join(tmp_dir, f"{prefix}.{ext}")
        with default_storage.open(storage_key, "rb") as src, open(path, "wb") as dst:
            dst.write(src.read())
        return path

    if image_url:
        req = urllib.request.Request(image_url, headers={"User-Agent": "LookerAI/1.0"})
        path = os.path.join(tmp_dir, f"{prefix}.jpg")
        with urllib.request.urlopen(req, timeout=20) as resp, open(path, "wb") as dst:
            dst.write(resp.read())
        return path

    raise RuntimeError(f"Missing {prefix} image for IDM-VTON.")


class IdmVtonProvider(BaseTryOnProvider):
    """Free Virtual Try-On provider using Hugging Face Space (yisol/IDM-VTON)."""

    name = "idm_vton"
    model_name = "yisol/IDM-VTON"

    def generate(self, req: TryOnRequest) -> TryOnOutput:
        try:
            from gradio_client import Client, handle_file
        except ImportError as exc:
            raise RuntimeError(
                "gradio_client is not installed. Run: .venv\\Scripts\\pip.exe install gradio_client"
            ) from exc

        hf_token = getattr(settings, "HF_TOKEN", "") or None
        started = time.monotonic()

        with tempfile.TemporaryDirectory() as tmp_dir:
            person_path = _materialize_image(
                req.user_image_storage_key, req.user_image_url, tmp_dir, "person"
            )
            garment_path = _materialize_image(
                req.garment_image_storage_key, req.garment_image_url, tmp_dir, "garment"
            )

            client = Client(
                self.model_name,
                token=hf_token,
                httpx_kwargs={"timeout": 180.0},
            )
            result = client.predict(
                dict={"background": handle_file(person_path), "layers": [], "composite": None},
                garm_img=handle_file(garment_path),
                garment_des=req.product_name or req.category_code or "clothing item",
                is_checked=True,
                is_checked_crop=False,
                denoise_steps=30,
                seed=42,
                api_name="/tryon",
            )

            output_path = result[0]
            ext = output_path.rsplit(".", 1)[-1] if "." in output_path else "png"
            target_key = f"tenants/{req.tenant_id}/tryon_result/{req.job_id}.{ext}"
            with open(output_path, "rb") as f:
                saved_key = default_storage.save(target_key, ContentFile(f.read()))

        latency_ms = max(1, int((time.monotonic() - started) * 1000))
        return TryOnOutput(
            result_storage_key=saved_key,
            provider=self.name,
            model_name=self.model_name,
            latency_ms=latency_ms,
            cost_usd=Decimal("0.0000"),
            quality_score=0.92,
        )
