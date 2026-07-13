"""Fail-closed runtime configuration for the financial agent."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime


def utc_now() -> datetime:
    """Return an aware UTC timestamp."""

    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime policy; defaults are safe for tests but never include credentials."""

    internal_api_token: str
    environment: str = "local"
    max_request_bytes: int = 65_536
    max_data_age_days: int = 90
    consent_attestation_ttl_minutes: int = 15
    future_clock_skew_seconds: int = 300
    minimum_feature_coverage: float = 0.40
    minimum_effective_data_quality: float = 0.30
    score_validity_days: int = 90
    clock: Callable[[], datetime] = field(default=utc_now, repr=False, compare=False)

    def __post_init__(self) -> None:
        if len(self.internal_api_token) < 32:
            raise ValueError(
                "CRUX_INTERNAL_API_TOKEN must contain at least 32 characters"
            )
        if not 1_024 <= self.max_request_bytes <= 1_048_576:
            raise ValueError("max_request_bytes must be between 1 KiB and 1 MiB")
        if not 1 <= self.max_data_age_days <= 365:
            raise ValueError("max_data_age_days must be between 1 and 365")
        if not 1 <= self.consent_attestation_ttl_minutes <= 60:
            raise ValueError("consent attestation TTL must be between 1 and 60 minutes")
        if not 0 < self.minimum_feature_coverage <= 1:
            raise ValueError("minimum_feature_coverage must be in (0, 1]")
        if not 0 < self.minimum_effective_data_quality <= 1:
            raise ValueError("minimum_effective_data_quality must be in (0, 1]")
        if not 1 <= self.score_validity_days <= 90:
            raise ValueError("score_validity_days must be between 1 and 90")

    @classmethod
    def from_env(cls) -> Settings:
        """Load settings without an insecure token fallback."""

        token = os.getenv("CRUX_INTERNAL_API_TOKEN", "")
        return cls(
            internal_api_token=token,
            environment=os.getenv("CRUX_ENV", "local"),
            max_request_bytes=int(os.getenv("CRUX_MAX_REQUEST_BYTES", "65536")),
            max_data_age_days=int(os.getenv("CRUX_MAX_DATA_AGE_DAYS", "90")),
            consent_attestation_ttl_minutes=int(
                os.getenv("CRUX_CONSENT_ATTESTATION_TTL_MINUTES", "15")
            ),
            future_clock_skew_seconds=int(
                os.getenv("CRUX_FUTURE_CLOCK_SKEW_SECONDS", "300")
            ),
            minimum_feature_coverage=float(
                os.getenv("CRUX_MINIMUM_FEATURE_COVERAGE", "0.40")
            ),
            minimum_effective_data_quality=float(
                os.getenv("CRUX_MINIMUM_EFFECTIVE_DATA_QUALITY", "0.30")
            ),
            score_validity_days=int(os.getenv("CRUX_SCORE_VALIDITY_DAYS", "90")),
        )
