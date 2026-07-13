from __future__ import annotations

from crux_financial_agent.guardrails import evaluate_request
from crux_financial_agent.scorer import ReferenceScorer, artifact_digest

from .factories import inference_request, settings


def _predict(**kwargs: object):  # type: ignore[no-untyped-def]
    runtime_settings = settings()
    request = inference_request(**kwargs)
    return ReferenceScorer().predict(
        request,
        evaluate_request(request, runtime_settings),
        runtime_settings,
    )


def test_reference_scorer_is_deterministic() -> None:
    first = _predict()
    second = _predict()

    assert first == second
    assert first.model.artifact_digest == artifact_digest()
    assert first.guardrails.decision_use == "advisory_only"


def test_better_liquidity_does_not_reduce_overall_score() -> None:
    weak = _predict(
        feature_values={
            "liquidity_ratio": 0.2,
            "cashflow_coverage_ratio": 1.35,
            "cashflow_volatility": 0.25,
            "emi_burden_ratio": 0.2,
            "gst_on_time_ratio": 0.95,
            "revenue_trend": 0.12,
            "account_history_months": 36,
            "bounced_payment_ratio": 0.02,
        }
    )
    strong = _predict(
        feature_values={
            "liquidity_ratio": 2.0,
            "cashflow_coverage_ratio": 1.35,
            "cashflow_volatility": 0.25,
            "emi_burden_ratio": 0.2,
            "gst_on_time_ratio": 0.95,
            "revenue_trend": 0.12,
            "account_history_months": 36,
            "bounced_payment_ratio": 0.02,
        }
    )

    assert strong.overall.value >= weak.overall.value
    assert strong.components[0].measure.value > weak.components[0].measure.value


def test_removing_features_widens_uncertainty_and_reduces_quality() -> None:
    complete = _predict()
    partial = _predict(
        feature_values={
            "liquidity_ratio": 1.8,
            "cashflow_coverage_ratio": 1.35,
            "cashflow_volatility": 0.25,
            "emi_burden_ratio": 0.2,
            "gst_on_time_ratio": None,
            "revenue_trend": None,
            "account_history_months": None,
            "bounced_payment_ratio": None,
        }
    )

    complete_width = complete.overall.upper_bound - complete.overall.lower_bound
    partial_width = partial.overall.upper_bound - partial.overall.lower_bound
    assert partial.uncertainty.data_quality < complete.uncertainty.data_quality
    assert partial_width > complete_width
    assert "PARTIAL_FEATURE_SET" in partial.guardrails.warnings
    assert len(partial.uncertainty.missing_inputs) == 4
