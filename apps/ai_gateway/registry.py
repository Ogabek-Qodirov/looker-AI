from django.conf import settings

from .base import BaseTryOnProvider
from .providers.gemini import GeminiTryOnProvider
from .providers.idm_vton import IdmVtonProvider
from .providers.mock import LocalMockTryOnProvider

_PROVIDERS: dict[str, type[BaseTryOnProvider]] = {
    "local_mock": LocalMockTryOnProvider,
    "gemini": GeminiTryOnProvider,
    "idm_vton": IdmVtonProvider,
}


def get_tryon_provider() -> BaseTryOnProvider:
    name = getattr(settings, "TRYON_PROVIDER", "local_mock")
    provider_cls = _PROVIDERS.get(name)
    if provider_cls is None:
        raise ValueError(f"Unknown TRYON_PROVIDER: {name}")
    return provider_cls()
