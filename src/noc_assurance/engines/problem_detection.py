"""Recurring-incident intelligence."""

from pydantic import BaseModel


class ProblemAssessment(BaseModel):
    problem_record_recommended: bool
    incident_count: int
    signature: str
    priority: str
    recommendation: list[str]
    estimated_engineer_hours: float


def detect_problem_pattern(
    incident_count: int,
    average_restoration_minutes: int,
    engineer_hours: float,
    signature: str,
) -> ProblemAssessment:
    record_recommended = incident_count >= 3
    priority = "Priority 2" if incident_count >= 10 or average_restoration_minutes >= 40 else "Priority 3"
    return ProblemAssessment(
        problem_record_recommended=record_recommended,
        incident_count=incident_count,
        signature=signature,
        priority=priority if record_recommended else "Monitor",
        recommendation=(
            [
                "Open Priority Problem Record",
                "Start Vendor Defect Investigation",
                "Stop treating recurrences as isolated incidents",
            ]
            if record_recommended
            else ["Continue trend monitoring"]
        ),
        estimated_engineer_hours=engineer_hours,
    )
