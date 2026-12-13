"""Bounded public checkout demonstration and its dedicated model routing."""
from datetime import datetime, timezone
from time import time
from urllib.parse import urlencode
from typing import Literal

from google.cloud import firestore
from pydantic import AwareDatetime, Field, PrivateAttr
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.account_keys import account_settings
from backend.cloudflare_ai import CloudflareAI
from backend.contracts import RunInput
from backend.invoice_demo_fixture import INVOICE_FIXTURE_BRANCH, INVOICE_REPOSITORY
from backend.storage import Conflict, Store

LIVE_PREFIX = "demo-live-"
AUTO_DEMO_PREFIX = LIVE_PREFIX + "auto-"
DemoProvider = Literal["groq", "gemini", "openrouter"]
DEMO_PROVIDERS = ("groq", "openrouter", "cloudflare", "gemini")
DEMO_REPOSITORY = "aurorasoftware-labs/test"
PREVIOUS_DEMO_REVISION = "889a2e3598713f044d9b51e3c6931d604f14b489"
TWO_FILE_DEMO_REVISION = "9f880e86b28713ab0ee20baead01c0d12c76ba04"


class DemoLimitReached(Conflict):
    pass


class PublicDemo(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="OMNIS_PUBLIC_DEMO_", env_ignore_empty=True)
    provider: DemoProvider = "groq"
    total_runs: int = Field(default=0, ge=0, le=30)
    expires_at: AwareDatetime | None = None
    whatsapp: str = Field(default="", pattern=r"^(?:[1-9][0-9]{7,14})?$")
    admin_uid: str = Field(default="", max_length=128)
    _cloudflare: CloudflareAI = PrivateAttr(default_factory=CloudflareAI)

    @property
    def reset_url(self):
        if not self.whatsapp:
            return None
        message = urlencode({"text": "Hi, the public OMNIS live demo has reached its limit. Could you make another run available?"})
        return f"https://wa.me/{self.whatsapp}?{message}"

    def enabled(self, base, provider=None):
        window_open = self.expires_at is None or datetime.now(timezone.utc) < self.expires_at
        if not self.total_runs or not window_open:
            return False
        if provider == "auto":
            return bool(self.providers(base))
        if provider == "cloudflare":
            return self._cloudflare.configured
        provider = provider or self.provider
        key = getattr(base, provider + "_api_key")
        if provider == "openrouter" and base.openrouter_model != "openrouter/free" and not base.openrouter_model.endswith(":free"):
            return False
        return bool(key.get_secret_value())

    def providers(self, base):
        return [name for name in DEMO_PROVIDERS if self.enabled(base, name)]

    def provider_for(self, uid):
        selected, separator, _ = uid.removeprefix(LIVE_PREFIX).partition("-")
        return selected if separator and selected in {"auto", "groq", "openrouter", "gemini"} else self.provider

    def permits(self, base, uid):
        return uid.startswith(LIVE_PREFIX) and self.enabled(base, self.provider_for(uid))

    def routes(self, base, stage):
        from backend.router import RouterProvider

        for name in self.providers(base):
            selected = base.model_copy(update={"provider": name, "reviewer_provider": name,
                                               "reviewer_model": "", "legacy_model_fallback": False,
                                               "model_attempts": 1,
                                               "max_output_tokens": min(base.max_output_tokens, 2600)
                                               if name == "groq" and stage in {"repair", "review"} else base.max_output_tokens})
            yield name, RouterProvider(selected, cloudflare=self._cloudflare if name == "cloudflare" else None)

    def can_manage(self, principal):
        return bool(self.admin_uid and not principal.is_demo and principal.uid == self.admin_uid)

    @staticmethod
    def sqlite_used(db):
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='public_demo_quota'").fetchone():
            return 0
        row = db.execute("SELECT used FROM public_demo_quota WHERE id = 1").fetchone()
        return row["used"] if row else 0

    def used(self, store):
        if isinstance(store, Store):
            with store.connect() as db:
                return self.sqlite_used(db)
        snapshot = store.db.collection("demo_quotas").document("public-checkout").get()
        return snapshot.get("used") if snapshot.exists else 0

    def exhausted(self, store):
        return self.used(store) >= self.total_runs

    def reset(self, store, expected_used):
        def require_current(used):
            if used != expected_used:
                raise Conflict("The demo quota changed. Refresh the count before resetting.")

        if isinstance(store, Store):
            with store.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                used = self.sqlite_used(db)
                require_current(used)
                if used:
                    db.execute("UPDATE public_demo_quota SET used = 0 WHERE id = 1")
            return

        ref = store.db.collection("demo_quotas").document("public-checkout")

        @firestore.transactional
        def reset_slot_count(transaction):
            snapshot = ref.get(transaction=transaction)
            used = snapshot.get("used") if snapshot.exists else 0
            require_current(used)
            if used:
                transaction.set(ref, {"used": 0}, merge=True)

        reset_slot_count(store.db.transaction())

    def reserve(self, store, base, provider=None, *, challenge_digest=None):
        if not self.enabled(base, provider):
            raise Conflict("The live demo is unavailable. The recorded repair and source explorer are available.")
        exhausted = "The public demo has reached its run limit. View the recorded repair or explore the source."
        replayed = "This human check was already used. Complete a fresh check to start another live demo."
        now = int(time())
        if isinstance(store, Store):
            with store.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS public_demo_quota (id INTEGER PRIMARY KEY CHECK (id = 1), used INTEGER NOT NULL)")
                db.execute("INSERT OR IGNORE INTO public_demo_quota (id, used) VALUES (1, 0)")
                if not db.execute("UPDATE public_demo_quota SET used = used + 1 WHERE id = 1 AND used < ?", (self.total_runs,)).rowcount:
                    raise DemoLimitReached(exhausted)
                if challenge_digest:
                    db.execute("CREATE TABLE IF NOT EXISTS public_demo_challenges (digest TEXT PRIMARY KEY, expires_at INTEGER NOT NULL)")
                    db.execute("DELETE FROM public_demo_challenges WHERE expires_at <= ?", (now,))
                    if not db.execute("INSERT OR IGNORE INTO public_demo_challenges VALUES (?, ?)", (challenge_digest, now + 300)).rowcount:
                        raise Conflict(replayed)
            return

        ref = store.db.collection("demo_quotas").document("public-checkout")

        @firestore.transactional
        def reserve_slot(transaction):
            snapshot = ref.get(transaction=transaction)
            count = snapshot.get("used") if snapshot.exists else 0
            if count >= self.total_runs:
                raise DemoLimitReached(exhausted)
            update = {"used": count + 1}
            if challenge_digest:
                quota = snapshot.to_dict() if snapshot.exists else {}
                redeemed = [entry for entry in quota.get("redeemed_challenges", []) if entry["expires_at"] > now]
                if any(entry["digest"] == challenge_digest for entry in redeemed):
                    raise Conflict(replayed)
                update["redeemed_challenges"] = [*redeemed, {"digest": challenge_digest, "expires_at": now + 300}]
            transaction.set(ref, update, merge=True)

        reserve_slot(store.db.transaction())

    def model_settings(self, store, base, uid, *, fixed_fixture=False):
        scoped = account_settings(store, base, uid)
        if not (fixed_fixture and self.permits(base, uid)):
            return scoped
        provider = self.provider_for(uid)
        if provider == "auto":
            return scoped
        key_field = provider + "_api_key"
        return scoped.model_copy(update={
            "provider": provider, "reviewer_provider": provider, "reviewer_model": "",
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


def live_sample_request(revision=INVOICE_FIXTURE_BRANCH):
    if revision == INVOICE_FIXTURE_BRANCH:
        return RunInput(
            source="fixture", repository=INVOICE_REPOSITORY, branch=INVOICE_FIXTURE_BRANCH,
            title="Demo: six defects in an itemized invoice",
            description="The invoice total and itemization are wrong for a mixed local order. "
                        "The failures span unit prices, quantities, coupons, delivery, tax and invoice reconciliation.",
            expected="Two kits at 19.995 each and a 15.00 exempt, coupon-ineligible digital voucher with a 10% local coupon "
                     "produce a 55.00 subtotal, 4.00 discount, 7.50 delivery, 3.48 tax and a total of 61.98.",
            reproduction_steps="Run the original test_invoice_pipeline.py cases in isolation after plan approval. "
                               "Trace build_invoice across the six modules and preserve the unit and integration tests.",
        ).model_dump()
    if revision == PREVIOUS_DEMO_REVISION:
        return RunInput(
            source="github", repository=DEMO_REPOSITORY, branch=revision,
            title="Demo: invoice discount uses a fixed amount",
            description="The invoice calculator subtracts the percentage value as a flat amount instead of applying it to the subtotal.",
            expected="A 200.00 subtotal with a 10% discount returns 180.00. Preserve the original pricing tests.",
            reproduction_steps="Inspect pricing.py and the existing test_pricing.py cases. Approve the plan before isolated execution.",
        ).model_dump()
    return RunInput(
        source="github", repository=DEMO_REPOSITORY, branch=TWO_FILE_DEMO_REVISION,
        title="Demo: invoice totals diverge across the pricing pipeline",
        description="An invoice with one unit at 120.00 and two at 40.00 returns 150.00 after a 10% discount. Empty invoices can also become negative.",
        expected="The subtotal is 200.00 and the discounted amount is 180.00. Empty invoices stay zero and invalid discounts remain rejected.",
        reproduction_steps="Trace pricing.py into line_items.py and discounts.py. Preserve the integration and module tests. Approve before execution.",
    ).model_dump()


def is_demo_sample(run):
    # Preserve access to in-flight sessions created by the previous release.
    if run.get("branch") in (INVOICE_FIXTURE_BRANCH, PREVIOUS_DEMO_REVISION, TWO_FILE_DEMO_REVISION):
        expected = live_sample_request(run["branch"])
    else:
        expected = sample_request()
    return all(run.get(key, "") == value for key, value in expected.items())
