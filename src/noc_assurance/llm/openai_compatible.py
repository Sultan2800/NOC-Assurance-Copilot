"""Bounded OpenAI-compatible structured explanation provider."""

from __future__ import annotations

import json

import httpx

from noc_assurance.llm.base import BaseExplanationProvider, CallBudget
from noc_assurance.models import Assessment, Explanation, Scenario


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
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.budget = budget
        self.transport = transport
        self.last_request_body = ""

    def explain(self, assessment: Assessment, scenario: Scenario) -> Explanation:
        self.budget.consume()
        synthetic_context = {
            "synthetic_data": True,
            "assessment": assessment.model_dump(mode="json"),
            "change": {
                "change_id": scenario.change.change_id,
                "scope": scenario.change.scope,
                "services": scenario.change.affected_services,
                "resources": scenario.change.affected_resources,
            },
        }
        schema = Explanation.model_json_schema()
        body = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Explain the supplied deterministic synthetic telecom assessment. "
                        "Do not alter its decision, invent evidence, claim RCA, or propose execution. "
                        "Return only JSON matching the schema."
                    ),
                },
                {"role": "user", "content": json.dumps(synthetic_context)},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "noc_assurance_explanation",
                    "strict": True,
                    "schema": schema,
                },
            },
        }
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
                    content = response.json()["choices"][0]["message"]["content"]
                    result = Explanation.model_validate_json(content)
                    return result.model_copy(update={"provider": "OpenAI-Compatible", "external_model_used": True})
            except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
                error = exc
        raise RuntimeError("External explanation provider failed safely") from error
