"""Configuration checks, distinct from live execution or a production audit."""
from urllib.parse import urlparse


def configuration_checks(settings):
    origins = [value.strip() for value in settings.allowed_origins.split(",") if value.strip()]
    hosts = [value.strip() for value in settings.allowed_hosts.split(",") if value.strip()]
    remote = urlparse(settings.remote_runner_url)
    deployment_values = [settings.allowed_origins, settings.allowed_hosts, settings.firebase_credentials,
                         settings.credential_key.get_secret_value(), settings.demo_signing_key.get_secret_value(),
                         settings.remote_runner_url, settings.remote_runner_token.get_secret_value()]
    def exact_https_origin(value):
        parsed = urlparse(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and "*" not in parsed.hostname and not parsed.username and not parsed.password and not parsed.path and not parsed.query and not parsed.fragment
    return [
        {"id": "production_environment", "passed": settings.environment == "production", "detail": "Use explicit production configuration on the hosted API."},
        {"id": "deployment_values", "passed": not any("REPLACE_WITH" in value.upper() for value in deployment_values), "detail": "Replace deployment template placeholders before startup."},
        {"id": "firebase_identity", "passed": settings.auth_mode == "firebase" and bool(settings.firebase_project_id), "detail": "Public account access uses verified Firebase identities."},
        {"id": "durable_storage", "passed": settings.storage_backend == "firestore", "detail": "Cloud runs must survive API restarts; local SQLite is a development adapter."},
        {"id": "https_origins", "passed": bool(origins) and all(exact_https_origin(value) for value in origins), "detail": "Configure exact HTTPS frontend origins."},
        {"id": "bounded_hosts", "passed": bool(hosts) and all("*" not in host for host in hosts), "detail": "Accept explicit API hostnames, with no wildcard."},
        {"id": "secure_cookies", "passed": settings.secure_cookies, "detail": "Hosted guest/session cookies require HTTPS-only transport."},
        {"id": "credential_encryption", "passed": len(settings.credential_key.get_secret_value()) >= 32, "detail": "Use a stable backend encryption secret of at least 32 characters."},
        {"id": "demo_signing", "passed": not settings.demo_enabled or len(settings.demo_signing_key.get_secret_value()) >= 32, "detail": "Enable guest access only with a separate stable signing secret."},
        {"id": "no_emulators", "passed": not settings.auth_emulator_host and not settings.firestore_emulator_host, "detail": "Production must not connect to development emulators."},
        {"id": "separate_runner", "passed": remote.scheme == "https" and bool(remote.hostname) and not remote.username and not remote.password and len(settings.remote_runner_token.get_secret_value()) >= 32, "detail": "Use a dedicated authenticated HTTPS runner host; this does not establish actual readiness."},
        {"id": "model_configured", "passed": settings.model_ready, "detail": "A selected model key is configured; live quota and outputs still need actual validation."},
    ]


def require_safe_production(settings):
    if settings.environment != "production":
        return
    mandatory = {"deployment_values", "firebase_identity", "durable_storage", "https_origins", "bounded_hosts", "secure_cookies", "credential_encryption", "demo_signing", "no_emulators"}
    failed = [check["id"] for check in configuration_checks(settings) if check["id"] in mandatory and not check["passed"]]
    if failed:
        raise RuntimeError("Unsafe production configuration: " + ", ".join(failed))
