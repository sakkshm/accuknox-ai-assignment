#!/usr/bin/env python3
"""Import users from a CSV file into SQLite.

Usage:
    python csv_to_sqlite.py
    python csv_to_sqlite.py --csv sample_users.csv --db users.db

The import is idempotent: re-running does not create duplicate rows because
email is UNIQUE and inserts use ON CONFLICT(email) DO NOTHING.
"""

import argparse
import csv
import sqlite3
import sys
from pathlib import Path

DEFAULT_CSV = Path(__file__).with_name("sample_users.csv")
DEFAULT_DB = Path(__file__).with_name("users.db")


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            role TEXT NOT NULL DEFAULT 'user'
        )
        """
    )


def read_users(csv_path: Path) -> list[tuple[str, str, str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    rows: list[tuple[str, str, str]] = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"name", "email"}
        fieldnames = set(reader.fieldnames or [])
        missing = required - fieldnames
        if missing:
            raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing))}")

        for line_no, row in enumerate(reader, start=2):
            name = (row.get("name") or "").strip()
            email = (row.get("email") or "").strip().lower()
            role = (row.get("role") or "user").strip() or "user"
            if not name or not email:
                print(f"Skipping invalid row at line {line_no}: name/email required.", file=sys.stderr)
                continue
            rows.append((name, email, role))

    if not rows:
        raise ValueError("No valid user rows found in CSV.")
    return rows


def upsert_users(conn: sqlite3.Connection, rows: list[tuple[str, str, str]]) -> int:
    before = conn.total_changes
    conn.executemany(
        """
        INSERT INTO users (name, email, role)
        VALUES (?, ?, ?)
        ON CONFLICT(email) DO NOTHING
        """,
        rows,
    )
    return conn.total_changes - before


def fetch_users(conn: sqlite3.Connection) -> list[tuple[int, str, str, str]]:
    cur = conn.execute("SELECT id, name, email, role FROM users ORDER BY id ASC")
    return cur.fetchall()


def display_users(rows: list[tuple[int, str, str, str]]) -> None:
    print(f"\nUsers in database ({len(rows)}):")
    print("-" * 72)
    for user_id, name, email, role in rows:
        print(f"{user_id:>3} | {name:<16} | {email:<30} | {role}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Import a CSV of users into SQLite.")
    parser.add_argument("--csv", default=str(DEFAULT_CSV), help="Path to input CSV file.")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="Path to SQLite database file.")
    args = parser.parse_args(argv)

    csv_path = Path(args.csv)
    db_path = Path(args.db)

    try:
        users = read_users(csv_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    with sqlite3.connect(db_path) as conn:
        init_db(conn)
        changed = upsert_users(conn, users)
        rows = fetch_users(conn)

    print(f"Read {len(users)} valid rows from {csv_path.name}; {changed} row changes written to {db_path.name}.")
    display_users(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
