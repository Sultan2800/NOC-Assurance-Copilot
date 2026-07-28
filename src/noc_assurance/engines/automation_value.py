"""Operational-unit automation value calculations."""

from pydantic import BaseModel


class AutomationValueResult(BaseModel):
    monthly_transactions: int
    manual_minutes_per_transaction: float
    manual_engineer_hours: float
    coverage_percent: float
    engineer_hours_released: float
    manual_touches_reduced: float


def calculate_automation_value(
    monthly_transactions: int,
    manual_minutes_per_transaction: float,
    coverage_percent: float,
) -> AutomationValueResult:
    hours = monthly_transactions * manual_minutes_per_transaction / 60
    released = hours * coverage_percent / 100
    return AutomationValueResult(
        monthly_transactions=monthly_transactions,
        manual_minutes_per_transaction=manual_minutes_per_transaction,
        manual_engineer_hours=round(hours, 2),
        coverage_percent=coverage_percent,
        engineer_hours_released=round(released, 2),
        manual_touches_reduced=round(monthly_transactions * coverage_percent / 100, 2),
    )
