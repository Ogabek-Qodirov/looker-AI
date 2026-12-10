from django.contrib import admin

from .models import Product, ProductCategory, ProductImage, ProductSyncLog, ProductVariant


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "parent")
    search_fields = ("code", "name")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("tenant", "external_product_id", "name", "category", "price", "currency", "is_active")
    list_filter = ("tenant", "category", "is_active")
    search_fields = ("external_product_id", "name", "brand")


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("tenant", "product", "sku", "size", "color", "stock_quantity", "is_active")
    list_filter = ("tenant", "is_active")


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("tenant", "product", "image_type", "storage_key", "sort_order")


@admin.register(ProductSyncLog)
class ProductSyncLogAdmin(admin.ModelAdmin):
    list_display = ("tenant", "sync_type", "status", "total_items", "created_count", "updated_count", "created_at")
    list_filter = ("tenant", "sync_type", "status")
