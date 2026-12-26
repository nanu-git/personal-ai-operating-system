from fastapi import Header, HTTPException

from core.config import settings


def require_api_key(x_api_key: str | None = Header(default=None)):
    """Optional API key: enforced only when PAIOS_API_KEY is set.

    The JWT auth routes remain available for user login; this guards
    the data routes when the API is exposed beyond localhost.
    """
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key.")
