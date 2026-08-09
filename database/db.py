import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "papers.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS papers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                extracted_text TEXT,
                short_summary TEXT,
                medium_summary TEXT,
                detailed_summary TEXT,
                keywords TEXT,
                main_topics TEXT,
                conclusions TEXT,
                recommendations TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        _ensure_column(conn, "papers", "recommendations", "TEXT")
        conn.commit()


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, col_type: str) -> None:
    """Add a column to an existing table when upgrading older databases."""
    columns = {
        row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
    }
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def save_paper(
    filename: str,
    file_path: str,
    extracted_text: str,
    short_summary: str = "",
    medium_summary: str = "",
    detailed_summary: str = "",
    keywords: str = "",
    main_topics: str = "",
    conclusions: str = "",
) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO papers (
                filename, file_path, extracted_text,
                short_summary, medium_summary, detailed_summary,
                keywords, main_topics, conclusions, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                filename,
                file_path,
                extracted_text,
                short_summary,
                medium_summary,
                detailed_summary,
                keywords,
                main_topics,
                conclusions,
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        return cursor.lastrowid


def update_paper(paper_id: int, **fields) -> None:
    if not fields:
        return
    columns = ", ".join(f"{key} = ?" for key in fields)
    values = list(fields.values()) + [paper_id]
    with get_connection() as conn:
        conn.execute(f"UPDATE papers SET {columns} WHERE id = ?", values)
        conn.commit()


def get_paper(paper_id: int) -> sqlite3.Row | None:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone()
        return row


def get_all_papers() -> list[sqlite3.Row]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM papers ORDER BY created_at DESC"
        ).fetchall()
        return rows


def delete_paper(paper_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM papers WHERE id = ?", (paper_id,))
        conn.commit()
