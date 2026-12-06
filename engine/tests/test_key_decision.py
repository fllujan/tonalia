"""Deciding the key from stored evidence (personal key calibration, step 3)."""

from __future__ import annotations

import json

import numpy as np

from tests.fixtures.music import SR, drums, progression
from tonalia_engine.analysis.key import default_params, detect_key
from tonalia_engine.analysis.key_decision import (
    ALL_KEYS,
    INDEX,
    KeyEvidence,
    KeyParams,
    Window,
    decide,
    relation,
)
from tonalia_engine.keys import Key


def one_hot(key: Key, peak: float = 0.6) -> np.ndarray:
    p = np.full(24, (1 - peak) / 23)
    p[INDEX[key]] = peak
    return p


def test_detection_decision_is_the_same_from_stored_evidence() -> None:
    a = progression(Key(9, "minor"), 30)
    b = progression(Key(4, "minor"), 20)
    audio = np.concatenate([a, b]) + drums(50, seed=3)
    result = detect_key(audio, SR)
    assert result is not None and result.evidence is not None
    stored = json.loads(json.dumps(result.evidence.to_json()))
    evidence = KeyEvidence.from_json(stored)
    assert evidence is not None
    again = decide(evidence, default_params())
    assert again.key == result.key
    assert again.alternatives == result.alternatives
    assert abs(again.confidence - result.confidence) < 1e-3
    assert (again.secondary is None) == (result.secondary is None)


def test_network_weight_chooses_between_the_two_opinions() -> None:
    am, em = Key(9, "minor"), Key(4, "minor")
    evidence = KeyEvidence(profiles=one_hot(am), cnn=one_hot(em), windows=())
    assert decide(evidence, KeyParams(cnn_weight=0.9)).key == em
    assert decide(evidence, KeyParams(cnn_weight=0.1)).key == am


def test_window_majority_overrides_the_whole_track() -> None:
    am, em = Key(9, "minor"), Key(4, "minor")
    windows = tuple(Window(one_hot(em), one_hot(em), 10.0, 30.0 * i) for i in range(7)) + tuple(
        Window(one_hot(am), one_hot(am), 10.0, 210 + 30.0 * i) for i in range(3)
    )
    evidence = KeyEvidence(profiles=one_hot(am), cnn=one_hot(am), windows=windows)
    strict = decide(evidence, KeyParams(majority=0.8))
    assert strict.key == am and strict.secondary is not None and strict.secondary[0] == em
    loose = decide(evidence, KeyParams(majority=0.6))
    assert loose.key == em and loose.confidence < 0.7  # scaled by the window share


def test_relation_bias_leans_towards_the_runner_up() -> None:
    am, c = Key(9, "minor"), Key(0, "major")  # 8A and its relative 8B
    p = np.full(24, 0.01)
    p[INDEX[am]], p[INDEX[c]] = 0.5, 0.4
    p /= p.sum()
    evidence = KeyEvidence(profiles=p, cnn=None, windows=())
    assert decide(evidence, KeyParams()).key == am
    assert decide(evidence, KeyParams(bias={"relative": 0.5})).key == c
    assert decide(evidence, KeyParams(bias={"fifth": 0.5})).key == am  # not a fifth


def test_relations() -> None:
    am = Key(9, "minor")
    assert relation(am, Key(4, "minor")) == "fifth"  # 9A
    assert relation(am, Key(2, "minor")) == "fifth"  # 7A
    assert relation(am, Key(0, "major")) == "relative"  # 8B
    assert relation(am, Key(9, "major")) == "parallel"
    assert relation(am, Key(11, "minor")) is None  # 10A, two steps
    assert relation(am, am) is None


def test_evidence_and_params_round_trip() -> None:
    evidence = KeyEvidence(
        profiles=one_hot(ALL_KEYS[3]), cnn=None, windows=(Window(one_hot(ALL_KEYS[3]), None, 4, 0),)
    )
    back = KeyEvidence.from_json(json.loads(json.dumps(evidence.to_json())))
    assert back is not None and back.cnn is None and len(back.windows) == 1
    assert KeyEvidence.from_json({"v": 99, "p": []}) is None
    params = KeyParams(cnn_weight=0.65, majority=0.7, bias={"fifth": -0.2, "nonsense": 3})
    again = KeyParams.from_json(params.to_json())
    assert (again.cnn_weight, again.majority, again.bias) == (0.65, 0.7, {"fifth": -0.2})
