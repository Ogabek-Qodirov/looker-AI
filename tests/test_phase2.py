from django.core.files.uploadedfile import SimpleUploadedFile
import pytest
from rest_framework.test import APIClient

from apps.catalog.models import ProductSyncLog
from apps.tenants.models import Tenant, TenantAPIKey

pytestmark = pytest.mark.django_db

PNG_1X1 = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00"
    b"\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def make_client(slug: str) -> tuple[Tenant, APIClient]:
    tenant = Tenant.objects.create(name=slug.title(), slug=slug, status=Tenant.Status.ACTIVE)
    _, raw_key = TenantAPIKey.issue(tenant)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {raw_key}")
    return tenant, client


def test_identify_user_idempotent_and_isolated():
    _, client_a = make_client("alpha")
    _, client_b = make_client("beta")

    r1 = client_a.post(
        "/v1/users/identify",
        {"external_user_id": "u_100", "consents": ["virtual_tryon"]},
        format="json",
    )
    assert r1.status_code == 201
    assert r1.data["created"] is True
    assert r1.data["consents"][0]["consent_type"] == "virtual_tryon"

    # Second call for same tenant+external_user_id returns same internal user_id
    r2 = client_a.post("/v1/users/identify", {"external_user_id": "u_100"}, format="json")
    assert r2.status_code == 200
    assert r2.data["created"] is False
    assert r2.data["user_id"] == r1.data["user_id"]

    # Different tenant with same external_user_id gets its own user_id
    r3 = client_b.post("/v1/users/identify", {"external_user_id": "u_100"}, format="json")
    assert r3.status_code == 201
    assert r3.data["user_id"] != r1.data["user_id"]


def test_media_upload_valid_and_invalid(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    tenant, client = make_client("alpha")

    valid_img = SimpleUploadedFile("shirt.png", PNG_1X1, content_type="image/png")
    r_ok = client.post("/v1/media/upload", {"file": valid_img, "purpose": "product"}, format="multipart")
    assert r_ok.status_code == 201
    assert r_ok.data["storage_key"].startswith(f"tenants/{tenant.id}/product/")
    assert r_ok.data["content_type"] == "image/png"

    bad_file = SimpleUploadedFile("bad.txt", b"not-an-image", content_type="text/plain")
    r_bad = client.post("/v1/media/upload", {"file": bad_file}, format="multipart")
    assert r_bad.status_code == 400


def test_product_upsert_normalization_and_isolation():
    _, client_a = make_client("alpha")
    _, client_b = make_client("beta")

    payload = {
        "external_product_id": "sku-900",
        "name": "White Cotton Tee",
        "category": "футболка",
        "price": "199000.00",
        "variants": [
            {"sku": "sku-900-M-WHT", "size": "M", "color": "White", "stock_quantity": 12},
            {"sku": "sku-900-L-WHT", "size": "L", "color": "White", "stock_quantity": 5},
        ],
        "images": [
            {"image_type": "front", "source_url": "https://cdn.example.com/tee.jpg"},
        ],
    }

    r_create = client_a.post("/v1/products", payload, format="json")
    assert r_create.status_code == 201
    assert r_create.data["category"]["code"] == "T_SHIRT"
    assert len(r_create.data["variants"]) == 2
    product_id = r_create.data["id"]

    # Upsert same external_product_id updates rather than duplicating
    payload["price"] = "210000.00"
    r_update = client_a.post("/v1/products", payload, format="json")
    assert r_update.status_code == 200
    assert r_update.data["id"] == product_id
    assert r_update.data["price"] == "210000.00"

    # Tenant B cannot see, read, patch, or delete Tenant A's product
    assert client_b.get("/v1/products").data["count"] == 0
    assert client_b.get(f"/v1/products/{product_id}").status_code == 404
    assert client_b.patch(f"/v1/products/{product_id}", {"name": "Hacked"}, format="json").status_code == 404
    assert client_b.delete(f"/v1/products/{product_id}").status_code == 404


def test_bulk_and_sync_catalog():
    tenant, client = make_client("alpha")

    r_bulk = client.post(
        "/v1/products/bulk",
        {
            "products": [
                {"external_product_id": "p1", "name": "Slim Jeans", "category": "jeans", "price": "350000"},
                {"external_product_id": "p2", "name": "Black Hoodie", "category": "Hoodie", "price": "280000"},
            ]
        },
        format="json",
    )
    assert r_bulk.status_code == 200
    assert r_bulk.data["status"] == "completed"
    assert r_bulk.data["created_count"] == 2
    assert r_bulk.data["updated_count"] == 0

    r_sync = client.post(
        "/v1/products/sync",
        {
            "products": [
                {"external_product_id": "p1", "name": "Slim Jeans v2", "category": "jeans", "price": "360000"},
                {"external_product_id": "p3"},
            ]
        },
        format="json",
    )
    assert r_sync.status_code == 200
    assert r_sync.data["status"] == "partial"
    assert r_sync.data["updated_count"] == 1
    assert len(r_sync.data["errors"]) == 1
    assert ProductSyncLog.objects.filter(tenant=tenant).count() == 2


def test_product_3d_model_fields_and_serialization(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    _, client = make_client("alpha")

    payload = {
        "external_product_id": "tee-3d",
        "name": "3D Cotton Tee",
        "category": "t-shirt",
        "price": "199000.00",
        "model_3d_url": "https://cdn.example.com/models/tee.glb",
        "variants": [
            {
                "sku": "tee-3d-M",
                "size": "M",
                "stock_quantity": 5,
                "model_3d_url": "https://cdn.example.com/models/tee-m.glb",
            }
        ],
    }
    r_create = client.post("/v1/products", payload, format="json")
    assert r_create.status_code == 201
    assert r_create.data["model_3d_url"] == "https://cdn.example.com/models/tee.glb"
    assert r_create.data["variants"][0]["model_3d_url"] == "https://cdn.example.com/models/tee-m.glb"

    # Uploaded .glb file on Product takes precedence in exposed model_3d_url
    from apps.catalog.models import Product

    product = Product.objects.get(pk=r_create.data["id"])
    product.model_3d.save("sample.glb", SimpleUploadedFile("sample.glb", b"glTF\x02\x00\x00\x00"), save=True)
    r_get = client.get(f"/v1/products/{product.id}")
    assert r_get.status_code == 200
    assert r_get.data["model_3d_url"].endswith(".glb")
