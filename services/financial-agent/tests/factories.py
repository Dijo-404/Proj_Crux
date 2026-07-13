"""Synthetic request factories shared by component tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from crux_financial_agent.config import Settings
from crux_financial_agent.guardrails import canonical_snapshot_digest
from crux_financial_agent.schemas import FinancialInferenceRequest

NOW = datetime(2026, 7, 13, 12, 0, tzinfo=UTC)
TOKEN = "test-internal-token-that-is-at-least-32-chars"


def settings(**updates: Any) -> Settings:
    values: dict[str, Any] = {
        "internal_api_token": TOKEN,
        "environment": "test",
        "clock": lambda: NOW,
    }
    values.update(updates)
    return Settings(**values)


def request_payload(
    *,
    feature_values: dict[str, float | int | None] | None = None,
    consent_updates: dict[str, Any] | None = None,
    feature_updates: dict[str, Any] | None = None,
    source_updates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    features = feature_values or {
        "liquidity_ratio": 1.8,
        "cashflow_coverage_ratio": 1.35,
        "cashflow_volatility": 0.25,
        "emi_burden_ratio": 0.2,
        "gst_on_time_ratio": 0.95,
        "revenue_trend": 0.12,
        "account_history_months": 36,
        "bounced_payment_ratio": 0.02,
    }
    consent: dict[str, Any] = {
        "consent_id": "con_01J2X3CRUX000000000000001",
        "business_id": "biz_01J2X3CRUX000000000000001",
        "purpose": "financial_health_scoring",
        "scopes": ["account_transactions", "gst_returns", "loan_accounts"],
        "status": "active",
        "verified_at": NOW - timedelta(minutes=1),
        "expires_at": NOW + timedelta(days=1),
        "policy_version": "consent-policy-v1",
    }
    consent.update(consent_updates or {})

    sources = source_updates or [
        {
            "source": source,
            "status": "available",
            "as_of": NOW - timedelta(days=1),
            "window_start": NOW - timedelta(days=31),
            "window_end": NOW - timedelta(days=1),
            "provenance_version": "synthetic-v1",
        }
        for source in ("account_aggregator", "gst", "loan_accounts")
    ]
    feature_snapshot: dict[str, Any] = {
        "schema_version": "1.0.0",
        "preprocessing_version": "reference-preprocessing-v1",
        "as_of": NOW - timedelta(days=1),
        "input_digest": "sha256:" + "0" * 64,
        "values": features,
        "sources": sources,
    }
    feature_snapshot.update(feature_updates or {})
    payload: dict[str, Any] = {
        "computation_id": "cmp_01J2X3CRUX000000000000001",
        "business_id": "biz_01J2X3CRUX000000000000001",
        "correlation_id": "req_01J2X3CRUX000000000000001",
        "consent": consent,
        "features": feature_snapshot,
    }
    request = FinancialInferenceRequest.model_validate(payload)
    payload["features"]["input_digest"] = canonical_snapshot_digest(request)
    return FinancialInferenceRequest.model_validate(payload).model_dump(mode="json")


def inference_request(**kwargs: Any) -> FinancialInferenceRequest:
    return FinancialInferenceRequest.model_validate(request_payload(**kwargs))
