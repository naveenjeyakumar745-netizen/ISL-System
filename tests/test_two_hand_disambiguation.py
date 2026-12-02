"""
Tests for two-hand detection and spatial disambiguation.
Verifies that when two hands are detected in a frame, even if both are
labeled "Right" or "Left" by MediaPipe, both hands are retained in slots 0 and 1.
"""

import numpy as np
import pytest

from backend import collection as COL
from backend import features as F


def _make_dummy_hand(wrist_x: float, wrist_y: float = 240.0):
    lm = []
    base_offsets = np.array([
        [0.0, 0.0, 0.0],
        [10.0, -10.0, 5.0],
        [18.0, -20.0, 5.0],
        [24.0, -30.0, 5.0],
        [30.0, -40.0, 5.0],
        [8.0, -50.0, 5.0],
        [9.0, -80.0, 5.0],
        [10.0, -100.0, 5.0],
        [10.0, -120.0, 5.0],
        [1.0, -55.0, 5.0],
        [1.0, -85.0, 5.0],
        [1.0, -110.0, 5.0],
        [1.0, -130.0, 5.0],
        [-7.0, -52.0, 5.0],
        [-8.0, -80.0, 5.0],
        [-9.0, -102.0, 5.0],
        [-9.0, -122.0, 5.0],
        [-14.0, -46.0, 5.0],
        [-16.0, -68.0, 5.0],
        [-17.0, -88.0, 5.0],
        [-17.0, -104.0, 5.0],
    ])
    for off in base_offsets:
        x = (wrist_x + off[0]) / 640.0
        y = (wrist_y + off[1]) / 480.0
        z = off[2] / 640.0
        lm.append([x, y, z])
    return lm


def test_collect_hands_with_duplicate_labels():
    h_right_pos = _make_dummy_hand(wrist_x=200.0)
    h_left_pos = _make_dummy_hand(wrist_x=440.0)

    frame = {
        "w": 640,
        "h": 480,
        "hands": [
            {"label": "Right", "landmarks": h_right_pos},
            {"label": "Right", "landmarks": h_left_pos},
        ],
    }

    hands = F._collect_hands(frame, 640, 480, frame_mirrored=False)
    assert 0 in hands, "Slot 0 (Left hand) must be populated"
    assert 1 in hands, "Slot 1 (Right hand) must be populated"
    assert hands[1].px[0, 0] < hands[0].px[0, 0], "Slot 1 must be signer's right (smaller x)"


def test_frames_to_clip_preserves_both_hands_with_duplicate_labels():
    h_right_pos = _make_dummy_hand(wrist_x=200.0)
    h_left_pos = _make_dummy_hand(wrist_x=440.0)

    frames = [
        {
            "w": 640,
            "h": 480,
            "hands": [
                {"label": "Right", "landmarks": h_right_pos},
                {"label": "Right", "landmarks": h_left_pos},
            ],
        }
        for _ in range(35)
    ]

    clip = COL.frames_to_clip(frames)
    assert clip is not None
    assert np.all(clip["present"][:, 0]), "Left hand must be present in all frames"
    assert np.all(clip["present"][:, 1]), "Right hand must be present in all frames"

    ok, detail = COL.quality_check(clip, required_hands=2)
    assert ok is True, f"Quality check for 2 hands should pass, got: {detail}"


def test_relation_block_computed_when_two_hands_present():
    h_right_pos = _make_dummy_hand(wrist_x=200.0)
    h_left_pos = _make_dummy_hand(wrist_x=440.0)

    frame = {
        "w": 640,
        "h": 480,
        "hands": [
            {"label": "Right", "landmarks": h_right_pos},
            {"label": "Left", "landmarks": h_left_pos},
        ],
    }

    feats = F.extract_frame(frame)
    rel = feats[F.LAYOUT["relation"][0] : F.LAYOUT["relation"][1]]
    assert len(rel) == 30
    assert not np.allclose(rel, 0.0), "Relation block must be non-zero when both hands are present"
