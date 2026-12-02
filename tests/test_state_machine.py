"""
Tests for the Prediction State Machine and Real-time Tracking Invariants.

Verifies:
1. State transitions: IDLE -> COLLECTING_SEQUENCE -> PREDICTING -> STABLE_PREDICTION -> SIGN_COMMITTED -> COOLDOWN -> TRACKING_LOST.
2. Rejection of predictions when hands are absent (no phantom signs).
3. Reset on tracking loss.
4. Cooldown prevents duplicate consecutive triggers.
"""

import pytest
import numpy as np

import config as C
from backend import features as F
from backend.predictor import SlidingWindowPredictor, WordGate
from tests.test_features import make_frame, make_hand


class MockClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def advance(self, ms):
        self.t += ms


class ScriptedBundle:
    def __init__(self, predictions, labels=None):
        self.predictions = list(predictions)
        self.labels = labels or ["A", "B", "NAMASTE", "UNKNOWN"]
        self.window_t = 3
        self.feature_dim = F.FEATURE_DIM
        self.input_kind = "sequence"
        self.model_type = "mock"

    def top_k(self, window, k=3):
        if self.predictions:
            p = self.predictions.pop(0)
        else:
            p = (self.labels[0], 0.90)
        gloss, conf = p
        rest = [(l, (1.0 - conf) / (len(self.labels) - 1)) for l in self.labels if l != gloss]
        return [(gloss, conf)] + rest[:k - 1]


def test_state_machine_idle_on_no_hands():
    bundle = ScriptedBundle([("A", 0.95)] * 10)
    p = SlidingWindowPredictor(bundle, window_t=5, stride=1)
    
    # Empty frames should immediately enter IDLE
    out1 = p.feed(make_frame([]))
    assert out1["state"] == "IDLE"
    assert out1["hands"] == 0
    assert out1["hands_warning"] is True
    assert out1["gloss"] is None
    assert out1["confidence"] == 0.0

    out2 = p.feed(make_frame([]))
    assert out2["state"] in ("IDLE", "TRACKING_LOST")
    assert out2["hands_warning"] is True
    assert out2["trigger"] is None


def test_state_machine_lifecycle_transitions():
    clock = MockClock()
    gate = WordGate(threshold=0.75, k=2, cooldown_ms=500, clock=clock)
    
    # Bundle is called once window reaches length window_t=3:
    # Frame 3 calls top_k -> ("A", 0.60) below threshold
    # Frame 4 calls top_k -> ("A", 0.92) stable streak 1
    # Frame 5 calls top_k -> ("A", 0.93) trigger fired (streak 2 reaches k=2)
    # Frame 6 calls top_k -> ("A", 0.90) cooldown
    script = [
        ("A", 0.60),  # Frame 3: below threshold
        ("A", 0.92),  # Frame 4: streak 1
        ("A", 0.93),  # Frame 5: streak 2 -> trigger fired!
        ("A", 0.90),  # Frame 6: cooldown
    ]
    bundle = ScriptedBundle(script)
    p = SlidingWindowPredictor(bundle, window_t=3, stride=1, smoother_n=1, gate=gate)

    hand = make_hand(label="Right")
    
    # Frame 1: warming up
    r1 = p.feed(make_frame([hand]))
    assert r1["state"] == "COLLECTING_SEQUENCE"
    assert r1["ready"] is False

    # Frame 2: warming up
    r2 = p.feed(make_frame([hand]))
    assert r2["state"] == "COLLECTING_SEQUENCE"
    assert r2["ready"] is False

    # Frame 3: window full, confidence 0.60 < 0.75 -> PREDICTING
    r3 = p.feed(make_frame([hand]))
    assert r3["ready"] is True
    assert r3["state"] == "PREDICTING"
    assert r3["trigger"] is None

    # Frame 4: confidence 0.92 >= 0.75 -> STABLE_PREDICTION (streak 1)
    r4 = p.feed(make_frame([hand]))
    assert r4["state"] == "STABLE_PREDICTION"
    assert r4["trigger"] is None

    # Frame 5: confidence 0.93 >= 0.75 -> SIGN_COMMITTED (streak 2 reaches k=2)
    r5 = p.feed(make_frame([hand]))
    assert r5["state"] == "SIGN_COMMITTED"
    assert r5["trigger"] == "A"

    # Frame 6: in cooldown -> COOLDOWN
    clock.advance(100)
    r6 = p.feed(make_frame([hand]))
    assert r6["state"] == "COOLDOWN"
    assert r6["trigger"] is None

    # Frame 7: hands disappear -> TRACKING_LOST
    r7 = p.feed(make_frame([]))
    assert r7["state"] in ("IDLE", "TRACKING_LOST")
    assert r7["hands"] == 0
    assert r7["trigger"] is None
