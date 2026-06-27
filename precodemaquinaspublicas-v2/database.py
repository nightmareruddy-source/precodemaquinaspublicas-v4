from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "pm_publicas.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS maquinas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    source_url TEXT,
    source_document_url TEXT,
    item_category TEXT,
    item_name TEXT NOT NULL,
    organ_name TEXT,
    municipality TEXT,
    supplier_name TEXT,
    contract_type TEXT,
    process_number TEXT,
    ata_number TEXT,
    purchase_year INTEGER,
    amount_brl REAL,
    validity_start TEXT,
    validity_end TEXT,
    status TEXT,
    raw_excerpt TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""

INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_maquinas_category ON maquinas(item_category)",
    "CREATE INDEX IF NOT EXISTS idx_maquinas_name ON maquinas(item_name)",
    "CREATE INDEX IF NOT EXISTS idx_maquinas_source ON maquinas(source)",
    "CREATE UNIQUE INDEX IF NOT EXISTS uq_maquinas_source_item ON maquinas(source, source_url, item_name)",
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def create_db() -> None:
    with get_conn() as conn:
        conn.execute(SCHEMA)
        for sql in INDEXES:
            conn.execute(sql)
        conn.commit()


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def upsert_machine(record: dict[str, Any]) -> bool:
    create_db()
    with get_conn() as conn:
        existing = conn.execute(
            """
            SELECT id FROM maquinas
            WHERE source = ? AND COALESCE(source_url, '') = COALESCE(?, '') AND item_name = ?
            """,
            (record.get("source"), record.get("source_url"), record.get("item_name")),
        ).fetchone()

        fields = [
            "source", "source_url", "source_document_url", "item_category", "item_name",
            "organ_name", "municipality", "supplier_name", "contract_type", "process_number",
            "ata_number", "purchase_year", "amount_brl", "validity_start", "validity_end",
            "status", "raw_excerpt",
        ]
        data = {field: record.get(field) for field in fields}

        if existing:
            assignments = ", ".join([f"{field} = COALESCE(?, {field})" for field in fields if field != "source"])
            values = [data[field] for field in fields if field != "source"] + [existing["id"]]
            conn.execute(f"UPDATE maquinas SET {assignments} WHERE id = ?", values)
            conn.commit()
            return False

        placeholders = ", ".join(["?"] * len(fields))
        conn.execute(
            f"INSERT INTO maquinas ({', '.join(fields)}) VALUES ({placeholders})",
            [data[field] for field in fields],
        )
        conn.commit()
        return True


def list_machines(term: str | None = None, limit: int = 500) -> list[dict[str, Any]]:
    create_db()
    term_clean = (term or "").strip().lower()
    with get_conn() as conn:
        if term_clean:
            like = f"%{term_clean}%"
            rows = conn.execute(
                """
                SELECT * FROM maquinas
                WHERE lower(COALESCE(item_name,'')) LIKE ?
                   OR lower(COALESCE(item_category,'')) LIKE ?
                   OR lower(COALESCE(organ_name,'')) LIKE ?
                   OR lower(COALESCE(municipality,'')) LIKE ?
                   OR lower(COALESCE(status,'')) LIKE ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (like, like, like, like, like, limit),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM maquinas ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [row_to_dict(row) for row in rows]


def count_machines() -> int:
    create_db()
    with get_conn() as conn:
        row = conn.execute("SELECT COUNT(*) AS total FROM maquinas").fetchone()
        return int(row["total"] if row else 0)
