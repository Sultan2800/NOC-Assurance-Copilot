from __future__ import annotations

import json

from noc_assurance.engines.decision_rules import assess_scenario
from noc_assurance.models import Scenario
from noc_assurance.reports import (
    REPORT_TYPES,
    build_json_report,
    build_pdf_report,
    build_vendor_payload,
    sanitize_filename,
)


def test_pdf_reports_generate_for_all_types(scenario3: Scenario) -> None:
    assessment = assess_scenario(scenario3)
    for report_type in REPORT_TYPES:
        content = build_pdf_report(report_type, scenario3, assessment)
        assert content.startswith(b"%PDF")
        assert len(content) > 1000


def test_vendor_pack_contains_mandatory_fields(scenario3: Scenario) -> None:
    payload = build_vendor_payload(scenario3, assess_scenario(scenario3))
    required = {
        "business_impact",
        "affected_services",
        "affected_regions",
        "severity",
        "sla_exposure",
        "timeline",
        "recent_changes",
        "logs",
        "alarms",
        "software_versions",
        "troubleshooting_completed",
        "requested_vendor_action",
        "required_response_time",
        "owner",
    }
    assert required <= payload.keys()


def test_json_report_is_valid(scenario3: Scenario) -> None:
    output = build_json_report("change_assurance", scenario3, assess_scenario(scenario3))
    assert json.loads(output)["synthetic_data"] is True


def test_report_filename_is_sanitized() -> None:
    name = sanitize_filename("../../Unsafe Report:01?.pdf")
    assert name == "unsafe_report_01.pdf"
