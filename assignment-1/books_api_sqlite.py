#!/usr/bin/env python3
"""Fetch books from Open Library, store in SQLite, and display them.

Usage:
    python books_api_sqlite.py
"""

import sqlite3
import sys
from pathlib import Path
from typing import Any

import requests

API_URL = "https://openlibrary.org/subjects/computer_science.json?limit=20"
DB_PATH = Path(__file__).with_name("books.db")
TIMEOUT_SECONDS = 10


def fetch_books() -> list[dict[str, Any]]:
    try:
        response = requests.get(API_URL, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise RuntimeError(f"HTTP request failed: {exc}") from exc
    if response.status_code != 200:
        raise RuntimeError(f"Unexpected status code: {response.status_code}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError("Response was not valid JSON.") from exc
    works = payload.get("works")
    if not isinstance(works, list):
        raise RuntimeError("Malformed response: 'works' list is missing.")
    return works


def normalize_books(works: list[dict[str, Any]]) -> list[tuple[str, str, str, int | None]]:
    rows: list[tuple[str, str, str, int | None]] = []
    for item in works:
        if not isinstance(item, dict):
            continue
        work_id = item.get("key")
        title = item.get("title")
        if not isinstance(work_id, str) or not isinstance(title, str) or not title.strip():
            continue
        authors_raw = item.get("authors")
        author_names: list[str] = []
        if isinstance(authors_raw, list):
            for author in authors_raw:
                if isinstance(author, dict):
                    name = author.get("name")
                    if isinstance(name, str) and name.strip():
                        author_names.append(name.strip())
        author = ", ".join(author_names) if author_names else "Unknown"
        year = item.get("first_publish_year")
        publication_year = year if isinstance(year, int) else None
        rows.append((work_id, title.strip(), author, publication_year))
    return rows


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            publication_year INTEGER
        )
        """
    )


def store_books(conn: sqlite3.Connection, rows: list[tuple[str, str, str, int | None]]) -> int:
    before = conn.total_changes
    conn.executemany(
        """
        INSERT INTO books (id, title, author, publication_year)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title = excluded.title,
            author = excluded.author,
            publication_year = excluded.publication_year
        """,
        rows,
    )
    return conn.total_changes - before


def fetch_all_books(conn: sqlite3.Connection) -> list[tuple[Any, ...]]:
    cur = conn.execute(
        """
        SELECT id, title, author, publication_year
        FROM books
        ORDER BY publication_year IS NULL, publication_year DESC, title ASC
        """
    )
    return cur.fetchall()


def display_books(rows: list[tuple[Any, ...]]) -> None:
    if not rows:
        print("No books found.")
        return
    print(f"\nStored books ({len(rows)}):")
    print("-" * 100)
    for book_id, title, author, year in rows:
        year_display = year if year is not None else "N/A"
        print(f"[{year_display}] {title} -- {author} ({book_id})")


def main() -> int:
    try:
        works = fetch_books()
        books = normalize_books(works)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if not books:
        print("Error: no valid book records to store.", file=sys.stderr)
        return 1

    with sqlite3.connect(DB_PATH) as conn:
        init_db(conn)
        changed = store_books(conn, books)
        rows = fetch_all_books(conn)

    print(f"Fetched {len(books)} valid records; {changed} row changes written to {DB_PATH.name}.")
    display_books(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
