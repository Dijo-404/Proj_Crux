"""Fail-closed input and output policy for financial inference."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from .config import Settings
from .errors import GuardrailViolation, ModelInvariantError
from .schemas import (
    ConsentPurpose,
    ConsentScope,
    ConsentStatus,
    DataSource,
    FinancialAgentResult,
    FinancialInferenceRequest,
    HealthBand,
    SourceStatus,
)

REQUIRED_COMPONENTS = {
    "liquidity",
    "cashflow_stability",
    "debt_capacity",
    "compliance",
}
SOURCE_SCOPE = {
    DataSource.ACCOUNT_AGGREGATOR: ConsentScope.ACCOUNT_TRANSACTIONS,
    DataSource.GST: ConsentScope.GST_RETURNS,
    DataSource.LOAN_ACCOUNTS: ConsentScope.LOAN_ACCOUNTS,
}
SOURCE_QUALITY = {
    SourceStatus.AVAILABLE: 1.0,
    SourceStatus.PARTIAL: 0.70,
    SourceStatus.STALE: 0.30,
    SourceStatus.MISSING: 0.0,
}


@dataclass(frozen=True, slots=True)
class GuardrailContext:
    feature_coverage: float
    source_quality: float
    warnings: tuple[str, ...]


def _require_aware(value: datetime, field: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise GuardrailViolation(
            "TIMEZONE_REQUIRED",
            f"{field} must include a timezone offset.",
        )
    return value.astimezone(UTC)


def canonical_snapshot_digest(request: FinancialInferenceRequest) -> str:
    """Hash the normalized snapshot while excluding its claimed digest."""

    content = request.features.model_dump(
        mode="json",
        exclude={"input_digest"},
    )
    encoded = json.dumps(
        content,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return f"sha256:{hashlib.sha256(encoded).hexdigest()}"


def evaluate_request(
    request: FinancialInferenceRequest,
    settings: Settings,
) -> GuardrailContext:
    """Validate policy evidence and return safe scoring context."""

    now = _require_aware(settings.clock(), "server clock")
    max_future = now + timedelta(seconds=settings.future_clock_skew_seconds)
    oldest_allowed = now - timedelta(days=settings.max_data_age_days)
    attestation_oldest = now - timedelta(
        minutes=settings.consent_attestation_ttl_minutes
    )
    consent = request.consent

    if consent.business_id != request.business_id:
        raise GuardrailViolation(
            "CONSENT_BUSINESS_MISMATCH",
            "Consent is not bound to the requested business.",
        )
    if consent.purpose is not ConsentPurpose.FINANCIAL_HEALTH_SCORING:
        raise GuardrailViolation(
            "CONSENT_PURPOSE_MISMATCH",
            "Consent does not permit financial-health scoring.",
        )
    if consent.status is not ConsentStatus.ACTIVE:
        code = {
            ConsentStatus.EXPIRED: "CONSENT_EXPIRED",
            ConsentStatus.REVOKED: "CONSENT_REVOKED",
        }.get(consent.status, "CONSENT_NOT_ACTIVE")
        raise GuardrailViolation(code, "Active consent is required for inference.")

    verified_at = _require_aware(consent.verified_at, "consent.verified_at")
    expires_at = _require_aware(consent.expires_at, "consent.expires_at")
    if verified_at > max_future:
        raise GuardrailViolation(
            "CONSENT_ATTESTATION_IN_FUTURE",
            "Consent verification time is in the future.",
        )
    if verified_at < attestation_oldest:
        raise GuardrailViolation(
            "CONSENT_ATTESTATION_STALE",
            "Consent must be rechecked immediately before inference.",
        )
    if expires_at <= now:
        raise GuardrailViolation(
            "CONSENT_EXPIRED",
            "Consent expired before inference started.",
        )

    if len(set(consent.scopes)) != len(consent.scopes):
        raise GuardrailViolation(
            "DUPLICATE_CONSENT_SCOPE",
            "Consent scopes must be unique.",
        )
    if len({snapshot.source for snapshot in request.features.sources}) != len(
        request.features.sources
    ):
        raise GuardrailViolation(
            "DUPLICATE_DATA_SOURCE",
            "Each data source may appear only once.",
        )

    feature_as_of = _require_aware(request.features.as_of, "features.as_of")
    if feature_as_of > max_future:
        raise GuardrailViolation(
            "FEATURE_SNAPSHOT_IN_FUTURE",
            "Feature snapshot time is in the future.",
        )
    if feature_as_of < oldest_allowed:
        raise GuardrailViolation(
            "INSUFFICIENT_FRESH_DATA",
            "Feature snapshot is older than the allowed policy window.",
        )

    scopes = set(consent.scopes)
    warnings: set[str] = set()
    source_quality_values: list[float] = []
    for snapshot in request.features.sources:
        required_scope = SOURCE_SCOPE[snapshot.source]
        if snapshot.status is not SourceStatus.MISSING and required_scope not in scopes:
            raise GuardrailViolation(
                "CONSENT_SCOPE_INSUFFICIENT",
                f"Consent scope is insufficient for {snapshot.source.value} data.",
            )

        if snapshot.status is SourceStatus.MISSING:
            if any(
                value is not None
                for value in (
                    snapshot.as_of,
                    snapshot.window_start,
                    snapshot.window_end,
                )
            ):
                raise GuardrailViolation(
                    "INCONSISTENT_SOURCE_FRESHNESS",
                    "Missing sources cannot declare observation timestamps.",
                )
        else:
            source_as_of = snapshot.as_of
            source_window_start = snapshot.window_start
            source_window_end = snapshot.window_end
            if (
                source_as_of is None
                or source_window_start is None
                or source_window_end is None
            ):
                raise GuardrailViolation(
                    "INCONSISTENT_SOURCE_FRESHNESS",
                    "Observed sources require as-of and window timestamps.",
                )
            as_of = _require_aware(source_as_of, "source.as_of")
            window_start = _require_aware(
                source_window_start,
                "source.window_start",
            )
            window_end = _require_aware(
                source_window_end,
                "source.window_end",
            )
            if as_of > max_future or window_end > max_future:
                raise GuardrailViolation(
                    "SOURCE_TIMESTAMP_IN_FUTURE",
                    "Source timestamps cannot be in the future.",
                )
            if window_start > window_end or window_end > as_of:
                raise GuardrailViolation(
                    "INVALID_SOURCE_WINDOW",
                    "Source observation window is inconsistent.",
                )
            if as_of < oldest_allowed:
                raise GuardrailViolation(
                    "INSUFFICIENT_FRESH_DATA",
                    f"{snapshot.source.value} data is older than policy permits.",
                )

        if snapshot.status is SourceStatus.PARTIAL:
            warnings.add("PARTIAL_DATA_SOURCE")
        elif snapshot.status is SourceStatus.STALE:
            warnings.add("SOURCE_DECLARED_STALE")
        elif snapshot.status is SourceStatus.MISSING:
            warnings.add("MISSING_DATA_SOURCE")
        source_quality_values.append(SOURCE_QUALITY[snapshot.status])

    available_count = len(request.features.values.available_names())
    total_count = len(type(request.features.values).model_fields)
    feature_coverage = available_count / total_count
    if feature_coverage < settings.minimum_feature_coverage:
        raise GuardrailViolation(
            "INSUFFICIENT_FEATURE_COVERAGE",
            "Too few supported financial features are available.",
        )
    if feature_coverage < 1:
        warnings.add("PARTIAL_FEATURE_SET")

    source_quality = sum(source_quality_values) / len(source_quality_values)
    effective_quality = feature_coverage * source_quality
    if effective_quality < settings.minimum_effective_data_quality:
        raise GuardrailViolation(
            "INSUFFICIENT_DATA_QUALITY",
            "Available financial data does not meet the quality floor.",
        )

    expected_digest = canonical_snapshot_digest(request)
    if request.features.input_digest != expected_digest:
        raise GuardrailViolation(
            "INPUT_DIGEST_MISMATCH",
            "Feature snapshot integrity check failed.",
        )

    return GuardrailContext(
        feature_coverage=feature_coverage,
        source_quality=source_quality,
        warnings=tuple(sorted(warnings)),
    )


def _expected_band(value: float) -> HealthBand:
    if value < 40:
        return HealthBand.CRITICAL
    if value < 60:
        return HealthBand.WATCH
    if value < 80:
        return HealthBand.STABLE
    return HealthBand.STRONG


def validate_result(result: FinancialAgentResult, settings: Settings) -> None:
    """Quarantine any model result that violates publication invariants."""

    measures = [result.overall]
    measures.extend(component.measure for component in result.components)
    for measure in measures:
        values = (measure.lower_bound, measure.value, measure.upper_bound)
        if not all(math.isfinite(value) for value in values):
            raise ModelInvariantError("Model returned a non-finite measure")
        if not measure.lower_bound <= measure.value <= measure.upper_bound:
            raise ModelInvariantError("Score confidence bounds are inverted")

    component_codes = [component.code for component in result.components]
    if set(component_codes) != REQUIRED_COMPONENTS or len(component_codes) != 4:
        raise ModelInvariantError("Result must contain each financial component once")
    if not math.isclose(
        sum(component.weight for component in result.components),
        1.0,
        abs_tol=1e-9,
    ):
        raise ModelInvariantError("Component weights must sum to one")
    if result.health_band is not _expected_band(result.overall.value):
        raise ModelInvariantError("Health band does not match the score policy")

    computed_at = _require_aware(result.computed_at, "result.computed_at")
    valid_until = _require_aware(result.valid_until, "result.valid_until")
    if valid_until <= computed_at:
        raise ModelInvariantError("Result validity must end after computation")
    if valid_until - computed_at > timedelta(days=settings.score_validity_days):
        raise ModelInvariantError("Result validity exceeds policy")
    if result.input_digest == "sha256:" + "0" * 64:
        raise ModelInvariantError("Result cannot contain a placeholder input digest")
    if len({factor.code for factor in result.factors}) != len(result.factors):
        raise ModelInvariantError("Factor codes must be unique")
