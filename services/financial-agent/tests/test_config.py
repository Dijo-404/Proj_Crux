from __future__ import annotations

from collections.abc import Callable

import pytest

from crux_financial_agent.config import Settings


def test_settings_reject_short_internal_token() -> None:
    with pytest.raises(ValueError, match="at least 32"):
        Settings(internal_api_token="short")


@pytest.mark.parametrize(
    "factory",
    [
        lambda: Settings(internal_api_token="x" * 32, max_request_bytes=100),
        lambda: Settings(internal_api_token="x" * 32, max_data_age_days=0),
        lambda: Settings(
            internal_api_token="x" * 32,
            consent_attestation_ttl_minutes=61,
        ),
        lambda: Settings(internal_api_token="x" * 32, minimum_feature_coverage=0),
        lambda: Settings(
            internal_api_token="x" * 32,
            minimum_effective_data_quality=1.1,
        ),
        lambda: Settings(internal_api_token="x" * 32, score_validity_days=91),
    ],
)
def test_settings_reject_unsafe_policy_values(
    factory: Callable[[], Settings],
) -> None:
    with pytest.raises(ValueError):
        factory()


def test_settings_load_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CRUX_INTERNAL_API_TOKEN", "e" * 32)
    monkeypatch.setenv("CRUX_MAX_DATA_AGE_DAYS", "30")

    loaded = Settings.from_env()

    assert loaded.internal_api_token == "e" * 32
    assert loaded.max_data_age_days == 30
