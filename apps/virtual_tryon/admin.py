from django.contrib import admin

from .models import AIModelRun, TryOnJob, TryOnResult


@admin.register(TryOnJob)
class TryOnJobAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "product", "status", "created_at", "completed_at")
    list_filter = ("tenant", "status")


@admin.register(TryOnResult)
class TryOnResultAdmin(admin.ModelAdmin):
    list_display = ("job", "result_storage_key", "quality_score", "created_at")


@admin.register(AIModelRun)
class AIModelRunAdmin(admin.ModelAdmin):
    list_display = ("job", "provider", "model_name", "latency_ms", "cost_usd", "status")
