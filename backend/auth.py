"""Local account authentication and an optional Firebase identity adapter.

Password mode is usable for local demos while cloud setup is deferred. Firebase
mode verifies real Firebase ID tokens and never falls back to the local token.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import base64
import json
import hmac
import secrets
import time
from uuid import uuid4

from fastapi import HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from backend.config import Settings


@dataclass(frozen=True)
class Principal:
    uid: str
    email: str = ""
    display_name: str = "Workspace owner"
    is_demo: bool = False


class AccountInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(default="OMNIS developer", min_length=1, max_length=80)

    @field_validator("email")
    @classmethod
    def email_format(cls, value):
        import re
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value.strip().lower()


class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


def password_hash(password: str, salt: str | None = None):
    salt = salt or secrets.token_hex(16)
    value = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=32768, r=8, p=1, maxmem=64 * 1024 * 1024)
    return salt + ":" + value.hex()


class Identity:
    def __init__(self, settings: Settings, store):
        self.settings, self.store = settings, store
        self.firebase_app = None
        self.verifier_request = None

    def demo_key(self):
        for candidate in (self.settings.demo_signing_key, self.settings.credential_key, self.settings.dev_token):
            value = candidate.get_secret_value()
            if len(value) >= 32:
                # Separate this signature domain from every other use of the key.
                return hmac.new(value.encode(), b"omnis-demo-session/v1", hashlib.sha256).digest()
        return None

    @property
    def demo_available(self):
        return self.settings.demo_enabled and self.demo_key() is not None

    def demo_session(self, *, live_provider=None):
        if not self.demo_available:
            raise HTTPException(503, "Demo access is not configured on this server")
        prefix = f"demo-live-{live_provider}-" if live_provider else "demo-"
        principal = Principal(prefix + uuid4().hex, "", "Demo visitor", True)
        lifetime = max(5, min(self.settings.demo_session_minutes, 120)) * 60
        payload = base64.urlsafe_b64encode(json.dumps({"uid": principal.uid, "exp": int(time.time()) + lifetime}, separators=(",", ":")).encode()).decode().rstrip("=")
        signature = hmac.new(self.demo_key(), payload.encode(), hashlib.sha256).hexdigest()
        return principal, payload + "." + signature, lifetime

    def demo_identity(self, cookie):
        if not self.demo_available or len(cookie) > 512:
            return None
        try:
            import re
            payload, signature = cookie.split(".")
            expected = hmac.new(self.demo_key(), payload.encode(), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, expected):
                return None
            data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
            if not re.fullmatch(r"demo-(?:live-(?:(?:auto|groq|gemini|openrouter)-)?)?[a-f0-9]{32}", data["uid"]) or not isinstance(data["exp"], int) or not time.time() < data["exp"] <= time.time() + 7201:
                return None
            return Principal(data["uid"], "", "Demo visitor", True)
        except (ValueError, KeyError, TypeError, UnicodeError):
            return None

    def register(self, body: AccountInput):
        import sqlite3
        uid = str(uuid4())
        try:
            with self.store.connect() as db:
                db.execute("INSERT INTO accounts(uid,email,display_name,password_hash,created_at) VALUES(?,?,?,?,?)",
                           (uid, body.email, body.display_name.strip(), password_hash(body.password), datetime.now(timezone.utc).isoformat()))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Unable to register this email. Try signing in.")
        return Principal(uid, body.email, body.display_name.strip())

    def login(self, body: LoginInput):
        with self.store.connect() as db:
            row = db.execute("SELECT * FROM accounts WHERE email=?", (body.email.strip().lower(),)).fetchone()
        # Perform the expensive hash even for unknown accounts to reduce enumeration.
        salt = row["password_hash"].split(":")[0] if row else "0" * 32
        candidate = password_hash(body.password, salt)
        if not row or not hmac.compare_digest(candidate, row["password_hash"]):
            raise HTTPException(401, "Email or password is incorrect")
        return Principal(row["uid"], row["email"], row["display_name"])

    def session(self, principal: Principal) -> str:
        token = secrets.token_urlsafe(48)
        with self.store.connect() as db:
            db.execute("DELETE FROM sessions WHERE expires_at<?", (time.time(),))
            db.execute("INSERT INTO sessions(token_hash,owner_uid,expires_at,created_at) VALUES(?,?,?,?)",
                       (hashlib.sha256(token.encode()).hexdigest(), principal.uid,
                        time.time() + self.settings.session_hours * 3600, datetime.now(timezone.utc).isoformat()))
        return token

    def authenticate(self, request: Request) -> Principal:
        mode = self.settings.auth_mode
        authorization = request.headers.get("authorization", "")
        token = authorization.removeprefix("Bearer ") if authorization.startswith("Bearer ") else ""
        # An explicitly supplied real identity must never fall back to a guest.
        if not authorization:
            demo = self.demo_identity(request.cookies.get("omnis_demo", ""))
            if demo:
                return demo
        if mode == "local":
            expected = self.settings.dev_token.get_secret_value()
            if len(expected) >= 32 and hmac.compare_digest(token, expected):
                return Principal("local-owner")
        elif mode == "password":
            cookie = request.cookies.get("omnis_session", "")
            if cookie:
                with self.store.connect() as db:
                    row = db.execute("SELECT a.uid,a.email,a.display_name FROM sessions s JOIN accounts a ON a.uid=s.owner_uid WHERE s.token_hash=? AND s.expires_at>?",
                                     (hashlib.sha256(cookie.encode()).hexdigest(), time.time())).fetchone()
                if row:
                    return Principal(row["uid"], row["email"], row["display_name"])
        elif mode == "firebase":
            if not self.settings.firebase_project_id:
                raise HTTPException(503, "Firebase project has not been configured")
            try:
                import os
                if not self.settings.auth_emulator_host and not self.settings.firebase_credentials and not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
                    # Public-key verification does not require granting this API a
                    # privileged service-account key. Admin operations/Firestore
                    # still require proper runtime credentials; no CLI token reuse.
                    if self.settings.firebase_check_revoked:
                        raise HTTPException(503, "Revocation checking requires Firebase Admin credentials")
                    from google.oauth2 import id_token
                    from google.auth.transport.requests import Request as VerificationRequest
                    if self.verifier_request is None:
                        import cachecontrol
                        import requests
                        self.verifier_request = VerificationRequest(session=cachecontrol.CacheControl(requests.Session()))
                    decoded = id_token.verify_firebase_token(token, self.verifier_request, audience=self.settings.firebase_project_id)
                    if decoded.get("iss") != "https://securetoken.google.com/" + self.settings.firebase_project_id:
                        raise ValueError("Invalid Firebase issuer")
                    uid = decoded.get("sub")
                    if not isinstance(uid, str) or not 1 <= len(uid) <= 128 or uid.startswith("demo-") or not isinstance(decoded.get("auth_time"), (int, float)) or decoded["auth_time"] > time.time() + 30:
                        raise ValueError("Invalid Firebase identity claims")
                    return Principal(uid, decoded.get("email", ""), decoded.get("name", "OMNIS developer"))
                import firebase_admin
                from firebase_admin import auth, credentials
                if self.firebase_app is None:
                    from backend.firebase_support import initialize_firebase
                    self.firebase_app = initialize_firebase(self.settings)
                decoded = auth.verify_id_token(token, app=self.firebase_app, check_revoked=self.settings.firebase_check_revoked)
                if decoded["uid"].startswith("demo-"):
                    raise ValueError("Reserved guest identity")
                return Principal(decoded["uid"], decoded.get("email", ""), decoded.get("name", "OMNIS developer"))
            except HTTPException:
                raise
            except Exception:
                raise HTTPException(401, "Valid Firebase sign-in required")
        raise HTTPException(401, "Sign-in required")

    def logout(self, token: str):
        if self.settings.auth_mode != "password":
            return
        with self.store.connect() as db:
            db.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))
