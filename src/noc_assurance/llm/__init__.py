"""Explanation provider selection and safe fallback."""

from noc_assurance.llm.base import CallBudget
from noc_assurance.llm.offline import OfflineExplanationProvider
from noc_assurance.llm.service import explain_with_fallback

__all__ = ["CallBudget", "OfflineExplanationProvider", "explain_with_fallback"]
