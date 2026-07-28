"""Reusable contextual-help and operational interface components."""

from __future__ import annotations

from typing import Any

import streamlit as st

from noc_assurance.ui.hints import get_hint


def render_brand(app_mode: str, external_status: str) -> None:
    st.markdown(
        """
        <div class="mode-strip">
          <span class="mode-chip teal">Synthetic Demo Data</span>
          <span class="mode-chip">No Live Network Connection</span>
          <span class="mode-chip">No Autonomous Network Actions</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(f"Application mode: **{app_mode}** · External LLM: **{external_status}**")


def render_section_header(
    title: str,
    hint_key: str,
    *,
    guidance_note: str | None = None,
) -> None:
    hint = get_hint(hint_key)
    left, right = st.columns([12, 1], vertical_alignment="center")
    with left:
        st.subheader(title)
    with right, st.popover("ⓘ", help=hint.short):
        st.markdown(hint.detail)
        st.caption(f"Operational relevance: {hint.relevance}")
        st.caption(f"Calculation: {hint.calculation}")
        st.success(f"Healthy — {hint.healthy}")
        st.warning(f"Risk — {hint.risk}")
        if hint.synthetic:
            st.caption("Source: synthetic or calculated demonstration evidence.")
    if guidance_note and st.session_state.get("operational_guidance", False):
        st.markdown(
            f'<div class="guidance-note"><b>Operational guidance</b> · {guidance_note}</div>',
            unsafe_allow_html=True,
        )


def render_metric_with_help(
    label: str,
    value: Any,
    hint_key: str,
    *,
    delta: str | None = None,
    delta_color: str = "normal",
) -> None:
    st.metric(
        label,
        value,
        delta=delta,
        delta_color=delta_color,
        help=get_hint(hint_key).short,
        border=False,
    )


def render_status_with_help(label: str, value: str, hint_key: str, level: str = "") -> None:
    level_class = f" {level}" if level else ""
    st.markdown(
        f'<div class="ops-panel{level_class}" title="{get_hint(hint_key).short}">'
        f'<div class="ops-label">{label} · ⓘ</div><div class="ops-value">{value}</div></div>',
        unsafe_allow_html=True,
    )


def render_calculation_details(title: str, payload: Any) -> None:
    if st.session_state.get("show_calculations", False):
        with st.expander(f"Calculation details · {title}", expanded=False):
            st.json(payload)


def render_operational_guidance(text: str) -> None:
    if st.session_state.get("operational_guidance", False):
        st.markdown(
            f'<div class="guidance-note"><b>Operational guidance</b> · {text}</div>',
            unsafe_allow_html=True,
        )


def dataframe_config(columns: dict[str, str]) -> dict[str, st.column_config.Column]:
    return {
        name: st.column_config.TextColumn(label=name.replace("_", " ").title(), help=help_text)
        for name, help_text in columns.items()
    }
