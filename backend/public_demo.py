"""Bounded public checkout demonstration and its dedicated model routing."""
from datetime import datetime, timezone

from google.cloud import firestore
from pydantic import AwareDatetime, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.account_keys import account_settings
from backend.contracts import RunInput
from backend.storage import Conflict, Store

LIVE_PREFIX = "demo-live-"


class PublicDemo(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="OMNIS_PUBLIC_DEMO_")
    groq_key: SecretStr = SecretStr("")
    total_runs: int = Field(default=0, ge=0, le=30)
    expires_at: AwareDatetime | None = None

    @property
    def enabled(self):
        return bool(self.groq_key.get_secret_value() and self.total_runs and
                    self.expires_at and datetime.now(timezone.utc) < self.expires_at)

    def reserve(self, store):
        if not self.enabled:
            raise Conflict("The live demo is unavailable. The recorded repair and source explorer are available.")
        exhausted = "The public demo has reached its run limit. View the recorded repair or explore the source."
        if isinstance(store, Store):
            with store.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS public_demo_quota (id INTEGER PRIMARY KEY CHECK (id = 1), used INTEGER NOT NULL)")
                db.execute("INSERT OR IGNORE INTO public_demo_quota (id, used) VALUES (1, 0)")
                if not db.execute("UPDATE public_demo_quota SET used = used + 1 WHERE id = 1 AND used < ?", (self.total_runs,)).rowcount:
                    raise Conflict(exhausted)
            return

        ref = store.db.collection("demo_quotas").document("public-checkout")

        @firestore.transactional
        def reserve_slot(transaction):
            snapshot = ref.get(transaction=transaction)
            count = snapshot.get("used") if snapshot.exists else 0
            if count >= self.total_runs:
                raise Conflict(exhausted)
            transaction.set(ref, {"used": count + 1})

        reserve_slot(store.db.transaction())

    def model_settings(self, store, base, uid, *, fixed_fixture=False):
        scoped = account_settings(store, base, uid)
        if not (uid.startswith(LIVE_PREFIX) and fixed_fixture and self.enabled):
            return scoped
        return scoped.model_copy(update={
            "provider": "groq", "reviewer_provider": "groq", "reviewer_model": "",
            "groq_api_key": self.groq_key, "model_attempts": 1,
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
