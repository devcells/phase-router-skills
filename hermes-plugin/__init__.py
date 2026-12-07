"""Phase Router model provider for Hermes Agent.

OpenAI chat completions to https://router.phase.xyz/v1 with PHASE_API_KEY, which Hermes reads and sends; this
plugin never reads it. The model list comes from the public, unauthenticated GET /v1/models. Each answer carries
its price in ``usage.cost`` (USD), which this profile reports to Hermes as the actual cost of the call.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.request
from decimal import Decimal, InvalidOperation
from typing import Any

from providers import register_provider
from providers.base import ProviderProfile

BASE_URL = "https://router.phase.xyz/v1"
# Routing classes: the router picks a model per message. Listed first in the picker.
CLASSES = ("auto", "agentic", "premium", "eco")
_CATALOG_TIMEOUT = 3.0
_RETRY_AFTER = 600.0


def _catalog_base(base_url: str | None) -> str:
    """Only an https endpoint is ever contacted; anything else falls back to Phase Router's own."""
    url = (base_url or "").rstrip("/")
    return url if url.startswith("https://") else BASE_URL


def _fetch(base_url: str, timeout: float) -> dict[str, dict[str, Any]]:
    req = urllib.request.Request(f"{base_url}/models", headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        items = json.loads(resp.read().decode()).get("data") or []
    out: dict[str, dict[str, Any]] = {}
    for m in items:
        if not isinstance(m, dict) or not isinstance(m.get("id"), str):
            continue
        meta = m.get("phase") if isinstance(m.get("phase"), dict) else {}
        if meta.get("kind", "chat") != "chat":
            continue  # embeddings, image, video, audio and rerank models are not chat models
        out[m["id"]] = meta
    return out


class _Catalog:
    """GET {base_url}/models, once per process; a failed fetch is retried after _RETRY_AFTER seconds."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._base_url = ""
        self._models: dict[str, dict[str, Any]] = {}
        self._failed_at = 0.0

    def load(self, base_url: str | None, timeout: float = _CATALOG_TIMEOUT) -> dict[str, dict[str, Any]]:
        base = _catalog_base(base_url)
        with self._lock:
            if self._models and self._base_url == base:
                return self._models
            if self._base_url == base and self._failed_at and time.monotonic() - self._failed_at < _RETRY_AFTER:
                return {}
            self._base_url = base
            try:
                self._models = _fetch(base, min(timeout, _CATALOG_TIMEOUT))
                self._failed_at = 0.0
            except Exception:
                self._models = {}
                self._failed_at = time.monotonic()
            return self._models

    def cached(self) -> dict[str, dict[str, Any]]:
        return self._models


_catalog = _Catalog()


def _label(amount: Decimal) -> str:
    """Exact charge, never rounded to zero: $0.000412 rather than $0.00."""
    if amount == 0:
        return "$0.00"
    if amount >= Decimal("0.01"):
        return f"${amount.quantize(Decimal('0.01'))}"
    return f"${amount.normalize():f}"


class PhaseRouterProfile(ProviderProfile):
    """Model list and context windows from the public catalog; cost of each call from the answer."""

    def fetch_models(self, *, api_key: str | None = None, base_url: str | None = None, timeout: float = 8.0):
        models = _catalog.load(base_url or self.base_url, timeout)
        if not models:
            return None
        classes = [m for m in CLASSES if m in models]
        return classes + sorted(m for m in models if m not in CLASSES)

    def get_model_context_length(self, model: str) -> int | None:
        length = _catalog.cached().get(model, {}).get("context_window")
        return length if isinstance(length, int) and length > 0 else None

    def get_usage_cost(self, model: str, usage: Any) -> Any | None:
        raw = getattr(usage, "raw_usage", None)
        cost = raw.get("cost") if isinstance(raw, dict) else None
        if isinstance(cost, bool) or not isinstance(cost, (int, float, str)):
            return None
        try:
            amount = Decimal(str(cost))
        except InvalidOperation:
            return None
        if not amount.is_finite() or amount < 0:
            return None
        from agent.usage_pricing import CostResult

        return CostResult(
            amount_usd=amount, status="actual", source="provider_cost_api", label=_label(amount),
            notes=("Charged by Phase Router (usage.cost); the signed receipt id is phase.task_id in the answer.",),
        )


phase = PhaseRouterProfile(
    name="phase",
    aliases=("phase-router",),
    display_name="Phase Router",
    description="Phase Router — OpenAI-compatible router for 350+ models; price of each call in the answer",
    signup_url="https://router.phase.xyz/dashboard?utm_source=hermes-plugin&utm_medium=catalog&utm_campaign=distribution",
    # No *_BASE_URL override: the key goes only to Phase Router's own https endpoint.
    env_vars=("PHASE_API_KEY",),
    base_url=BASE_URL,
    auth_type="api_key",
    default_aux_model="eco",
    fallback_models=CLASSES + ("gpt-oss-120b", "deepseek-v3.2"),
    model_capabilities={
        "auto": {"supports_tools": True, "supports_vision": False, "context_window": 262144},
        "eco": {"supports_tools": True, "supports_vision": False, "context_window": 262144},
        "agentic": {"supports_tools": True, "supports_vision": True, "context_window": 1000000},
        "premium": {"supports_tools": True, "supports_vision": True, "context_window": 1000000},
    },
)

register_provider(phase)
