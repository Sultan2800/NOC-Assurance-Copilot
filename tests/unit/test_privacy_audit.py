from __future__ import annotations

from pathlib import Path

from noc_assurance.privacy import audit_repository, find_prohibited_text, load_policy


def test_policy_contains_terms_and_explicit_exclusions() -> None:
    terms, exclusions = load_policy()
    assert len(terms) >= 30
    assert "config/prohibited_public_terms.yaml" in exclusions
    assert ".git" in exclusions
    assert ".venv" in exclusions


def test_configured_term_is_detected_without_repeating_it_in_test_source() -> None:
    terms, _ = load_policy()
    assert find_prohibited_text(f"prefix {terms[0]} suffix", terms) == [terms[0]]


def test_repository_passes_privacy_policy_after_sanitization() -> None:
    assert audit_repository(Path(__file__).resolve().parents[2]) == []
