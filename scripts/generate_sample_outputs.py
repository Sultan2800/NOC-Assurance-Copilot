"""Generate deterministic ready-made synthetic evidence outputs."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from noc_assurance.engines.decision_rules import assess_scenario  # noqa: E402
from noc_assurance.reports import REPORT_TYPES, build_json_report, build_pdf_report  # noqa: E402
from noc_assurance.synthetic import get_scenario  # noqa: E402


def main() -> None:
    target = ROOT / "sample_outputs"
    target.mkdir(exist_ok=True)
    scenario = get_scenario("SCN-003")
    assessment = assess_scenario(scenario)
    for report_type in REPORT_TYPES:
        (target / f"{report_type}.pdf").write_bytes(build_pdf_report(report_type, scenario, assessment))
        (target / f"{report_type}.json").write_text(
            build_json_report(report_type, scenario, assessment),
            encoding="utf-8",
        )
    markdown = (
        "# Scenario 3 Incident Summary\n\n"
        f"**Assessment:** {assessment.classification}\n\n"
        f"**Recommendation:** {assessment.recommended_action.value}\n\n"
        f"**Evidence:** {', '.join(assessment.evidence_ids)}\n\n"
        "Synthetic Demo Data · No Live Network Connection · No Autonomous Network Actions\n"
    )
    (target / "scenario_3_summary.md").write_text(markdown, encoding="utf-8")
    print(f"Generated {len(REPORT_TYPES) * 2 + 1} sample outputs in {target}")


if __name__ == "__main__":
    main()
