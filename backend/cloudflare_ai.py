"""Workers AI configuration scoped to the public demo."""
import re

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class CloudflareAI(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="OMNIS_CLOUDFLARE_", env_ignore_empty=True)

    account_id: str = ""
    api_token: SecretStr = SecretStr("")
    model: str = "@cf/openai/gpt-oss-20b"

    @property
    def configured(self) -> bool:
        return bool(re.fullmatch(r"[a-fA-F0-9]{32}", self.account_id) and self.api_token.get_secret_value() and self.model)

    def selection(self):
        if not self.configured:
            raise ValueError("Workers AI requires a Cloudflare account ID and API token.")
        return (f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}/ai/v1",
                self.model, self.api_token.get_secret_value())
