"""Pytest fixtures for the financial agent."""

from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from crux_financial_agent.app import create_app
from crux_financial_agent.config import Settings

from .factories import settings


@pytest.fixture
def runtime_settings() -> Settings:
    return settings()


@pytest.fixture
def client(runtime_settings: Settings) -> Generator[TestClient, None, None]:
    with TestClient(create_app(runtime_settings)) as test_client:
        yield test_client
