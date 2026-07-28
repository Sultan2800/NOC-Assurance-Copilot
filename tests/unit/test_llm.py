from __future__ import annotations

import json

import httpx

from noc_assurance.config import Settings
from noc_assurance.engines.decision_rules import assess_scenario
from noc_assurance.llm import CallBudget, OfflineExplanationProvider, explain_with_fallback
from noc_assurance.llm.openai_compatible import OpenAICompatibleExplanationProvider
from noc_assurance.models import Explanation, Scenario


def test_offline_output_validates(scenario3: Scenario) -> None:
    explanation = OfflineExplanationProvider().explain(assess_scenario(scenario3), scenario3)
    assert Explanation.model_validate_json(explanation.model_dump_json()) == explanation
    assert not explanation.external_model_used


def test_safe_demo_makes_no_network_call(monkeypatch: object, scenario3: Scenario) -> None:
    def fail(*args: object, **kwargs: object) -> None:
        raise AssertionError("network call attempted")

    monkeypatch.setattr(httpx.Client, "post", fail)  # type: ignore[attr-defined]
    settings = Settings()
    explanation = explain_with_fallback(settings, assess_scenario(scenario3), scenario3)
    assert explanation.provider == "Offline Deterministic"


def test_online_failure_falls_back_safely(scenario3: Scenario) -> None:
    settings = Settings(
        app_mode="online",
        llm_provider="openai_compatible",
        enable_external_llm=True,
        llm_base_url="https://invalid.invalid/v1",
        llm_api_key="not-a-real-key",
        llm_model="synthetic-model",
        llm_timeout_seconds=0.01,
        llm_max_retries=0,
    )
    explanation = explain_with_fallback(settings, assess_scenario(scenario3), scenario3)
    assert explanation.provider == "Offline Deterministic (safe fallback)"
    assert not explanation.external_model_used


def test_online_structured_response_and_budget(scenario3: Scenario) -> None:
    expected = OfflineExplanationProvider().explain(assess_scenario(scenario3), scenario3)
    payload = expected.model_copy(
        update={"provider": "OpenAI-Compatible", "external_model_used": True}
    ).model_dump_json()

    def handler(request: httpx.Request) -> httpx.Response:
        assert "not-a-real-key" in request.headers["authorization"]
        return httpx.Response(200, json={"choices": [{"message": {"content": payload}}]})

    budget = CallBudget(limit=1)
    provider = OpenAICompatibleExplanationProvider(
        base_url="https://example.test/v1",
        api_key="not-a-real-key",
        model="synthetic-model",
        timeout_seconds=1,
        max_retries=0,
        budget=budget,
        transport=httpx.MockTransport(handler),
    )
    result = provider.explain(assess_scenario(scenario3), scenario3)
    assert result.external_model_used
    assert budget.used == 1
    request_body = json.loads(provider.last_request_body)
    assert request_body["response_format"]["type"] == "json_schema"
