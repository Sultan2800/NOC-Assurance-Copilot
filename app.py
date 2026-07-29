"""Streamlit Community Cloud entry point."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import streamlit as st  # noqa: E402

from noc_assurance.config import Settings  # noqa: E402
from noc_assurance.llm import CallBudget  # noqa: E402
from noc_assurance.repositories import StateRepository  # noqa: E402
from noc_assurance.ui.pages import (  # noqa: E402
    change_assurance_page,
    governance_readiness_page,
    incident_problem_vendor_page,
    overview_page,
    transformation_value_page,
)
from noc_assurance.ui.sidebar import render_sidebar  # noqa: E402
from noc_assurance.ui.theme import apply_theme  # noqa: E402

st.set_page_config(
    page_title="NOC Assurance Copilot",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": (
            "Synthetic telecom operations-assurance prototype. No live network connection and no autonomous actions."
        )
    },
)
apply_theme()


@st.cache_resource
def repository() -> StateRepository:
    return StateRepository(ROOT / "data" / "runtime" / "demo.db")


@st.cache_resource
def llm_server_budget(limit: int) -> CallBudget:
    return CallBudget(limit)


def load_settings() -> Settings:
    try:
        secret_values = dict(st.secrets)
    except FileNotFoundError:
        secret_values = {}
    return Settings.from_mapping(secret_values or None)


st.session_state.app_settings = load_settings()
st.session_state.repository = repository()
server_call_limit = int(getattr(st.session_state.app_settings, "max_llm_calls_per_server", 25))
st.session_state.llm_server_budget = llm_server_budget(server_call_limit)
render_sidebar(st.session_state.app_settings, st.session_state.repository)

page = st.navigation(
    [
        st.Page(overview_page, title="NOC Command Overview", icon=":material/dashboard:", default=True),
        st.Page(
            change_assurance_page,
            title="AI-Assisted Change Assurance",
            icon=":material/change_circle:",
        ),
        st.Page(
            incident_problem_vendor_page,
            title="Incident, Problem & Vendor",
            icon=":material/crisis_alert:",
        ),
        st.Page(
            governance_readiness_page,
            title="Governance & Readiness",
            icon=":material/policy:",
        ),
        st.Page(
            transformation_value_page,
            title="Transformation Value",
            icon=":material/insights:",
        ),
    ],
    position="sidebar",
    expanded=True,
)
page.run()
