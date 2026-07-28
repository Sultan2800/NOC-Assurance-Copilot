# Tooltip and Hint Guide

## Architecture

`src/noc_assurance/ui/hints.py` is the single registry. Each immutable `Hint`
contains a unique key, short tooltip, detailed explanation, operational
relevance, calculation, healthy meaning, risk meaning, and synthetic-source flag.
Tests fail if any mandatory key is absent or too short to be meaningful.

Reusable rendering is in `ui/components.py`:

- `render_section_header()` displays a section and accessible details popover.
- `render_metric_with_help()` uses native `st.metric(help=...)`.
- `render_status_with_help()` supplies a visible state and hover title.
- `render_calculation_details()` shows formulas/inputs only when enabled.
- `render_operational_guidance()` shows neutral control explanations only when enabled.
- `dataframe_config()` supplies table-column help.

## Writing standard

Write concise professional English. Explain what the element means, why it
matters, its calculation, the decision it supports, healthy/risky interpretation,
and whether it is synthetic/calculated/model-generated. Expand acronyms on first
use; do not use help as decorative prose.

## Mandatory keys

The registry includes all required keys for incidents, customer impact,
telemetry, quality, service/change correlation, confidence, missing ROPs,
baselines/MAD, registration, Diameter, capacity, new normal, rollback,
evidence, severity/timers, SLA/WLA, problems, vendor, configuration/CMDB,
patches, segregation, audit, approval, value, automation, risk, reversibility,
AI/rules, and operating modes. The exact authoritative set is
`MANDATORY_HINT_KEYS`.

## Accessibility

Native widget `help` icons are focusable. Section detail uses `st.popover`, which
supports pointer and keyboard interaction. Essential safety disclaimers remain
visible rather than hidden in hover. Table headers have help metadata. Color is
paired with words such as Healthy, At risk, Blocked, and Critical.

## Operational Guidance

The sidebar toggle defaults to off. When deliberately enabled, concise notes
describe evidence relationships and control boundaries; they never change
scenario, rules, confidence, or state.

## Calculation Details

The sidebar toggle defaults to off. It exposes formulas, inputs, weights,
thresholds, rule matches, confidence components, missing evidence, and retained
contradictions. It changes the interface only.

## Chart hover standard

Every primary KPI trace includes timestamp, metric, observed value, baseline,
guardrail, change-window position, unit, Evidence ID, and interpretation. Charts
use explicit Observed, Pre-change baseline, and Guardrail legends and shade the
change window.

## Adding a hint

1. Add a unique snake-case key and complete `Hint` to `HINTS`.
2. Add it to `MANDATORY_HINT_KEYS` if it controls a safety or main-path concept.
3. Reference the key from a reusable component or native widget `help`.
4. Run `pytest tests/ui/test_hints_and_charts.py`.
