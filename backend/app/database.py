from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Iterator

from app.config import DATA_DIR, DATABASE_PATH

DEMO_JOBS = [
    {
        "title": "AI Product Engineering Intern",
        "company": "Sample role",
        "description": "Help build reliable AI-powered product features, search experiences, and backend services. This illustrative listing is for the FitCheck demo and is not a live vacancy.",
        "requirements": [
            "Python programming and building backend APIs",
            "SQL data modeling and writing queries",
            "Retrieval, semantic search, or working with embeddings",
            "LLM prompting, structured outputs, and careful evaluation",
            "Ability to explain a shipped project and learn unfamiliar tools",
        ],
        "source_label": "Illustrative demo listing",
    },
    {
        "title": "Backend Software Intern",
        "company": "Sample role",
        "description": "Work on APIs and data systems that support a growing software product. This illustrative listing is for the FitCheck demo and is not a live vacancy.",
        "requirements": [
            "Python or another backend programming language",
            "Designing REST APIs and validating structured data",
            "Relational databases, SQL, and schema design",
            "Debugging, documentation, and reliable software habits",
        ],
        "source_label": "Illustrative demo listing",
    },
    {
        "title": "Search and Recommendations Intern",
        "company": "Sample role",
        "description": "Explore ways to help people find relevant information through search and personalization. This illustrative listing is for the FitCheck demo and is not a live vacancy.",
        "requirements": [
            "Embeddings or other methods for representing text",
            "Information retrieval, ranking, or recommendation systems",
            "Python data processing and API development",
            "Evaluating search quality with examples and measurable metrics",
        ],
        "source_label": "Illustrative demo listing",
    },
]


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    with connect() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                description TEXT NOT NULL,
                requirements_json TEXT NOT NULL,
                source_label TEXT NOT NULL DEFAULT 'User added',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rating TEXT NOT NULL CHECK (rating IN ('helpful', 'not_helpful')),
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        existing = db.execute("SELECT COUNT(*) AS total FROM jobs").fetchone()["total"]
        if existing == 0:
            db.executemany(
                """INSERT INTO jobs
                   (title, company, description, requirements_json, source_label)
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    (
                        job["title"],
                        job["company"],
                        job["description"],
                        json.dumps(job["requirements"]),
                        job["source_label"],
                    )
                    for job in DEMO_JOBS
                ],
            )


def list_jobs() -> list[dict]:
    with connect() as db:
        rows = db.execute(
            "SELECT * FROM jobs ORDER BY id ASC"
        ).fetchall()
    return [job_from_row(row) for row in rows]


def get_job(job_id: int) -> dict | None:
    with connect() as db:
        row = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    return job_from_row(row) if row else None


def add_job(*, title: str, company: str, description: str, requirements: list[str]) -> dict:
    with connect() as db:
        cursor = db.execute(
            """INSERT INTO jobs
               (title, company, description, requirements_json, source_label)
               VALUES (?, ?, ?, ?, 'Added by you')""",
            (title, company or "Company not specified", description, json.dumps(requirements)),
        )
        row = db.execute("SELECT * FROM jobs WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return job_from_row(row)


def save_feedback(rating: str, note: str) -> None:
    with connect() as db:
        db.execute(
            "INSERT INTO feedback (rating, note) VALUES (?, ?)",
            (rating, note[:500]),
        )


def job_from_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "company": row["company"],
        "description": row["description"],
        "requirements": json.loads(row["requirements_json"]),
        "source_label": row["source_label"],
        "created_at": row["created_at"],
    }

