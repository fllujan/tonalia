"""The key the user's files already carry in their tags.

Other programs leave the key they found in the key tag (TKEY, ``initialkey``) or at the
start of the comment ("7A - Energy 6"). Tonalia keeps it apart from its own analysis: it
is the reference the personal key calibration learns from, and what the app suggests when
the analysis is unsure. Values Tonalia wrote itself are its own estimate, not a reference,
and are left out.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .db import Database
from .keys import Key, parse_key
from .tags.writer import TagWriteError, read_fields

TagKeySource = Literal["key_tag", "comment"]

# Fields read, in order of trust: a dedicated key tag, then a key leading a text field.
_FIELDS: tuple[tuple[str, TagKeySource], ...] = (
    ("key", "key_tag"),
    ("comment", "comment"),
    ("grouping", "comment"),
)

# A key at the very start of a text: "7A", "08A", "1d", "Am", "F#m", "E♭m", "C major"...
# followed by the end or a separator, so "Amazing remix" or "Deep" are not keys.
_LEADING = re.compile(
    r"^\s*("
    r"0?\d{1,2}\s*[ABabmdMD]"
    r"|[A-G]\s*[#♯b♭]?\s*(?:minor|major|min|maj|moll|dur|m|M)?"
    r")(?=$|[\s\-\u2013\u2014·/|,;:(\[])"
)


def key_from_text(text: str | None) -> Key | None:
    """The key leading ``text``, in any notation Tonalia reads, or None."""
    if not text:
        return None
    match = _LEADING.match(text)
    return parse_key(match.group(1)) if match else None


def from_fields(
    values: Mapping[str, str | None], ours: frozenset[tuple[str, str]] = frozenset()
) -> tuple[Key, TagKeySource, str] | None:
    """The tag key among a file's ``values`` by field, skipping ``(field, text)`` pairs that
    Tonalia wrote. A key tag must be a key as a whole; text fields may lead with one."""
    for field, source in _FIELDS:
        text = (values.get(field) or "").strip()
        if not text or (field, text) in ours:
            continue
        key = parse_key(text) if field == "key" else key_from_text(text)
        if key is not None:
            return key, source, text
    return None


def written_by_tonalia(conn: sqlite3.Connection, track_id: int) -> frozenset[tuple[str, str]]:
    """``(field, text)`` pairs Tonalia wrote into this track's file (batches not undone)."""
    out: set[tuple[str, str]] = set()
    for (changes,) in conn.execute(
        "SELECT b.changes FROM tag_backups b JOIN tag_batches t ON t.id = b.batch_id "
        "WHERE b.track_id = ? AND t.undone_at IS NULL AND b.changes IS NOT NULL",
        (track_id,),
    ):
        for change in json.loads(changes):
            if change.get("after"):
                out.add((str(change["field"]), str(change["after"]).strip()))
    return frozenset(out)


def columns(found: tuple[Key, TagKeySource, str] | None) -> dict[str, object]:
    """The ``tracks`` columns that store a tag key (all NULL without one)."""
    if found is None:
        return {"tag_key_root": None, "tag_key_mode": None, "tag_key_source": None}
    key, source, _ = found
    return {"tag_key_root": key.root, "tag_key_mode": key.mode, "tag_key_source": source}


@dataclass(frozen=True)
class ReadResult:
    scanned: int
    found: int
    written_by_tonalia: int
    unreadable: int


def read_tags(db: Database) -> ReadResult:
    """Read the key in every file's tags again (only tags: no audio is decoded)."""
    scanned = found = ours_count = unreadable = 0
    rows = db.conn.execute("SELECT id, path FROM tracks ORDER BY id").fetchall()
    updates: list[dict[str, object]] = []
    for track_id, path in rows:
        scanned += 1
        try:
            values = read_fields(Path(path), tuple(f for f, _ in _FIELDS))
        except (TagWriteError, OSError, ValueError):
            unreadable += 1
            continue
        ours = written_by_tonalia(db.conn, track_id)
        hit = from_fields(values, ours)
        if hit is None and from_fields(values) is not None:
            ours_count += 1
        found += hit is not None
        updates.append({**columns(hit), "id": track_id})
    db.conn.execute("BEGIN")
    try:
        db.conn.executemany(
            "UPDATE tracks SET tag_key_root = :tag_key_root, tag_key_mode = :tag_key_mode, "
            "tag_key_source = :tag_key_source WHERE id = :id",
            updates,
        )
        db.conn.execute("COMMIT")
    except BaseException:
        db.conn.execute("ROLLBACK")
        raise
    return ReadResult(scanned, found, ours_count, unreadable)
