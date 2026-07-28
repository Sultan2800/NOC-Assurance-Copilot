"""Repository privacy controls for public-release content."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pypdf import PdfReader

from noc_assurance.config import ROOT

POLICY_PATH = ROOT / "config" / "prohibited_public_terms.yaml"


@dataclass(frozen=True)
class PrivacyFinding:
    path: str
    term: str
    location: str


def load_policy(path: Path = POLICY_PATH) -> tuple[list[str], set[str]]:
    payload: dict[str, Any]
    with path.open(encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle)
    if not isinstance(loaded, dict):
        raise ValueError("Privacy policy must be a mapping")
    payload = loaded
    terms = payload.get("terms")
    excluded = payload.get("excluded_paths")
    if not isinstance(terms, list) or not all(isinstance(item, str) and item for item in terms):
        raise ValueError("Privacy policy terms must be non-empty strings")
    if not isinstance(excluded, list) or not all(isinstance(item, str) for item in excluded):
        raise ValueError("Privacy exclusions must be strings")
    return terms, set(excluded)


def _pattern(term: str) -> re.Pattern[str]:
    escaped = re.escape(term)
    if term and term[0].isalnum() and term[-1].isalnum():
        escaped = rf"(?<![^\W_]){escaped}(?![^\W_])"
    return re.compile(escaped, re.IGNORECASE)


def find_prohibited_text(text: str, terms: list[str] | None = None) -> list[str]:
    active_terms = terms if terms is not None else load_policy()[0]
    return [term for term in active_terms if _pattern(term).search(text)]


def _is_excluded(relative: Path, excluded: set[str]) -> bool:
    normalized = relative.as_posix()
    return any(
        normalized == item or normalized.startswith(f"{item.rstrip('/')}/") or item in relative.parts
        for item in excluded
    )


def _extract_pdf(path: Path) -> str:
    reader = PdfReader(path)
    metadata = " ".join(str(value) for value in (reader.metadata or {}).values())
    pages = "\n".join(page.extract_text() or "" for page in reader.pages)
    return f"{metadata}\n{pages}"


def _read_searchable_content(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return _extract_pdf(path)
    data = path.read_bytes()
    if b"\x00" in data[:4096]:
        return data.decode("latin-1", errors="ignore")
    return data.decode("utf-8", errors="replace")


def audit_repository(root: Path = ROOT) -> list[PrivacyFinding]:
    terms, excluded = load_policy(root / "config" / "prohibited_public_terms.yaml")
    findings: list[PrivacyFinding] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if _is_excluded(relative, excluded):
            continue
        path_matches = find_prohibited_text(relative.as_posix(), terms)
        findings.extend(PrivacyFinding(relative.as_posix(), term, "path") for term in path_matches)
        try:
            content = _read_searchable_content(path)
        except (OSError, ValueError):
            findings.append(PrivacyFinding(relative.as_posix(), "unreadable content", "content inspection"))
            continue
        content_matches = find_prohibited_text(content, terms)
        findings.extend(PrivacyFinding(relative.as_posix(), term, "content") for term in content_matches)
    return findings
