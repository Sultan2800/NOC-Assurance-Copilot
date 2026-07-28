"""SLA and work-level agreement timer control."""

from pydantic import BaseModel


class SlaWlaResult(BaseModel):
    target_minutes: int
    elapsed_minutes: int
    remaining_minutes: int
    risk: str
    escalation_required: bool
    recommendation: str


def assess_sla_wla(
    elapsed_minutes: int,
    target_minutes: int,
    l1_breached: bool,
) -> SlaWlaResult:
    remaining = max(0, target_minutes - elapsed_minutes)
    risk = "Breached" if remaining == 0 else "At risk" if remaining <= 90 or l1_breached else "Healthy"
    required = risk in {"At risk", "Breached"}
    return SlaWlaResult(
        target_minutes=target_minutes,
        elapsed_minutes=elapsed_minutes,
        remaining_minutes=remaining,
        risk=risk,
        escalation_required=required,
        recommendation=(
            "Escalate to Operations Manager and Vendor Duty Manager" if required else "Continue timer monitoring"
        ),
    )
