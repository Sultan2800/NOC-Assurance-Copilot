from __future__ import annotations

import json

import httpx

from noc_assurance.config import Settings
from noc_assurance.engines.decision_rules import assess_scenario
from noc_assurance.llm import CallBudget, OfflineExplanationProvider, explain_with_fallback
from noc_assurance.llm.openai_compatible import OpenAICompatibleExplanationProvider
from noc_assurance.models import Explanation, Scenario
from noc_assurance.retrieval import retrieve_rag_context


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
    assert explanation.knowledge_ids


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
    assessment = assess_scenario(scenario3)
    rag_context = retrieve_rag_context(assessment, scenario3)
    payload = json.dumps(
        {
            "summary": "Synthetic service evidence supports the governed recommendation.",
            "rationale": ["KPI-320 and KPI-321 crossed their configured guardrails."],
            "uncertainty": "No definitive root cause is claimed.",
        }
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert "not-a-real-key" in request.headers["authorization"]
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": payload}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
            },
        )

    budget = CallBudget(limit=1)
    server_budget = CallBudget(limit=2)
    provider = OpenAICompatibleExplanationProvider(
        base_url="https://example.test/v1",
        api_key="not-a-real-key",
        model="gpt-5-nano",
        timeout_seconds=1,
        max_retries=0,
        budget=budget,
        server_budget=server_budget,
        max_completion_tokens=600,
        safety_identifier="a" * 64,
        transport=httpx.MockTransport(handler),
    )
    result = provider.explain(assessment, scenario3, rag_context)
    assert result.external_model_used
    assert result.assessment_id == assessment.assessment_id
    assert result.change_id == scenario3.change.change_id
    assert result.evidence_ids == assessment.evidence_ids
    assert result.knowledge_ids == [item.document_id for item in rag_context.items]
    assert result.next_steps == assessment.next_steps
    assert budget.used == 1
    assert budget.remaining == 0
    assert server_budget.used == 1
    assert provider.last_usage["total_tokens"] == 150
    request_body = json.loads(provider.last_request_body)
    assert request_body["response_format"]["type"] == "json_schema"
    schema = request_body["response_format"]["json_schema"]["schema"]
    assert schema["required"] == ["summary", "rationale", "uncertainty"]
    assert "default" not in json.dumps(schema)
    assert request_body["reasoning_effort"] == "minimal"
    assert request_body["max_completion_tokens"] == 600
    assert request_body["store"] is False
    assert request_body["safety_identifier"] == "a" * 64
    assert "temperature" not in request_body
    supplied_context = json.loads(request_body["messages"][1]["content"])["retrieved_knowledge"]
    assert supplied_context["assessment_id"] == assessment.assessment_id
    assert [item["document_id"] for item in supplied_context["items"]] == result.knowledge_ids


def test_server_budget_blocks_external_call(scenario3: Scenario) -> None:
    called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(500)

    provider = OpenAICompatibleExplanationProvider(
        base_url="https://example.test/v1",
        api_key="not-a-real-key",
        model="synthetic-model",
        timeout_seconds=1,
        max_retries=0,
        budget=CallBudget(limit=1),
        server_budget=CallBudget(limit=0),
        transport=httpx.MockTransport(handler),
    )

    try:
        provider.explain(assess_scenario(scenario3), scenario3)
    except RuntimeError as error:
        assert str(error) == "External LLM call limit reached"
    else:
        raise AssertionError("Expected the server budget to block the call")
    assert called is False


def test_non_reasoning_model_omits_reasoning_effort(scenario3: Scenario) -> None:
    payload = json.dumps(
        {
            "summary": "Synthetic summary.",
            "rationale": ["Synthetic evidence."],
            "uncertainty": "Uncertainty retained.",
        }
    )

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert "reasoning_effort" not in body
        return httpx.Response(200, json={"choices": [{"message": {"content": payload}}]})

    provider = OpenAICompatibleExplanationProvider(
        base_url="https://example.test/v1",
        api_key="not-a-real-key",
        model="gpt-4.1-nano",
        timeout_seconds=1,
        max_retries=0,
        budget=CallBudget(limit=1),
        transport=httpx.MockTransport(handler),
    )

    assert provider.explain(assess_scenario(scenario3), scenario3).external_model_used
