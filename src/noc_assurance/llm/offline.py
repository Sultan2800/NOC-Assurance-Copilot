"""Local structured explanation renderer."""

from noc_assurance.llm.base import BaseExplanationProvider
from noc_assurance.models import Assessment, Explanation, RagContext, Scenario


class OfflineExplanationProvider(BaseExplanationProvider):
    def __init__(self, provider_name: str = "Offline Deterministic") -> None:
        self.provider_name = provider_name

    def explain(
        self,
        assessment: Assessment,
        scenario: Scenario,
        rag_context: RagContext | None = None,
    ) -> Explanation:
        rationale = [
            f"Deterministic classification: {assessment.classification}.",
            f"Change correlation is {assessment.change_correlation.value}; "
            f"telemetry status is {assessment.telemetry_status.value}.",
            f"Calculated confidence is {assessment.confidence:.0%}; it is not model-generated.",
        ]
        if assessment.contradictory_evidence:
            rationale.append(
                "Contradictory evidence was retained: " + ", ".join(assessment.contradictory_evidence) + "."
            )
        uncertainty = (
            "Additional evidence is required before a stronger conclusion."
            if assessment.service_impact.value == "uncertain"
            else "No definitive root cause is claimed; the evidence supports the operational action only."
        )
        return Explanation(
            assessment_id=assessment.assessment_id,
            change_id=scenario.change.change_id,
            summary=(
                f"{assessment.classification}. Recommended controlled action: "
                f"{assessment.recommended_action.value.replace('_', ' ')}."
            ),
            rationale=rationale,
            uncertainty=uncertainty,
            evidence_ids=assessment.evidence_ids,
            knowledge_ids=[item.document_id for item in rag_context.items] if rag_context else [],
            next_steps=assessment.next_steps,
            provider=self.provider_name,
            external_model_used=False,
        )
