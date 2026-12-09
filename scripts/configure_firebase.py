"""Import an approved local worker key, check real Firestore access, then activate.

Private key material never goes to stdout. The one temporary connectivity
document created by this script is deleted; existing application data is untouched.
"""
import argparse
import json
from pathlib import Path
from uuid import uuid4

from backend.config import ROOT, Settings
from backend.firebase_support import initialize_firebase


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credential-file", required=True, type=Path)
    args = parser.parse_args()
    source = args.credential_file.resolve(strict=True)
    if not source.is_file() or source.stat().st_size > 20000:
        raise SystemExit("Expected a small local JSON credential file.")
    try:
        key = json.loads(source.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError):
        raise SystemExit("The credential file is not valid JSON. Contents were not displayed.")
    if (key.get("type") != "service_account" or key.get("project_id") != "omnis-asl"
            or key.get("client_email") != "omnis-worker@omnis-asl.iam.gserviceaccount.com" or not key.get("private_key")):
        raise SystemExit("Expected the approved omnis-worker identity for omnis-asl. No configuration changed.")
    settings = Settings().model_copy(update={"firebase_project_id": "omnis-asl", "firebase_credentials": str(source),
                                             "auth_emulator_host": "", "firestore_emulator_host": ""})
    from firebase_admin import firestore
    database = firestore.client(app=initialize_firebase(settings), database_id="(default)")
    nonce = uuid4().hex
    check = database.collection("_omnis_setup_checks").document(nonce)
    created = False
    try:
        check.create({"nonce": nonce, "scope": "Temporary owner-approved runtime credential check"}, timeout=15)
        created = True
        result = check.get(timeout=15)
        if not result.exists or result.get("nonce") != nonce:
            raise RuntimeError("The runtime read-back did not match the temporary connectivity check.")
    finally:
        if created:
            check.delete(timeout=15)
    target = (ROOT / ".omnis" / "firebase-service-account.json").resolve()
    if not target.is_relative_to((ROOT / ".omnis").resolve()):
        raise SystemExit("Credential target escaped the private workspace directory.")
    target.parent.mkdir(exist_ok=True)
    if source != target:
        if target.exists():
            raise SystemExit("An existing backend credential was preserved. Review rotation before replacing it.")
        with target.open("x", encoding="utf-8") as output:
            json.dump(key, output)
    env = ROOT / ".env"
    lines = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
    updates = {"OMNIS_AUTH_MODE": "firebase", "OMNIS_STORAGE_BACKEND": "firestore",
               "OMNIS_FIREBASE_PROJECT_ID": "omnis-asl", "OMNIS_FIREBASE_CREDENTIALS": str(target)}
    for index, line in enumerate(lines):
        name = line.partition("=")[0]
        if name in updates:
            lines[index] = name + "=" + updates.pop(name)
    lines.extend(name + "=" + value for name, value in updates.items())
    env.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("PASS: actual Firestore create/read/delete check. Activated approved worker credentials and Firestore in ignored .env. Restart the API to apply.")


if __name__ == "__main__":
    main()
