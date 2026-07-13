#!/usr/bin/env python3
"""Run deterministic financial-agent release scenarios through the real ASGI app."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import ValidationError

from crux_financial_agent.app import create_app
from crux_financial_agent.config import Settings
from crux_financial_agent.guardrails import canonical_snapshot_digest
from crux_financial_agent.schemas import FinancialInferenceRequest
from crux_financial_agent.scorer import artifact_digest

TOKEN = "synthetic-harness-token-with-32-characters"  # noqa: S105
BUSINESS_ID = "biz_01J2X3CRUX000000000000001"
CONSENT_ID = "con_01J2X3CRUX000000000000001"


class HarnessFailure(RuntimeError):
    """One or more release-gate assertions failed."""


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise HarnessFailure("evaluation_time must contain a timezone")
    return parsed.astimezone(UTC)


def build_payload(scenario: dict[str, Any], now: datetime) -> dict[str, Any]:
    consent_config = scenario.get("consent", {})
    age_days = int(scenario.get("source_age_days", 1))
    source_time = now - timedelta(days=age_days)
    expires_offset = int(consent_config.get("expires_offset_minutes", 60))
    payload: dict[str, Any] = {
        "computation_id": "cmp_01J2X3CRUX000000000000001",
        "business_id": BUSINESS_ID,
        "correlation_id": "req_01J2X3CRUX000000000000001",
        "consent": {
            "consent_id": CONSENT_ID,
            "business_id": BUSINESS_ID,
            "purpose": "financial_health_scoring",
            "scopes": ["account_transactions", "gst_returns", "loan_accounts"],
            "status": consent_config.get("status", "active"),
            "verified_at": (now - timedelta(minutes=1)).isoformat(),
            "expires_at": (now + timedelta(minutes=expires_offset)).isoformat(),
            "policy_version": "consent-policy-v1",
        },
        "features": {
            "schema_version": "1.0.0",
            "preprocessing_version": "reference-preprocessing-v1",
            "as_of": source_time.isoformat(),
            "input_digest": "sha256:" + "0" * 64,
            "values": scenario["features"],
            "sources": [
                {
                    "source": source,
                    "status": "available",
                    "as_of": source_time.isoformat(),
                    "window_start": (source_time - timedelta(days=30)).isoformat(),
                    "window_end": source_time.isoformat(),
                    "provenance_version": "synthetic-harness-v1",
                }
                for source in ("account_aggregator", "gst", "loan_accounts")
            ],
        },
    }
    try:
        request = FinancialInferenceRequest.model_validate(payload)
    except ValidationError:
        return payload
    payload["features"]["input_digest"] = canonical_snapshot_digest(request)
    return payload


def assert_success(
    name: str,
    body: dict[str, Any],
    expected: dict[str, Any],
) -> None:
    overall = body["overall"]
    value = float(overall["value"])
    width = float(overall["upper_bound"] - overall["lower_bound"])
    if not expected["overall_min"] <= value <= expected["overall_max"]:
        raise HarnessFailure(f"{name}: overall score {value} is outside expected range")
    if "health_band" in expected and body["health_band"] != expected["health_band"]:
        raise HarnessFailure(f"{name}: unexpected health band {body['health_band']}")
    if width > float(expected.get("maximum_interval_width", math.inf)):
        raise HarnessFailure(f"{name}: confidence interval is too wide ({width})")
    if width < float(expected.get("minimum_interval_width", 0)):
        raise HarnessFailure(f"{name}: confidence interval is too narrow ({width})")
    warnings = set(body["guardrails"]["warnings"])
    missing_warnings = set(expected.get("warnings", [])) - warnings
    if missing_warnings:
        raise HarnessFailure(f"{name}: missing warnings {sorted(missing_warnings)}")
    if body["guardrails"]["decision_use"] != "advisory_only":
        raise HarnessFailure(f"{name}: decision-use guardrail is absent")


def percentile_95(values: list[float]) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(len(ordered) * 0.95) - 1)
    return ordered[index]


def run_harness(config_path: Path, manifest_path: Path) -> dict[str, Any]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["artifact_digest"] != artifact_digest():
        raise HarnessFailure("model manifest digest does not match the scorer")

    now = parse_time(config["evaluation_time"])
    settings = Settings(
        internal_api_token=TOKEN,
        environment="test",
        clock=lambda: now,
    )
    timings: list[float] = []
    results: list[dict[str, Any]] = []
    with TestClient(create_app(settings)) as client:
        for scenario in config["scenarios"]:
            payload = build_payload(scenario, now)
            started = time.perf_counter()
            response = client.post(
                "/internal/v1/financial-inferences",
                headers={"X-Crux-Internal-Token": TOKEN},
                json=payload,
            )
            elapsed_ms = (time.perf_counter() - started) * 1_000
            timings.append(elapsed_ms)
            expected = scenario["expected"]
            if response.status_code != expected["status"]:
                raise HarnessFailure(
                    f"{scenario['name']}: expected HTTP {expected['status']}, "
                    f"received {response.status_code}"
                )
            body = response.json()
            if response.status_code == 200:
                assert_success(scenario["name"], body, expected)
                replay = client.post(
                    "/internal/v1/financial-inferences",
                    headers={"X-Crux-Internal-Token": TOKEN},
                    json=payload,
                )
                if replay.json() != body:
                    raise HarnessFailure(
                        f"{scenario['name']}: replay was not deterministic"
                    )
            elif body.get("code") != expected["code"]:
                raise HarnessFailure(
                    f"{scenario['name']}: expected {expected['code']}, "
                    f"received {body.get('code')}"
                )
            results.append(
                {
                    "name": scenario["name"],
                    "status": "passed",
                    "http_status": response.status_code,
                    "duration_ms": round(elapsed_ms, 3),
                }
            )

    p95_ms = percentile_95(timings)
    if p95_ms > float(config["warm_p95_budget_ms"]):
        raise HarnessFailure(
            f"warm in-process p95 {p95_ms:.3f} ms exceeds "
            f"{config['warm_p95_budget_ms']} ms"
        )
    return {
        "status": "passed",
        "model_version": manifest["model_version"],
        "artifact_digest": manifest["artifact_digest"],
        "scenario_count": len(results),
        "warm_p95_ms": round(p95_ms, 3),
        "results": results,
    }


def parse_args() -> argparse.Namespace:
    script_dir = Path(__file__).resolve().parent
    repository_root = script_dir.parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scenarios",
        type=Path,
        default=script_dir / "reference-v1.scenarios.json",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=(
            repository_root
            / "ml/artifacts/financial-health-reference-v0.1.0/manifest.json"
        ),
    )
    parser.add_argument("--report", type=Path, help="Optional JSON report path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        report = run_harness(args.scenarios.resolve(), args.manifest.resolve())
    except (HarnessFailure, OSError, KeyError, TypeError, ValueError) as exc:
        print(f"Financial-agent harness failed: {exc}", file=sys.stderr)
        return 1
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
