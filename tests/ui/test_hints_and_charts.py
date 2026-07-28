from __future__ import annotations

from noc_assurance.synthetic import get_scenario
from noc_assurance.ui.charts import HOVER_TEMPLATE, kpi_chart
from noc_assurance.ui.hints import HINTS, MANDATORY_HINT_KEYS


def test_every_mandatory_hint_exists() -> None:
    assert HINTS.keys() >= MANDATORY_HINT_KEYS


def test_every_mandatory_hint_is_meaningful() -> None:
    for key in MANDATORY_HINT_KEYS:
        hint = HINTS[key]
        assert len(hint.short) >= 20
        assert len(hint.detail) >= 30
        assert len(hint.relevance) >= 20


def test_main_charts_have_required_hover_information() -> None:
    figure = kpi_chart(
        "Registration Success",
        get_scenario("SCN-003").kpis["Registration Success"],
    )
    assert "Timestamp" in HOVER_TEMPLATE
    assert "Baseline" in HOVER_TEMPLATE
    assert "Guardrail" in HOVER_TEMPLATE
    assert "Change window" in HOVER_TEMPLATE
    for trace in figure.data:
        assert trace.hovertemplate
