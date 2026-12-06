
import logging

import requests
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from core.config import settings
from database.chroma_db import chroma_client

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])

HEALTH_CHECK_TIMEOUT = 2


def check_ollama() -> bool:
    """Check whether the local Ollama server is reachable."""
    try:
        response = requests.get(
            f"{settings.ollama_base_url.rstrip('/')}/api/tags",
            timeout=HEALTH_CHECK_TIMEOUT,
        )
        response.raise_for_status()
        return True

    except requests.RequestException:
        logger.warning("Ollama readiness check failed.")
        return False


def check_chromadb() -> bool:
    """Check whether the ChromaDB client is accessible."""
    try:
        chroma_client.heartbeat()
        return True

    except Exception:
        logger.warning("ChromaDB readiness check failed.", exc_info=True)
        return False


@router.get("/live")
def liveness_check():
    """Check whether the API process is running."""
    return {"status": "alive"}


@router.get("/ready")
def readiness_check():
    """Check whether application dependencies are available."""
    dependencies = {
        "ollama": check_ollama(),
        "chromadb": check_chromadb(),
    }

    is_ready = all(dependencies.values())

    response = {
        "status": "ready" if is_ready else "not_ready",
        "dependencies": {
            name: "available" if available else "unavailable"
            for name, available in dependencies.items()
        },
    }

    return JSONResponse(
        status_code=200 if is_ready else 503,
        content=response,
    )
