"""Provider routing that makes offline fallback unconditional."""

from __future__ import annotations

import hashlib

from noc_assurance.config import Settings
from noc_assurance.llm.base import CallBudget
from noc_assurance.llm.offline import OfflineExplanationProvider
from noc_assurance.llm.openai_compatible import OpenAICompatibleExplanationProvider
from noc_assurance.models import Assessment, Explanation, RagContext, Scenario
from noc_assurance.retrieval import retrieve_rag_context


def explain_with_fallback(
    settings: Settings,
    assessment: Assessment,
    scenario: Scenario,
    budget: CallBudget | None = None,
    server_budget: CallBudget | None = None,
    session_reference: str = "",
    rag_context: RagContext | None = None,
) -> Explanation:
    governed_context = rag_context or retrieve_rag_context(assessment, scenario)
    if not settings.external_llm_ready:
        return OfflineExplanationProvider().explain(assessment, scenario, governed_context)
    provider = OpenAICompatibleExplanationProvider(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
        budget=budget or CallBudget(settings.max_llm_calls_per_session),
        server_budget=server_budget,
        max_completion_tokens=int(getattr(settings, "llm_max_completion_tokens", 400)),
        safety_identifier=(hashlib.sha256(session_reference.encode("utf-8")).hexdigest() if session_reference else ""),
    )
    try:
        return provider.explain(assessment, scenario, governed_context)
    except Exception:
        return OfflineExplanationProvider("Offline Deterministic (safe fallback)").explain(
            assessment, scenario, governed_context
        )
