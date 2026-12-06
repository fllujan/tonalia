"""The key the user's files already carry in their tags (the reference for the personal
key calibration and the suggestion shown when the analysis is unsure)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.fixtures.generate import make_all
from tests.test_analysis_queue import call, ctx, import_folder
from tonalia_engine import tag_keys
from tonalia_engine.keys import Key
from tonalia_engine.server import EngineContext
from tonalia_engine.tags.writer import plan_fields, write_tags

__all__ = ["ctx"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("7A - Energy 6", Key(2, "minor")),
        ("12B - Energy 10", Key(4, "major")),
        ("08A", Key(9, "minor")),
        ("1d", Key(0, "major")),  # Open Key 1d = 8B
        ("Am", Key(9, "minor")),
        ("F#m - 128 BPM", Key(6, "minor")),
        ("E♭m", Key(3, "minor")),
        ("Bbm/Gb", Key(10, "minor")),
        ("C major", Key(0, "major")),
        ("Dm · cálido", Key(2, "minor")),
    ],
)
def test_finds_a_leading_key(text: str, expected: Key) -> None:
    assert tag_keys.key_from_text(text) == expected


@pytest.mark.parametrize(
    "text",
    ["", "Energy 7", "8 - Great track", "Free download", "13A", "Amazing remix", "Bonus", "Deep"],
)
def test_ignores_text_without_a_key(text: str) -> None:
    assert tag_keys.key_from_text(text) is None


def test_key_tag_wins_over_the_comment() -> None:
    assert tag_keys.from_fields({"key": "Am", "comment": "7A - Energy 6"}) == (
        Key(9, "minor"),
        "key_tag",
        "Am",
    )
    assert tag_keys.from_fields({"key": None, "comment": "7A - Energy 6"}) == (
        Key(2, "minor"),
        "comment",
        "7A - Energy 6",
    )
    assert tag_keys.from_fields({"key": "", "comment": "Promo"}) is None


def test_import_and_refresh_keep_the_users_key_but_not_tonalias(
    ctx: EngineContext, tmp_path: Path
) -> None:
    folder = tmp_path / "Con tonalidad ñ"
    files = make_all(folder, stem="tema 🎧")
    (folder / "tema 🎧.source.wav").unlink()
    write_tags(files["mp3"], plan_fields(files["mp3"], {"comment": "4A - Energy 7"}))
    write_tags(files["flac"], plan_fields(files["flac"], {"key": "Em"}))
    import_folder(ctx, folder)
    ids = {row[1]: row[0] for row in ctx.db.conn.execute("SELECT id, path FROM tracks").fetchall()}
    mp3, flac, m4a = ids[str(files["mp3"])], ids[str(files["flac"])], ids[str(files["m4a"])]

    def stored(track_id: int) -> tuple[object, ...]:
        return tuple(
            ctx.db.conn.execute(
                "SELECT tag_key_root, tag_key_mode, tag_key_source FROM tracks WHERE id = ?",
                (track_id,),
            ).fetchone()
        )

    assert stored(mp3) == (5, "minor", "comment")
    assert stored(flac) == (4, "minor", "key_tag")
    assert stored(m4a) == (None, None, None)

    # Tonalia wrote this key itself: its own estimate is no reference.
    write_tags(files["m4a"], plan_fields(files["m4a"], {"key": "8A"}))
    ctx.db.conn.execute("INSERT INTO tag_batches (id, options, written) VALUES ('b1', '{}', 1)")
    ctx.db.conn.execute(
        "INSERT INTO tag_backups (batch_id, track_id, path, original_tags, changes) "
        "VALUES ('b1', ?, ?, x'00', ?)",
        (m4a, str(files["m4a"]), json.dumps([{"field": "key", "before": None, "after": "8A"}])),
    )
    # The user retags the FLAC in another program.
    write_tags(files["flac"], plan_fields(files["flac"], {"key": "9A"}))

    result = call(ctx, "keyPersonal.readTags")
    assert result == {"scanned": len(files), "found": 2, "writtenByTonalia": 1, "unreadable": 0}
    assert stored(m4a) == (None, None, None)
    assert stored(flac) == (4, "minor", "key_tag")  # 9A = Em
    assert stored(mp3) == (5, "minor", "comment")


def test_track_summary_carries_the_tag_key(ctx: EngineContext, tmp_path: Path) -> None:
    folder = tmp_path / "uno"
    files = make_all(folder, stem="t")
    (folder / "t.source.wav").unlink()
    write_tags(files["mp3"], plan_fields(files["mp3"], {"comment": "9A - Energy 7"}))
    import_folder(ctx, folder)
    page = call(ctx, "library.list", {"sort": "title"})
    by_path = {item["path"]: item for item in page["items"]}
    assert by_path[str(files["mp3"])]["tagKey"] == {"root": 4, "mode": "minor"}
    assert by_path[str(files["flac"])]["tagKey"] is None
