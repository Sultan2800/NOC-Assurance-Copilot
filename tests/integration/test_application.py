from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from noc_assurance.config import Settings
from noc_assurance.synthetic import all_scenarios

ROOT = Path(__file__).resolve().parents[2]


def test_app_initializes_without_external_secrets() -> None:
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
    app.run()
    assert not app.exception
    assert any("NOC Command Overview" in title.value for title in app.title)
    assert any("Data Sources & Integration Readiness" in heading.value for heading in app.subheader)
    assert any(metric.label == "Source Contracts" and metric.value == "8" for metric in app.metric)
    assert any(metric.label == "Live Connections" and metric.value == "0" for metric in app.metric)
    assert any(
        caption.value == "Fictional sample records only. No external system was queried." for caption in app.caption
    )
    assert any("Simulated target processing path" in markdown.value for markdown in app.markdown)


def test_operational_guidance_defaults_off() -> None:
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
    app.run()
    toggles = {toggle.label: toggle.value for toggle in app.toggle}
    assert toggles["Operational Guidance"] is False
    assert toggles["Show Calculation Details"] is False


def test_safe_and_offline_modes_disable_external_provider() -> None:
    assert not Settings(app_mode="safe_demo").external_llm_ready
    assert not Settings(app_mode="offline").external_llm_ready


def test_app_entrypoint_tolerates_pre_upgrade_settings_objects() -> None:
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'getattr(st.session_state.app_settings, "max_llm_calls_per_server", 25)' in source


def test_synthetic_fixtures_pass_configured_privacy_terms() -> None:
    from noc_assurance.privacy import find_prohibited_text

    corpus = " ".join(item.model_dump_json() for item in all_scenarios().values())
    assert find_prohibited_text(corpus) == []


def test_exactly_five_primary_pages_are_declared() -> None:
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert source.count("st.Page(") == 5


def test_all_four_detail_pages_render_scenario_three() -> None:
    for target, expected_title in {
        "change": "AI-Assisted Change Assurance",
        "incident": "Incident, Problem, and Vendor Control",
        "governance": "Governance and Readiness",
        "value": "Transformation Value",
    }.items():
        app = AppTest.from_file(str(ROOT / "tests" / "ui" / "page_harness.py"), default_timeout=20)
        app.session_state["target_page"] = target
        app.run()
        assert not app.exception
        assert any(expected_title in title.value for title in app.title)
        if target == "change":
            assert any("Evidence Package + RAG Context" in heading.value for heading in app.subheader)
