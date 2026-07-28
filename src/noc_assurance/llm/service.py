"""Provider routing that makes offline fallback unconditional."""

from __future__ import annotations

from noc_assurance.config import Settings
from noc_assurance.llm.base import CallBudget
from noc_assurance.llm.offline import OfflineExplanationProvider
from noc_assurance.llm.openai_compatible import OpenAICompatibleExplanationProvider
from noc_assurance.models import Assessment, Explanation, Scenario


def explain_with_fallback(
    settings: Settings,
    assessment: Assessment,
    scenario: Scenario,
    budget: CallBudget | None = None,
) -> Explanation:
    if not settings.external_llm_ready:
        return OfflineExplanationProvider().explain(assessment, scenario)
    provider = OpenAICompatibleExplanationProvider(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
        budget=budget or CallBudget(settings.max_llm_calls_per_session),
    )
    try:
        return provider.explain(assessment, scenario)
    except Exception:
        return OfflineExplanationProvider("Offline Deterministic (safe fallback)").explain(assessment, scenario)
