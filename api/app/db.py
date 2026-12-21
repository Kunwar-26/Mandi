from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.schemas import AuditSummary, InvoiceAuditResult

DEFAULT_DB = Path(__file__).resolve().parent.parent / "mandi_local.db"


def _get_db_path() -> Path:
    url = os.getenv("DATABASE_URL", "")
    if url.startswith("sqlite:///"):
        return Path(url.replace("sqlite:///", "", 1))
    return DEFAULT_DB


def init_db() -> None:
    db_path = _get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audits (
                audit_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                vendor_name TEXT NOT NULL,
                city TEXT NOT NULL,
                total_billed_inr REAL NOT NULL,
                total_potential_savings_inr REAL NOT NULL,
                flagged_count INTEGER NOT NULL,
                payload_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_audit(result: InvoiceAuditResult) -> None:
    init_db()
    created_at = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(_get_db_path()) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO audits (
                audit_id, created_at, vendor_name, city,
                total_billed_inr, total_potential_savings_inr,
                flagged_count, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result.audit_id,
                created_at,
                result.vendor_name,
                result.city,
                result.total_billed_inr,
                result.total_potential_savings_inr,
                result.flagged_count,
                result.model_dump_json(),
            ),
        )
        conn.commit()


def list_audits(limit: int = 20) -> list[AuditSummary]:
    init_db()
    with sqlite3.connect(_get_db_path()) as conn:
        rows = conn.execute(
            """
            SELECT audit_id, created_at, vendor_name, city,
                   total_billed_inr, total_potential_savings_inr, flagged_count
            FROM audits
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [
        AuditSummary(
            audit_id=r[0],
            created_at=r[1],
            vendor_name=r[2],
            city=r[3],
            total_billed_inr=r[4],
            total_potential_savings_inr=r[5],
            flagged_count=r[6],
        )
        for r in rows
    ]


def get_audit(audit_id: str) -> InvoiceAuditResult | None:
    init_db()
    with sqlite3.connect(_get_db_path()) as conn:
        row = conn.execute(
            "SELECT payload_json FROM audits WHERE audit_id = ?",
            (audit_id,),
        ).fetchone()
    if not row:
        return None
    return InvoiceAuditResult.model_validate(json.loads(row[0]))
