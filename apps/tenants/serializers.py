from rest_framework import serializers

from .models import Tenant


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ("id", "name", "slug", "status", "created_at")
        read_only_fields = ("id", "slug", "status", "created_at")
