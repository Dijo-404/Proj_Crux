"""Transparent deterministic reference scorer used to exercise the ML harness."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import timedelta
from typing import Final

from .config import Settings
from .guardrails import GuardrailContext, validate_result
from .schemas import (
    Effect,
    FinancialAgentResult,
    FinancialInferenceRequest,
    GuardrailReport,
    HealthBand,
    MissingImpact,
    MissingInput,
    ModelMetadata,
    ScoreComponent,
    ScoreFactor,
    ScoreMeasure,
    Uncertainty,
)

MODEL_NAME: Final = "crux_financial_health_reference"
MODEL_VERSION: Final = "0.1.0"
FEATURE_SCHEMA_VERSION: Final = "1.0.0"
POLICY_VERSION: Final = "financial-inference-policy-v1"
PRIOR_SCORE: Final = 50.0


@dataclass(frozen=True, slots=True)
class FeatureRule:
    low: float
    high: float
    invert: bool
    label: str


@dataclass(frozen=True, slots=True)
class ComponentRule:
    label: str
    weight: float
    features: dict[str, float]


FEATURE_RULES: Final = {
    "liquidity_ratio": FeatureRule(0.0, 2.0, False, "Liquidity coverage"),
    "cashflow_coverage_ratio": FeatureRule(0.8, 1.5, False, "Cash-flow coverage"),
    "cashflow_volatility": FeatureRule(0.0, 1.5, True, "Cash-flow volatility"),
    "emi_burden_ratio": FeatureRule(0.0, 0.6, True, "EMI burden"),
    "gst_on_time_ratio": FeatureRule(0.0, 1.0, False, "GST filing timeliness"),
    "revenue_trend": FeatureRule(-0.2, 0.2, False, "Revenue trend"),
    "account_history_months": FeatureRule(0.0, 36.0, False, "Account history"),
    "bounced_payment_ratio": FeatureRule(0.0, 0.2, True, "Bounced payments"),
}
COMPONENT_RULES: Final = {
    "liquidity": ComponentRule(
        "Liquidity",
        0.30,
        {"liquidity_ratio": 0.60, "cashflow_coverage_ratio": 0.40},
    ),
    "cashflow_stability": ComponentRule(
        "Cash-flow stability",
        0.30,
        {
            "cashflow_volatility": 0.50,
            "revenue_trend": 0.30,
            "bounced_payment_ratio": 0.20,
        },
    ),
    "debt_capacity": ComponentRule(
        "Debt capacity",
        0.25,
        {"emi_burden_ratio": 0.70, "cashflow_coverage_ratio": 0.30},
    ),
    "compliance": ComponentRule(
        "Compliance",
        0.15,
        {"gst_on_time_ratio": 1.0},
    ),
}


def _model_specification() -> dict[str, object]:
    return {
        "name": MODEL_NAME,
        "version": MODEL_VERSION,
        "prior": PRIOR_SCORE,
        "features": {
            name: {
                "low": rule.low,
                "high": rule.high,
                "invert": rule.invert,
            }
            for name, rule in FEATURE_RULES.items()
        },
        "components": {
            name: {"weight": rule.weight, "features": rule.features}
            for name, rule in COMPONENT_RULES.items()
        },
        "health_bands": {"critical": 40, "watch": 60, "stable": 80},
    }


def artifact_digest() -> str:
    encoded = json.dumps(
        _model_specification(),
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return f"sha256:{hashlib.sha256(encoded).hexdigest()}"


def _clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(upper, value))


def _feature_score(name: str, value: float) -> float:
    rule = FEATURE_RULES[name]
    scaled = (float(value) - rule.low) / (rule.high - rule.low)
    if rule.invert:
        scaled = 1.0 - scaled
    return _clamp(scaled * 100.0)


def _measure(value: float, width: float) -> ScoreMeasure:
    value = round(_clamp(value), 2)
    return ScoreMeasure(
        value=value,
        lower_bound=round(_clamp(value - width), 2),
        upper_bound=round(_clamp(value + width), 2),
    )


def _health_band(value: float) -> HealthBand:
    if value < 40:
        return HealthBand.CRITICAL
    if value < 60:
        return HealthBand.WATCH
    if value < 80:
        return HealthBand.STABLE
    return HealthBand.STRONG


def _missing_impact(feature_name: str) -> MissingImpact:
    contribution = max(
        (
            component.weight * feature_weight
            for component in COMPONENT_RULES.values()
            for name, feature_weight in component.features.items()
            if name == feature_name
        ),
        default=0.0,
    )
    if contribution >= 0.15:
        return MissingImpact.HIGH
    if contribution >= 0.075:
        return MissingImpact.MEDIUM
    return MissingImpact.LOW


class ReferenceScorer:
    """Deterministic heuristic baseline; not a trained underwriting model."""

    def predict(
        self,
        request: FinancialInferenceRequest,
        context: GuardrailContext,
        settings: Settings,
    ) -> FinancialAgentResult:
        values = request.features.values.model_dump()
        feature_scores = {
            name: _feature_score(name, value)
            for name, value in values.items()
            if value is not None
        }

        components: list[ScoreComponent] = []
        factor_contributions: dict[str, float] = {}
        for code, rule in COMPONENT_RULES.items():
            observed_weight = sum(
                weight
                for name, weight in rule.features.items()
                if name in feature_scores
            )
            if observed_weight:
                observed = (
                    sum(
                        feature_scores[name] * weight
                        for name, weight in rule.features.items()
                        if name in feature_scores
                    )
                    / observed_weight
                )
            else:
                observed = PRIOR_SCORE
            component_value = (
                observed_weight * observed + (1.0 - observed_weight) * PRIOR_SCORE
            )
            width = 6.0 + (1.0 - observed_weight) * 20.0
            width += (1.0 - context.source_quality) * 8.0
            components.append(
                ScoreComponent(
                    code=code,  # type: ignore[arg-type]
                    label=rule.label,
                    measure=_measure(component_value, width),
                    weight=rule.weight,
                )
            )
            for name, feature_weight in rule.features.items():
                if name in feature_scores:
                    factor_contributions[name] = factor_contributions.get(name, 0.0) + (
                        rule.weight
                        * feature_weight
                        * ((feature_scores[name] - PRIOR_SCORE) / 50.0)
                    )

        overall_value = sum(
            component.measure.value * component.weight for component in components
        )
        data_quality = context.feature_coverage * context.source_quality
        overall_width = 5.0 + (1.0 - data_quality) * 24.0
        overall = _measure(overall_value, overall_width)

        factors = []
        for name, impact in sorted(
            factor_contributions.items(),
            key=lambda item: abs(item[1]),
            reverse=True,
        )[:5]:
            effect = Effect.NEUTRAL
            if impact > 0.01:
                effect = Effect.POSITIVE
            elif impact < -0.01:
                effect = Effect.NEGATIVE
            factors.append(
                ScoreFactor(
                    code=name.upper(),
                    title=FEATURE_RULES[name].label,
                    effect=effect,
                    impact=round(_clamp(impact, -1.0, 1.0), 4),
                    evidence_codes=[f"FEATURE_{name.upper()}_V1"],
                )
            )

        missing_inputs = [
            MissingInput(code=name, impact=_missing_impact(name))
            for name in FEATURE_RULES
            if name not in feature_scores
        ]
        warnings = set(context.warnings)
        if overall.upper_bound - overall.lower_bound >= 25:
            warnings.add("WIDE_UNCERTAINTY")

        now = settings.clock()
        result = FinancialAgentResult(
            computation_id=request.computation_id,
            business_id=request.business_id,
            correlation_id=request.correlation_id,
            computed_at=now,
            valid_until=now + timedelta(days=settings.score_validity_days),
            overall=overall,
            health_band=_health_band(overall.value),
            components=components,
            uncertainty=Uncertainty(
                method="prior_shrinkage_reference_v1",
                data_quality=round(data_quality, 4),
                feature_coverage=round(context.feature_coverage, 4),
                missing_inputs=missing_inputs,
            ),
            factors=factors,
            model=ModelMetadata(
                name=MODEL_NAME,
                version=MODEL_VERSION,
                feature_schema_version=FEATURE_SCHEMA_VERSION,
                preprocessing_version=request.features.preprocessing_version,
                artifact_digest=artifact_digest(),
            ),
            input_digest=request.features.input_digest,
            consent_id=request.consent.consent_id,
            guardrails=GuardrailReport(
                policy_version=POLICY_VERSION,
                passed=True,
                warnings=sorted(warnings),
                decision_use="advisory_only",
            ),
        )
        validate_result(result, settings)
        return result
