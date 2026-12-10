from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import TenantSerializer


class PartnerMeView(APIView):
    """GET/PATCH /v1/partners/me — a tenant sees and edits only itself."""

    def get(self, request):
        return Response(TenantSerializer(request.tenant).data)

    def patch(self, request):
        ser = TenantSerializer(request.tenant, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)
