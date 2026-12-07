"""Tests for the Phase Router provider profile, with a mocked catalog: no network, no charges.

Run inside a Hermes Agent environment (the plugin imports `providers`), from the repository root:
    pytest --import-mode=importlib hermes-plugin/tests
"""
import importlib.util
import io
import json
import sys
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "phase_router_hermes", Path(__file__).resolve().parents[1] / "__init__.py"
)
plugin = importlib.util.module_from_spec(_SPEC)
sys.modules["phase_router_hermes"] = plugin
_SPEC.loader.exec_module(plugin)

CATALOG = {
    "object": "list",
    "data": [
        {"id": "gpt-oss-120b", "phase": {"kind": "chat", "context_window": 131072}},
        {"id": "auto", "phase": {"kind": "chat", "context_window": 262144}},
        {"id": "eco", "phase": {"kind": "chat", "context_window": 262144}},
        {"id": "text-embedding-3-small", "phase": {"kind": "embeddings"}},
        {"id": "flux-schnell", "phase": {"kind": "image"}},
        {"id": "a-model", "phase": {"kind": "chat"}},
        {"bad": "entry"},
    ],
}


@pytest.fixture
def catalog(monkeypatch):
    calls = []

    def fake_urlopen(req, timeout):
        calls.append((req.full_url, dict(req.header_items()), timeout))
        return io.BytesIO(json.dumps(CATALOG).encode())

    monkeypatch.setattr(plugin.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(plugin, "_catalog", plugin._Catalog())
    return calls


def test_profile_registered():
    from providers import get_provider_profile

    for name in ("phase", "phase-router"):
        p = get_provider_profile(name)
        assert p is not None and p.name == "phase"
        assert p.base_url == "https://router.phase.xyz/v1"
        assert p.env_vars == ("PHASE_API_KEY",)


def test_models_chat_only_classes_first(catalog):
    models = plugin.phase.fetch_models(api_key="phk_secret")
    assert models == ["auto", "eco", "a-model", "gpt-oss-120b"]
    url, headers, _ = catalog[0]
    assert url == "https://router.phase.xyz/v1/models"
    assert not any(k.lower() == "authorization" for k in headers)  # the catalog fetch never carries the key


def test_catalog_fetched_once(catalog):
    plugin.phase.fetch_models()
    plugin.phase.fetch_models()
    assert len(catalog) == 1


@pytest.mark.parametrize("base", ["http://router.phase.xyz/v1", "ftp://x", "", None])
def test_non_https_base_never_contacted(catalog, base):
    plugin.phase.fetch_models(base_url=base)
    assert catalog[0][0].startswith("https://router.phase.xyz/")


def test_failed_fetch_returns_none_and_waits(monkeypatch):
    n = []

    def boom(req, timeout):
        n.append(1)
        raise OSError("down")

    monkeypatch.setattr(plugin.urllib.request, "urlopen", boom)
    monkeypatch.setattr(plugin, "_catalog", plugin._Catalog())
    assert plugin.phase.fetch_models() is None
    assert plugin.phase.fetch_models() is None
    assert len(n) == 1


def test_context_length(catalog):
    plugin.phase.fetch_models()
    assert plugin.phase.get_model_context_length("gpt-oss-120b") == 131072
    assert plugin.phase.get_model_context_length("a-model") is None
    assert plugin.phase.get_model_context_length("unknown") is None


@pytest.mark.parametrize(
    "cost,amount,label",
    [(0.000412, Decimal("0.000412"), "$0.000412"), (0.25, Decimal("0.25"), "$0.25"), (0, Decimal("0"), "$0.00")],
)
def test_usage_cost_from_answer(cost, amount, label):
    r = plugin.phase.get_usage_cost("auto", SimpleNamespace(raw_usage={"prompt_tokens": 5, "cost": cost}))
    assert r.amount_usd == amount and r.status == "actual" and r.label == label


@pytest.mark.parametrize("raw", [None, {}, {"cost": None}, {"cost": True}, {"cost": -1}, {"cost": "nan"}, {"cost": "x"}])
def test_usage_cost_missing(raw):
    assert plugin.phase.get_usage_cost("auto", SimpleNamespace(raw_usage=raw)) is None
