from __future__ import annotations

import pytest

from noc_assurance.engines.decision_rules import assess_scenario
from noc_assurance.retrieval import KNOWLEDGE_CORPUS, retrieve_rag_context
from noc_assurance.synthetic import get_scenario


@pytest.mark.parametrize("scenario_id", ["SCN-001", "SCN-002", "SCN-003"])
def test_retrieval_is_bounded_cited_and_deterministic(scenario_id: str) -> None:
    scenario = get_scenario(scenario_id)
    assessment = assess_scenario(scenario)

    first = retrieve_rag_context(assessment, scenario)
    second = retrieve_rag_context(assessment, scenario)

    assert first == second
    assert len(first.items) == 3
    assert all(item.document_id.startswith("KB-SYN-") for item in first.items)
    assert all(item.matched_terms for item in first.items)
    assert all(0 <= item.relevance_score <= 1 for item in first.items)
    assert "no enterprise repository queried" in first.data_boundary.lower()


def test_retrieval_uses_only_approved_synthetic_corpus() -> None:
    assert KNOWLEDGE_CORPUS
    assert all(document.approved and document.synthetic for document in KNOWLEDGE_CORPUS)
    assert len({document.document_id for document in KNOWLEDGE_CORPUS}) == len(KNOWLEDGE_CORPUS)


def test_retrieval_rejects_empty_limit() -> None:
    scenario = get_scenario("SCN-003")
    with pytest.raises(ValueError, match="at least one"):
        retrieve_rag_context(assess_scenario(scenario), scenario, limit=0)
