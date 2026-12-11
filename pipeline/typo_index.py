#!/usr/bin/env python3
"""Build a one-edit candidate index for a local SQLite dictionary."""
import sqlite3

SCHEMA = """CREATE TABLE entry_typo_key(
    signature TEXT NOT NULL,
    entry_id INTEGER NOT NULL REFERENCES entry(id) ON DELETE CASCADE,
    PRIMARY KEY (signature, entry_id)
) WITHOUT ROWID"""


def signatures(word: str) -> set[str]:
    """Full normalized key and each distinct key after one deletion."""
    return {word, *(word[:i] + word[i + 1:] for i in range(len(word)))}


def build_typo_index(db: sqlite3.Connection) -> None:
    db.execute(SCHEMA)
    db.executemany(
        "INSERT INTO entry_typo_key(signature, entry_id) VALUES(?, ?)",
        (
            (signature, entry_id)
            for entry_id, word in db.execute("SELECT id, search_key FROM entry")
            if 2 <= len(word) <= 65
            for signature in sorted(signatures(word))
        ),
    )
