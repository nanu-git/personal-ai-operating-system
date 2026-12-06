
import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
):
    request_id = get_request_id(request)

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": "http_error",
                "message": str(exc.detail),
                "request_id": request_id,
            }
        },
        headers=exc.headers,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    request_id = get_request_id(request)

    errors = [
        {
            "location": error["loc"],
            "message": error["msg"],
            "type": error["type"],
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": "Request validation failed.",
                "details": errors,
                "request_id": request_id,
            }
        },
    )


async def global_exception_handler(
    request: Request,
    exc: Exception,
):
    request_id = get_request_id(request)

    logger.exception(
        "Unhandled application exception | request_id=%s",
        request_id,
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_server_error",
                "message": "An unexpected error occurred.",
                "request_id": request_id,
            }
        },
        headers={
            "X-Request-ID": request_id,
        },
    )