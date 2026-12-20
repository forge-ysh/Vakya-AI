import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "vakya.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS calls (
                call_id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                phone_e164 TEXT NOT NULL,
                language TEXT NOT NULL,
                due_amount_inr INTEGER NOT NULL,
                status TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS webhook_events (
                event_id TEXT PRIMARY KEY,
                call_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def save_call(call: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO calls (
                call_id, customer_id, customer_name, phone_e164,
                language, due_amount_inr, status, state
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                call["call_id"],
                call["customer_id"],
                call["customer_name"],
                call["phone_e164"],
                call["language"],
                int(call["due_amount_inr"]),
                call["status"],
                call["state"],
            ),
        )
        conn.commit()


def record_event_if_new(event_id: str, call_id: str, event_type: str, payload_json: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO webhook_events (event_id, call_id, event_type, payload_json)
            VALUES (?, ?, ?, ?)
            """,
            (event_id, call_id, event_type, payload_json),
        )
        conn.commit()
        return cur.rowcount == 1