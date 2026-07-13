"""Versioned normalized feature and result schemas for financial inference."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

BUSINESS_ID_PATTERN = r"^biz_[A-Za-z0-9]{16,64}$"
COMPUTATION_ID_PATTERN = r"^cmp_[A-Za-z0-9]{16,64}$"
CONSENT_ID_PATTERN = r"^con_[A-Za-z0-9]{16,64}$"


class StrictModel(BaseModel):
    """Reject unknown fields, coercion surprises, and non-finite floats."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )


class ConsentStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    REJECTED = "rejected"
    EXPIRED = "expired"
    REVOKED = "revoked"


class ConsentPurpose(StrEnum):
    FINANCIAL_HEALTH_SCORING = "financial_health_scoring"


class ConsentScope(StrEnum):
    ACCOUNT_TRANSACTIONS = "account_transactions"
    GST_RETURNS = "gst_returns"
    LOAN_ACCOUNTS = "loan_accounts"


class DataSource(StrEnum):
    ACCOUNT_AGGREGATOR = "account_aggregator"
    GST = "gst"
    LOAN_ACCOUNTS = "loan_accounts"


class SourceStatus(StrEnum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    MISSING = "missing"
    STALE = "stale"


class HealthBand(StrEnum):
    CRITICAL = "critical"
    WATCH = "watch"
    STABLE = "stable"
    STRONG = "strong"


class Effect(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class MissingImpact(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ConsentAttestation(StrictModel):
    consent_id: str = Field(pattern=CONSENT_ID_PATTERN)
    business_id: str = Field(pattern=BUSINESS_ID_PATTERN)
    purpose: ConsentPurpose
    scopes: list[ConsentScope] = Field(min_length=1, max_length=3)
    status: ConsentStatus
    verified_at: datetime
    expires_at: datetime
    policy_version: str = Field(min_length=1, max_length=64)


class SourceSnapshot(StrictModel):
    source: DataSource
    status: SourceStatus
    as_of: datetime | None
    window_start: datetime | None
    window_end: datetime | None
    provenance_version: str = Field(min_length=1, max_length=64)


class FeatureValues(StrictModel):
    """Allowlisted, unitless aggregates; missing is distinct from numeric zero."""

    liquidity_ratio: float | None = Field(default=None, strict=True, ge=0, le=10)
    cashflow_coverage_ratio: float | None = Field(
        default=None, strict=True, ge=0, le=10
    )
    cashflow_volatility: float | None = Field(default=None, strict=True, ge=0, le=3)
    emi_burden_ratio: float | None = Field(default=None, strict=True, ge=0, le=2)
    gst_on_time_ratio: float | None = Field(default=None, strict=True, ge=0, le=1)
    revenue_trend: float | None = Field(default=None, strict=True, ge=-1, le=1)
    account_history_months: int | None = Field(default=None, strict=True, ge=0, le=120)
    bounced_payment_ratio: float | None = Field(default=None, strict=True, ge=0, le=1)

    def available_names(self) -> tuple[str, ...]:
        return tuple(
            name for name in type(self).model_fields if getattr(self, name) is not None
        )


class FeatureSnapshot(StrictModel):
    schema_version: Literal["1.0.0"]
    preprocessing_version: str = Field(min_length=1, max_length=64)
    as_of: datetime
    input_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    values: FeatureValues
    sources: list[SourceSnapshot] = Field(min_length=1, max_length=3)


class FinancialInferenceRequest(StrictModel):
    computation_id: str = Field(pattern=COMPUTATION_ID_PATTERN)
    business_id: str = Field(pattern=BUSINESS_ID_PATTERN)
    correlation_id: str = Field(min_length=8, max_length=128)
    consent: ConsentAttestation
    features: FeatureSnapshot


class ScoreMeasure(StrictModel):
    value: float = Field(strict=True, ge=0, le=100)
    lower_bound: float = Field(strict=True, ge=0, le=100)
    upper_bound: float = Field(strict=True, ge=0, le=100)


class ScoreComponent(StrictModel):
    code: Literal[
        "liquidity",
        "cashflow_stability",
        "debt_capacity",
        "compliance",
    ]
    label: str = Field(min_length=1, max_length=80)
    measure: ScoreMeasure
    weight: float = Field(strict=True, ge=0, le=1)


class MissingInput(StrictModel):
    code: str = Field(pattern=r"^[a-z][a-z0-9_]{2,63}$")
    impact: MissingImpact


class Uncertainty(StrictModel):
    method: Literal["prior_shrinkage_reference_v1"]
    data_quality: float = Field(strict=True, ge=0, le=1)
    feature_coverage: float = Field(strict=True, ge=0, le=1)
    missing_inputs: list[MissingInput]


class ScoreFactor(StrictModel):
    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]{2,63}$")
    title: str = Field(min_length=1, max_length=120)
    effect: Effect
    impact: float = Field(strict=True, ge=-1, le=1)
    evidence_codes: list[str] = Field(max_length=8)


class ModelMetadata(StrictModel):
    name: Literal["crux_financial_health_reference"]
    version: Literal["0.1.0"]
    feature_schema_version: Literal["1.0.0"]
    preprocessing_version: str = Field(min_length=1, max_length=64)
    artifact_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")


class GuardrailReport(StrictModel):
    policy_version: Literal["financial-inference-policy-v1"]
    passed: Literal[True]
    warnings: list[str] = Field(max_length=16)
    decision_use: Literal["advisory_only"]


class FinancialAgentResult(StrictModel):
    computation_id: str = Field(pattern=COMPUTATION_ID_PATTERN)
    business_id: str = Field(pattern=BUSINESS_ID_PATTERN)
    correlation_id: str = Field(min_length=8, max_length=128)
    computed_at: datetime
    valid_until: datetime
    overall: ScoreMeasure
    health_band: HealthBand
    components: list[ScoreComponent] = Field(min_length=4, max_length=4)
    uncertainty: Uncertainty
    factors: list[ScoreFactor] = Field(max_length=8)
    model: ModelMetadata
    input_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    consent_id: str = Field(pattern=CONSENT_ID_PATTERN)
    guardrails: GuardrailReport


class HealthResponse(StrictModel):
    status: Literal["ok"]
    service: Literal["financial-agent"]
    version: Literal["0.1.0"]
    model_version: Literal["0.1.0"]


class FieldViolation(StrictModel):
    field: str = Field(min_length=1, max_length=160)
    message: str = Field(min_length=1, max_length=280)


class Problem(StrictModel):
    type: Literal["about:blank"] = "about:blank"
    title: str = Field(min_length=1, max_length=120)
    status: int = Field(strict=True, ge=400, le=599)
    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]{2,63}$")
    detail: str | None = Field(default=None, max_length=600)
    request_id: str = Field(min_length=8, max_length=128)
    errors: list[FieldViolation] = Field(default_factory=list, max_length=64)
