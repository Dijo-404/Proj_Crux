#!/usr/bin/env python3
"""Print a fresh synthetic financial-inference request for local smoke tests."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from crux_financial_agent.guardrails import canonical_snapshot_digest
from crux_financial_agent.schemas import FinancialInferenceRequest


def build_sample(now: datetime | None = None) -> dict[str, Any]:
    """Build and self-validate a non-PII request with current policy timestamps."""

    generated_at = (now or datetime.now(UTC)).astimezone(UTC)
    source_time = generated_at - timedelta(days=1)
    payload: dict[str, Any] = {
        "computation_id": "cmp_01J2X3CRUX000000000000001",
        "business_id": "biz_01J2X3CRUX000000000000001",
        "correlation_id": "req_local_smoke_00000001",
        "consent": {
            "consent_id": "con_01J2X3CRUX000000000000001",
            "business_id": "biz_01J2X3CRUX000000000000001",
            "purpose": "financial_health_scoring",
            "scopes": [
                "account_transactions",
                "gst_returns",
                "loan_accounts",
            ],
            "status": "active",
            "verified_at": generated_at.isoformat(),
            "expires_at": (generated_at + timedelta(hours=1)).isoformat(),
            "policy_version": "consent-policy-v1",
        },
        "features": {
            "schema_version": "1.0.0",
            "preprocessing_version": "reference-preprocessing-v1",
            "as_of": source_time.isoformat(),
            "input_digest": "sha256:" + "0" * 64,
            "values": {
                "liquidity_ratio": 1.8,
                "cashflow_coverage_ratio": 1.35,
                "cashflow_volatility": 0.25,
                "emi_burden_ratio": 0.2,
                "gst_on_time_ratio": 0.95,
                "revenue_trend": 0.12,
                "account_history_months": 36,
                "bounced_payment_ratio": 0.02,
            },
            "sources": [
                {
                    "source": source,
                    "status": "available",
                    "as_of": source_time.isoformat(),
                    "window_start": (source_time - timedelta(days=30)).isoformat(),
                    "window_end": source_time.isoformat(),
                    "provenance_version": "synthetic-local-v1",
                }
                for source in ("account_aggregator", "gst", "loan_accounts")
            ],
        },
    }
    request = FinancialInferenceRequest.model_validate(payload)
    payload["features"]["input_digest"] = canonical_snapshot_digest(request)
    return FinancialInferenceRequest.model_validate(payload).model_dump(mode="json")


def main() -> None:
    print(json.dumps(build_sample(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
