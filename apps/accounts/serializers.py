from rest_framework import serializers

from .models import UserConsent


class IdentifyUserSerializer(serializers.Serializer):
    external_user_id = serializers.CharField(max_length=128, trim_whitespace=True)
    consents = serializers.ListField(
        child=serializers.ChoiceField(choices=UserConsent.ConsentType.choices),
        required=False,
        default=list,
    )


class UserConsentSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = UserConsent
        fields = ("consent_type", "granted_at", "revoked_at", "is_active")
