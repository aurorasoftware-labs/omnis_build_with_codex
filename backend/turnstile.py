"""Verify the Cloudflare challenge used for public live demo admission."""
from hashlib import sha256
from urllib.parse import urlsplit

from fastapi import HTTPException
import httpx
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


ACTION = "omnis_live_demo"
VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


class Turnstile(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="OMNIS_TURNSTILE_", env_ignore_empty=True)
    site_key: str = ""
    secret_key: SecretStr = SecretStr("")

    @property
    def ready(self) -> bool:
        return bool(self.site_key and self.secret_key.get_secret_value())

    async def verify(self, token: str, allowed_origins: str) -> str | None:
        secret = self.secret_key.get_secret_value()
        if not self.site_key and not secret:
            return None
        if not self.ready:
            raise HTTPException(503, "The live demo human check is not configured.")
        if not token or len(token) > 2048:
            raise HTTPException(403, "Complete the human check before starting a live demo.")

        try:
            async with httpx.AsyncClient(timeout=8, follow_redirects=False) as client:
                response = await client.post(VERIFY_URL, data={"secret": secret, "response": token})
                response.raise_for_status()
                result = response.json()
        except (httpx.HTTPError, ValueError):
            raise HTTPException(503, "The human check is unavailable. Try again shortly.") from None

        hosts = {urlsplit(origin.strip()).hostname for origin in allowed_origins.split(",")}
        if not isinstance(result, dict) or result.get("success") is not True or result.get("action") != ACTION or result.get("hostname") not in hosts - {None}:
            raise HTTPException(403, "The human check expired or was rejected. Please try it again.")
        return sha256(token.encode()).hexdigest()
