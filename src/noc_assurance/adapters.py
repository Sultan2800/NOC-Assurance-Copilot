"""Synthetic-only future integration contracts."""

from __future__ import annotations

from typing import Any, Protocol


class ReadAdapter(Protocol):
    synthetic: bool

    def fetch(self, reference: str) -> dict[str, Any]: ...


class SyntheticAdapter:
    synthetic = True

    def __init__(self, adapter_name: str) -> None:
        self.adapter_name = adapter_name

    def fetch(self, reference: str) -> dict[str, Any]:
        return {
            "synthetic": True,
            "adapter": self.adapter_name,
            "reference": reference,
            "status": "Mock data only; no external integration attempted",
        }


ADAPTERS = {
    name: SyntheticAdapter(name)
    for name in (
        "Network Management Adapter",
        "Ticketing Adapter",
        "CMDB Adapter",
        "Metrics Adapter",
        "Alarm Adapter",
        "Log Adapter",
        "Vendor Case Adapter",
        "Identity and Approval Adapter",
    )
}
