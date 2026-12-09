"""Initialize Firebase without copying CLI credentials into runtime configuration."""
import os
from uuid import uuid4
from backend.config import Settings


def initialize_firebase(settings: Settings):
    import firebase_admin
    from firebase_admin import credentials
    if settings.auth_emulator_host or settings.firestore_emulator_host:
        if settings.environment != "development":
            raise RuntimeError("Emulators are forbidden outside explicit development mode.")
        for host in (settings.auth_emulator_host, settings.firestore_emulator_host):
            if host and not host.startswith(("127.0.0.1:", "localhost:")):
                raise RuntimeError("Development emulators must use loopback.")
        if settings.auth_emulator_host:
            os.environ["FIREBASE_AUTH_EMULATOR_HOST"] = settings.auth_emulator_host
        if settings.firestore_emulator_host:
            os.environ["FIRESTORE_EMULATOR_HOST"] = settings.firestore_emulator_host
        from google.auth.credentials import AnonymousCredentials
        class EmulatorCredentials(credentials.Base):
            def get_credential(self):
                return AnonymousCredentials()
        credential = EmulatorCredentials()
    else:
        if os.environ.get("FIREBASE_AUTH_EMULATOR_HOST") or os.environ.get("FIRESTORE_EMULATOR_HOST"):
            raise RuntimeError("Ambient emulator variables require explicit OMNIS development configuration.")
        credential = credentials.Certificate(settings.firebase_credentials) if settings.firebase_credentials else credentials.ApplicationDefault()
    return firebase_admin.initialize_app(credential, {"projectId": settings.firebase_project_id}, name="omnis-" + uuid4().hex)
