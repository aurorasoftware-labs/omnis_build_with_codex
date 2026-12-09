"""Optional same-origin frontend hosting; platform metadata is never request input."""
import os
import re


def hosted_settings(settings):
    if settings.serve_frontend and settings.environment == "production" and not settings.allowed_origins:
        hostname = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.onrender\.com", hostname):
            raise RuntimeError("Configure exact HTTPS origins or a valid Render service hostname")
        return settings.model_copy(update={
            "allowed_origins": "https://" + hostname,
            "allowed_hosts": hostname,
        })
    return settings
