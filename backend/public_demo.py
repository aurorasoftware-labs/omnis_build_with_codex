"""Bounded public checkout demonstration and its dedicated model routing."""
from datetime import datetime, timezone
from urllib.parse import urlencode
from typing import Literal

from google.cloud import firestore
from pydantic import AwareDatetime, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.account_keys import account_settings
from backend.contracts import RunInput
from backend.storage import Conflict, Store

LIVE_PREFIX = "demo-live-"


class DemoLimitReached(Conflict):
    pass


class PublicDemo(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="OMNIS_PUBLIC_DEMO_", env_ignore_empty=True)
    provider: Literal["groq", "gemini", "openrouter"] = "groq"
    total_runs: int = Field(default=0, ge=0, le=30)
    expires_at: AwareDatetime | None = None
    whatsapp: str = Field(default="", pattern=r"^(?:[1-9][0-9]{7,14})?$")

    @property
    def reset_url(self):
        if not self.whatsapp:
            return None
        message = urlencode({"text": "Hi, the public OMNIS live demo has reached its limit. Could you make another run available?"})
        return f"https://wa.me/{self.whatsapp}?{message}"

    def enabled(self, base):
        key = getattr(base, self.provider + "_api_key")
        if self.provider == "openrouter" and base.openrouter_model != "openrouter/free" and not base.openrouter_model.endswith(":free"):
            return False
        window_open = self.expires_at is None or datetime.now(timezone.utc) < self.expires_at
        return bool(key.get_secret_value() and self.total_runs and window_open)

    def exhausted(self, store):
        if isinstance(store, Store):
            with store.connect() as db:
                if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='public_demo_quota'").fetchone():
                    return False
                row = db.execute("SELECT used FROM public_demo_quota WHERE id = 1").fetchone()
                return bool(row and row["used"] >= self.total_runs)
        snapshot = store.db.collection("demo_quotas").document("public-checkout").get()
        return snapshot.exists and snapshot.get("used") >= self.total_runs

    def reserve(self, store, base):
        if not self.enabled(base):
            raise Conflict("The live demo is unavailable. The recorded repair and source explorer are available.")
        exhausted = "The public demo has reached its run limit. View the recorded repair or explore the source."
        if isinstance(store, Store):
            with store.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS public_demo_quota (id INTEGER PRIMARY KEY CHECK (id = 1), used INTEGER NOT NULL)")
                db.execute("INSERT OR IGNORE INTO public_demo_quota (id, used) VALUES (1, 0)")
                if not db.execute("UPDATE public_demo_quota SET used = used + 1 WHERE id = 1 AND used < ?", (self.total_runs,)).rowcount:
                    raise DemoLimitReached(exhausted)
            return

        ref = store.db.collection("demo_quotas").document("public-checkout")

        @firestore.transactional
        def reserve_slot(transaction):
            snapshot = ref.get(transaction=transaction)
            count = snapshot.get("used") if snapshot.exists else 0
            if count >= self.total_runs:
                raise DemoLimitReached(exhausted)
            transaction.set(ref, {"used": count + 1})

        reserve_slot(store.db.transaction())

    def model_settings(self, store, base, uid, *, fixed_fixture=False):
        scoped = account_settings(store, base, uid)
        if not (uid.startswith(LIVE_PREFIX) and fixed_fixture and self.enabled(base)):
            return scoped
        key_field = self.provider + "_api_key"
        return scoped.model_copy(update={
            "provider": self.provider, "reviewer_provider": self.provider, "reviewer_model": "",
            key_field: getattr(base, key_field), "model_attempts": 1,
        })


def sample_request():
    return RunInput(
        source="fixture", repository="aurora-labs/checkout-fixture", branch="bundled",
        title="Demo: percentage coupon applies the wrong discount",
        description="A basket priced 120.00 and 80.00 totals 190.00 after a 10% coupon. An empty basket becomes negative when a coupon is applied.",
        expected="A 200.00 basket with 10% off totals 180.00; an empty basket remains 0.00.",
        reproduction_steps="Inspect checkout.py and the preserved test_checkout.py cases. Approve a plan before any isolated execution.",
    ).model_dump()


def is_sample(run):
    return all(run.get(key, "") == value for key, value in sample_request().items())
