"""FastAPI application factory for guarded financial inference."""

from __future__ import annotations

import json
import logging
import re
import secrets
import time
import uuid
from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.security import APIKeyHeader
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram

from . import __version__
from .config import Settings
from .errors import AuthenticationFailed, GuardrailViolation, ModelInvariantError
from .guardrails import evaluate_request
from .schemas import (
    FieldViolation,
    FinancialAgentResult,
    FinancialInferenceRequest,
    HealthResponse,
    Problem,
)
from .scorer import MODEL_VERSION, ReferenceScorer

LOGGER = logging.getLogger("crux.financial_agent")
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")
INTERNAL_TOKEN = APIKeyHeader(
    name="X-Crux-Internal-Token",
    scheme_name="internalServiceToken",
    description="Service credential supplied by the orchestrator; never a user token.",
    auto_error=False,
)


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", f"req_{uuid.uuid4().hex}")


def _problem_response(
    request: Request,
    *,
    status: int,
    code: str,
    title: str,
    detail: str | None = None,
    errors: list[FieldViolation] | None = None,
) -> JSONResponse:
    problem = Problem(
        title=title,
        status=status,
        code=code,
        detail=detail,
        request_id=_request_id(request),
        errors=errors or [],
    )
    return JSONResponse(
        status_code=status,
        content=problem.model_dump(mode="json"),
        media_type="application/problem+json",
    )


def _safe_validation_errors(exc: RequestValidationError) -> list[FieldViolation]:
    violations: list[FieldViolation] = []
    for error in exc.errors()[:64]:
        location = ".".join(
            str(part) for part in error.get("loc", ()) if part != "body"
        )
        violations.append(
            FieldViolation(
                field=location or "request",
                message=str(error.get("msg", "Invalid value"))[:280],
            )
        )
    return violations


def _route_label(path: str) -> str:
    allowed = {
        "/health/live",
        "/health/ready",
        "/internal/v1/financial-inferences",
        "/metrics",
    }
    return path if path in allowed else "other"


def create_app(
    settings: Settings | None = None,
    scorer: ReferenceScorer | None = None,
) -> FastAPI:
    """Create an isolated app with injected policy and model runtime."""

    runtime_settings = settings or Settings.from_env()
    runtime_scorer = scorer or ReferenceScorer()
    registry = CollectorRegistry()
    request_count = Counter(
        "crux_financial_agent_http_requests_total",
        "HTTP requests handled by route and status.",
        ("method", "route", "status"),
        registry=registry,
    )
    request_duration = Histogram(
        "crux_financial_agent_http_request_duration_seconds",
        "HTTP request duration without identifier labels.",
        ("method", "route"),
        registry=registry,
        buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
    )

    app = FastAPI(
        title="Crux Financial Agent",
        version=__version__,
        summary="Guarded internal financial-health reference inference service.",
        description=(
            "Consumes normalized, non-PII financial features. This reference scorer "
            "is advisory-only and is not a credit approval or underwriting model."
        ),
        docs_url="/docs" if runtime_settings.environment != "production" else None,
        redoc_url=None,
        openapi_url=(
            "/openapi.json" if runtime_settings.environment != "production" else None
        ),
    )
    app.state.settings = runtime_settings
    app.state.scorer = runtime_scorer
    app.state.metrics_registry = registry

    @app.middleware("http")
    async def request_controls(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        started = time.perf_counter()
        supplied_id = request.headers.get("X-Request-ID", "")
        request.state.request_id = (
            supplied_id
            if REQUEST_ID_PATTERN.fullmatch(supplied_id)
            else f"req_{uuid.uuid4().hex}"
        )
        route = _route_label(request.url.path)
        response: Response

        content_length = request.headers.get("content-length")
        if content_length:
            try:
                declared_size = int(content_length)
            except ValueError:
                response = _problem_response(
                    request,
                    status=400,
                    code="MALFORMED_CONTENT_LENGTH",
                    title="Malformed content length",
                )
            else:
                if declared_size > runtime_settings.max_request_bytes:
                    response = _problem_response(
                        request,
                        status=413,
                        code="PAYLOAD_TOO_LARGE",
                        title="Request payload is too large",
                    )
                else:
                    response = await call_next(request)
        elif request.method in {"POST", "PUT", "PATCH"}:
            body = await request.body()
            if len(body) > runtime_settings.max_request_bytes:
                response = _problem_response(
                    request,
                    status=413,
                    code="PAYLOAD_TOO_LARGE",
                    title="Request payload is too large",
                )
            else:
                response = await call_next(request)
        else:
            response = await call_next(request)

        response.headers["X-Request-ID"] = request.state.request_id
        elapsed = time.perf_counter() - started
        request_count.labels(request.method, route, str(response.status_code)).inc()
        request_duration.labels(request.method, route).observe(elapsed)
        LOGGER.info(
            json.dumps(
                {
                    "event": "request_completed",
                    "request_id": request.state.request_id,
                    "method": request.method,
                    "route": route,
                    "status": response.status_code,
                    "duration_ms": round(elapsed * 1_000, 3),
                    "model_version": MODEL_VERSION,
                },
                separators=(",", ":"),
            )
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return _problem_response(
            request,
            status=422,
            code="VALIDATION_FAILED",
            title="Request validation failed",
            detail="One or more request fields are invalid.",
            errors=_safe_validation_errors(exc),
        )

    @app.exception_handler(GuardrailViolation)
    async def guardrail_exception_handler(
        request: Request,
        exc: GuardrailViolation,
    ) -> JSONResponse:
        return _problem_response(
            request,
            status=exc.status_code,
            code=exc.code,
            title="Inference request rejected",
            detail=exc.message,
        )

    @app.exception_handler(ModelInvariantError)
    async def invariant_exception_handler(
        request: Request,
        exc: ModelInvariantError,
    ) -> JSONResponse:
        LOGGER.error(
            json.dumps(
                {
                    "event": "model_result_quarantined",
                    "request_id": _request_id(request),
                    "reason": type(exc).__name__,
                    "model_version": MODEL_VERSION,
                },
                separators=(",", ":"),
            )
        )
        return _problem_response(
            request,
            status=500,
            code="MODEL_RESULT_REJECTED",
            title="Model result failed integrity checks",
            detail="No financial score was produced.",
        )

    def require_internal_token(
        token: Annotated[str | None, Depends(INTERNAL_TOKEN)] = None,
    ) -> None:
        if token is None or not secrets.compare_digest(
            token,
            runtime_settings.internal_api_token,
        ):
            raise AuthenticationFailed()

    @app.get("/health/live", response_model=HealthResponse, tags=["Health"])
    async def live() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service="financial-agent",
            version=__version__,
            model_version=MODEL_VERSION,
        )

    @app.get("/health/ready", response_model=HealthResponse, tags=["Health"])
    async def ready() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service="financial-agent",
            version=__version__,
            model_version=MODEL_VERSION,
        )

    @app.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        from prometheus_client import generate_latest

        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    problem_schema = {"schema": {"$ref": "#/components/schemas/Problem"}}
    problem_responses: dict[int | str, dict[str, Any]] = {
        401: {
            "description": "Internal authentication failed.",
            "model": Problem,
            "content": {"application/problem+json": problem_schema},
        },
        413: {
            "description": "Request body exceeds policy.",
            "model": Problem,
            "content": {"application/problem+json": problem_schema},
        },
        422: {
            "description": "Validation or guardrail rejection.",
            "model": Problem,
            "content": {"application/problem+json": problem_schema},
        },
        500: {
            "description": "Result failed integrity checks.",
            "model": Problem,
            "content": {"application/problem+json": problem_schema},
        },
    }

    @app.post(
        "/internal/v1/financial-inferences",
        response_model=FinancialAgentResult,
        responses=problem_responses,
        dependencies=[Depends(require_internal_token)],
        tags=["Financial inference"],
        summary="Run guarded reference financial inference",
    )
    async def create_financial_inference(
        request: FinancialInferenceRequest,
        request_id: Annotated[
            str | None,
            Header(
                alias="X-Request-ID",
                min_length=8,
                max_length=128,
                description="End-to-end request correlation identifier.",
            ),
        ] = None,
        traceparent: Annotated[
            str | None,
            Header(
                alias="Traceparent",
                min_length=1,
                max_length=128,
                description="W3C distributed tracing context.",
            ),
        ] = None,
    ) -> FinancialAgentResult:
        del request_id, traceparent
        context = evaluate_request(request, runtime_settings)
        return runtime_scorer.predict(request, context, runtime_settings)

    default_openapi = app.openapi

    def accurate_openapi() -> dict[str, Any]:
        """Remove FastAPI's fallback media type from problem responses."""

        schema = default_openapi()
        responses = schema["paths"]["/internal/v1/financial-inferences"]["post"][
            "responses"
        ]
        for status in ("401", "413", "422", "500"):
            responses[status]["content"].pop("application/json", None)
        return schema

    app.openapi = accurate_openapi  # type: ignore[method-assign]
    return app
