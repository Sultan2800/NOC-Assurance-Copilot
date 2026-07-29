"""Persistent application controls."""

from __future__ import annotations

import uuid

import streamlit as st

from noc_assurance.config import Settings
from noc_assurance.repositories import StateRepository
from noc_assurance.synthetic import all_scenarios
from noc_assurance.ui.hints import get_hint

ROLES = [
    "L1 Operator",
    "L2 Engineer",
    "Incident Commander",
    "Operations Manager",
    "Change Approver",
    "Vendor Manager",
]

GLOSSARY = {
    "KPI": "Key Performance Indicator",
    "SLA": "Service Level Agreement with the customer",
    "WLA": "Work Level Agreement between operating parties",
    "MTTD": "Mean Time to Detect",
    "MTTA": "Mean Time to Acknowledge",
    "MTTR": "Mean Time to Restore",
    "ROP": "Result Output Period; a monitoring collection interval",
    "CMDB": "Configuration Management Database",
    "RCA": "Root Cause Analysis",
    "NOC": "Network Operations Center",
    "L1 / L2": "First-line / second-line operational support",
    "Rollback": "Controlled return to a validated previous state",
    "Workaround": "Temporary restoration or impact-reduction method",
    "Guardrail": "Predefined safety or service boundary",
    "New Normal": "Validated expected behavior after an approved change",
    "Telemetry": "Machine-observed monitoring data",
    "Change Correlation": "Evidence strength linking change timing/scope to symptoms",
}


def ensure_session() -> str:
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"demo-{uuid.uuid4().hex[:12]}"
    return str(st.session_state.session_id)


def render_sidebar(settings: Settings, repository: StateRepository) -> None:
    scenarios = all_scenarios()
    with st.sidebar:
        st.markdown("## NOC Assurance Copilot")
        st.caption("AI-Assisted Operations Assurance — Synthetic Prototype")
        st.divider()
        st.selectbox(
            "Scenario Selector",
            options=list(scenarios),
            format_func=lambda key: scenarios[key].short_name,
            key="scenario_id",
            help="Select one of three fixed-seed synthetic operational cases.",
        )
        st.selectbox(
            "Simulated Role Selector",
            ROLES,
            index=3,
            key="simulated_role",
            help=get_hint("human_approval").short,
        )
        st.toggle(
            "Operational Guidance",
            value=False,
            key="operational_guidance",
            help=get_hint("operational_guidance").short,
        )
        st.toggle(
            "Show Calculation Details",
            value=False,
            key="show_calculations",
            help=get_hint("calculation_details").short,
        )
        st.divider()
        st.markdown("**Application Mode**")
        st.caption(settings.app_mode.value.replace("_", " ").title())
        external_status = (
            f"Ready · {settings.llm_model} · manual synthetic calls only" if settings.external_llm_ready else "Disabled"
        )
        st.markdown("**External LLM Status**")
        st.caption(external_status)
        if st.button(
            "Reset Demo",
            type="secondary",
            width="stretch",
            help="Restore this session to deterministic initial state; preserve append-only audit.",
        ):
            repository.reset_session(ensure_session(), str(st.session_state.simulated_role))
            for key in list(st.session_state):
                if str(key).startswith(("explanation_", "vendor_pack_", "decision_result")):
                    del st.session_state[key]
            st.success("Demo state restored. Audit history preserved.")
        with st.popover("Operational Terms", width="stretch"):
            for term, definition in GLOSSARY.items():
                st.markdown(f"**{term}** — {definition}")
        st.info(
            "Synthetic Demo Data\n\nNo Live Network Connection\n\nNo Autonomous Network Actions",
            icon=":material/shield:",
        )
