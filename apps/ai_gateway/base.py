from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class TryOnRequest:
    job_id: str
    tenant_id: str
    user_image_storage_key: str = ""
    user_image_url: str = ""
    garment_image_storage_key: str = ""
    garment_image_url: str = ""
    product_name: str = ""
    category_code: str = ""
    params: dict = field(default_factory=dict)


@dataclass(frozen=True)
class TryOnOutput:
    result_storage_key: str
    provider: str
    model_name: str
    latency_ms: int
    cost_usd: Decimal = Decimal("0.0000")
    quality_score: float = 1.0


class BaseTryOnProvider(ABC):
    """Abstract interface for all Virtual Try-On AI providers."""

    name: str = "base"

    @abstractmethod
    def generate(self, req: TryOnRequest) -> TryOnOutput:
        """Run virtual try-on inference and return stored result metadata."""
