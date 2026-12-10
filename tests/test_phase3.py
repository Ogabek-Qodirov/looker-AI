from django.core.files.uploadedfile import SimpleUploadedFile
import pytest
from rest_framework.test import APIClient

from apps.tenants.models import Tenant, TenantAPIKey
from apps.virtual_tryon.models import AIModelRun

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


def test_end_to_end_virtual_tryon_pipeline(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    tenant, client = make_client("alpha")
    _, client_b = make_client("beta")

    # 1. Identify user with virtual_tryon consent
    r_user = client.post(
        "/v1/users/identify",
        {"external_user_id": "buyer_1", "consents": ["virtual_tryon"]},
        format="json",
    )
    assert r_user.status_code == 201
    user_id = r_user.data["user_id"]

    # 2. Upload user photo & create avatar
    photo = SimpleUploadedFile("person.png", PNG_1X1, content_type="image/png")
    r_media = client.post("/v1/media/upload", {"file": photo, "purpose": "avatar"}, format="multipart")
    assert r_media.status_code == 201

    r_avatar = client.post(
        "/v1/avatars",
        {"user_id": user_id, "avatar_type": "photo", "storage_key": r_media.data["storage_key"]},
        format="json",
    )
    assert r_avatar.status_code == 201
    avatar_id = r_avatar.data["id"]

    # 3. Create product
    r_prod = client.post(
        "/v1/products",
        {"external_product_id": "tee-1", "name": "White Tee", "category": "t-shirt", "price": "150000"},
        format="json",
    )
    assert r_prod.status_code == 201
    product_id = r_prod.data["id"]

    # 4. Run try-on job
    r_job = client.post(
        "/v1/try-on/jobs",
        {"user_id": user_id, "avatar_id": avatar_id, "product_id": product_id},
        format="json",
    )
    assert r_job.status_code == 201
    assert r_job.data["status"] == "completed"
    assert r_job.data["result"]["result_storage_key"].startswith(f"tenants/{tenant.id}/tryon_result/")
    job_id = r_job.data["id"]

    # 5. Fetch result & verify telemetry
    r_res = client.get(f"/v1/try-on/jobs/{job_id}/result")
    assert r_res.status_code == 200
    assert AIModelRun.objects.filter(job_id=job_id, provider="local_mock", status="completed").exists()

    # 6. Tenant B cannot access Tenant A's avatar or job
    assert client_b.get(f"/v1/avatars/{avatar_id}").status_code == 404
    assert client_b.get(f"/v1/try-on/jobs/{job_id}").status_code == 404


def test_tryon_requires_consent(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    _, client = make_client("alpha")

    r_user = client.post("/v1/users/identify", {"external_user_id": "no_consent_user"}, format="json")
    user_id = r_user.data["user_id"]
    r_prod = client.post(
        "/v1/products",
        {"external_product_id": "p1", "name": "Shirt", "category": "shirt"},
        format="json",
    )

    r_job = client.post(
        "/v1/try-on/jobs",
        {
            "user_id": user_id,
            "product_id": r_prod.data["id"],
            "input_image_url": "https://cdn.example.com/user.jpg",
        },
        format="json",
    )
    assert r_job.status_code == 403


def test_demo_and_docs_pages_load():
    c = APIClient()
    assert c.get("/").status_code == 200
    assert c.get("/docs/").status_code == 200


def test_gemini_provider_with_mocked_http(settings, tmp_path, monkeypatch):
    import base64
    import io
    import json

    settings.MEDIA_ROOT = tmp_path
    settings.TRYON_PROVIDER = "gemini"
    settings.GEMINI_API_KEY = "test-key"

    fake_resp = json.dumps(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "inlineData": {
                                    "mimeType": "image/png",
                                    "data": base64.b64encode(PNG_1X1).decode("ascii"),
                                }
                            }
                        ]
                    }
                }
            ]
        }
    ).encode("utf-8")

    class FakeHTTPResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=60: FakeHTTPResponse(fake_resp))

    tenant, client = make_client("alpha")
    r_user = client.post(
        "/v1/users/identify",
        {"external_user_id": "g_user", "consents": ["virtual_tryon"]},
        format="json",
    )
    photo = SimpleUploadedFile("person.png", PNG_1X1, content_type="image/png")
    r_media = client.post("/v1/media/upload", {"file": photo, "purpose": "avatar"}, format="multipart")
    r_prod = client.post(
        "/v1/products",
        {"external_product_id": "g-tee", "name": "Blue Tee", "category": "t-shirt"},
        format="json",
    )
    r_job = client.post(
        "/v1/try-on/jobs",
        {
            "user_id": r_user.data["user_id"],
            "input_storage_key": r_media.data["storage_key"],
            "product_id": r_prod.data["id"],
        },
        format="json",
    )
    assert r_job.status_code == 201
    assert r_job.data["status"] == "completed"
    assert AIModelRun.objects.filter(job_id=r_job.data["id"], provider="gemini").exists()
