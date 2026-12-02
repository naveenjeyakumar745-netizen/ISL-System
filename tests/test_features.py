"""
Unit tests for backend/features.py.

These use small synthetic landmark fixtures ONLY to test plumbing
(shape, ordering, invariance, missing-hand handling). They never measure
or claim recognition accuracy.
"""

import numpy as np
import pytest

from backend import features as F

# Canonical open-palm template in local hand coordinates (wrist at origin,
# fingers pointing up = negative y). 21 x 3.
_TEMPLATE = np.array([
    [0.00, 0.00, 0.0],   # 0 wrist
    [-0.05, -0.03, 0.0],  # 1 thumb cmc
    [-0.08, -0.07, 0.0],  # 2 thumb mcp
    [-0.10, -0.11, 0.0],  # 3 thumb ip
    [-0.12, -0.15, 0.0],  # 4 thumb tip
    [-0.04, -0.09, 0.0],  # 5 index mcp
    [-0.04, -0.15, 0.0],  # 6 index pip
    [-0.04, -0.20, 0.0],  # 7 index dip
    [-0.04, -0.24, 0.0],  # 8 index tip
    [0.00, -0.10, 0.0],   # 9 middle mcp
    [0.00, -0.17, 0.0],   # 10 middle pip
    [0.00, -0.23, 0.0],   # 11 middle dip
    [0.00, -0.28, 0.0],   # 12 middle tip
    [0.04, -0.09, 0.0],   # 13 ring mcp
    [0.04, -0.15, 0.0],   # 14 ring pip
    [0.04, -0.20, 0.0],   # 15 ring dip
    [0.04, -0.24, 0.0],   # 16 ring tip
    [0.07, -0.08, 0.0],   # 17 pinky mcp
    [0.08, -0.13, 0.0],   # 18 pinky pip
    [0.09, -0.17, 0.0],   # 19 pinky dip
    [0.09, -0.21, 0.0],   # 20 pinky tip
])

W, H = 640.0, 480.0


def make_hand(cx=0.5, cy=0.6, scale=0.9, label="Right", angle=0.0):
    """A hand in normalized image coordinates around (cx, cy)."""
    c, s = np.cos(angle), np.sin(angle)
    rot = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    local = (_TEMPLATE * scale) @ rot.T
    lm = local.copy()
    lm[:, 0] += cx
    lm[:, 1] += cy
    return {"label": label, "landmarks": lm.tolist()}


def make_frame(hands, w=W, h=H, pose=None):
    return {"hands": hands, "w": w, "h": h, "pose": pose}


def make_pose(w=W, h=H):
    """Minimal upper-body pose: nose + shoulders far enough apart."""
    pm = np.zeros((33, 3))
    pm[0] = [0.5, 0.25, 0.0]        # nose
    pm[11] = [0.35, 0.45, 0.0]      # left shoulder
    pm[12] = [0.65, 0.45, 0.0]      # right shoulder
    return {"landmarks": pm.tolist()}


# ── Layout / shape ────────────────────────────────────────────────────────────
def test_feature_dim_is_documented_constant():
    assert F.FEATURE_DIM == 235
    assert F.POOLED_DIM == 940


def test_layout_is_contiguous_and_complete():
    spans = sorted(F.LAYOUT.values())
    starts = [s for s, _ in spans]
    ends = [e for _, e in spans]
    assert starts[0] == 0
    assert ends[-1] == F.FEATURE_DIM
    assert starts[1:] == ends[:-1], "layout blocks must be contiguous"


def test_hand_layout_sums_to_block():
    assert F.HAND_BLOCK == 82
    spans = sorted(F.HAND_LAYOUT.values())
    assert spans[0][0] == 0
    assert spans[-1][1] == F.HAND_BLOCK
    assert spans[1][0] == spans[0][1]


def test_extract_frame_shape_and_dtype():
    frame = make_frame([make_hand(label="Right")])
    vec = F.extract_frame(frame)
    assert vec.shape == (F.FEATURE_DIM,)
    assert vec.dtype == np.float32
    assert np.all(np.isfinite(vec))


def test_extract_window_shape():
    frames = [make_frame([make_hand(label="Right")]) for _ in range(7)]
    win = F.extract_window(frames)
    assert win.shape == (7, F.FEATURE_DIM)


def test_pool_window_shape():
    frames = [make_frame([make_hand(label="Right")]) for _ in range(5)]
    pooled = F.pool_window(F.extract_window(frames))
    assert pooled.shape == (F.POOLED_DIM,)


# ── Slot ordering ─────────────────────────────────────────────────────────────
def test_left_hand_occupies_slot_zero_regardless_of_input_order():
    left = make_hand(cx=0.3, cy=0.6, scale=0.8, label="Left", angle=0.3)
    right = make_hand(cx=0.7, cy=0.6, scale=1.1, label="Right", angle=-0.3)

    l0 = F.extract_frame(make_frame([left]))
    l1 = F.extract_frame(make_frame([right]))

    both_a = F.extract_frame(make_frame([left, right]))
    both_b = F.extract_frame(make_frame([right, left]))

    lb, rb = F.LAYOUT["hand_left"], F.LAYOUT["hand_right"]
    np.testing.assert_allclose(both_a[lb[0]:lb[1]], l0[lb[0]:lb[1]], atol=1e-6)
    np.testing.assert_allclose(both_a[rb[0]:rb[1]], l1[rb[0]:rb[1]], atol=1e-6)
    np.testing.assert_allclose(both_a, both_b, atol=1e-6)


def test_label_to_slot_and_mirror_correction():
    assert F.label_to_slot("Left") == 0
    assert F.label_to_slot("Right") == 1
    assert F.label_to_slot("Left", frame_mirrored=True) == 1
    assert F.label_to_slot("Right", frame_mirrored=True) == 0
    assert F.label_to_slot("left") == 0


def test_mirrored_frame_moves_hand_to_other_slot():
    right = make_hand(cx=0.7, label="Right")
    vec_raw = F.extract_frame(make_frame([right]), frame_mirrored=False)
    vec_mir = F.extract_frame(make_frame([right]), frame_mirrored=True)
    lb, rb = F.LAYOUT["hand_left"], F.LAYOUT["hand_right"]
    assert vec_raw[lb[0] + F.HAND_LAYOUT["presence"][0]] == 0.0
    assert vec_raw[rb[0] + F.HAND_LAYOUT["presence"][0]] == 1.0
    assert vec_mir[lb[0] + F.HAND_LAYOUT["presence"][0]] == 1.0
    assert vec_mir[rb[0] + F.HAND_LAYOUT["presence"][0]] == 0.0


# ── Invariance ────────────────────────────────────────────────────────────────
def _scale_translate(lm, s, tx_px, ty_px):
    """Isotropic scale + translation in PIXEL space, expressed on normalized
    landmarks (x,y normalized by W/H; z normalized by W)."""
    out = np.asarray(lm, dtype=np.float64).copy()
    out[:, 0] = out[:, 0] * s + tx_px / W
    out[:, 1] = out[:, 1] * s + ty_px / H
    out[:, 2] = out[:, 2] * s
    return out


def test_scale_and_translation_invariance_of_hand_block():
    hand = make_hand(cx=0.5, cy=0.55, scale=1.0, angle=0.2)
    base = F.extract_frame(make_frame([hand]))

    warped = make_hand(cx=0.5, cy=0.55, scale=1.0, angle=0.2)
    warped["landmarks"] = _scale_translate(warped["landmarks"], 2.3, 91.0, -63.0)
    moved = F.extract_frame(make_frame([warped]))

    lb = F.LAYOUT["hand_left"]
    rb = F.LAYOUT["hand_right"]
    # slot 1 (Right hand) contains the fixture in both frames
    np.testing.assert_allclose(base[rb[0]:rb[1]], moved[rb[0]:rb[1]], atol=1e-5)
    assert base[lb[0]:lb[1]].sum() == 0.0 and moved[lb[0]:lb[1]].sum() == 0.0


def test_two_hand_relation_scale_invariance():
    left = make_hand(cx=0.3, label="Left")
    right = make_hand(cx=0.7, label="Right")
    base = F.extract_frame(make_frame([left, right]))

    for hand in (left, right):
        hand["landmarks"] = _scale_translate(hand["landmarks"], 1.15, 40.0, 25.0)
    warped = F.extract_frame(make_frame([left, right]))

    rel = F.LAYOUT["relation"]
    np.testing.assert_allclose(base[rel[0]:rel[1]], warped[rel[0]:rel[1]], atol=1e-5)


# ── Missing / degenerate hands ───────────────────────────────────────────────
def test_missing_hand_is_zeros_with_presence_flag():
    only_left = F.extract_frame(make_frame([make_hand(label="Left")]))
    lb, rb = F.LAYOUT["hand_left"], F.LAYOUT["hand_right"]
    pres_l = lb[0] + F.HAND_LAYOUT["presence"][0]
    pres_r = rb[0] + F.HAND_LAYOUT["presence"][0]

    assert only_left[pres_l] == 1.0
    assert only_left[pres_r] == 0.0
    assert only_left[rb[0]:rb[1]].sum() == 0.0
    rel = F.LAYOUT["relation"]
    assert only_left[rel[0]:rel[1]].sum() == 0.0


def test_no_hands_all_zeros_except_valid_layout():
    vec = F.extract_frame(make_frame([]))
    assert vec.shape == (F.FEATURE_DIM,)
    assert vec.sum() == 0.0


def test_degenerate_hand_rejected():
    bad = {"label": "Right", "landmarks": np.zeros((21, 3)).tolist()}
    vec = F.extract_frame(make_frame([bad]))
    rb = F.LAYOUT["hand_right"]
    assert vec[rb[0] + F.HAND_LAYOUT["presence"][0]] == 0.0


def test_malformed_landmarks_rejected():
    bad = {"label": "Right", "landmarks": [[0.1, 0.2, 0.3]] * 5}
    vec = F.extract_frame(make_frame([bad]))
    rb = F.LAYOUT["hand_right"]
    assert vec[rb[0] + F.HAND_LAYOUT["presence"][0]] == 0.0


def test_invalid_frame_size_raises():
    with pytest.raises(ValueError):
        F.extract_frame({"hands": [], "w": 0, "h": 0})


# ── Motion ────────────────────────────────────────────────────────────────────
def test_wrist_velocity_direction_and_magnitude():
    hand0 = make_hand(cx=0.5, cy=0.6, scale=1.0, label="Right")
    hand1 = make_hand(cx=0.5 + 50.0 / W, cy=0.6, scale=1.0, label="Right")
    f0 = make_frame([hand0])
    f1 = make_frame([hand1])

    v = F.extract_frame(f1, prev_frame=f0)
    mo = F.LAYOUT["motion"]
    # slot 1 (Right) motion starts at motion_start + 18
    wrist_vel = v[mo[0] + 18: mo[0] + 21]
    scale_px = 0.10 * H  # wrist->middle-MCP distance of the template
    assert wrist_vel[0] == pytest.approx(50.0 / scale_px, rel=1e-4)
    assert abs(wrist_vel[1]) < 1e-6


def test_motion_zero_on_first_frame_and_when_hand_missing():
    f0 = make_frame([make_hand(label="Right")])
    f1 = make_frame([make_hand(label="Right")])
    mo = F.LAYOUT["motion"]
    first = F.extract_frame(f0)
    assert first[mo[0]:mo[1]].sum() == 0.0
    second = F.extract_frame(f1, prev_frame=f0)
    assert np.abs(second[mo[0]:mo[1]]).max() < 1e-6  # static hand -> ~0 velocity

    only_prev = F.extract_frame(f0)
    new_hand = F.extract_frame(f1, prev_frame=only_prev)
    assert new_hand[mo[0]:mo[1]].sum() == 0.0


# ── Pose ─────────────────────────────────────────────────────────────────────
def test_pose_block_populated_and_normalized():
    hand = make_hand(cx=0.5, cy=0.5, label="Right")
    frame = make_frame([hand], pose=make_pose())
    vec = F.extract_frame(frame)
    po = F.LAYOUT["pose"]
    assert vec[po[0] + 4] == 1.0  # pose present flag
    # right-wrist dx relative to nose / shoulder width is finite and small
    assert np.isfinite(vec[po[0] + 2:po[0] + 4]).all()


def test_pose_block_zero_when_absent():
    vec = F.extract_frame(make_frame([make_hand()], pose=None))
    po = F.LAYOUT["pose"]
    assert vec[po[0]:po[1]].sum() == 0.0


def test_pose_block_zero_when_shoulders_degenerate():
    pm = np.zeros((33, 3))  # all zeros -> shoulder width 0
    vec = F.extract_frame(make_frame([make_hand()], pose={"landmarks": pm.tolist()}))
    po = F.LAYOUT["pose"]
    assert vec[po[0]:po[1]].sum() == 0.0


# ── Presence flag details ─────────────────────────────────────────────────────
def test_presence_flag_is_exactly_one_for_valid_hand():
    vec = F.extract_frame(make_frame([make_hand(label="Left")]))
    lb = F.LAYOUT["hand_left"]
    pres = lb[0] + F.HAND_LAYOUT["presence"][0]
    assert vec[pres] == 1.0


def test_curls_in_valid_range():
    vec = F.extract_frame(make_frame([make_hand()]))
    rb = F.LAYOUT["hand_right"]
    curl_slice = F.HAND_LAYOUT["curls"]
    curls = vec[rb[0] + curl_slice[0]: rb[0] + curl_slice[1]]
    assert np.all(curls >= 0.0) and np.all(curls <= np.pi + 1e-5)
