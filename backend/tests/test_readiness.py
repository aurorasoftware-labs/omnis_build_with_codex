from pydantic import SecretStr
import pytest

from backend.readiness import configuration_checks, require_safe_production
from backend.tests.test_workflow import settings


def test_public_configuration_rejects_local_identity_and_insecure_cookies(settings):
    settings.environment = "production"
    with pytest.raises(RuntimeError, match="firebase_identity"):
        require_safe_production(settings)


def test_safe_public_settings_allow_startup_without_claiming_live_readiness(settings):
    settings.environment = "production"
    settings.auth_mode = "firebase"
    settings.firebase_project_id = "omnis-asl"
    settings.storage_backend = "firestore"
    settings.allowed_origins = "https://omnis.example.test"
    settings.secure_cookies = True
    settings.credential_key = SecretStr("unit-test-only-" + "x" * 40)
    settings.demo_signing_key = SecretStr("unit-test-only-" + "y" * 40)
    require_safe_production(settings)
    gates = {gate["id"]: gate["passed"] for gate in configuration_checks(settings)}
    assert gates["https_origins"] and not gates["separate_runner"] and not gates["model_configured"]
    original_key = settings.credential_key
    settings.credential_key = SecretStr("REPLACE_WITH_STABLE_RANDOM_SECRET_AT_LEAST_32_CHARACTERS")
    with pytest.raises(RuntimeError, match="deployment_values"):
        require_safe_production(settings)
    settings.credential_key = original_key
    for origin in ("http://omnis.example.test", "https://*.example.test", "https://user:password@example.test", "https://example.test/path"):
        settings.allowed_origins = origin
        with pytest.raises(RuntimeError, match="https_origins"):
            require_safe_production(settings)
