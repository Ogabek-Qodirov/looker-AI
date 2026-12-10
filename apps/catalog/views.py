from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Product, ProductSyncLog
from .serializers import ProductPatchSerializer, ProductSerializer, ProductUpsertSerializer
from .services import upsert_product


class CatalogPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class ProductListCreateView(APIView):
    """GET/POST /v1/products — list or upsert a tenant's product."""

    def get(self, request):
        qs = (
            Product.objects.filter(tenant=request.tenant)
            .select_related("category")
            .prefetch_related("variants", "images")
        )
        if ext_id := request.query_params.get("external_product_id"):
            qs = qs.filter(external_product_id=ext_id)
        if cat := request.query_params.get("category"):
            qs = qs.filter(category__code=cat.upper())
        if (active := request.query_params.get("is_active")) in ("true", "false"):
            qs = qs.filter(is_active=(active == "true"))

        paginator = CatalogPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(ProductSerializer(page, many=True).data)

    def post(self, request):
        ser = ProductUpsertSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        product, created = upsert_product(request.tenant, ser.validated_data)
        return Response(
            ProductSerializer(product).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ProductDetailView(APIView):
    """GET/PATCH/DELETE /v1/products/{id} — strictly scoped to request.tenant."""

    def _get_product(self, request, pk):
        return get_object_or_404(
            Product.objects.select_related("category").prefetch_related("variants", "images"),
            pk=pk,
            tenant=request.tenant,
        )

    def get(self, request, pk):
        return Response(ProductSerializer(self._get_product(request, pk)).data)

    def patch(self, request, pk):
        product = self._get_product(request, pk)
        ser = ProductPatchSerializer(product, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ProductSerializer(product).data)

    def delete(self, request, pk):
        product = self._get_product(request, pk)
        product.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class _BatchSyncBaseView(APIView):
    sync_type = ProductSyncLog.SyncType.BULK
    max_items = 100

    def post(self, request):
        items = request.data.get("products")
        if not isinstance(items, list) or not items:
            return Response(
                {"detail": "Request body must include a non-empty 'products' list."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(items) > self.max_items:
            return Response(
                {"detail": f"Maximum {self.max_items} products per request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        created_count = 0
        updated_count = 0
        errors = []

        for idx, raw_item in enumerate(items):
            ser = ProductUpsertSerializer(data=raw_item)
            try:
                ser.is_valid(raise_exception=True)
                _, created = upsert_product(request.tenant, ser.validated_data)
                if created:
                    created_count += 1
                else:
                    updated_count += 1
            except serializers.ValidationError as exc:
                errors.append({"index": idx, "errors": exc.detail})

        if errors and (created_count + updated_count) == 0:
            sync_status = ProductSyncLog.Status.FAILED
        elif errors:
            sync_status = ProductSyncLog.Status.PARTIAL
        else:
            sync_status = ProductSyncLog.Status.COMPLETED

        log = ProductSyncLog.objects.create(
            tenant=request.tenant,
            sync_type=self.sync_type,
            status=sync_status,
            total_items=len(items),
            created_count=created_count,
            updated_count=updated_count,
            errors=errors,
        )

        http_status = status.HTTP_400_BAD_REQUEST if sync_status == ProductSyncLog.Status.FAILED else status.HTTP_200_OK
        return Response(
            {
                "sync_id": str(log.id),
                "status": log.status,
                "total_items": log.total_items,
                "created_count": log.created_count,
                "updated_count": log.updated_count,
                "errors": log.errors,
            },
            status=http_status,
        )


class ProductBulkView(_BatchSyncBaseView):
    """POST /v1/products/bulk — bulk import up to 100 products."""

    sync_type = ProductSyncLog.SyncType.BULK


class ProductSyncView(_BatchSyncBaseView):
    """POST /v1/products/sync — incremental catalog sync."""

    sync_type = ProductSyncLog.SyncType.SYNC
