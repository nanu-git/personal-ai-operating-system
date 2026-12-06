
from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/live")
def liveness_check():
    """Check whether the API process is running."""
    return {
        "status": "alive",
    }


@router.get("/ready")
def readiness_check():
    """Check whether the API is accepting requests."""
    return {
        "status": "ready",
    }
