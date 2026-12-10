from django.urls import path

from .views import PartnerMeView

urlpatterns = [
    path("partners/me", PartnerMeView.as_view(), name="partner-me"),
]
