from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OMNIS_", env_file=ROOT / ".env", extra="ignore"
    )
    dev_token: SecretStr = SecretStr("")
    database_path: Path = ROOT / ".omnis" / "workspace.sqlite3"
    model_api_key: SecretStr = SecretStr("")
    model_base_url: str = "https://api.openai.com/v1"
    model_name: str = ""
    github_token: SecretStr = SecretStr("")
    gemini_api_key: SecretStr = SecretStr("")
    groq_api_key: SecretStr = SecretStr("")
    openrouter_api_key: SecretStr = SecretStr("")
    provider: str = "gemini"
    reviewer_provider: str = ""
    reviewer_model: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_model: str = "openai/gpt-oss-120b"
    openrouter_model: str = "openrouter/free"
    max_output_tokens: int = 6000
    model_attempts: int = 2
    auth_mode: str = "local"
    firebase_project_id: str = ""
    firestore_database: str = "(default)"
    firebase_credentials: str = ""
    auth_emulator_host: str = ""
    firestore_emulator_host: str = ""
    storage_backend: str = "sqlite"
    allowed_origins: str = "http://127.0.0.1:5173,http://localhost:5173"
    allowed_hosts: str = "127.0.0.1,localhost,testserver"
    runner_image: str = "omnis-runner:py313-v1"
    runner_timeout: int = 75
    runner_memory_mb: int = 256
    runner_cpus: float = 1.0
    runner_enabled: bool = False
    runner_backend: Literal["docker", "daytona"] = "docker"
    daytona_api_key: SecretStr = SecretStr("")
    daytona_region: Literal["eu", "us"] = "eu"
    daytona_snapshot: str = ""
    max_active_runs: int = 5
    allow_github_release: bool = False
    credential_key: SecretStr = SecretStr("")
    session_hours: int = 24
    secure_cookies: bool = False
    environment: str = "development"
    serve_frontend: bool = False
    frontend_dist: Path = ROOT / "dist"
    remote_runner_url: str = ""
    remote_runner_token: SecretStr = SecretStr("")
    firebase_check_revoked: bool = False
    demo_enabled: bool = True
    demo_signing_key: SecretStr = SecretStr("")
    demo_session_minutes: int = 120
    demo_allow_models: bool = False
    legacy_model_fallback: bool = True

    @property
    def model_ready(self) -> bool:
        legacy_ready = bool(self.model_api_key.get_secret_value() and self.model_name)
        return (legacy_ready if self.provider == "compatible" else
                (legacy_ready and self.provider == "gemini" and self.legacy_model_fallback) or bool({
            "gemini": self.gemini_api_key, "groq": self.groq_api_key,
            "openrouter": self.openrouter_api_key}.get(self.provider, SecretStr("")).get_secret_value()))
