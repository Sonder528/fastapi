from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError, WebSocketRequestValidationError
from fastapi.utils import is_body_allowed_for_status_code
from fastapi.websockets import WebSocket
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.status import WS_1008_POLICY_VIOLATION


async def http_exception_handler(request: Request, exc: HTTPException) -> Response:
    headers = getattr(exc, "headers", None)
    if not is_body_allowed_for_status_code(exc.status_code):
        return Response(status_code=exc.status_code, headers=headers)
    return JSONResponse(
        {"detail": exc.detail}, status_code=exc.status_code, headers=headers
    )


def _get_error_loc_name(error: dict[str, Any]) -> str:
    loc = error.get("loc", ())
    if loc:
        param_types = ("body", "path", "query", "header", "cookie")
        if loc[0] in param_types and len(loc) > 1:
            return ".".join(str(x) for x in loc[1:])
        return ".".join(str(x) for x in loc)
    return ""


def _group_errors_by_field(errors: list[dict[str, Any]]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for error in errors:
        field = _get_error_loc_name(error)
        if field not in result:
            result[field] = []
        result[field].append(error.get("msg", ""))
    return result


def _generate_user_message(errors: list[dict[str, Any]]) -> str:
    grouped = _group_errors_by_field(errors)
    field_count = len(grouped)
    
    if field_count == 0:
        return "Validation failed"
    
    if field_count == 1:
        field = list(grouped.keys())[0]
        messages = grouped[field]
        if len(messages) == 1:
            return f"{field}: {messages[0]}"
        return f"{field}: {'; '.join(messages)}"
    
    fields = list(grouped.keys())
    if field_count <= 3:
        return f"Validation failed for: {', '.join(fields)}"
    return f"{field_count} fields failed validation"


async def request_validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = exc.errors()
    content = {
        "detail": jsonable_encoder(errors),
        "errors": _group_errors_by_field(errors),
        "message": _generate_user_message(errors),
    }
    return JSONResponse(
        status_code=422,
        content=content,
    )


async def websocket_request_validation_exception_handler(
    websocket: WebSocket, exc: WebSocketRequestValidationError
) -> None:
    await websocket.close(
        code=WS_1008_POLICY_VIOLATION, reason=jsonable_encoder(exc.errors())
    )
