"""Approved, observed, and CMDB configuration reconciliation."""

from pydantic import BaseModel


class ConfigurationResult(BaseModel):
    drift_detected: bool
    drifted_resources: list[str]
    cmdb_mismatch: bool
    closure_blocked: bool
    recommendation: list[str]


def assess_configuration(
    approved_target: str,
    observed: dict[str, str],
    cmdb_state: str,
) -> ConfigurationResult:
    drifted = [resource for resource, version in observed.items() if version != approved_target]
    cmdb_mismatch = approved_target not in cmdb_state or bool(drifted)
    blocked = bool(drifted or cmdb_mismatch)
    return ConfigurationResult(
        drift_detected=bool(drifted),
        drifted_resources=drifted,
        cmdb_mismatch=cmdb_mismatch,
        closure_blocked=blocked,
        recommendation=(
            [
                "Do not close change",
                "Open configuration reconciliation task",
                "Update CMDB after validation",
            ]
            if blocked
            else ["Configuration and CMDB are reconciled"]
        ),
    )
