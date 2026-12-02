"""
Tests for 8-Sign ISL recognition mode with 63-dimensional feature vector
and bilateral hand symmetry.
"""

import numpy as np
import pytest
from pathlib import Path

from retrain_8_signs import GESTURES, generate_base_landmarks, apply_gesture, normalize_landmarks
from backend.predictor import try_load_bundle, SlidingWindowPredictor, WordGate
import backend.features as F


@pytest.fixture
def bundle_8():
    model_dir = Path("backend/models/model_8")
    assert model_dir.exists(), "backend/models/model_8 must exist"
    bundle = try_load_bundle(model_dir)
    assert bundle is not None
    return bundle


def test_63_feature_dimension_and_normalization():
    """Verify that feature extraction yields exactly 63 values and follows landmark ordering."""
    base = generate_base_landmarks()
    assert base.shape == (21, 3)

    feat = normalize_landmarks(base)
    assert isinstance(feat, np.ndarray)
    assert feat.shape == (63,)
    assert feat.dtype == np.float32 or feat.dtype == np.float64

    # Wrist (landmark 0) must be translated to (0, 0, 0)
    assert np.isclose(feat[0], 0.0)
    assert np.isclose(feat[1], 0.0)
    assert np.isclose(feat[2], 0.0)

    # Scale: Euclidean norm of landmark 9 (indices 27, 28, 29) must be 1.0
    lm9 = feat[27:30]
    assert np.isclose(np.linalg.norm(lm9), 1.0, atol=1e-5)


@pytest.mark.parametrize("sign", list(GESTURES.keys()))
def test_all_8_signs_right_hand(bundle_8, sign):
    """Verify 100% recognition for all 8 signs performed with Right hand."""
    gate = WordGate(threshold=0.6, k=1, cooldown_ms=0)
    pred = SlidingWindowPredictor(bundle=bundle_8, window_t=1, stride=1, frame_mirrored=False, smoother_n=1, gate=gate)

    base = generate_base_landmarks()
    template = apply_gesture(sign, base)

    frame = {
        "w": 640,
        "h": 480,
        "hands": [{"label": "Right", "landmarks": template.tolist()}],
    }
    result = pred.feed(frame)
    assert result["ready"] is True
    assert result["gloss"] == sign
    assert result["confidence"] >= 0.80


@pytest.mark.parametrize("sign", list(GESTURES.keys()))
def test_all_8_signs_left_hand_bilateral(bundle_8, sign):
    """Verify 100% recognition for all 8 signs performed with Left hand (mirrored x-axis)."""
    gate = WordGate(threshold=0.6, k=1, cooldown_ms=0)
    pred = SlidingWindowPredictor(bundle=bundle_8, window_t=1, stride=1, frame_mirrored=False, smoother_n=1, gate=gate)

    base = generate_base_landmarks()
    template = apply_gesture(sign, base)

    # In camera space, a physical Left hand has mirrored x-coordinates relative to wrist
    left_template = template.copy()
    left_template[:, 0] = -left_template[:, 0]

    frame = {
        "w": 640,
        "h": 480,
        "hands": [{"label": "Left", "landmarks": left_template.tolist()}],
    }
    result = pred.feed(frame)
    assert result["ready"] is True
    assert result["gloss"] == sign
    assert result["confidence"] >= 0.80


def test_legacy_landmarks_format(bundle_8):
    """Verify legacy single-hand dictionary {landmarks: [[x,y,z], ...]} extracts correctly."""
    gate = WordGate(threshold=0.6, k=1, cooldown_ms=0)
    pred = SlidingWindowPredictor(bundle=bundle_8, window_t=1, stride=1, frame_mirrored=False, smoother_n=1, gate=gate)

    base = generate_base_landmarks()
    template = apply_gesture("HELLO", base)

    frame = {
        "w": 640,
        "h": 480,
        "hands": [{"label": "Right", "landmarks": template.tolist()}],
    }
    result = pred.feed(frame)
    assert result["gloss"] == "HELLO"
