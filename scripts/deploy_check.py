"""Clean deployment and public-safety checks."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from noc_assurance.config import Settings  # noqa: E402
from noc_assurance.engines.decision_rules import assess_scenario  # noqa: E402
from noc_assurance.privacy import audit_repository  # noqa: E402
from noc_assurance.reports import build_pdf_report  # noqa: E402
from noc_assurance.synthetic import get_scenario  # noqa: E402


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)
    print(f"PASS · {message}")


def main() -> None:
    require(not audit_repository(ROOT), "repository privacy audit passes")
    requirements = ROOT / "requirements.txt"
    require(requirements.exists(), "requirements.txt exists")
    require((ROOT / "app.py").exists(), "app.py entry point exists")
    git = shutil.which("git")
    require(git is not None, "Git executable is available")
    tracked = subprocess.check_output(  # noqa: S603 - executable resolved by shutil.which
        [git, "ls-files"], cwd=ROOT, text=True
    ).splitlines()
    require(".streamlit/secrets.toml" not in tracked, "real Streamlit secrets are not tracked")
    require(".env" not in tracked, "local environment file is not tracked")
    source_files = [
        path for path in ROOT.rglob("*") if path.is_file() and ".venv" not in path.parts and ".git" not in path.parts
    ]
    windows_runtime = re.compile(r"(?:[A-Z]:\\\\|powershell\.exe|cmd\.exe)", re.IGNORECASE)
    py_sources = [path for path in source_files if path.suffix == ".py"]
    require(
        not any(windows_runtime.search(path.read_text(encoding="utf-8")) for path in py_sources),
        "deployed Python runtime has no Windows-only assumptions",
    )
    settings = Settings.from_mapping({"APP_MODE": "safe_demo"})
    require(not settings.external_llm_ready, "Safe Demo Mode disables external calls")
    scenario = get_scenario("SCN-003")
    pdf = build_pdf_report("change_assurance", scenario, assess_scenario(scenario))
    require(pdf.startswith(b"%PDF"), "one deployment-time PDF report generates")

    env = os.environ.copy()
    env["APP_MODE"] = "safe_demo"
    env["ENABLE_EXTERNAL_LLM"] = "false"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.headless=true",
            "--server.port=8765",
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        deadline = time.monotonic() + 20
        output = ""
        while time.monotonic() < deadline:
            line = process.stdout.readline() if process.stdout else ""
            output += line
            if "Local URL" in output or "Network URL" in output:
                break
            if process.poll() is not None:
                break
        require(process.poll() is None, "Streamlit startup smoke test")
    finally:
        process.terminate()
        process.wait(timeout=10)
    print("Deployment checks completed successfully.")


if __name__ == "__main__":
    main()
