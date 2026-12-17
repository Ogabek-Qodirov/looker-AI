from django.urls import path

from .views import (
    TryOnJobCancelView,
    TryOnJobDetailView,
    TryOnJobListCreateView,
    TryOnJobResultView,
    TryOnJobTo3DView,
)

urlpatterns = [
    path("try-on/jobs", TryOnJobListCreateView.as_view(), name="tryon-job-list-create"),
    path("try-on/jobs/<uuid:pk>", TryOnJobDetailView.as_view(), name="tryon-job-detail"),
    path("try-on/jobs/<uuid:pk>/result", TryOnJobResultView.as_view(), name="tryon-job-result"),
    path("try-on/jobs/<uuid:pk>/cancel", TryOnJobCancelView.as_view(), name="tryon-job-cancel"),
    path("try-on/jobs/<uuid:pk>/to-3d", TryOnJobTo3DView.as_view(), name="tryon-job-to-3d"),
]
