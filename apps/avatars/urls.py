from django.urls import path

from .views import AvatarDetailView, AvatarListCreateView

urlpatterns = [
    path("avatars", AvatarListCreateView.as_view(), name="avatar-list-create"),
    path("avatars/<uuid:pk>", AvatarDetailView.as_view(), name="avatar-detail"),
]
