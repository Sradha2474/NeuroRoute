"""Application errors, rendered as a consistent {"error": {...}} envelope."""

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.logging import get_logger

logger = get_logger("errors")


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class InvalidUploadError(AppError):
    status_code = 415
    code = "invalid_upload"


class UploadTooLargeError(AppError):
    status_code = 413
    code = "upload_too_large"


class NotImplementedFeatureError(AppError):
    """Raised by every placeholder so nothing silently pretends to work."""

    status_code = 501
    code = "not_implemented"

    def __init__(self, feature: str, phase: int) -> None:
        super().__init__(f"{feature} is not implemented yet (planned for Phase {phase}).")


class ProviderUnavailableError(AppError):
    status_code = 503
    code = "provider_unavailable"


def _envelope(status: int, code: str, message: str, details: object = None) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "details": details}}
    return JSONResponse(status_code=status, content=jsonable_encoder(body))


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError) -> JSONResponse:
        return _envelope(exc.status_code, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Omit raw input and exception objects from the echoed details.
        details = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return _envelope(422, "validation_error", "Request validation failed.", details)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return _envelope(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled error", exc_info=exc)
        return _envelope(500, "internal_error", "An internal error occurred.")
