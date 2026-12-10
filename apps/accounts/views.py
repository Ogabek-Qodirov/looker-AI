from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import EndUser, UserConsent, UserTenantLink
from .serializers import IdentifyUserSerializer, UserConsentSerializer


class UserIdentifyView(APIView):
    """POST /v1/users/identify — idempotently link a partner user and record consents."""

    @transaction.atomic
    def post(self, request):
        ser = IdentifyUserSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        external_user_id = ser.validated_data["external_user_id"]
        consent_types = ser.validated_data["consents"]

        link = (
            UserTenantLink.objects.select_related("user")
            .filter(tenant=request.tenant, external_user_id=external_user_id)
            .first()
        )
        created = False
        if link is None:
            user = EndUser.objects.create()
            link = UserTenantLink.objects.create(
                user=user,
                tenant=request.tenant,
                external_user_id=external_user_id,
            )
            created = True
        else:
            user = link.user

        now = timezone.now()
        for consent_type in consent_types:
            UserConsent.objects.update_or_create(
                tenant=request.tenant,
                user=user,
                consent_type=consent_type,
                defaults={"granted_at": now, "revoked_at": None},
            )

        active_consents = UserConsent.objects.filter(
            tenant=request.tenant,
            user=user,
            revoked_at__isnull=True,
        )
        return Response(
            {
                "user_id": str(user.id),
                "external_user_id": link.external_user_id,
                "created": created,
                "consents": UserConsentSerializer(active_consents, many=True).data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
