"""MIREX key scoring: how close an estimated key is to a reference (SPEC 2.2)."""

from __future__ import annotations

from .keys import Key, compatibility

MIREX_FIFTH = 0.5
MIREX_RELATIVE = 0.3
MIREX_PARALLEL = 0.2

MIREX_WEIGHTS = {
    "correct": 1.0,
    "fifth": MIREX_FIFTH,
    "relative": MIREX_RELATIVE,
    "parallel": MIREX_PARALLEL,
    "other": 0.0,
    "none": 0.0,
}


def mirex_category(estimate: Key | None, reference: Key) -> str:
    if estimate is None:
        return "none"
    if estimate == reference:
        return "correct"
    relation = compatibility(reference, estimate).relation
    if relation == "adjacent":  # a fifth up or down, same mode
        return "fifth"
    if relation == "relative":
        return "relative"
    if estimate.root == reference.root:
        return "parallel"
    return "other"
