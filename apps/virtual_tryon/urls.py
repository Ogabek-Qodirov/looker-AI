from django.urls import path

from .views import (
    TryOnJobCancelView,
    TryOnJobDetailView,
    TryOnJobListCreateView,
    TryOnJobResultView,
)

urlpatterns = [
    path("try-on/jobs", TryOnJobListCreateView.as_view(), name="tryon-job-list-create"),
    path("try-on/jobs/<uuid:pk>", TryOnJobDetailView.as_view(), name="tryon-job-detail"),
    path("try-on/jobs/<uuid:pk>/result", TryOnJobResultView.as_view(), name="tryon-job-result"),
    path("try-on/jobs/<uuid:pk>/cancel", TryOnJobCancelView.as_view(), name="tryon-job-cancel"),
]
