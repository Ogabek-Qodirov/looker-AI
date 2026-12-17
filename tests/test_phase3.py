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
    r_demo = c.get("/")
    assert r_demo.status_code == 200
    body = r_demo.content.decode("utf-8")
    assert "<model-viewer" in body
    assert "3D Kiyim Ko‘rish (360°)" in body
    assert "3D modelga aylantirish" in body
    assert "active3DModelUrl" in body
    assert "Developer Mode / API" in body
    assert "addProductModal" in body
    assert "compareRange" in body
    assert "downloadTryOnResult" in body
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


def test_tryon_to_3d_conversion_and_isolation(settings, tmp_path, monkeypatch):
    from django.core.files.base import ContentFile
    from django.core.files.storage import default_storage
    from apps.ai_gateway.img_to_3d import ImageTo3DOutput

    settings.MEDIA_ROOT = tmp_path
    tenant, client = make_client("alpha")
    _, client_b = make_client("beta")

    r_user = client.post(
        "/v1/users/identify",
        {"external_user_id": "u3d", "consents": ["virtual_tryon"]},
        format="json",
    )
    photo = SimpleUploadedFile("person.png", PNG_1X1, content_type="image/png")
    r_media = client.post("/v1/media/upload", {"file": photo, "purpose": "avatar"}, format="multipart")
    r_prod = client.post(
        "/v1/products",
        {"external_product_id": "tee-3d-conv", "name": "Tee", "category": "t-shirt"},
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
    assert r_job.data["result"]["model_3d_url"] == ""
    job_id = r_job.data["id"]

    calls = []

    def fake_generate_3d(tenant_id, job_id, image_storage_key):
        calls.append((tenant_id, job_id, image_storage_key))
        saved_key = default_storage.save(
            f"tenants/{tenant_id}/tryon_3d/{job_id}.glb",
            ContentFile(b"glTF\x02\x00\x00\x00"),
        )
        return ImageTo3DOutput(
            model_3d_storage_key=saved_key,
            provider="instantmesh",
            model_name="TencentARC/InstantMesh",
            latency_ms=123,
        )

    monkeypatch.setattr("apps.virtual_tryon.services.generate_3d_from_tryon_image", fake_generate_3d)

    r_3d = client.post(f"/v1/try-on/jobs/{job_id}/to-3d", {}, format="json")
    assert r_3d.status_code == 200
    assert r_3d.data["model_3d_storage_key"].endswith(".glb")
    assert r_3d.data["model_3d_url"].endswith(".glb")
    assert len(calls) == 1
    assert AIModelRun.objects.filter(job_id=job_id, provider="instantmesh", status="completed").exists()

    # Subsequent call reuses existing stored .glb without re-invoking the HF Space
    r_3d_cached = client.post(f"/v1/try-on/jobs/{job_id}/to-3d", {}, format="json")
    assert r_3d_cached.status_code == 200
    assert len(calls) == 1

    # Tenant B cannot trigger 3D conversion for Tenant A's job
    assert client_b.post(f"/v1/try-on/jobs/{job_id}/to-3d", {}, format="json").status_code == 404


def test_img_to_3d_falls_back_on_zerogpu_quota_exceeded(settings, tmp_path, monkeypatch):
    import sys
    import types
    from django.core.files.base import ContentFile
    from django.core.files.storage import default_storage
    from apps.ai_gateway.img_to_3d import generate_3d_from_tryon_image

    settings.MEDIA_ROOT = tmp_path
    settings.HF_TOKEN = "hf_test_token"
    img_key = default_storage.save("tenants/t1/tryon_result/j1.png", ContentFile(PNG_1X1))

    out_glb = tmp_path / "fallback_mesh.glb"
    out_glb.write_bytes(b"glTF\x02\x00\x00\x00")

    attempted_spaces = []
    tokens_seen = []

    class FakeClient:
        def __init__(self, space_id, token=None, verbose=False, httpx_kwargs=None):
            self.space_id = space_id
            attempted_spaces.append(space_id)
            tokens_seen.append(token)

        def predict(self, *args, api_name=None, **kwargs):
            if self.space_id == "TencentARC/InstantMesh" and api_name == "/generate_mvs":
                raise RuntimeError("You have exceeded your ZeroGPU quota.")
            if self.space_id == "TencentARC/InstantMesh" and api_name == "/preprocess":
                return {"path": str(tmp_path / "pre.png")}
            if self.space_id == "tencent/Hunyuan3D-2" and api_name == "/generation_all":
                return (str(out_glb), str(out_glb), "<html/>", {}, 1234)
            raise AssertionError(f"Unexpected call: {self.space_id} {api_name}")

    (tmp_path / "pre.png").write_bytes(PNG_1X1)
    fake_gradio = types.SimpleNamespace(Client=FakeClient, handle_file=lambda p: p)
    monkeypatch.setitem(sys.modules, "gradio_client", fake_gradio)

    out = generate_3d_from_tryon_image("t1", "j1", img_key)
    assert attempted_spaces == ["TencentARC/InstantMesh", "tencent/Hunyuan3D-2"]
    assert tokens_seen == ["hf_test_token", "hf_test_token"]
    assert out.provider == "hunyuan3d"
    assert out.model_name == "tencent/Hunyuan3D-2"
    assert default_storage.exists(out.model_3d_storage_key)
