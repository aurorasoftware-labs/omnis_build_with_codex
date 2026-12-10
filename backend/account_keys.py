"""Account-only AI credentials. Never return secret values or inherit operator keys."""
import json

from cryptography.fernet import InvalidToken
from pydantic import SecretStr

from backend.integrations import GitHub

PROVIDERS = ("gemini", "groq", "openrouter")
PRIVATE_FIELD = "_model_credentials"


def keys_for(store, settings, uid):
    encrypted = store.preferences(uid).get(PRIVATE_FIELD)
    if not encrypted:
        return {}
    try:
        record = json.loads(GitHub(store, settings).cipher().decrypt(encrypted.encode()))
        if record.get("owner_uid") != uid:
            raise ValueError("Credential ownership mismatch")
        return record.get("keys", {})
    except (InvalidToken, ValueError, TypeError):
        raise ValueError("Saved AI keys cannot be read. Save them again in My AI keys.") from None


def save_key(store, settings, uid, provider, key):
    keys = keys_for(store, settings, uid)
    if key:
        keys[provider] = key
    else:
        keys.pop(provider, None)
    encrypted = GitHub(store, settings).cipher().encrypt(json.dumps({"owner_uid": uid, "keys": keys}).encode()).decode()
    store.preferences(uid, {PRIVATE_FIELD: encrypted})
    choice = store.preferences(uid).get('model_routing') or {}
    primary = choice.get('provider') or settings.provider
    if key and not keys.get(primary):
        store.preferences(uid, {'model_routing': {'provider': provider, 'model': '', 'reviewer_provider': provider, 'reviewer_model': ''}})
    return key_status(store, settings, uid)


def key_status(store, settings, uid):
    keys = keys_for(store, settings, uid)
    return {"providers": [{"provider": name, "configured": bool(keys.get(name))} for name in PROVIDERS],
            "policy": "Your account keys only. Operator keys are never used for your AI requests."}


def account_settings(store, base, uid):
    keys = {} if uid.startswith("demo-") else keys_for(store, base, uid)
    updates = {name + "_api_key": SecretStr(keys.get(name, "")) for name in PROVIDERS}
    updates.update(model_api_key=SecretStr(""), legacy_model_fallback=False)
    # Compatible endpoints are not offered for user credentials: keep destinations fixed.
    return base.model_copy(update=updates)


def public_preferences(preferences):
    return {key: value for key, value in preferences.items() if not key.startswith("_")}
