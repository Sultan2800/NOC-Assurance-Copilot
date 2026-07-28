"""Explanation provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from noc_assurance.models import Assessment, Explanation, Scenario


@dataclass
class CallBudget:
    limit: int
    used: int = 0

    def consume(self) -> None:
        if self.used >= self.limit:
            raise RuntimeError("External LLM session call limit reached")
        self.used += 1


class BaseExplanationProvider(ABC):
    @abstractmethod
    def explain(self, assessment: Assessment, scenario: Scenario) -> Explanation:
        """Explain an existing deterministic assessment without changing it."""
