"""Independent enterprise NOC visual theme."""

import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        .stApp { background:
            radial-gradient(circle at 85% 0%, rgba(45,212,191,.08), transparent 24%),
            #07111F;
        }
        [data-testid="stSidebar"] { background: #0B1625; border-right: 1px solid #203047; }
        h1, h2, h3 { letter-spacing: -0.02em; }
        .mode-strip {
            display:flex; gap:.55rem; flex-wrap:wrap; margin:.25rem 0 1rem 0;
        }
        .mode-chip {
            border:1px solid #2A3C54; padding:.25rem .55rem; color:#C9D6E7;
            font-size:.75rem; text-transform:uppercase; letter-spacing:.05em;
        }
        .mode-chip.teal { border-color:#2DD4BF; color:#5EEAD4; }
        .ops-panel {
            border-left:3px solid #2DD4BF; background:#0E1A2B;
            padding:.85rem 1rem; margin:.4rem 0 .9rem 0;
        }
        .ops-panel.risk { border-left-color:#F59E0B; }
        .ops-panel.critical { border-left-color:#EF4444; }
        .ops-label { color:#8FA3BC; font-size:.72rem; text-transform:uppercase; letter-spacing:.07em; }
        .ops-value { color:#F3F7FC; font-size:1.05rem; font-weight:650; }
        [data-testid="stMetric"] {
            background:#0E1A2B; border-top:2px solid #203047; padding:.7rem .8rem;
        }
        [data-testid="stMetric"] label { color:#9FB0C5; }
        .guidance-note {
            border:1px dashed #2DD4BF; color:#B9FFF5; background:rgba(45,212,191,.06);
            padding:.65rem .8rem; margin:.5rem 0; font-size:.86rem;
        }
        .small-disclaimer { color:#8FA3BC; font-size:.75rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )
