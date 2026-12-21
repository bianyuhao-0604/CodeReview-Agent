"""Explicit opt-in smoke test. Never calls a real service in ordinary CI."""

import asyncio
import os

import pytest

from code_review_agent.contracts import ModelSettings
from code_review_agent.providers import provider_for


@pytest.mark.skipif(os.environ.get("REVIEW_LIVE_SMOKE") != "1", reason="live model test is opt-in")
def test_live_provider():
    config = ModelSettings(
        provider=os.environ["REVIEW_PROVIDER"],
        base_url=os.environ["REVIEW_BASE_URL"],
        model=os.environ["REVIEW_MODEL"],
        api_key=os.environ.get("REVIEW_API_KEY", ""),
        reasoning_mode=os.environ.get("REVIEW_REASONING_MODE", "unknown"),
        reasoning_effort=os.environ.get("REVIEW_REASONING_EFFORT", "auto"),
    )
    assert asyncio.run(provider_for(config).health_check(config))["ok"]
