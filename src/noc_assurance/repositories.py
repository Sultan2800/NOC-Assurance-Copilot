"""SQLite repositories for per-session state and append-only audit evidence."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from noc_assurance.models import AuditRecord


class StateRepository:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._initialize()

    def _initialize(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS session_state (
                session_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS audit_log (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                session_id TEXT NOT NULL,
                user_role TEXT NOT NULL,
                selected_action TEXT NOT NULL,
                payload TEXT NOT NULL
            );
            CREATE TRIGGER IF NOT EXISTS audit_no_update
            BEFORE UPDATE ON audit_log BEGIN
                SELECT RAISE(ABORT, 'audit records are append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS audit_no_delete
            BEFORE DELETE ON audit_log BEGIN
                SELECT RAISE(ABORT, 'audit records are append-only');
            END;
            """
        )
        self.connection.commit()

    def set_state(self, session_id: str, state: dict[str, Any]) -> None:
        payload = json.dumps(state, sort_keys=True)
        self.connection.execute(
            """
            INSERT INTO session_state(session_id, payload) VALUES (?, ?)
            ON CONFLICT(session_id) DO UPDATE SET payload=excluded.payload
            """,
            (session_id, payload),
        )
        self.connection.commit()

    def get_state(self, session_id: str) -> dict[str, Any]:
        row = self.connection.execute("SELECT payload FROM session_state WHERE session_id=?", (session_id,)).fetchone()
        return json.loads(row["payload"]) if row else {}

    def append_audit(self, record: AuditRecord) -> int:
        payload = record.model_dump_json()
        cursor = self.connection.execute(
            """
            INSERT INTO audit_log(timestamp, session_id, user_role, selected_action, payload)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                record.timestamp.isoformat(),
                record.session_id,
                record.user_role,
                record.selected_action,
                payload,
            ),
        )
        self.connection.commit()
        if cursor.lastrowid is None:
            raise RuntimeError("Audit insert did not return a sequence")
        return cursor.lastrowid

    def list_audit(self, session_id: str) -> list[AuditRecord]:
        rows = self.connection.execute(
            "SELECT sequence, payload FROM audit_log WHERE session_id=? ORDER BY sequence",
            (session_id,),
        ).fetchall()
        return [
            AuditRecord.model_validate_json(row["payload"]).model_copy(update={"sequence": row["sequence"]})
            for row in rows
        ]

    def reset_session(self, session_id: str, role: str) -> None:
        previous = self.get_state(session_id)
        self.connection.execute("DELETE FROM session_state WHERE session_id=?", (session_id,))
        self.connection.commit()
        self.append_audit(
            AuditRecord(
                timestamp=datetime.now(UTC),
                session_id=session_id,
                user_role=role,
                selected_action="reset_demo",
                human_rationale="Restore deterministic synthetic demo initial state.",
                evidence_ids=["SYS-RESET-001"],
                previous_state=json.dumps(previous, sort_keys=True),
                new_state="initial",
                required_approval="None",
                approval_status="Approved",
                rule_checks=["Reset is session-scoped"],
                policy_blockers=[],
                ai_recommendation="Not applicable",
            )
        )
