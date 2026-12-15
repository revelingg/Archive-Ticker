from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, TimeoutError
from starlette.exceptions import HTTPException

from app.api.routes.catalog import router
from app.core.errors import Problem

app = FastAPI(
    title="Archive Ticker",
    version="0.1.0",
    openapi_url="/api/v1/openapi.json",
    docs_url=None,
    redoc_url=None,
    redirect_slashes=False,
)
app.include_router(router)
CODES = {
    400: "bad_request",
    404: "not_found",
    409: "conflict",
    422: "validation_error",
    500: "internal_error",
    503: "unavailable",
}


def error(status: int, message: str, *details: dict[str, Any]) -> JSONResponse:
    return JSONResponse(
        {
            "error": {
                "code": CODES.get(status, "bad_request"),
                "message": message,
                "details": details,
                "request_id": f"req_{uuid4().hex}",
            }
        },
        status_code=status,
    )


@app.exception_handler(Problem)
async def problem(request: Request, exc: Problem) -> JSONResponse:
    return error(exc.status, exc.message, *exc.details)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    return error(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    status = (
        400
        if any(
            e["loc"][0] == "query" and e["loc"] != ("query", "as_of") for e in errors
        )
        else 422
    )
    return error(
        status,
        "Invalid request",
        *(
            {"field": ".".join(map(str, e["loc"][1:])) or "body", "issue": e["msg"]}
            for e in errors
        ),
    )


@app.exception_handler(TimeoutError)
@app.exception_handler(OperationalError)
async def unavailable(request: Request, exc: Exception) -> JSONResponse:
    return error(503, "Database unavailable", {"component": "database"})


@app.exception_handler(Exception)
async def unexpected(request: Request, exc: Exception) -> JSONResponse:
    return error(500, "Internal server error")
