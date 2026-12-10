from django.urls import path

from .views import UserIdentifyView

urlpatterns = [
    path("users/identify", UserIdentifyView.as_view(), name="user-identify"),
]
