"""Pydantic domain models shared by engines, reports, and the UI."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AppMode(StrEnum):
    SAFE_DEMO = "safe_demo"
    ONLINE = "online"
    OFFLINE = "offline"


class TelemetryStatus(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"


class ServiceImpact(StrEnum):
    NONE = "none"
    CONFIRMED = "confirmed"
    UNCERTAIN = "uncertain"
    EXPECTED_NEW_NORMAL = "expected_new_normal"


class ChangeCorrelation(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Action(StrEnum):
    CONTINUE_OBSERVATION = "continue_observation"
    ACCEPT_NEW_BASELINE = "accept_new_baseline"
    INITIATE_APPROVED_ROLLBACK = "initiate_approved_rollback"
    APPROVE_CLOSURE = "approve_closure"
    REJECT_CLOSURE = "reject_closure"
    ESCALATE = "escalate"
    DECLARE_MAJOR_INCIDENT = "declare_major_incident"


class KpiPoint(BaseModel):
    timestamp: datetime
    metric: str
    value: float | None
    baseline: float
    threshold: float | None = None
    unit: str
    evidence_id: str
    change_window: str = "outside"
    interpretation: str


class Evidence(BaseModel):
    evidence_id: str
    kind: str
    signal: str
    value: float | str | bool | None = None
    baseline: float | None = None
    unit: str | None = None
    timestamp: datetime | None = None
    source: str = "Synthetic generator"
    supports: str = ""


class Change(BaseModel):
    change_id: str
    change_type: str
    scope: str
    affected_services: list[str]
    affected_resources: list[str]
    domain: str
    classification: str
    risk_level: str
    planned_start: datetime
    planned_end: datetime
    implementation_status: str
    precheck_status: str
    postcheck_status: str
    rollback_plan_validated: bool
    planned_topology_change: bool = False
    requester_role: str = "L2 Engineer"


class ConfidenceBreakdown(BaseModel):
    evidence_completeness: float
    independent_signals: float
    analytics_rule_agreement: float
    resource_match: float
    temporal_proximity: float
    data_quality: float
    customer_signal: float
    topology_consistency: float
    contradiction_penalty: float
    total: float = Field(ge=0, le=1)


class Assessment(BaseModel):
    assessment_id: str
    change_id: str
    classification: str
    service_impact: ServiceImpact
    telemetry_status: TelemetryStatus
    change_correlation: ChangeCorrelation
    severity: str
    confidence: float = Field(ge=0, le=1)
    recommended_action: Action
    evidence_ids: list[str] = Field(min_length=1)
    missing_evidence: list[str] = Field(default_factory=list)
    contradictory_evidence: list[str] = Field(default_factory=list)
    rule_matches: list[str] = Field(default_factory=list)
    statistical_findings: list[str] = Field(default_factory=list)
    required_approver: str
    next_steps: list[str]
    blockers: list[str] = Field(default_factory=list)
    confidence_breakdown: ConfidenceBreakdown

    @field_validator("evidence_ids")
    @classmethod
    def evidence_ids_must_be_named(cls, value: list[str]) -> list[str]:
        if any(not item.strip() or "-" not in item for item in value):
            raise ValueError("Every recommendation requires named Evidence IDs")
        return value


class Explanation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessment_id: str
    change_id: str
    summary: str
    rationale: list[str]
    uncertainty: str
    evidence_ids: list[str] = Field(min_length=1)
    knowledge_ids: list[str] = Field(default_factory=list)
    next_steps: list[str]
    provider: str
    external_model_used: bool = False


class KnowledgeDocument(BaseModel):
    """Approved synthetic operational knowledge available to local retrieval."""

    document_id: str
    title: str
    document_type: str
    version: str
    domain: str
    keywords: list[str]
    content: str
    approved: bool = True
    synthetic: bool = True


class RetrievedKnowledge(BaseModel):
    """One cited knowledge item selected for an assessment."""

    document_id: str
    title: str
    document_type: str
    version: str
    excerpt: str
    relevance_score: float = Field(ge=0, le=1)
    matched_terms: list[str]


class RagContext(BaseModel):
    """Bounded retrieval package supplied to an explanation provider."""

    assessment_id: str
    retrieval_method: str
    data_boundary: str
    items: list[RetrievedKnowledge] = Field(min_length=1)


class Scenario(BaseModel):
    scenario_id: str
    name: str
    short_name: str
    purpose: str
    change: Change
    kpis: dict[str, list[KpiPoint]]
    evidence: list[Evidence]
    alarms: list[dict[str, Any]]
    logs: list[dict[str, Any]]
    telemetry_events: list[dict[str, Any]]
    topology: list[dict[str, str]]
    services: list[str]
    resources: list[str]
    incident: dict[str, Any]
    problem: dict[str, Any]
    sla_wla: dict[str, Any]
    configuration: dict[str, Any]
    patch: dict[str, Any]
    automation: dict[str, Any]
    security: dict[str, Any]
    mandatory_evidence: list[str]
    present_evidence: list[str]
    expected_classification: str
    expected_recommendation: Action


class AuditRecord(BaseModel):
    timestamp: datetime
    session_id: str
    user_role: str
    selected_action: str
    human_rationale: str
    evidence_ids: list[str]
    previous_state: str
    new_state: str
    required_approval: str
    approval_status: str
    rule_checks: list[str]
    policy_blockers: list[str]
    ai_recommendation: str
    sequence: int | None = None
