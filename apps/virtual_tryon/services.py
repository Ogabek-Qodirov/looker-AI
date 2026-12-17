from django.core.files.storage import default_storage
from django.utils import timezone

from apps.ai_gateway.base import TryOnRequest
from apps.ai_gateway.img_to_3d import generate_3d_from_tryon_image
from apps.ai_gateway.registry import get_tryon_provider

from .models import AIModelRun, TryOnJob, TryOnResult


def _resolve_user_image(job: TryOnJob) -> tuple[str, str]:
    if job.input_storage_key or job.input_image_url:
        return job.input_storage_key, job.input_image_url
    if job.avatar_id:
        asset = job.avatar.assets.first()
        if asset:
            return asset.storage_key, asset.source_url
    return "", ""


def _resolve_garment_image(job: TryOnJob) -> tuple[str, str]:
    image = job.product.images.first()
    if image:
        return image.storage_key, image.source_url
    return "", ""


def execute_tryon_job(job_id) -> TryOnJob:
    """Execute a TryOnJob via the configured AI Gateway provider."""
    job = (
        TryOnJob.objects.select_related("product__category", "avatar")
        .prefetch_related("product__images", "avatar__assets")
        .get(pk=job_id)
    )
    if job.status == TryOnJob.Status.CANCELLED:
        return job

    job.status = TryOnJob.Status.PROCESSING
    job.save(update_fields=["status", "updated_at"])

    user_key, user_url = _resolve_user_image(job)
    garment_key, garment_url = _resolve_garment_image(job)
    category_code = job.product.category.code if job.product.category else ""

    req = TryOnRequest(
        job_id=str(job.id),
        tenant_id=str(job.tenant_id),
        user_image_storage_key=user_key,
        user_image_url=user_url,
        garment_image_storage_key=garment_key,
        garment_image_url=garment_url,
        product_name=job.product.name,
        category_code=category_code,
    )

    try:
        output = get_tryon_provider().generate(req)
        TryOnResult.objects.update_or_create(
            job=job,
            defaults={
                "result_storage_key": output.result_storage_key,
                "quality_score": output.quality_score,
            },
        )
        AIModelRun.objects.create(
            job=job,
            provider=output.provider,
            model_name=output.model_name,
            latency_ms=output.latency_ms,
            cost_usd=output.cost_usd,
            status="completed",
        )
        job.status = TryOnJob.Status.COMPLETED
        job.completed_at = timezone.now()
        job.save(update_fields=["status", "completed_at", "updated_at"])
    except Exception as exc:
        AIModelRun.objects.create(
            job=job,
            provider="unknown",
            model_name="unknown",
            status="failed",
        )
        job.status = TryOnJob.Status.FAILED
        job.error_message = str(exc)
        job.save(update_fields=["status", "error_message", "updated_at"])

    return job


def convert_tryon_result_to_3d(job: TryOnJob, *, force: bool = False) -> TryOnResult:
    """Generate and persist a .glb 3D mesh from an existing completed TryOnResult."""
    result = job.result
    if (
        not force
        and result.model_3d_storage_key
        and default_storage.exists(result.model_3d_storage_key)
    ):
        return result

    output = generate_3d_from_tryon_image(
        tenant_id=str(job.tenant_id),
        job_id=str(job.id),
        image_storage_key=result.result_storage_key,
    )
    result.model_3d_storage_key = output.model_3d_storage_key
    result.save(update_fields=["model_3d_storage_key", "updated_at"])

    AIModelRun.objects.create(
        job=job,
        provider=output.provider,
        model_name=output.model_name,
        latency_ms=output.latency_ms,
        cost_usd=0,
        status="completed",
    )
    return result
