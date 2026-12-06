"""Personal key: the keys in the user's own tags calibrate the key decision.

Mirrors the personal energy model (``energy_personal``), on the user's machine only:

- ``compare`` scores the analysed keys against the keys the files' tags carry (read by
  ``tag_keys``; values Tonalia wrote itself never count): exact agreement, MIREX, the
  usual confusions and how often the tag key is among Tonalia's three candidates.
- ``calibrate`` fits the few parameters of the decision (``key_decision.KeyParams``: the
  network's share, the window majority and a bias per relation) to those references by
  coordinate search, and reports the agreement before and after with 5-fold
  cross-validation, so a few hundred tracks cannot overfit it. With ``apply`` the
  parameters become the active model and the library is decided again from the stored
  evidence, without decoding any audio. ``revert`` goes back to the shipped decision.

Keys edited by hand or imported from another DJ program never change.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import numpy as np
import numpy.typing as npt

from .analysis.key import default_params
from .analysis.key_decision import (
    ALL_KEYS,
    INDEX,
    RELATIONS,
    KeyEvidence,
    KeyParams,
    decide,
    relation,
)
from .db import Database
from .errors import TonaliaError
from .key_scoring import MIREX_WEIGHTS, mirex_category
from .keys import Key

MIN_REFERENCES = 50
FOLDS = 5
MODEL_SETTING = "key_model"  # "default" | "personal"
PARAMS_SETTING = "key_personal"  # the calibrated KeyParams and its report

CNN_GRID = tuple(round(x, 2) for x in np.arange(0.0, 1.0001, 0.05))
MAJORITY_GRID = (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 1.01)  # 1.01: windows never override
BIAS_GRID = tuple(round(x, 2) for x in np.arange(-1.5, 1.5001, 0.25))
CATEGORIES = ("correct", "fifth", "relative", "parallel", "other")

FloatArray = npt.NDArray[np.float64]
IntArray = npt.NDArray[np.int64]


class NotEnoughReferencesError(TonaliaError):
    def __init__(self, count: int) -> None:
        super().__init__(
            f"{count} tracks with a key in their tags, {MIN_REFERENCES} needed to calibrate",
            reason="not_enough_references",
            count=count,
            needed=MIN_REFERENCES,
        )


# ---- the active model ----


def personal_params(db: Database) -> dict[str, Any] | None:
    """The calibration new analyses use, or None while the shipped decision is active."""
    if db.get_setting(MODEL_SETTING, "default") != "personal":
        return None
    stored = db.get_setting(PARAMS_SETTING)
    params = stored.get("params") if isinstance(stored, dict) else None
    return params if isinstance(params, dict) else None


def active_params(db: Database) -> KeyParams:
    personal = personal_params(db)
    base = default_params()
    return KeyParams.from_json(personal, base) if personal else base


# ---- references ----


@dataclass(frozen=True)
class Reference:
    track_id: int
    tag_key: Key
    analysed: Key | None
    alternatives: tuple[Key, ...]
    evidence: KeyEvidence


def _protected(edited_json: str | None, imported_json: str | None) -> bool:
    return "key" in json.loads(edited_json or "[]") or "key" in json.loads(imported_json or "[]")


def references(db: Database) -> list[Reference]:
    """Tracks whose tags carry a key and whose analysis kept its evidence, leaving out
    keys the user edited or imported (the analysis did not decide those)."""
    rows = db.conn.execute(
        "SELECT t.id, t.tag_key_root, t.tag_key_mode, a.key_root, a.key_mode, "
        "a.key_alternatives, a.key_evidence, a.edited_fields, a.imported_fields "
        "FROM tracks t JOIN analysis a ON a.track_id = t.id "
        "WHERE t.tag_key_root IS NOT NULL AND t.tag_key_mode IS NOT NULL "
        "AND a.key_evidence IS NOT NULL ORDER BY t.id"
    ).fetchall()
    out = []
    for tid, t_root, t_mode, root, mode, alts, ev, edited, imported in rows:
        if _protected(edited, imported):
            continue
        evidence = KeyEvidence.from_json(json.loads(ev))
        if evidence is None:
            continue
        out.append(
            Reference(
                track_id=int(tid),
                tag_key=Key(int(t_root), t_mode),
                analysed=None if root is None else Key(int(root), mode),
                alternatives=tuple(
                    Key(int(k["root"]), k["mode"]) for k in json.loads(alts or "[]")
                ),
                evidence=evidence,
            )
        )
    return out


# ---- comparison ----


@dataclass(frozen=True)
class Agreement:
    tracks: int
    exact: float  # share of tracks where the key matches the tags
    mirex: float  # MIREX weighted score (fifth 0.5, relative 0.3, parallel 0.2)
    confusions: dict[str, int]  # correct / fifth / relative / parallel / other

    def to_json(self) -> dict[str, Any]:
        return {
            "tracks": self.tracks,
            "exact": round(self.exact, 4),
            "mirex": round(self.mirex, 4),
            "confusions": self.confusions,
        }


def agreement(estimates: list[Key | None], tags: list[Key]) -> Agreement:
    cats = [mirex_category(e, t) for e, t in zip(estimates, tags, strict=True)]
    counts = Counter("other" if c == "none" else c for c in cats)
    n = len(tags)
    return Agreement(
        tracks=n,
        exact=counts["correct"] / n if n else 0.0,
        mirex=sum(MIREX_WEIGHTS[c] for c in cats) / n if n else 0.0,
        confusions={c: counts[c] for c in CATEGORIES},
    )


@dataclass(frozen=True)
class Comparison:
    with_tag_key: int  # tracks whose tags carry a key
    needs_reanalysis: int  # of those, analysed before the evidence was kept
    protected: int  # of those, keys edited by hand or imported (left out)
    agreement: Agreement  # analysed key against the tags, over the references
    in_candidates: int  # references whose tag key is the key or one of its alternatives


def compare(db: Database) -> Comparison:
    refs = references(db)
    with_tag, old, protected = db.conn.execute(
        "SELECT COUNT(*), "
        "SUM(CASE WHEN a.track_id IS NOT NULL AND a.key_root IS NOT NULL "
        "AND a.key_evidence IS NULL THEN 1 ELSE 0 END), "
        "SUM(CASE WHEN a.edited_fields LIKE '%\"key\"%' OR a.imported_fields LIKE '%\"key\"%' "
        "THEN 1 ELSE 0 END) "
        "FROM tracks t LEFT JOIN analysis a ON a.track_id = t.id "
        "WHERE t.tag_key_root IS NOT NULL AND t.tag_key_mode IS NOT NULL"
    ).fetchone()
    return Comparison(
        with_tag_key=int(with_tag or 0),
        needs_reanalysis=int(old or 0),
        protected=int(protected or 0),
        agreement=agreement([r.analysed for r in refs], [r.tag_key for r in refs]),
        in_candidates=sum(
            1 for r in refs if r.tag_key == r.analysed or r.tag_key in r.alternatives
        ),
    )


# ---- fast decision over many tracks ----

_REL_INDEX = {name: i for i, name in enumerate(RELATIONS)}
# Relation of (winner, runner-up) as an index into RELATIONS, or -1.
_RELATION = np.array(
    [[_REL_INDEX[r] if (r := relation(a, b)) else -1 for b in ALL_KEYS] for a in ALL_KEYS],
    dtype=np.int64,
)
# MIREX credit of an estimate (column) against a reference (row).
_CREDIT = np.array([[MIREX_WEIGHTS[mirex_category(e, ref)] for e in ALL_KEYS] for ref in ALL_KEYS])
_EPS = 1e-6


@dataclass
class Batch:
    """The evidence of many tracks stacked for a vectorized decision: the same winner as
    ``key_decision.decide`` (tested), thousands of times faster for the search."""

    log_p: FloatArray  # (N, 24) log of the profile distribution
    log_c: FloatArray  # (N, 24) log of the network distribution (= log_p without one)
    w_log_p: FloatArray  # (N, W, 24), windows padded
    w_log_c: FloatArray
    w_weight: FloatArray  # (N, W), 0 for padding
    tags: IntArray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))

    @classmethod
    def of(cls, evidence: list[KeyEvidence], tags: list[Key]) -> Batch:
        n = len(evidence)
        width = max((len(e.windows) for e in evidence), default=0) or 1
        log_p = np.zeros((n, 24))
        log_c = np.zeros((n, 24))
        w_log_p = np.zeros((n, width, 24))
        w_log_c = np.zeros((n, width, 24))
        w_weight = np.zeros((n, width))
        for i, e in enumerate(evidence):
            log_p[i] = np.log(e.profiles + _EPS)
            log_c[i] = np.log((e.cnn if e.cnn is not None else e.profiles) + _EPS)
            for j, w in enumerate(e.windows):
                w_log_p[i, j] = np.log(w.profiles + _EPS)
                w_log_c[i, j] = np.log((w.cnn if w.cnn is not None else w.profiles) + _EPS)
                w_weight[i, j] = w.weight
        return cls(log_p, log_c, w_log_p, w_log_c, w_weight, np.array([INDEX[t] for t in tags]))

    def subset(self, rows: IntArray) -> Batch:
        return Batch(
            self.log_p[rows],
            self.log_c[rows],
            self.w_log_p[rows],
            self.w_log_c[rows],
            self.w_weight[rows],
            self.tags[rows],
        )

    def winners(self, params: KeyParams) -> IntArray:
        whole = _biased_winner(self.log_p, self.log_c, params)
        if not self.w_weight.any():
            return whole
        per_window = _biased_winner(self.w_log_p, self.w_log_c, params)  # (N, W)
        shares = np.zeros((len(whole), 24))
        rows = np.repeat(np.arange(len(whole)), per_window.shape[1])
        np.add.at(shares, (rows, per_window.ravel()), self.w_weight.ravel())
        total = shares.sum(axis=1)
        dominant = shares.argmax(axis=1)
        share = np.divide(
            shares[np.arange(len(whole)), dominant],
            total,
            out=np.zeros_like(total),
            where=total > 0,
        )
        override = (total > 0) & (share >= params.majority - 1e-9)
        return np.where(override, dominant, whole)

    def score(self, params: KeyParams) -> tuple[float, float]:
        """(MIREX, exact) of the decision under ``params`` against the tags."""
        won = self.winners(params)
        return float(_CREDIT[self.tags, won].mean()), float((won == self.tags).mean())


def _biased_winner(log_p: FloatArray, log_c: FloatArray, params: KeyParams) -> IntArray:
    w = params.cnn_weight
    z = (1.0 - w) * log_p + w * log_c  # combine() before its softmax: same argmax
    if not params.bias:
        return z.argmax(axis=-1)  # type: ignore[no-any-return]
    z = z - z.max(axis=-1, keepdims=True)
    log_q = z - np.log(np.exp(z).sum(axis=-1, keepdims=True))  # log of the distribution
    order = np.argsort(-z, axis=-1, kind="stable")
    first, second = order[..., 0], order[..., 1]
    rel = _RELATION[first, second]
    shifts = np.array([params.bias.get(r, 0.0) for r in RELATIONS] + [0.0])
    gap = (
        np.take_along_axis(log_q, first[..., None], -1)[..., 0]
        - np.take_along_axis(log_q, second[..., None], -1)[..., 0]
    )
    # The runner-up wins when its shift closes the gap (log(p + 1e-12) in decide()).
    flips = shifts[rel] > gap
    return np.where(flips, second, first)


# ---- calibration ----


def fit(batch: Batch, start: KeyParams) -> KeyParams:
    """Coordinate search over the network's share, the window majority and the three
    relation biases, two passes, maximizing MIREX (exact agreement breaks ties)."""
    best = start
    best_score = batch.score(best)

    def consider(candidate: KeyParams) -> None:
        nonlocal best, best_score
        s = batch.score(candidate)
        if s > best_score:
            best, best_score = candidate, s

    for _ in range(2):
        for w in CNN_GRID:
            consider(_replace(best, cnn_weight=w))
        for m in MAJORITY_GRID:
            consider(_replace(best, majority=m))
        for rel in RELATIONS:
            for b in BIAS_GRID:
                consider(_replace(best, bias={**best.bias, rel: b}))
    return _replace(best, bias={k: v for k, v in best.bias.items() if v})


def _replace(p: KeyParams, **changes: Any) -> KeyParams:
    return KeyParams(
        cnn_weight=changes.get("cnn_weight", p.cnn_weight),
        majority=changes.get("majority", p.majority),
        bias=changes.get("bias", p.bias),
        secondary_min_share=p.secondary_min_share,
    )


@dataclass(frozen=True)
class Calibration:
    tracks: int
    before: Agreement  # the shipped decision
    after: Agreement  # the calibrated one, out of fold (5-fold cross-validation)
    params: KeyParams  # fitted on every reference

    @property
    def improves(self) -> bool:
        return (self.after.mirex, self.after.exact) > (self.before.mirex, self.before.exact)


def calibrate(evidence: list[KeyEvidence], tags: list[Key], base: KeyParams) -> Calibration:
    batch = Batch.of(evidence, tags)
    n = len(tags)
    # Folds by position (references come ordered by track id): deterministic.
    fold = np.arange(n) % FOLDS
    predicted = np.zeros(n, dtype=np.int64)
    for f in range(FOLDS):
        test = np.flatnonzero(fold == f)
        train = np.flatnonzero(fold != f)
        params = fit(batch.subset(train), base)
        predicted[test] = batch.subset(test).winners(params)
    before = batch.winners(base)
    return Calibration(
        tracks=n,
        before=agreement([ALL_KEYS[i] for i in before], tags),
        after=agreement([ALL_KEYS[i] for i in predicted], tags),
        params=fit(batch, base),
    )


@dataclass(frozen=True)
class CalibrationOutcome:
    calibration: Calibration
    applied: bool
    updated: int  # tracks whose key was decided again


def calibrate_library(db: Database, apply: bool) -> CalibrationOutcome:
    """Fit the decision to the keys in the user's tags; with ``apply`` (and only if it
    improves the cross-validated agreement), make it the active one."""
    refs = references(db)
    if len(refs) < MIN_REFERENCES:
        raise NotEnoughReferencesError(len(refs))
    cal = calibrate([r.evidence for r in refs], [r.tag_key for r in refs], default_params())
    updated = 0
    applied = apply and cal.improves
    if applied:
        report = {
            "tracks": cal.tracks,
            "before": cal.before.to_json(),
            "after": cal.after.to_json(),
            "calibratedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        db.set_setting(PARAMS_SETTING, {"params": cal.params.to_json(), "report": report})
        db.set_setting(MODEL_SETTING, "personal")
        updated = recompute(db, active_params(db))
    return CalibrationOutcome(cal, applied, updated)


def revert(db: Database) -> int:
    """Back to the shipped decision; the calibration is kept. Returns the tracks decided
    again."""
    db.set_setting(MODEL_SETTING, "default")
    return recompute(db, default_params())


def recompute(db: Database, params: KeyParams) -> int:
    """Key, confidence, alternatives and secondary key of every track with stored
    evidence, under ``params``; keys edited by hand or imported stay."""
    rows = db.conn.execute(
        "SELECT track_id, key_evidence, edited_fields, imported_fields FROM analysis "
        "WHERE key_evidence IS NOT NULL"
    ).fetchall()
    updates = []
    for track_id, ev, edited, imported in rows:
        if _protected(edited, imported):
            continue
        evidence = KeyEvidence.from_json(json.loads(ev))
        if evidence is None:
            continue
        d = decide(evidence, params)
        sec = d.secondary
        updates.append(
            (
                d.key.root,
                d.key.mode,
                d.confidence,
                json.dumps([{"root": k.root, "mode": k.mode} for k in d.alternatives]),
                sec[0].root if sec else None,
                sec[0].mode if sec else None,
                round(sec[1], 2) if sec else None,
                track_id,
            )
        )
    db.conn.execute("BEGIN")
    try:
        db.conn.executemany(
            "UPDATE analysis SET key_root = ?, key_mode = ?, key_confidence = ?, "
            "key_alternatives = ?, key_secondary_root = ?, key_secondary_mode = ?, "
            "key_secondary_start = ? WHERE track_id = ?",
            updates,
        )
        db.conn.execute("COMMIT")
    except BaseException:
        db.conn.execute("ROLLBACK")
        raise
    return len(updates)


# ---- status ----


@dataclass(frozen=True)
class Status:
    references: int
    needed: int
    model: str  # "default" | "personal"
    calibration: dict[str, Any] | None  # tracks, before, after, calibratedAt


def status(db: Database) -> Status:
    stored = db.get_setting(PARAMS_SETTING)
    report = stored.get("report") if isinstance(stored, dict) else None
    return Status(
        references=len(references(db)),
        needed=MIN_REFERENCES,
        model="personal" if personal_params(db) is not None else "default",
        calibration=report if isinstance(report, dict) else None,
    )
