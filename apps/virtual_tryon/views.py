from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserConsent, UserTenantLink
from apps.avatars.models import Avatar
from apps.catalog.models import Product, ProductVariant

from .models import TryOnJob
from .serializers import TryOnJobCreateSerializer, TryOnJobSerializer, TryOnResultSerializer
from .services import convert_tryon_result_to_3d, execute_tryon_job


class TryOnJobListCreateView(APIView):
    """GET/POST /v1/try-on/jobs — list or create a Virtual Try-On job."""

    def get(self, request):
        qs = TryOnJob.objects.filter(tenant=request.tenant).select_related("result")[:50]
        return Response(TryOnJobSerializer(qs, many=True).data)

    def post(self, request):
        ser = TryOnJobCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        link_qs = UserTenantLink.objects.select_related("user").filter(tenant=request.tenant)
        link = (
            link_qs.filter(user_id=data["user_id"]).first()
            if data.get("user_id")
            else link_qs.filter(external_user_id=data["external_user_id"]).first()
        )
        if link is None:
            raise exceptions.NotFound("User not found for this tenant. Call /v1/users/identify first.")

        has_consent = UserConsent.objects.filter(
            tenant=request.tenant,
            user=link.user,
            consent_type=UserConsent.ConsentType.VIRTUAL_TRYON,
            revoked_at__isnull=True,
        ).exists()
        if not has_consent:
            raise exceptions.PermissionDenied("User has not granted virtual_tryon consent.")

        product = get_object_or_404(Product, pk=data["product_id"], tenant=request.tenant, is_active=True)

        variant = None
        if data.get("variant_id"):
            variant = get_object_or_404(ProductVariant, pk=data["variant_id"], product=product)

        avatar = None
        if data.get("avatar_id"):
            avatar = get_object_or_404(Avatar, pk=data["avatar_id"], tenant=request.tenant, user=link.user)

        job = TryOnJob.objects.create(
            tenant=request.tenant,
            user=link.user,
            avatar=avatar,
            product=product,
            variant=variant,
            status=TryOnJob.Status.QUEUED,
            input_storage_key=data.get("input_storage_key", ""),
            input_image_url=data.get("input_image_url", ""),
            webhook_url=data.get("webhook_url", ""),
        )

        if getattr(settings, "TRYON_EAGER", True):
            job = execute_tryon_job(job.id)

        return Response(TryOnJobSerializer(job).data, status=status.HTTP_201_CREATED)


class TryOnJobDetailView(APIView):
    """GET /v1/try-on/jobs/{id} — retrieve job status and result."""

    def get(self, request, pk):
        job = get_object_or_404(TryOnJob.objects.select_related("result"), pk=pk, tenant=request.tenant)
        return Response(TryOnJobSerializer(job).data)


class TryOnJobResultView(APIView):
    """GET /v1/try-on/jobs/{id}/result — retrieve generated try-on result."""

    def get(self, request, pk):
        job = get_object_or_404(TryOnJob.objects.select_related("result"), pk=pk, tenant=request.tenant)
        if not hasattr(job, "result"):
            return Response(
                {"detail": f"Result not ready (status: {job.status})."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(TryOnResultSerializer(job.result).data)


class TryOnJobCancelView(APIView):
    """POST /v1/try-on/jobs/{id}/cancel — cancel a pending or queued job."""

    def post(self, request, pk):
        job = get_object_or_404(TryOnJob, pk=pk, tenant=request.tenant)
        if job.status in (TryOnJob.Status.COMPLETED, TryOnJob.Status.FAILED, TryOnJob.Status.CANCELLED):
            return Response(
                {"detail": f"Cannot cancel job in status '{job.status}'."},
                status=status.HTTP_409_CONFLICT,
            )
        job.status = TryOnJob.Status.CANCELLED
        job.save(update_fields=["status", "updated_at"])
        return Response(TryOnJobSerializer(job).data)


class TryOnJobTo3DView(APIView):
    """POST /v1/try-on/jobs/{id}/to-3d — convert a completed 2D try-on result into a 3D .glb mesh."""

    def post(self, request, pk):
        job = get_object_or_404(TryOnJob.objects.select_related("result"), pk=pk, tenant=request.tenant)
        if job.status != TryOnJob.Status.COMPLETED or not hasattr(job, "result"):
            return Response(
                {"detail": f"Result not ready (status: {job.status})."},
                status=status.HTTP_409_CONFLICT,
            )

        force = bool(request.data.get("force", False))
        try:
            result = convert_tryon_result_to_3d(job, force=force)
        except Exception as exc:
            return Response(
                {"detail": f"3D conversion failed: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(TryOnResultSerializer(result).data, status=status.HTTP_200_OK)
