"""
Tests for backend/predictor.py: model bundle loading (plumbing only — the
model here is fitted to random labels and says nothing about accuracy),
smoothing, word gating, and the sliding-window pipeline.

No accuracy claims: this file tests that the machinery behaves.
"""

import json
import pickle

import numpy as np
import pytest

from backend import features as F
from backend.predictor import (
    MajoritySmoother,
    ModelBundle,
    ModelBundleError,
    SlidingWindowPredictor,
    WordGate,
)
from tests.test_features import make_frame, make_hand

LABELS = ["AAA", "BBB", "CCC"]


# ── ModelBundle (sklearn) ─────────────────────────────────────────────────────
def make_bundle_dir(path):
    """A structurally valid bundle with a tiny RF fitted on random data.
    Plain helper (not a fixture) so other test modules can build one too."""
    from sklearn.ensemble import RandomForestClassifier

    rng = np.random.default_rng(0)
    x = rng.standard_normal((60, F.POOLED_DIM))
    y = [LABELS[i % 3] for i in range(60)]
    clf = RandomForestClassifier(n_estimators=10, random_state=0)
    clf.fit(x, y)

    meta = {
        "name": "plumbing_fixture",
        "model_type": "sklearn",
        "model_file": "baseline_rf.pkl",
        "input_kind": "pooled",
        "labels": LABELS,
        "feature_dim": F.FEATURE_DIM,
        "window_t": 9,
    }
    (path / "meta.json").write_text(json.dumps(meta), "utf-8")
    (path / "labels.json").write_text(json.dumps({"labels": LABELS}), "utf-8")
    with (path / "baseline_rf.pkl").open("wb") as fh:
        pickle.dump(clf, fh)
    return path


@pytest.fixture
def bundle_dir(tmp_path):
    return make_bundle_dir(tmp_path)


def _window(t=9, seed=0):
    return np.random.default_rng(seed).standard_normal((t, F.FEATURE_DIM)).astype(
        np.float32
    )


def test_bundle_loads_and_predicts_valid_probabilities(bundle_dir):
    b = ModelBundle(bundle_dir)
    assert b.labels == LABELS
    proba = b.predict_proba(_window())
    assert proba.shape == (3,)
    assert np.isclose(proba.sum(), 1.0)
    assert np.all(proba >= 0)


def test_bundle_top_k_sorted(bundle_dir):
    b = ModelBundle(bundle_dir)
    top = b.top_k(_window(), k=3)
    assert len(top) == 3
    confs = [c for _, c in top]
    assert confs == sorted(confs, reverse=True)
    assert all(g in LABELS for g, _ in top)


def test_bundle_sequence_input_pads_and_truncates(bundle_dir):
    b = ModelBundle(bundle_dir)   # sklearn -> normalised to pooled input
    assert b.input_kind == "pooled"
    # force the sequence path to unit-test window length handling
    b.input_kind = "sequence"
    assert b._prepare(_window(t=3)).shape == (1, 9, F.FEATURE_DIM)
    assert b._prepare(_window(t=20)).shape == (1, 9, F.FEATURE_DIM)
    with pytest.raises(ValueError):
        b._prepare(np.zeros((5, F.FEATURE_DIM - 1), dtype=np.float32))
    b.input_kind = "pooled"
    proba = b.predict_proba(_window(t=3))
    assert proba.shape == (3,) and np.isclose(proba.sum(), 1.0)


def test_bundle_rejects_wrong_feature_dim(tmp_path, bundle_dir):
    meta = json.loads((bundle_dir / "meta.json").read_text("utf-8"))
    meta["feature_dim"] = 999
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "meta.json").write_text(json.dumps(meta), "utf-8")
    with pytest.raises(ModelBundleError):
        ModelBundle(tmp_path / "bad")


def test_bundle_requires_meta_json(tmp_path):
    with pytest.raises(ModelBundleError):
        ModelBundle(tmp_path)


def test_bundle_missing_model_file(tmp_path, bundle_dir):
    meta = json.loads((bundle_dir / "meta.json").read_text("utf-8"))
    meta["model_file"] = "nope.pkl"
    d = tmp_path / "missing"
    d.mkdir()
    (d / "meta.json").write_text(json.dumps(meta), "utf-8")
    with pytest.raises(ModelBundleError):
        ModelBundle(d)


# ── MajoritySmoother ──────────────────────────────────────────────────────────
def test_smoother_majority_vote():
    s = MajoritySmoother(n=5)
    for g in ["A", "A", "B", "A", "B"]:
        best, conf, votes = s.update(g, 0.9 if g == "A" else 0.6)
    assert best == "A"
    assert votes == 3
    assert conf == pytest.approx(0.9)


def test_smoother_tie_breaks_by_confidence():
    s = MajoritySmoother(n=4)
    s.update("A", 0.5)
    s.update("B", 0.95)
    s.update("A", 0.5)
    s.update("B", 0.95)
    best, conf, votes = s.update("B", 0.95)
    assert best == "B" and conf == pytest.approx(0.95)


def test_smoother_reset():
    s = MajoritySmoother(n=3)
    s.update("A", 0.9)
    s.reset()
    best, _, _ = s.update("C", 0.5)
    assert best == "C"


# ── WordGate ──────────────────────────────────────────────────────────────────
class _Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_gate_fires_after_k_consecutive():
    clock = _Clock()
    g = WordGate(threshold=0.8, k=3, cooldown_ms=1000, clock=clock)
    assert g.update("HI", 0.9)["trigger"] is None
    assert g.update("HI", 0.9)["trigger"] is None
    fired = g.update("HI", 0.9)
    assert fired["trigger"] == "HI"
    assert fired["reason"] == "fired"


def test_gate_resets_streak_below_threshold():
    g = WordGate(threshold=0.8, k=3, clock=_Clock())
    g.update("HI", 0.9)
    g.update("HI", 0.9)
    r = g.update("HI", 0.5)
    assert r["streak"] == 0 and r["trigger"] is None
    assert g.update("HI", 0.9)["streak"] == 1


def test_gate_streak_breaks_on_label_change():
    g = WordGate(threshold=0.8, k=3, clock=_Clock())
    g.update("HI", 0.9)
    g.update("HI", 0.9)
    r = g.update("BYE", 0.9)
    assert r["streak"] == 1 and r["trigger"] is None


def test_gate_cooldown_suppresses_repeat():
    clock = _Clock()
    g = WordGate(threshold=0.8, k=1, cooldown_ms=1000, clock=clock)
    assert g.update("HI", 0.9)["trigger"] == "HI"
    clock.t += 100
    r = g.update("HI", 0.9)
    assert r["trigger"] is None and r["reason"] == "cooldown"
    clock.t += 10000
    assert g.update("HI", 0.9)["trigger"] == "HI"


def test_gate_reset_clears_cooldown():
    clock = _Clock()
    g = WordGate(threshold=0.8, k=1, cooldown_ms=1000, clock=clock)
    g.update("HI", 0.9)
    g.reset()
    assert g.update("HI", 0.9)["trigger"] == "HI"


# ── SlidingWindowPredictor ────────────────────────────────────────────────────
class FakeBundle:
    """Returns scripted top-1 predictions; proves plumbing, not accuracy."""

    def __init__(self, script, labels):
        self.script = list(script)
        self.labels = labels
        self.window_t = 5

    def top_k(self, window, k=3):
        g = self.script.pop(0) if self.script else self.labels[0]
        return [(g, 0.95)] + [(l, 0.01) for l in self.labels if l != g][: k - 1]


def _stream(label="Right", n=1):
    return [make_frame([make_hand(label=label)]) for _ in range(n)]


def test_predictor_warms_up_then_predicts():
    bundle = FakeBundle(["AAA", "AAA", "AAA"], LABELS)
    p = SlidingWindowPredictor(bundle, window_t=5, stride=1, smoother_n=1,
                               gate=WordGate(threshold=0.5, k=1, cooldown_ms=0,
                                             clock=_Clock()))
    for _ in range(4):
        out = p.feed(make_frame([make_hand()]))
        assert out["ready"] is False and out["error"] == "warming up"
        assert out["progress"] < 1.0
    out = p.feed(make_frame([make_hand()]))
    assert out["ready"] is True
    assert out["gloss"] == "AAA"
    assert out["confidence"] == pytest.approx(0.95)
    assert out["trigger"] == "AAA"
    assert out["latency_ms"] >= 0


def test_predictor_hands_count_and_warning():
    bundle = FakeBundle([], LABELS)
    p = SlidingWindowPredictor(bundle, window_t=2, stride=1)
    out = p.feed(make_frame([]))
    assert out["hands"] == 0 and out["hands_warning"] is True
    out = p.feed(
        make_frame([make_hand(cx=0.3, label="Left"),
                    make_hand(cx=0.7, label="Right")])
    )
    assert out["hands"] == 2 and out["hands_warning"] is False


def test_predictor_requires_k_windows_for_gate():
    clock = _Clock()
    bundle = FakeBundle(["AAA"] * 30, LABELS)
    p = SlidingWindowPredictor(
        bundle, window_t=3, stride=1, smoother_n=1,
        gate=WordGate(threshold=0.5, k=3, cooldown_ms=0, clock=clock),
    )
    triggers = [p.feed(make_frame([make_hand()])).get("trigger")
                for _ in range(6)]
    # feeds 1-2 warm up, feed 3 = pred #1, feed 4 = #2, feed 5 = #3 -> fire
    assert triggers == [None, None, None, None, "AAA", None]


def test_predictor_stride_caches_last_prediction():
    bundle = FakeBundle(["AAA", "BBB", "CCC"], LABELS)
    p = SlidingWindowPredictor(bundle, window_t=2, stride=3, smoother_n=1,
                               gate=WordGate(threshold=0.5, k=1,
                                             cooldown_ms=0, clock=_Clock()))
    outs = [p.feed(make_frame([make_hand()])) for _ in range(4)]
    assert outs[0]["ready"] is False          # warming up
    assert outs[1]["ready"] is True           # real prediction
    for cached in outs[2:]:
        assert cached["ready"] is True
        assert cached["gloss"] == outs[1]["gloss"]   # served from cache
        assert cached["progress"] == 1.0


def test_predictor_reset_clears_state():
    bundle = FakeBundle(["AAA"] * 50, LABELS)
    p = SlidingWindowPredictor(bundle, window_t=3, stride=1, smoother_n=1,
                               gate=WordGate(threshold=0.5, k=1,
                                             cooldown_ms=0, clock=_Clock()))
    for _ in range(5):
        p.feed(make_frame([make_hand()]))
    p.reset()
    assert p.frames_seen == 0
    out = p.feed(make_frame([make_hand()]))
    assert out["ready"] is False


def test_predictor_reports_model_missing():
    p = SlidingWindowPredictor(None, window_t=2, stride=1)
    out = p.feed(make_frame([make_hand()]))
    assert out["error"] == "model not loaded"


def test_predictor_mirror_flag_changes_slot_assignment():
    """A 'Right'-labelled frame in mirrored mode lands in the LEFT slot."""
    bundle = FakeBundle([], LABELS)
    p_raw = SlidingWindowPredictor(bundle, window_t=1, stride=1,
                                   frame_mirrored=False)
    p_mir = SlidingWindowPredictor(bundle, window_t=1, stride=1,
                                   frame_mirrored=True)
    frame = make_frame([make_hand(label="Right")])
    assert p_raw._count_hands(frame) == 1
    assert p_mir._count_hands(frame) == 1
    # feature placement differs between the two modes
    w_raw = F.extract_window([frame], frame_mirrored=False)
    w_mir = F.extract_window([frame], frame_mirrored=True)
    assert not np.allclose(w_raw, w_mir)
