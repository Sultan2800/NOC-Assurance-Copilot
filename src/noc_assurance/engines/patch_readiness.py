"""Deterministic patch/upgrade readiness scoring."""

from pydantic import BaseModel


class PatchReadinessResult(BaseModel):
    score: int
    decision: str
    blockers: list[str]


def assess_patch_readiness(
    rollback_validated: bool,
    degraded_node: bool,
    vendor_coverage: bool,
    backup_fresh: bool,
) -> PatchReadinessResult:
    blockers: list[str] = []
    score = 100
    if not rollback_validated:
        blockers.append("Rollback package not validated")
        score -= 10
    if degraded_node:
        blockers.append("One cluster node is already degraded")
        score -= 8
    if not vendor_coverage:
        blockers.append("Vendor support coverage is not confirmed")
        score -= 7
    if not backup_fresh:
        blockers.append("Pre-upgrade backup exceeds the policy age")
        score -= 7
    return PatchReadinessResult(
        score=max(0, score),
        decision="Ready" if not blockers and score >= 80 else "Not Ready",
        blockers=blockers,
    )
