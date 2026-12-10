from django.urls import path

from .views import ProductBulkView, ProductDetailView, ProductListCreateView, ProductSyncView

urlpatterns = [
    path("products", ProductListCreateView.as_view(), name="product-list-create"),
    path("products/bulk", ProductBulkView.as_view(), name="product-bulk"),
    path("products/sync", ProductSyncView.as_view(), name="product-sync"),
    path("products/<uuid:pk>", ProductDetailView.as_view(), name="product-detail"),
]
