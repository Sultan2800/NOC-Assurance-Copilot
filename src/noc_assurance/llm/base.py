"""Explanation provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from threading import Lock

from noc_assurance.models import Assessment, Explanation, RagContext, Scenario


@dataclass
class CallBudget:
    limit: int
    used: int = 0
    _lock: Lock = field(default_factory=Lock, init=False, repr=False)

    def consume(self) -> None:
        with self._lock:
            if self.used >= self.limit:
                raise RuntimeError("External LLM call limit reached")
            self.used += 1

    @property
    def remaining(self) -> int:
        with self._lock:
            return max(0, self.limit - self.used)


class BaseExplanationProvider(ABC):
    @abstractmethod
    def explain(
        self,
        assessment: Assessment,
        scenario: Scenario,
        rag_context: RagContext | None = None,
    ) -> Explanation:
        """Explain an existing deterministic assessment without changing it."""
