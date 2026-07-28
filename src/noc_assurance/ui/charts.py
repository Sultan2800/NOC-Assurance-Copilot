"""Operational Plotly charts with explicit evidence-rich hover details."""

from __future__ import annotations

from collections.abc import Iterable

import plotly.graph_objects as go

from noc_assurance.models import KpiPoint

HOVER_TEMPLATE = (
    "<b>%{customdata[0]}</b><br>"
    "Timestamp: %{x|%Y-%m-%d %H:%M UTC}<br>"
    "Observed: %{y:.2f} %{customdata[1]}<br>"
    "Baseline: %{customdata[2]:.2f} %{customdata[1]}<br>"
    "Guardrail: %{customdata[3]}<br>"
    "Change window: %{customdata[4]}<br>"
    "Evidence ID: %{customdata[5]}<br>"
    "Interpretation: %{customdata[6]}<extra></extra>"
)


def kpi_chart(title: str, points: Iterable[KpiPoint]) -> go.Figure:
    values = list(points)
    x = [point.timestamp for point in values]
    y = [point.value for point in values]
    custom = [
        [
            point.metric,
            point.unit,
            point.baseline,
            f"{point.threshold:.2f} {point.unit}" if point.threshold is not None else "Not set",
            point.change_window,
            point.evidence_id,
            point.interpretation,
        ]
        for point in values
    ]
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=x,
            y=y,
            name="Observed",
            mode="lines+markers",
            line={"color": "#2DD4BF", "width": 3},
            marker={"size": 5},
            customdata=custom,
            hovertemplate=HOVER_TEMPLATE,
            connectgaps=False,
        )
    )
    figure.add_trace(
        go.Scatter(
            x=x,
            y=[point.baseline for point in values],
            name="Pre-change baseline",
            line={"color": "#94A3B8", "dash": "dash"},
            customdata=custom,
            hovertemplate=HOVER_TEMPLATE,
        )
    )
    if values and values[0].threshold is not None:
        figure.add_trace(
            go.Scatter(
                x=x,
                y=[point.threshold for point in values],
                name="Guardrail",
                line={"color": "#F59E0B", "dash": "dot"},
                customdata=custom,
                hovertemplate=HOVER_TEMPLATE,
            )
        )
    if len(values) >= 14:
        figure.add_vrect(
            x0=values[10].timestamp,
            x1=values[13].timestamp,
            fillcolor="#38BDF8",
            opacity=0.10,
            line_width=0,
            annotation_text="Change window",
            annotation_position="top left",
        )
    figure.update_layout(
        title=title,
        height=300,
        margin={"l": 20, "r": 20, "t": 55, "b": 20},
        hovermode="x unified",
        legend={"orientation": "h", "y": 1.12},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"gridcolor": "rgba(148,163,184,.12)"},
        yaxis={"gridcolor": "rgba(148,163,184,.12)", "title": values[0].unit if values else ""},
    )
    return figure
