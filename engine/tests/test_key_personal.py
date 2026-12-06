"""Personal key calibration: compare with the tags, calibrate, apply and revert."""

from __future__ import annotations

import json

import numpy as np
import pytest

from tests.test_analysis_queue import call, ctx
from tests.test_track_update import call_error
from tonalia_engine import key_personal
from tonalia_engine.analysis.key import default_params
from tonalia_engine.analysis.key_cnn import combine
from tonalia_engine.analysis.key_decision import (
    ALL_KEYS,
    KeyEvidence,
    KeyParams,
    Window,
    decide,
)
from tonalia_engine.keys import Key
from tonalia_engine.server import EngineContext

__all__ = ["ctx"]

HIDDEN = 0.3  # the network share the "other program" behaves like


def synthetic(n: int, seed: int = 4) -> list[tuple[KeyEvidence, Key]]:
    """Evidence where profiles and network often disagree, and a tag key that follows a
    decision with the network at ``HIDDEN`` (the shipped one uses 0.8)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        p = rng.dirichlet(np.full(24, 0.15))
        c = rng.dirichlet(np.full(24, 0.15))
        windows = tuple(Window(p, c, 20.0, 30.0 * i) for i in range(4))
        tag = ALL_KEYS[int(np.argmax(combine(p, c, HIDDEN)))]
        out.append((KeyEvidence(p, c, windows), tag))
    return out


def add_library(context: EngineContext, items: list[tuple[KeyEvidence, Key]]) -> None:
    db = context.db
    params = default_params()
    for i, (evidence, tag) in enumerate(items, 1):
        d = decide(evidence, params)
        db.conn.execute(
            "INSERT INTO tracks (id, path, title, duration, status, display_title, "
            "tag_key_root, tag_key_mode, tag_key_source) "
            "VALUES (?, ?, ?, 360, 'ready', ?, ?, ?, 'comment')",
            (i, f"/música/ñ {i}.mp3", f"Tema {i}", f"Tema {i}", tag.root, tag.mode),
        )
        db.conn.execute(
            "INSERT INTO analysis (track_id, key_root, key_mode, key_confidence, "
            "key_alternatives, key_evidence) VALUES (?, ?, ?, ?, ?, ?)",
            (
                i,
                d.key.root,
                d.key.mode,
                d.confidence,
                json.dumps([{"root": k.root, "mode": k.mode} for k in d.alternatives]),
                json.dumps(evidence.to_json()),
            ),
        )


def keys(context: EngineContext) -> dict[int, tuple[int, str]]:
    rows = context.db.conn.execute("SELECT track_id, key_root, key_mode FROM analysis")
    return {tid: (root, mode) for tid, root, mode in rows}


def test_batch_decision_matches_decide() -> None:
    items = synthetic(300, seed=9)
    batch = key_personal.Batch.of([e for e, _ in items], [t for _, t in items])
    rng = np.random.default_rng(1)
    for params in (
        KeyParams(),
        KeyParams(cnn_weight=0.3, majority=0.5),
        KeyParams(cnn_weight=0.6, bias={"relative": 0.8, "fifth": -0.5}),
        KeyParams(cnn_weight=float(rng.uniform()), bias={"parallel": 1.2}),
    ):
        won = batch.winners(params)
        assert [ALL_KEYS[i] for i in won] == [decide(e, params).key for e, _ in items]


def test_window_majority_in_the_batch() -> None:
    am, em = Key(9, "minor"), Key(4, "minor")
    p = np.full(24, 0.01)
    p[0] = 0.77
    q = np.full(24, 0.01)
    q[4 + 12] = 0.77
    windows = tuple(Window(q, q, 10.0, 30.0 * i) for i in range(7)) + tuple(
        Window(p, p, 10.0, 210.0 + 30 * i) for i in range(3)
    )
    evidence = KeyEvidence(p, p, windows)
    batch = key_personal.Batch.of([evidence], [am])
    for majority in (0.6, 0.8):
        params = KeyParams(majority=majority)
        assert ALL_KEYS[batch.winners(params)[0]] == decide(evidence, params).key
    assert decide(evidence, KeyParams(majority=0.6)).key == em


def test_calibration_recovers_the_tags_decision() -> None:
    items = synthetic(200)
    cal = key_personal.calibrate([e for e, _ in items], [t for _, t in items], default_params())
    assert cal.improves
    assert cal.after.exact > cal.before.exact + 0.1  # cross-validated
    assert abs(cal.params.cnn_weight - HIDDEN) <= 0.15
    assert sum(cal.after.confusions.values()) == 200


def test_compare_counts_agreement_and_candidates(ctx: EngineContext) -> None:
    add_library(ctx, synthetic(60))
    # One key edited by hand and one track analysed before the evidence was kept.
    ctx.db.conn.execute("UPDATE analysis SET edited_fields = '[\"key\"]' WHERE track_id = 1")
    ctx.db.conn.execute("UPDATE analysis SET key_evidence = NULL WHERE track_id = 2")
    out = call(ctx, "keyPersonal.compare")
    assert out["withTagKey"] == 60
    assert out["protected"] == 1 and out["needsReanalysis"] == 1
    agreement = out["agreement"]
    assert agreement["tracks"] == 58
    assert sum(agreement["confusions"].values()) == 58
    assert 0 <= agreement["exact"] <= agreement["mirex"] <= 1
    assert out["inCandidates"] >= agreement["confusions"]["correct"]
    assert out["status"] == {
        "references": 58,
        "needed": 50,
        "model": "default",
        "calibration": None,
    }


def test_calibration_needs_50_references(ctx: EngineContext) -> None:
    add_library(ctx, synthetic(49))
    error = call_error(ctx, "keyPersonal.calibrate", {})
    assert error["data"]["reason"] == "not_enough_references"
    assert error["data"]["params"] == {"count": "49", "needed": "50"}


def test_calibrate_preview_apply_and_revert(ctx: EngineContext) -> None:
    add_library(ctx, synthetic(150))
    ctx.db.conn.execute(
        "UPDATE analysis SET key_root = 7, key_mode = 'major', imported_fields = '[\"key\"]' "
        "WHERE track_id = 150"
    )
    before = keys(ctx)

    preview = call(ctx, "keyPersonal.calibrate", {"apply": False})
    assert preview["tracks"] == 149 and preview["improves"]
    assert not preview["applied"] and preview["updated"] == 0
    assert preview["after"]["exact"] > preview["before"]["exact"]
    assert keys(ctx) == before

    applied = call(ctx, "keyPersonal.calibrate", {"apply": True})
    assert applied["applied"] and applied["updated"] == 149
    assert applied["status"]["model"] == "personal"
    assert applied["status"]["calibration"]["tracks"] == 149
    after = keys(ctx)
    assert after[150] == (7, "major")  # imported: untouched
    assert after != before
    assert key_personal.compare(ctx.db).agreement.exact > preview["before"]["exact"]
    settings, _ = ctx.analysis._settings(ctx.db)
    assert settings.key_params == key_personal.personal_params(ctx.db)

    reverted = call(ctx, "keyPersonal.revert")
    assert reverted["updated"] == 149 and reverted["status"]["model"] == "default"
    assert reverted["status"]["calibration"]["tracks"] == 149  # kept to apply again
    assert keys(ctx) == before


def test_a_calibration_that_does_not_improve_is_not_applied(ctx: EngineContext) -> None:
    # Tags that follow the shipped decision exactly: nothing to gain.
    items = [(e, decide(e, default_params()).key) for e, _ in synthetic(60)]
    add_library(ctx, items)
    out = call(ctx, "keyPersonal.calibrate", {"apply": True})
    assert not out["improves"] and not out["applied"]
    assert out["status"]["model"] == "default"


@pytest.mark.parametrize("stored", [{"params": "nope"}, None, "x"])
def test_bad_stored_settings_fall_back_to_default(ctx: EngineContext, stored: object) -> None:
    ctx.db.set_setting(key_personal.MODEL_SETTING, "personal")
    ctx.db.set_setting(key_personal.PARAMS_SETTING, stored)
    assert key_personal.personal_params(ctx.db) is None
    assert key_personal.active_params(ctx.db) == default_params()
