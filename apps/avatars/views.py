from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserTenantLink

from .models import Avatar, AvatarAsset
from .serializers import AvatarCreateSerializer, AvatarSerializer


class AvatarListCreateView(APIView):
    """GET/POST /v1/avatars — list or create a tenant-scoped user avatar."""

    def get(self, request):
        qs = Avatar.objects.filter(tenant=request.tenant).prefetch_related("assets")
        if user_id := request.query_params.get("user_id"):
            qs = qs.filter(user_id=user_id)
        return Response(AvatarSerializer(qs, many=True).data)

    @transaction.atomic
    def post(self, request):
        ser = AvatarCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        link_qs = UserTenantLink.objects.select_related("user").filter(tenant=request.tenant)
        if data.get("user_id"):
            link = link_qs.filter(user_id=data["user_id"]).first()
        else:
            link = link_qs.filter(external_user_id=data["external_user_id"]).first()

        if link is None:
            raise exceptions.NotFound("User not found for this tenant. Call /v1/users/identify first.")

        avatar = Avatar.objects.create(
            tenant=request.tenant,
            user=link.user,
            avatar_type=data["avatar_type"],
            status=Avatar.Status.READY,
            height_cm=data.get("height_cm"),
            weight_kg=data.get("weight_kg"),
            metadata=data.get("metadata", {}),
        )

        if data.get("storage_key") or data.get("source_url"):
            AvatarAsset.objects.create(
                avatar=avatar,
                asset_type=AvatarAsset.AssetType.FRONT_PHOTO,
                storage_key=data.get("storage_key", ""),
                source_url=data.get("source_url", ""),
            )

        return Response(AvatarSerializer(avatar).data, status=status.HTTP_201_CREATED)


class AvatarDetailView(APIView):
    """GET/DELETE /v1/avatars/{id} — strictly scoped to request.tenant."""

    def get(self, request, pk):
        avatar = get_object_or_404(
            Avatar.objects.prefetch_related("assets"), pk=pk, tenant=request.tenant
        )
        return Response(AvatarSerializer(avatar).data)

    def delete(self, request, pk):
        avatar = get_object_or_404(Avatar, pk=pk, tenant=request.tenant)
        avatar.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
