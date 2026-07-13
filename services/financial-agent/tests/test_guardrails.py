from __future__ import annotations

from datetime import timedelta

import pytest

from crux_financial_agent.errors import GuardrailViolation, ModelInvariantError
from crux_financial_agent.guardrails import evaluate_request, validate_result
from crux_financial_agent.schemas import HealthBand
from crux_financial_agent.scorer import ReferenceScorer

from .factories import NOW, inference_request, settings


def _source(
    name: str,
    *,
    status: str = "available",
    as_of_offset_days: int = -1,
) -> dict[str, object]:
    as_of = NOW + timedelta(days=as_of_offset_days)
    return {
        "source": name,
        "status": status,
        "as_of": as_of,
        "window_start": as_of - timedelta(days=30),
        "window_end": as_of,
        "provenance_version": "synthetic-v1",
    }


def test_complete_request_passes_without_warnings() -> None:
    context = evaluate_request(inference_request(), settings())

    assert context.feature_coverage == 1
    assert context.source_quality == 1
    assert context.warnings == ()


@pytest.mark.parametrize(
    ("consent_updates", "expected_code"),
    [
        ({"status": "revoked"}, "CONSENT_REVOKED"),
        ({"status": "expired"}, "CONSENT_EXPIRED"),
        ({"expires_at": NOW}, "CONSENT_EXPIRED"),
        (
            {"verified_at": NOW - timedelta(minutes=16)},
            "CONSENT_ATTESTATION_STALE",
        ),
        (
            {"business_id": "biz_01J2X3CRUX000000000000002"},
            "CONSENT_BUSINESS_MISMATCH",
        ),
    ],
)
def test_consent_guardrails_fail_closed(
    consent_updates: dict[str, object],
    expected_code: str,
) -> None:
    request = inference_request(consent_updates=consent_updates)

    with pytest.raises(GuardrailViolation) as error:
        evaluate_request(request, settings())

    assert error.value.code == expected_code


def test_insufficient_feature_coverage_is_rejected() -> None:
    request = inference_request(
        feature_values={
            "liquidity_ratio": 1.0,
            "cashflow_coverage_ratio": None,
            "cashflow_volatility": None,
            "emi_burden_ratio": None,
            "gst_on_time_ratio": None,
            "revenue_trend": None,
            "account_history_months": None,
            "bounced_payment_ratio": None,
        }
    )

    with pytest.raises(GuardrailViolation) as error:
        evaluate_request(request, settings())

    assert error.value.code == "INSUFFICIENT_FEATURE_COVERAGE"


def test_stale_source_is_rejected() -> None:
    stale = NOW - timedelta(days=91)
    request = inference_request(
        source_updates=[
            {
                "source": "account_aggregator",
                "status": "available",
                "as_of": stale,
                "window_start": stale - timedelta(days=30),
                "window_end": stale,
                "provenance_version": "synthetic-v1",
            }
        ]
    )

    with pytest.raises(GuardrailViolation) as error:
        evaluate_request(request, settings())

    assert error.value.code == "INSUFFICIENT_FRESH_DATA"


@pytest.mark.parametrize(
    ("request_factory", "expected_code"),
    [
        (
            lambda: inference_request(
                consent_updates={"verified_at": NOW + timedelta(minutes=6)}
            ),
            "CONSENT_ATTESTATION_IN_FUTURE",
        ),
        (
            lambda: inference_request(
                consent_updates={
                    "scopes": [
                        "account_transactions",
                        "account_transactions",
                        "loan_accounts",
                    ]
                }
            ),
            "DUPLICATE_CONSENT_SCOPE",
        ),
        (
            lambda: inference_request(
                source_updates=[_source("account_aggregator")] * 2
            ),
            "DUPLICATE_DATA_SOURCE",
        ),
        (
            lambda: inference_request(
                feature_updates={"as_of": NOW + timedelta(minutes=6)}
            ),
            "FEATURE_SNAPSHOT_IN_FUTURE",
        ),
        (
            lambda: inference_request(
                feature_updates={"as_of": NOW - timedelta(days=91)}
            ),
            "INSUFFICIENT_FRESH_DATA",
        ),
        (
            lambda: inference_request(
                consent_updates={"scopes": ["gst_returns", "loan_accounts"]}
            ),
            "CONSENT_SCOPE_INSUFFICIENT",
        ),
        (
            lambda: inference_request(
                source_updates=[
                    {
                        **_source("account_aggregator"),
                        "status": "missing",
                    }
                ]
            ),
            "INCONSISTENT_SOURCE_FRESHNESS",
        ),
        (
            lambda: inference_request(
                source_updates=[
                    {
                        **_source("account_aggregator"),
                        "as_of": None,
                    }
                ]
            ),
            "INCONSISTENT_SOURCE_FRESHNESS",
        ),
        (
            lambda: inference_request(
                source_updates=[_source("account_aggregator", as_of_offset_days=1)]
            ),
            "SOURCE_TIMESTAMP_IN_FUTURE",
        ),
        (
            lambda: inference_request(
                source_updates=[
                    {
                        **_source("account_aggregator"),
                        "window_start": NOW,
                    }
                ]
            ),
            "INVALID_SOURCE_WINDOW",
        ),
    ],
)
def test_request_policy_rejections(
    request_factory: object,
    expected_code: str,
) -> None:
    with pytest.raises(GuardrailViolation) as error:
        evaluate_request(request_factory(), settings())  # type: ignore[operator]

    assert error.value.code == expected_code


def test_source_quality_warnings_are_explicit() -> None:
    missing = {
        "source": "loan_accounts",
        "status": "missing",
        "as_of": None,
        "window_start": None,
        "window_end": None,
        "provenance_version": "synthetic-v1",
    }
    request = inference_request(
        source_updates=[
            _source("account_aggregator", status="partial"),
            _source("gst", status="stale"),
            missing,
        ]
    )

    context = evaluate_request(request, settings())

    assert set(context.warnings) == {
        "MISSING_DATA_SOURCE",
        "PARTIAL_DATA_SOURCE",
        "SOURCE_DECLARED_STALE",
    }


def test_naive_timestamp_is_rejected() -> None:
    request = inference_request(feature_updates={"as_of": NOW.replace(tzinfo=None)})

    with pytest.raises(GuardrailViolation) as error:
        evaluate_request(request, settings())

    assert error.value.code == "TIMEZONE_REQUIRED"


def test_input_digest_mismatch_is_rejected() -> None:
    request = inference_request().model_copy(
        update={
            "features": inference_request().features.model_copy(
                update={"input_digest": "sha256:" + "f" * 64}
            )
        }
    )

    with pytest.raises(GuardrailViolation) as error:
        evaluate_request(request, settings())

    assert error.value.code == "INPUT_DIGEST_MISMATCH"


def test_result_band_invariant_fails_closed() -> None:
    runtime_settings = settings()
    request = inference_request()
    result = ReferenceScorer().predict(
        request,
        evaluate_request(request, runtime_settings),
        runtime_settings,
    )
    invalid = result.model_copy(update={"health_band": HealthBand.CRITICAL})

    with pytest.raises(ModelInvariantError, match="Health band"):
        validate_result(invalid, runtime_settings)


def test_result_cross_field_invariants_fail_closed() -> None:
    runtime_settings = settings()
    request = inference_request()
    result = ReferenceScorer().predict(
        request,
        evaluate_request(request, runtime_settings),
        runtime_settings,
    )
    invalid_results = [
        result.model_copy(
            update={
                "overall": result.overall.model_copy(
                    update={"lower_bound": result.overall.value + 1}
                )
            }
        ),
        result.model_copy(update={"components": result.components[:3]}),
        result.model_copy(
            update={
                "components": [
                    result.components[0].model_copy(update={"weight": 0.9}),
                    *result.components[1:],
                ]
            }
        ),
        result.model_copy(update={"valid_until": result.computed_at}),
        result.model_copy(
            update={"valid_until": result.valid_until + timedelta(days=1)}
        ),
        result.model_copy(update={"input_digest": "sha256:" + "0" * 64}),
        result.model_copy(update={"factors": [result.factors[0], result.factors[0]]}),
    ]

    for invalid in invalid_results:
        with pytest.raises(ModelInvariantError):
            validate_result(invalid, runtime_settings)
