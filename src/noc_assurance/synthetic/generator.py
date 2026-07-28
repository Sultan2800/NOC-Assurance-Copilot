"""Serializable synthetic dataset generator used by setup and reset scripts."""

from __future__ import annotations

import json
from pathlib import Path

from noc_assurance.config import ROOT
from noc_assurance.synthetic import all_scenarios


def generate_datasets(output_dir: Path | None = None) -> list[Path]:
    target = output_dir or ROOT / "data" / "synthetic"
    target.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for scenario in all_scenarios().values():
        path = target / f"{scenario.scenario_id.lower()}.json"
        path.write_text(scenario.model_dump_json(indent=2), encoding="utf-8")
        paths.append(path)
    manifest = target / "manifest.json"
    manifest.write_text(
        json.dumps(
            {"seed": 20260730, "scenarios": [path.name for path in paths]},
            indent=2,
        ),
        encoding="utf-8",
    )
    paths.append(manifest)
    return paths


if __name__ == "__main__":
    for generated in generate_datasets():
        print(generated)
