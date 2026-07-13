from __future__ import annotations

import json
import logging

from fastapi.testclient import TestClient

from crux_financial_agent.app import create_app
from crux_financial_agent.errors import ModelInvariantError
from crux_financial_agent.scorer import ReferenceScorer

from .factories import TOKEN, request_payload, settings


def test_health_endpoints_do_not_require_internal_token(client: TestClient) -> None:
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").json()["model_version"] == "0.1.0"


def test_openapi_declares_authentication_and_problem_schema() -> None:
    schema = create_app(settings()).openapi()
    operation = schema["paths"]["/internal/v1/financial-inferences"]["post"]

    assert operation["security"] == [{"internalServiceToken": []}]
    assert "Problem" in schema["components"]["schemas"]
    assert "application/json" not in operation["responses"]["401"]["content"]
    assert (
        operation["responses"]["401"]["content"]["application/problem+json"]["schema"][
            "$ref"
        ]
        == "#/components/schemas/Problem"
    )


def test_inference_requires_internal_token(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/financial-inferences",
        json=request_payload(),
    )

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "UNAUTHENTICATED"


def test_valid_inference_returns_guarded_result(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/financial-inferences",
        headers={"X-Crux-Internal-Token": TOKEN, "X-Request-ID": "req_test_1234"},
        json=request_payload(),
    )

    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["overall"]["lower_bound"] <= body["overall"]["value"]
    assert body["overall"]["value"] <= body["overall"]["upper_bound"] <= 100
    assert {component["code"] for component in body["components"]} == {
        "liquidity",
        "cashflow_stability",
        "debt_capacity",
        "compliance",
    }
    assert body["guardrails"]["decision_use"] == "advisory_only"
    assert response.headers["X-Request-ID"] == "req_test_1234"


def test_unexpected_pii_field_is_rejected_without_echo(client: TestClient) -> None:
    payload = request_payload()
    canary = "ABCDE1234F"
    payload["features"]["values"]["pan"] = canary

    response = client.post(
        "/internal/v1/financial-inferences",
        headers={"X-Crux-Internal-Token": TOKEN},
        json=payload,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_FAILED"
    assert canary not in response.text


def test_oversized_payload_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/financial-inferences",
        headers={
            "X-Crux-Internal-Token": TOKEN,
            "Content-Type": "application/json",
        },
        content=json.dumps({"padding": "x" * 70_000}),
    )

    assert response.status_code == 413
    assert response.json()["code"] == "PAYLOAD_TOO_LARGE"


def test_logs_and_metrics_do_not_contain_financial_identifiers(
    client: TestClient,
    caplog: object,
) -> None:
    logger = logging.getLogger("crux.financial_agent")
    logger.setLevel(logging.INFO)
    payload = request_payload()

    with caplog.at_level(logging.INFO, logger="crux.financial_agent"):  # type: ignore[attr-defined]
        response = client.post(
            "/internal/v1/financial-inferences",
            headers={"X-Crux-Internal-Token": TOKEN},
            json=payload,
        )
    metrics = client.get("/metrics").text
    captured = caplog.text  # type: ignore[attr-defined]

    assert response.status_code == 200
    assert payload["business_id"] not in captured
    assert payload["consent"]["consent_id"] not in captured
    assert payload["business_id"] not in metrics
    assert payload["consent"]["consent_id"] not in metrics


def test_model_invariant_failure_returns_safe_problem() -> None:
    class BrokenScorer(ReferenceScorer):
        def predict(self, *args: object, **kwargs: object):  # type: ignore[no-untyped-def]
            raise ModelInvariantError("sensitive internal reason")

    with TestClient(create_app(settings(), BrokenScorer())) as client:
        response = client.post(
            "/internal/v1/financial-inferences",
            headers={"X-Crux-Internal-Token": TOKEN},
            json=request_payload(),
        )

    assert response.status_code == 500
    assert response.json()["code"] == "MODEL_RESULT_REJECTED"
    assert "sensitive internal reason" not in response.text
