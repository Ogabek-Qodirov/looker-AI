from dataclasses import dataclass
import logging
import os
import tempfile
import time

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

logger = logging.getLogger(__name__)

_DEFAULT_PRIMARY_SPACE = "TencentARC/InstantMesh"
_DEFAULT_FALLBACK_SPACES = (
    "tencent/Hunyuan3D-2",
    "VAST-AI/TripoSG",
    "stabilityai/TripoSR",
)

_FALLBACK_ERROR_MARKERS = (
    "quota",
    "zerogpu",
    "exceeded",
    "too many requests",
    "429",
    "rate limit",
    "runtime_error",
    "invalid state",
    "sleeping",
    "capacity",
    "queue is full",
    "gpu",
)


@dataclass(frozen=True)
class ImageTo3DOutput:
    model_3d_storage_key: str
    provider: str
    model_name: str
    latency_ms: int


def _extract_filepath(value) -> str:
    """Extract local file path or URL from a Gradio FileData dict or string."""
    if isinstance(value, dict):
        return value.get("path") or value.get("url") or ""
    return str(value) if value else ""


def _is_fallback_eligible(exc: Exception) -> bool:
    """Return True when an upstream Space failed due to ZeroGPU quota or Space unavailability."""
    msg = str(exc).lower()
    return any(marker in msg for marker in _FALLBACK_ERROR_MARKERS)


def _run_instantmesh(client, handle_file, input_path: str) -> str:
    preprocessed = client.predict(
        input_image=handle_file(input_path),
        do_remove_background=True,
        api_name="/preprocess",
    )
    mv_input = _extract_filepath(preprocessed) or input_path
    client.predict(
        input_image=handle_file(mv_input),
        sample_steps=75,
        sample_seed=42,
        api_name="/generate_mvs",
    )
    mesh_result = client.predict(api_name="/make3d")
    candidate = (
        mesh_result[1]
        if isinstance(mesh_result, (list, tuple)) and len(mesh_result) > 1
        else mesh_result
    )
    return _extract_filepath(candidate)


def _run_hunyuan3d(client, handle_file, input_path: str) -> str:
    result = client.predict(
        caption=None,
        image=handle_file(input_path),
        mv_image_front=None,
        mv_image_back=None,
        mv_image_left=None,
        mv_image_right=None,
        steps=20,
        guidance_scale=5.0,
        seed=1234,
        octree_resolution=256,
        check_box_rembg=True,
        num_chunks=8000,
        randomize_seed=False,
        api_name="/generation_all",
    )
    if isinstance(result, (list, tuple)):
        for item in (result[1] if len(result) > 1 else None, result[0] if result else None):
            path = _extract_filepath(item)
            if path and os.path.exists(path):
                return path
    return _extract_filepath(result)


def _run_triposg(client, handle_file, input_path: str) -> str:
    segmented = client.predict(
        image=handle_file(input_path),
        api_name="/run_segmentation",
    )
    seg_path = _extract_filepath(segmented) or input_path
    mesh = client.predict(
        image=handle_file(seg_path),
        seed=0,
        num_inference_steps=50,
        guidance_scale=7.0,
        simplify=True,
        target_face_num=100000,
        api_name="/image_to_3d",
    )
    return _extract_filepath(mesh)


def _run_triposr(client, handle_file, input_path: str) -> str:
    preprocessed = client.predict(
        handle_file(input_path),
        True,
        0.85,
        api_name="/preprocess",
    )
    proc_path = _extract_filepath(preprocessed) or input_path
    mesh_result = client.predict(
        handle_file(proc_path),
        256,
        api_name="/generate",
    )
    candidate = (
        mesh_result[1]
        if isinstance(mesh_result, (list, tuple)) and len(mesh_result) > 1
        else mesh_result
    )
    return _extract_filepath(candidate)


_SPACE_RUNNERS = {
    "TencentARC/InstantMesh": ("instantmesh", _run_instantmesh),
    "tencent/Hunyuan3D-2": ("hunyuan3d", _run_hunyuan3d),
    "VAST-AI/TripoSG": ("triposg", _run_triposg),
    "stabilityai/TripoSR": ("triposr", _run_triposr),
}


class ImageTo3DService:
    """Image-to-3D mesh generator using Hugging Face Spaces with ZeroGPU quota fallback."""

    def _space_chain(self) -> list[str]:
        primary = getattr(settings, "IMAGE_TO_3D_SPACE", _DEFAULT_PRIMARY_SPACE)
        fallbacks = getattr(settings, "IMAGE_TO_3D_FALLBACK_SPACES", _DEFAULT_FALLBACK_SPACES)
        chain: list[str] = []
        for space_id in [primary, *fallbacks]:
            if space_id and space_id in _SPACE_RUNNERS and space_id not in chain:
                chain.append(space_id)
        return chain

    def generate(self, *, tenant_id: str, job_id: str, image_storage_key: str) -> ImageTo3DOutput:
        try:
            from gradio_client import Client, handle_file
        except ImportError as exc:
            raise RuntimeError(
                "gradio_client is not installed. Run: venv\\Scripts\\pip.exe install gradio_client"
            ) from exc

        if not image_storage_key or not default_storage.exists(image_storage_key):
            raise RuntimeError("Try-on result image not found in storage.")

        hf_token = getattr(settings, "HF_TOKEN", "") or None
        spaces_to_try = self._space_chain()
        started = time.monotonic()

        with tempfile.TemporaryDirectory() as tmp_dir:
            ext = image_storage_key.rsplit(".", 1)[-1] if "." in image_storage_key else "png"
            input_path = os.path.join(tmp_dir, f"tryon_result.{ext}")
            with default_storage.open(image_storage_key, "rb") as src, open(input_path, "wb") as dst:
                dst.write(src.read())

            errors: list[str] = []
            for idx, space_id in enumerate(spaces_to_try):
                provider_name, runner = _SPACE_RUNNERS[space_id]
                try:
                    client = Client(
                        space_id,
                        token=hf_token,
                        verbose=False,
                        httpx_kwargs={"timeout": 240.0},
                    )
                    glb_path = runner(client, handle_file, input_path)
                    if not glb_path or not os.path.exists(glb_path):
                        raise RuntimeError(f"{space_id} did not return a .glb mesh file.")

                    target_key = f"tenants/{tenant_id}/tryon_3d/{job_id}.glb"
                    if default_storage.exists(target_key):
                        default_storage.delete(target_key)
                    with open(glb_path, "rb") as f:
                        saved_key = default_storage.save(target_key, ContentFile(f.read()))

                    latency_ms = max(1, int((time.monotonic() - started) * 1000))
                    return ImageTo3DOutput(
                        model_3d_storage_key=saved_key,
                        provider=provider_name,
                        model_name=space_id,
                        latency_ms=latency_ms,
                    )
                except Exception as exc:
                    errors.append(f"{space_id}: {exc}")
                    has_next = idx < len(spaces_to_try) - 1
                    if has_next and _is_fallback_eligible(exc):
                        logger.warning(
                            "Image-to-3D Space %s failed (%s); falling back to next Space.",
                            space_id,
                            exc,
                        )
                        continue
                    break

        raise RuntimeError("Image-to-3D conversion failed across Spaces: " + " | ".join(errors))


# Backwards-compatible alias
InstantMeshImageTo3DService = ImageTo3DService


def generate_3d_from_tryon_image(tenant_id: str, job_id: str, image_storage_key: str) -> ImageTo3DOutput:
    """Convert a 2D try-on result image into a stored .glb 3D mesh."""
    return ImageTo3DService().generate(
        tenant_id=tenant_id,
        job_id=job_id,
        image_storage_key=image_storage_key,
    )
