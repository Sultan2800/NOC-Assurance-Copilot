"""Streamlit test harness for callable detail pages."""

from pathlib import Path

import streamlit as st

from noc_assurance.config import Settings
from noc_assurance.repositories import StateRepository
from noc_assurance.ui.pages import (
    change_assurance_page,
    governance_readiness_page,
    incident_problem_vendor_page,
    transformation_value_page,
)

ROOT = Path(__file__).resolve().parents[2]

st.session_state.app_settings = Settings()
st.session_state.repository = StateRepository(ROOT / "data" / "runtime" / "ui_test.db")
st.session_state.scenario_id = "SCN-003"
st.session_state.simulated_role = "Operations Manager"
st.session_state.operational_guidance = False
st.session_state.show_calculations = False

PAGES = {
    "change": change_assurance_page,
    "incident": incident_problem_vendor_page,
    "governance": governance_readiness_page,
    "value": transformation_value_page,
}
PAGES[str(st.session_state.get("target_page", "change"))]()
