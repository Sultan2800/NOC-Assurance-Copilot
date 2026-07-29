"""PDF and structured evidence-pack generation."""

from __future__ import annotations

import io
import json
import re
from collections.abc import Iterable
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from noc_assurance.models import Assessment, AuditRecord, Scenario

REPORT_TYPES = (
    "change_assurance",
    "vendor_escalation",
    "incident_summary",
    "problem_record",
    "patch_readiness",
    "configuration_reconciliation",
    "transformation_value",
    "audit_export",
)

TITLES = {
    "change_assurance": "Change Assurance Evidence Pack",
    "vendor_escalation": "Vendor Escalation Pack",
    "incident_summary": "Incident Summary",
    "problem_record": "Problem Record Recommendation",
    "patch_readiness": "Patch Readiness Report",
    "configuration_reconciliation": "Configuration Reconciliation Report",
    "transformation_value": "Transformation Value Summary",
    "audit_export": "Audit Export",
}


def sanitize_filename(value: str) -> str:
    basename = value.replace("\\", "/").split("/")[-1].lower()
    stem, dot, extension = basename.rpartition(".")
    if not dot:
        stem, extension = basename, ""
    safe = re.sub(r"[^a-z0-9]+", "_", stem).strip("_") or "report"
    safe_extension = re.sub(r"[^a-z0-9]", "", extension)
    return f"{safe}.{safe_extension}" if safe_extension else safe


def build_vendor_payload(scenario: Scenario, assessment: Assessment) -> dict[str, Any]:
    return {
        "synthetic_data": True,
        "business_impact": assessment.classification,
        "affected_services": scenario.services,
        "affected_regions": scenario.incident["affected_regions"],
        "severity": assessment.severity,
        "sla_exposure": scenario.sla_wla,
        "timeline": {
            "change_start": scenario.change.planned_start.isoformat(),
            "detection": scenario.incident["detection_time"],
        },
        "recent_changes": [scenario.change.change_id],
        "logs": scenario.logs,
        "alarms": scenario.alarms,
        "software_versions": scenario.configuration["observed"],
        "configuration_versions": scenario.configuration,
        "troubleshooting_completed": ["Pre-check", "Post-check", "Synthetic service test"],
        "workaround_status": scenario.incident["workaround"],
        "requested_vendor_action": "Analyze supplied synthetic evidence and identify next diagnostics",
        "required_response_time": "Per vendor WLA; response currently pending",
        "owner": "Vendor Manager",
        "vendor_acknowledgment": "Pending",
        "vendor_defect_id": "Not assigned",
        "eta": "Pending vendor acknowledgment",
        "escalation_level": "Duty Manager",
        "missing_evidence_requested": assessment.missing_evidence,
    }


def _audit_summary(record: AuditRecord) -> str:
    """Readable audit line; a model repr must never reach an evidence pack."""
    sequence = f"#{record.sequence} · " if record.sequence is not None else ""
    return (
        f"{sequence}{record.timestamp:%Y-%m-%d %H:%M UTC} · {record.user_role} · "
        f"{record.selected_action.replace('_', ' ').title()} · {record.approval_status}"
    )


def _payload(
    report_type: str,
    scenario: Scenario,
    assessment: Assessment,
    audit: Iterable[AuditRecord] = (),
) -> dict[str, Any]:
    if report_type not in REPORT_TYPES:
        raise ValueError(f"Unsupported report type: {report_type}")
    records = list(audit)
    sections: dict[str, Any] = {
        "change_assurance": {
            "executive_summary": assessment.classification,
            "change_scope": scenario.change.model_dump(mode="json"),
            "precheck_evidence": scenario.change.precheck_status,
            "change_timeline": {
                "start": scenario.change.planned_start,
                "end": scenario.change.planned_end,
            },
            "post_change_comparison": assessment.statistical_findings,
            "alarms": scenario.alarms,
            "telemetry_quality": assessment.telemetry_status,
            "rule_matches": assessment.rule_matches,
            "ai_explanation": "Explanation is generated separately; decision remains deterministic",
            "human_decision": [_audit_summary(record) for record in records] or ["No human decision recorded"],
            "post_action_verification": "No live action occurred",
        },
        "vendor_escalation": build_vendor_payload(scenario, assessment),
        "incident_summary": scenario.incident,
        "problem_record": scenario.problem,
        "patch_readiness": scenario.patch,
        "configuration_reconciliation": scenario.configuration,
        "transformation_value": scenario.automation,
        "audit_export": {"records": [record.model_dump(mode="json") for record in records]},
    }
    return {
        "report_type": report_type,
        "title": TITLES[report_type],
        "synthetic_data": True,
        "no_live_network_connection": True,
        "no_autonomous_network_actions": True,
        "assessment": assessment.model_dump(mode="json"),
        "content": sections[report_type],
        "disclaimer": (
            "Synthetic demonstration data only. This report is not an operational record "
            "and no live network action was performed."
        ),
    }


def build_json_report(
    report_type: str,
    scenario: Scenario,
    assessment: Assessment,
    audit: Iterable[AuditRecord] = (),
) -> str:
    return json.dumps(_payload(report_type, scenario, assessment, audit), indent=2, default=str)


def _stringify(value: Any) -> str:
    """Render nested synthetic values as readable text rather than Python reprs."""
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, dict):
        return " · ".join(f"{str(key).replace('_', ' ')}: {_stringify(item)}" for key, item in value.items()) or "None"
    if isinstance(value, list):
        return "; ".join(_stringify(item) for item in value) or "None"
    if value is None:
        return "None"
    return str(value)


def _flatten(prefix: str, value: Any) -> list[list[str]]:
    rows: list[list[str]] = []
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    if isinstance(value, dict):
        for key, item in value.items():
            rows.extend(_flatten(f"{prefix} / {key}" if prefix else str(key), item))
    else:
        rows.append([prefix.replace("_", " "), _stringify(value)])
    return rows


def build_pdf_report(
    report_type: str,
    scenario: Scenario,
    assessment: Assessment,
    audit: Iterable[AuditRecord] = (),
) -> bytes:
    payload = _payload(report_type, scenario, assessment, audit)
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=payload["title"],
    )
    styles = getSampleStyleSheet()
    story: list[Any] = [
        Paragraph(payload["title"], styles["Title"]),
        Paragraph("NOC Assurance Copilot", styles["Heading2"]),
        Paragraph(
            "Synthetic Demo Data · No Live Network Connection · No Autonomous Network Actions",
            styles["Heading3"],
        ),
        Spacer(1, 6 * mm),
        Paragraph("Executive Assessment", styles["Heading2"]),
        Paragraph(assessment.classification, styles["BodyText"]),
        Paragraph(
            f"Recommendation: {assessment.recommended_action.value.replace('_', ' ').title()} "
            f"· Calculated confidence: {assessment.confidence:.0%}",
            styles["BodyText"],
        ),
        Spacer(1, 4 * mm),
    ]
    cell = ParagraphStyle("EvidenceCell", parent=styles["BodyText"], fontSize=7, leading=9, spaceAfter=0)
    header = ParagraphStyle("EvidenceHeader", parent=cell, textColor=colors.white)
    rows = [[Paragraph("Field", header), Paragraph("Synthetic value", header)]] + [
        [Paragraph(escape(field), cell), Paragraph(escape(value), cell)]
        for field, value in _flatten("", payload["content"])
    ]
    table = Table(rows, colWidths=[60 * mm, 110 * mm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15314B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#9CA3AF")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F4F6")]),
            ]
        )
    )
    story.extend([table, PageBreak(), Paragraph("Evidence and Governance", styles["Heading2"])])
    story.append(
        Table(
            [
                [Paragraph("Evidence IDs", cell), Paragraph(escape(", ".join(assessment.evidence_ids)), cell)],
                [Paragraph("Rules", cell), Paragraph(escape(", ".join(assessment.rule_matches) or "None"), cell)],
            ],
            colWidths=[35 * mm, 135 * mm],
            style=[("VALIGN", (0, 0), (-1, -1), "TOP")],
        )
    )
    story.extend(
        [
            Spacer(1, 8 * mm),
            Paragraph("Limitations", styles["Heading2"]),
            Paragraph(str(payload["disclaimer"]), styles["BodyText"]),
        ]
    )
    document.build(story)
    return buffer.getvalue()
