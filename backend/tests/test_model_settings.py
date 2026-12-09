import asyncio

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest

from backend.main import create_app
from backend.model_settings import effective_settings, model_catalog, resolved_choice, validate_choice
from backend.router import RouterProvider
from backend.storage import Store
from backend.worker import Worker
from backend.tests.test_workflow import REQUEST, TOKEN, settings


def test_selection_uses_catalog_and_never_returns_keys(settings):
    settings.groq_api_key = SecretStr("unit-test-only-provider-key")
    catalog = model_catalog(settings)
    assert "unit-test-only-provider-key" not in str(catalog)
    assert next(x for x in catalog["options"] if x["provider"] == "groq")["key_configured"]
    with pytest.raises(ValueError):
        validate_choice(settings, {"provider": "groq", "model": "unapproved-model"})
    with pytest.raises(ValueError):
        validate_choice(settings, {"provider": "compatible"})
    selected = effective_settings(settings, {"provider": "groq", "model": settings.groq_model})
    assert selected.model_ready and RouterProvider(selected).selection("diagnosis")[0] == "groq"


def test_explicit_selection_does_not_fall_back_to_legacy_key(settings):
    settings.model_api_key = SecretStr("unit-test-only-legacy-key")
    settings.model_name = "unit-test-model"
    assert settings.model_ready
    selected = effective_settings(settings, {"provider": "gemini"})
    assert not selected.model_ready
    with pytest.raises(ValueError):
        RouterProvider(selected).selection("diagnosis")
    settings.gemini_api_key = SecretStr("unit-test-only-gemini-key")
    selected = effective_settings(settings, {"provider": "gemini", "reviewer_provider": "compatible"})
    assert RouterProvider(selected).selection("review")[0] == "compatible"


def test_preferences_patch_preserves_other_fields(settings):
    with TestClient(create_app(settings, start_worker=False)) as client:
        client.headers["Authorization"] = "Bearer " + TOKEN
        response = client.put("/api/preferences", json={"model_routing": {"provider": "groq", "model": settings.groq_model}})
        assert response.status_code == 200
        client.put("/api/preferences", json={"notify_completed": False}).raise_for_status()
        saved = client.get("/api/preferences").json()
        assert saved["model_routing"]["provider"] == "groq" and saved["notify_completed"] is False
        assert client.put("/api/preferences", json={"model_routing": {"provider": "groq", "model": "unapproved"}}).status_code == 400


def test_investigation_pins_model_choices_across_preference_changes(settings):
    store = Store(settings.database_path)
    store.initialize()
    store.preferences("local-owner", {"model_routing": {"provider": "groq"}})
    run_id = store.create(REQUEST)
    asyncio.run(Worker(store, settings).process(run_id))
    run = store.get(run_id)
    assert run["state"] == "AWAITING_CONFIGURATION"
    pinned = run["artifacts"]["model_routing"]["data"]
    assert pinned["provider"] == "groq" and pinned["model"] == settings.groq_model
    store.preferences("local-owner", {"model_routing": {"provider": "gemini"}})
    asyncio.run(Worker(store, settings).process(run_id))
    assert store.get(run_id)["artifacts"]["model_routing"]["data"] == pinned
