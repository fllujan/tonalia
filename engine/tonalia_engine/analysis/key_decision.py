"""The key decision, apart from the audio it comes from.

Detection (``key.py``) gathers the *evidence*: the key distribution of the learned
profiles and of the network, for the whole track and for each 30 s window. ``decide``
turns that evidence into a key with a few parameters. Keeping the two apart lets the
personal key calibration try other parameters on the whole library, and apply them,
without decoding any audio again (the way the personal energy model reuses its stored
block descriptors).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np
import numpy.typing as npt

from ..keys import Key, wheel_letter, wheel_number
from .key_cnn import combine

FloatArray = npt.NDArray[np.float64]
ALL_KEYS: tuple[Key, ...] = tuple(Key(r, m) for m in ("major", "minor") for r in range(12))
INDEX = {k: i for i, k in enumerate(ALL_KEYS)}
EVIDENCE_VERSION = 1

Relation = Literal["fifth", "relative", "parallel"]
RELATIONS: tuple[Relation, ...] = ("fifth", "relative", "parallel")


def relation(a: Key, b: Key) -> Relation | None:
    """How two keys DJs confuse are related: a fifth apart (±1 on the wheel, same mode),
    relative (same wheel number) or parallel (same root, other mode)."""
    if a == b:
        return None
    if a.root == b.root:
        return "parallel"
    na, nb = wheel_number(a), wheel_number(b)
    if na == nb:
        return "relative"
    if wheel_letter(a) == wheel_letter(b) and (na - nb) % 12 in (1, 11):
        return "fifth"
    return None


@dataclass(frozen=True)
class KeyParams:
    """What the decision depends on. The defaults are the shipped model's."""

    # Share of the network against the learned profiles (``key_weights.json``).
    cnn_weight: float = 0.8
    # Share of the windows a key must rule to override the whole-track decision.
    majority: float = 0.6
    # Log-odds added to the runner-up when it is a fifth / relative / parallel of the
    # winner (positive: lean towards it; the personal calibration learns them).
    bias: dict[str, float] = field(default_factory=dict)
    secondary_min_share: float = 0.25

    def to_json(self) -> dict[str, Any]:
        return {
            "cnnWeight": self.cnn_weight,
            "majority": self.majority,
            "bias": {k: v for k, v in self.bias.items() if v},
        }

    @classmethod
    def from_json(cls, data: dict[str, Any], base: KeyParams | None = None) -> KeyParams:
        base = base or cls()
        return cls(
            cnn_weight=float(data.get("cnnWeight", base.cnn_weight)),
            majority=float(data.get("majority", base.majority)),
            bias={k: float(v) for k, v in (data.get("bias") or {}).items() if k in RELATIONS},
            secondary_min_share=base.secondary_min_share,
        )


@dataclass(frozen=True)
class Window:
    profiles: FloatArray  # (24,) distribution of the learned profiles
    cnn: FloatArray | None  # (24,) network distribution (softmax of its mean logits)
    weight: float  # tonal frames in the window
    start_sec: float


@dataclass(frozen=True)
class KeyEvidence:
    profiles: FloatArray
    cnn: FloatArray | None
    windows: tuple[Window, ...]

    def to_json(self) -> dict[str, Any]:
        def arr(a: FloatArray | None) -> list[float] | None:
            return None if a is None else [round(float(x), 6) for x in a]

        return {
            "v": EVIDENCE_VERSION,
            "p": arr(self.profiles),
            "c": arr(self.cnn),
            "w": [
                {"p": arr(w.profiles), "c": arr(w.cnn), "n": w.weight, "t": round(w.start_sec, 2)}
                for w in self.windows
            ],
        }

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> KeyEvidence | None:
        """None for evidence of another version (the track needs analysing again)."""
        if data.get("v") != EVIDENCE_VERSION:
            return None

        def arr(a: list[float] | None) -> FloatArray | None:
            return None if a is None else np.asarray(a, dtype=np.float64)

        profiles = arr(data["p"])
        if profiles is None:
            return None
        return cls(
            profiles=profiles,
            cnn=arr(data.get("c")),
            windows=tuple(
                Window(
                    profiles=np.asarray(w["p"], dtype=np.float64),
                    cnn=arr(w.get("c")),
                    weight=float(w["n"]),
                    start_sec=float(w["t"]),
                )
                for w in data.get("w", [])
            ),
        )


@dataclass(frozen=True)
class Decision:
    key: Key
    confidence: float
    alternatives: tuple[Key, ...]
    scores: FloatArray  # (24,) the distribution the decision ranks
    secondary: tuple[Key, float, float] | None  # key, first start (s), share


def _distribution(profiles: FloatArray, cnn: FloatArray | None, params: KeyParams) -> FloatArray:
    return profiles if cnn is None else combine(profiles, cnn, params.cnn_weight)


def _with_bias(p: FloatArray, params: KeyParams) -> FloatArray:
    """Lean the runner-up up or down by its relation to the winner (personal bias)."""
    if not params.bias:
        return p
    order = np.argsort(p)[::-1]
    winner, runner = int(order[0]), int(order[1])
    rel = relation(ALL_KEYS[winner], ALL_KEYS[runner])
    shift = params.bias.get(rel, 0.0) if rel else 0.0
    if not shift:
        return p
    z = np.log(p + 1e-12)
    z[runner] += shift
    z -= z.max()
    e = np.exp(z)
    out: FloatArray = e / e.sum()
    return out


def decide(evidence: KeyEvidence, params: KeyParams) -> Decision:
    scores = _with_bias(_distribution(evidence.profiles, evidence.cnn, params), params)
    winner = int(np.argmax(scores))
    confidence = float(np.max(scores))

    shares = np.zeros(24)
    first: dict[int, float] = {}
    for w in evidence.windows:
        w_winner = int(np.argmax(_with_bias(_distribution(w.profiles, w.cnn, params), params)))
        shares[w_winner] += w.weight
        first.setdefault(w_winner, w.start_sec)
    secondary = None
    if shares.sum() > 0:
        shares /= shares.sum()
        dominant = int(np.argmax(shares))
        if shares[dominant] >= params.majority - 1e-9 and dominant != winner:
            winner = dominant
            confidence *= float(shares[dominant])
        rest = shares.copy()
        rest[winner] = 0.0
        candidate = int(np.argmax(rest))
        if rest[candidate] > params.secondary_min_share:
            secondary = (ALL_KEYS[candidate], first[candidate], float(rest[candidate]))

    order = [int(i) for i in np.argsort(scores)[::-1] if int(i) != winner]
    return Decision(
        key=ALL_KEYS[winner],
        confidence=round(confidence, 4),
        alternatives=tuple(ALL_KEYS[i] for i in order[:2]),
        scores=scores,
        secondary=secondary,
    )
