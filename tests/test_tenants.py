from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.tenants.models import Tenant, TenantAPIKey

pytestmark = pytest.mark.django_db
URL = "/v1/partners/me"


def make(slug, status=Tenant.Status.ACTIVE, **kw):
    t = Tenant.objects.create(name=slug.title(), slug=slug, status=status)
    key, raw = TenantAPIKey.issue(t, **kw)
    return t, key, raw


def client(raw=None):
    c = APIClient()
    if raw:
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {raw}")
    return c


def test_key_is_stored_hashed_only():
    _, key, raw = make("a")
    assert raw not in (key.key_hash, key.prefix)
    assert len(key.key_hash) == 64 and key.matches(raw)


def test_valid_key_returns_own_tenant():
    t, _, raw = make("a")
    r = client(raw).get(URL)
    assert r.status_code == 200 and r.data["slug"] == "a"
    assert r["X-Request-ID"].startswith("req_")


def test_tenant_isolation():
    _, _, raw_a = make("a")
    make("b")
    assert client(raw_a).get(URL).data["slug"] == "a"


def test_no_or_bad_key_rejected():
    assert client().get(URL).status_code == 401
    assert client("lk_deadbeef_wrong").get(URL).status_code == 401
    assert client("garbage").get(URL).status_code == 401


def test_revoked_and_expired_rejected():
    _, key, raw = make("a")
    key.revoked_at = timezone.now(); key.save()
    assert client(raw).get(URL).status_code == 401
    _, _, raw2 = make("b", expires_at=timezone.now() - timedelta(days=1))
    assert client(raw2).get(URL).status_code == 401


def test_suspended_tenant_blocked():
    _, _, raw = make("a", status=Tenant.Status.SUSPENDED)
    assert client(raw).get(URL).status_code == 403


def test_patch_name_only():
    t, _, raw = make("a")
    r = client(raw).patch(URL, {"name": "New Name", "status": "suspended", "slug": "x"}, format="json")
    t.refresh_from_db()
    assert r.status_code == 200 and t.name == "New Name"
    assert t.status == "active" and t.slug == "a"


def test_health_is_public():
    assert client().get("/health/").status_code == 200
