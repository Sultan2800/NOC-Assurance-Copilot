"""Bounded OpenAI-compatible structured explanation provider."""

from __future__ import annotations

import json
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict

from noc_assurance.llm.base import BaseExplanationProvider, CallBudget
from noc_assurance.models import Assessment, Explanation, RagContext, Scenario


class ExternalNarrative(BaseModel):
    """Only narrative fields are model-generated; governed fields stay local."""

    model_config = ConfigDict(extra="forbid")

    summary: str
    rationale: list[str]
    uncertainty: str


class OpenAICompatibleExplanationProvider(BaseExplanationProvider):
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout_seconds: float,
        max_retries: int,
        budget: CallBudget,
        server_budget: CallBudget | None = None,
        max_completion_tokens: int = 800,
        safety_identifier: str = "",
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.budget = budget
        self.server_budget = server_budget
        self.max_completion_tokens = max_completion_tokens
        self.safety_identifier = safety_identifier
        self.transport = transport
        self.last_request_body = ""
        self.last_usage: dict[str, Any] = {}

    def explain(
        self,
        assessment: Assessment,
        scenario: Scenario,
        rag_context: RagContext | None = None,
    ) -> Explanation:
        self.budget.consume()
        if self.server_budget is not None:
            self.server_budget.consume()
        synthetic_context = {
            "synthetic_data": True,
            "assessment": assessment.model_dump(mode="json"),
            "change": {
                "change_id": scenario.change.change_id,
                "scope": scenario.change.scope,
                "services": scenario.change.affected_services,
                "resources": scenario.change.affected_resources,
            },
            "retrieved_knowledge": (
                rag_context.model_dump(mode="json")
                if rag_context
                else {
                    "items": [],
                    "data_boundary": "No retrieved knowledge supplied.",
                }
            ),
        }
        body: dict[str, Any] = {
            "model": self.model,
            "max_completion_tokens": self.max_completion_tokens,
            "store": False,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Explain the supplied deterministic synthetic telecom assessment. "
                        "Return a concise operational narrative only. Preserve the supplied "
                        "classification and recommendation, cite only supplied Evidence IDs, "
                        "mention only supplied Knowledge Document IDs when using retrieved guidance, "
                        "retain uncertainty, never claim root cause, and never propose autonomous execution."
                    ),
                },
                {"role": "user", "content": json.dumps(synthetic_context)},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "noc_assurance_narrative",
                    "strict": True,
                    "schema": ExternalNarrative.model_json_schema(),
                },
            },
        }
        reasoning_effort = _reasoning_effort_for(self.model)
        if reasoning_effort:
            body["reasoning_effort"] = reasoning_effort
        if self.safety_identifier:
            body["safety_identifier"] = self.safety_identifier
        self.last_request_body = json.dumps(body)
        error: Exception | None = None
        timeout = httpx.Timeout(self.timeout_seconds)
        for _attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=timeout, transport=self.transport) as client:
                    response = client.post(
                        f"{self.base_url}/chat/completions",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        json=body,
                    )
                    response.raise_for_status()
                    response_payload = response.json()
                    content = response_payload["choices"][0]["message"]["content"]
                    narrative = ExternalNarrative.model_validate_json(content)
                    usage = response_payload.get("usage", {})
                    self.last_usage = usage if isinstance(usage, dict) else {}
                    return Explanation(
                        assessment_id=assessment.assessment_id,
                        change_id=scenario.change.change_id,
                        summary=narrative.summary,
                        rationale=narrative.rationale,
                        uncertainty=narrative.uncertainty,
                        evidence_ids=assessment.evidence_ids,
                        knowledge_ids=[item.document_id for item in rag_context.items] if rag_context else [],
                        next_steps=assessment.next_steps,
                        provider="OpenAI-Compatible",
                        external_model_used=True,
                    )
            except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
                error = exc
        raise RuntimeError("External explanation provider failed safely") from error


def _reasoning_effort_for(model: str) -> str:
    """Use the lowest documented effort for supported OpenAI reasoning models."""

    normalized = model.lower()
    if normalized.startswith(("gpt-5.6", "gpt-5.5", "gpt-5.4")):
        return "none"
    if normalized == "gpt-5" or normalized.startswith(("gpt-5-", "gpt-5.")):
        return "minimal"
    return ""
