"""Deterministic local retrieval that simulates an approved enterprise RAG boundary."""

from __future__ import annotations

import re
from typing import Protocol

from noc_assurance.models import Assessment, KnowledgeDocument, RagContext, RetrievedKnowledge, Scenario

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")

KNOWLEDGE_CORPUS: tuple[KnowledgeDocument, ...] = (
    KnowledgeDocument(
        document_id="KB-SYN-CHG-001",
        title="Post-change service guardrail and rollback runbook",
        document_type="Runbook",
        version="3.2",
        domain="Change Assurance",
        keywords=[
            "change",
            "rollback",
            "guardrail",
            "registration",
            "diameter",
            "service",
            "degradation",
            "customer",
        ],
        content=(
            "Corroborate a failed service guardrail with independent service tests and customer evidence. "
            "When change timing and resource scope match, use the validated rollback plan only after the "
            "required human approval. Preserve pre-check and post-check evidence."
        ),
    ),
    KnowledgeDocument(
        document_id="KB-SYN-OBS-002",
        title="Telemetry-loss observation procedure",
        document_type="Standard Operating Procedure",
        version="2.4",
        domain="Observability",
        keywords=[
            "telemetry",
            "missing",
            "statistics",
            "uncertain",
            "observation",
            "monitoring",
            "reachability",
        ],
        content=(
            "Do not infer customer impact from missing telemetry alone. Verify collection health, retain "
            "reachability and service-test evidence, continue observation, and open a monitoring-data "
            "incident if statistics do not recover."
        ),
    ),
    KnowledgeDocument(
        document_id="KB-SYN-CAP-003",
        title="Planned redistribution and new-baseline validation",
        document_type="Engineering Standard",
        version="1.8",
        domain="Capacity Assurance",
        keywords=[
            "capacity",
            "redistribution",
            "topology",
            "baseline",
            "expected",
            "normal",
            "headroom",
            "threshold",
        ],
        content=(
            "Treat a planned traffic redistribution as a proposed new normal only when service tests remain "
            "healthy and capacity headroom is adequate. Validate the busy-hour pattern before updating "
            "operational thresholds."
        ),
    ),
    KnowledgeDocument(
        document_id="KB-SYN-INC-004",
        title="Major incident activation and coordination guide",
        document_type="Incident Guide",
        version="4.1",
        domain="Incident Management",
        keywords=[
            "major",
            "incident",
            "customer",
            "impact",
            "rollback",
            "escalate",
            "vendor",
            "coordination",
        ],
        content=(
            "For confirmed customer-impacting degradation, establish incident command, freeze unrelated "
            "changes, assign technical workstreams, maintain a communication cadence, and track restoration "
            "evidence separately from the initial trigger."
        ),
    ),
    KnowledgeDocument(
        document_id="KB-SYN-EVD-005",
        title="Operational evidence package checklist",
        document_type="Control Standard",
        version="2.1",
        domain="Operations Governance",
        keywords=[
            "evidence",
            "alarm",
            "log",
            "kpi",
            "ticket",
            "change",
            "approval",
            "diagnostic",
        ],
        content=(
            "An operational evidence package should retain named KPI, alarm, log, topology, change, service, "
            "and approval references. Record missing or contradictory evidence and keep diagnostic proposals "
            "separate from authorized execution."
        ),
    ),
)


class KnowledgeRetriever(Protocol):
    """Replaceable read-only boundary for an approved knowledge repository."""

    def retrieve(self, assessment: Assessment, scenario: Scenario, limit: int = 3) -> RagContext: ...


class SyntheticKnowledgeRetriever:
    """Local implementation with the bounded output expected from enterprise retrieval."""

    def __init__(self, corpus: tuple[KnowledgeDocument, ...] = KNOWLEDGE_CORPUS) -> None:
        self.corpus = corpus

    def retrieve(self, assessment: Assessment, scenario: Scenario, limit: int = 3) -> RagContext:
        """Select a small, reproducible set of synthetic approved knowledge items."""

        if limit < 1:
            raise ValueError("RAG retrieval limit must be at least one")

        query = " ".join(
            [
                assessment.classification,
                assessment.recommended_action.value,
                assessment.service_impact.value,
                assessment.telemetry_status.value,
                scenario.change.change_type,
                scenario.change.domain,
                *scenario.services,
                *assessment.rule_matches,
                *assessment.next_steps,
            ]
        )
        query_terms = _terms(query)
        ranked: list[tuple[float, KnowledgeDocument, list[str]]] = []
        for document in self.corpus:
            document_terms = _terms(
                " ".join(
                    [
                        document.title,
                        document.document_type,
                        document.domain,
                        *document.keywords,
                        document.content,
                    ]
                )
            )
            matched = sorted(query_terms & document_terms)
            keyword_matches = query_terms & _terms(" ".join(document.keywords))
            raw_score = len(matched) + len(keyword_matches) * 2
            score = min(1.0, round(raw_score / 18, 3))
            ranked.append((score, document, matched))

        ranked.sort(key=lambda item: (-item[0], item[1].document_id))
        selected = ranked[: min(limit, len(ranked))]
        return RagContext(
            assessment_id=assessment.assessment_id,
            retrieval_method="Deterministic lexical and metadata retrieval",
            data_boundary="Approved synthetic runbooks and standards only; no enterprise repository queried.",
            items=[
                RetrievedKnowledge(
                    document_id=document.document_id,
                    title=document.title,
                    document_type=document.document_type,
                    version=document.version,
                    excerpt=document.content,
                    relevance_score=score,
                    matched_terms=matched[:8],
                )
                for score, document, matched in selected
            ],
        )


def retrieve_rag_context(assessment: Assessment, scenario: Scenario, limit: int = 3) -> RagContext:
    """Retrieve through the default synthetic knowledge boundary."""

    return SyntheticKnowledgeRetriever().retrieve(assessment, scenario, limit)


def _terms(value: str) -> set[str]:
    return set(_TOKEN_PATTERN.findall(value.lower()))
