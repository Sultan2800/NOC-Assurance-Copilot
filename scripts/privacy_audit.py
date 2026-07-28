"""Fail the build when public repository content violates the privacy policy."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from noc_assurance.privacy import audit_repository  # noqa: E402


def main() -> int:
    findings = audit_repository(ROOT)
    if findings:
        print(f"PRIVACY AUDIT FAILED · {len(findings)} finding(s)")
        for finding in findings:
            print(f"{finding.path} · {finding.location} · {finding.term}")
        return 1
    print("PRIVACY AUDIT PASSED · no prohibited public content detected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
