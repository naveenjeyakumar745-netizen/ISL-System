"""
Tests for backend/train.py helpers: windowing, signer-independent splits,
landmark-space augmentation (shape/parity only — never accuracy).
"""

import numpy as np
import pytest

from backend import train as T
from backend import features as F
from backend import collection as COL
from tests.test_features import make_frame, make_hand, make_pose


# ── pad_or_window ─────────────────────────────────────────────────────────────
def test_pad_short_clip_repeats_last_frame():
    frames = [make_frame([make_hand()]) for _ in range(4)]
    wins = T.pad_or_window(frames, t=10, stride=5)
    assert len(wins) == 1
    assert len(wins[0]) == 10
    np.testing.assert_allclose(
        np.asarray(wins[0][9]["hands"][0]["landmarks"]),
        np.asarray(wins[0][3]["hands"][0]["landmarks"]),
    )


def test_sliding_windows_cover_clip_with_final_window():
    frames = [make_frame([make_hand(cx=0.4 + 0.001 * i)]) for i in range(23)]
    wins = T.pad_or_window(frames, t=10, stride=4)
    assert wins[-1] == frames[13:23]      # last window flush with the end
    assert all(len(w) == 10 for w in wins)
    assert len(wins) > 1


def test_exact_length_clip_yields_single_window():
    frames = [make_frame([make_hand()]) for _ in range(10)]
    assert len(T.pad_or_window(frames, t=10, stride=3)) == 1


def test_empty_clip_yields_no_windows():
    assert T.pad_or_window([], t=10, stride=3) == []


# ── make_splits ───────────────────────────────────────────────────────────────
def _items(signers_and_labels):
    out = []
    for signer, label in signers_and_labels:
        x = np.zeros((4, F.FEATURE_DIM), dtype=np.float32)
        out.append(T.WindowItem(x, label, signer, "s0"))
    return out


def test_split_is_signer_independent():
    items = _items([("alice", "AAA")] * 5 + [("bob", "AAA")] * 5 +
                   [("carol", "AAA")] * 5 + [("dan", "AAA")] * 5)
    tr, va, te = T.make_splits(items, seed=1)
    tr_s = {items[i].signer for i in tr}
    va_s = {items[i].signer for i in va}
    te_s = {items[i].signer for i in te}
    assert not (tr_s & te_s), "test signer leaked into train"
    assert not (va_s & te_s), "test signer leaked into val"
    assert not (tr_s & va_s), "val signer leaked into train"
    assert te_s and va_s and tr_s
    assert len(tr) + len(va) + len(te) == len(items)


def test_split_is_deterministic_for_seed():
    items = _items([("s1", "A")] * 4 + [("s2", "B")] * 4 +
                   [("s3", "C")] * 4 + [("s4", "D")] * 4)
    a = T.make_splits(items, seed=7)
    b = T.make_splits(items, seed=7)
    assert a == b


def test_single_signer_split_refuses():
    items = _items([("alice", "AAA")] * 10)
    with pytest.raises(SystemExit):
        T.make_splits(items, seed=0)


def test_two_signers_split_still_separates():
    items = _items([("alice", "AAA")] * 6 + [("bob", "BBB")] * 6)
    tr, va, te = T.make_splits(items, seed=3)
    signers_tr = {items[i].signer for i in tr}
    signers_hold = {items[i].signer for i in te} | {items[i].signer for i in va}
    assert not (signers_tr & signers_hold)
    assert len(tr) + len(va) + len(te) == 12


# ── augmentation ──────────────────────────────────────────────────────────────
def _window_frames(n=8):
    return [
        make_frame(
            [make_hand(cx=0.35, label="Left"),
             make_hand(cx=0.65, label="Right")],
            pose=make_pose(),
        )
        for _ in range(n)
    ]


def test_augment_preserves_shape_and_validity():
    rng = np.random.default_rng(0)
    frames = _window_frames(45)
    for _ in range(20):
        aug = T.augment_window(frames, rng, mirror_ok=True, t=45)
        assert len(aug) == 45
        vec = F.extract_window(aug)
        assert vec.shape == (45, F.FEATURE_DIM)
        assert np.all(np.isfinite(vec))


def test_augment_mirror_swap_moves_hand_slots():
    rng = np.random.default_rng(123)
    frames = _window_frames(5)
    base = F.extract_window(frames)
    lb, rb = F.LAYOUT["hand_left"], F.LAYOUT["hand_right"]
    found_swap = False
    for _ in range(50):
        aug = T.augment_window(frames, rng, mirror_ok=True, t=5)
        got = F.extract_window(aug)
        # either identity (no swap this draw) or slots mirrored:
        if np.allclose(got, base, atol=1e-5):
            continue
        found_swap = True
        assert not np.allclose(got[0][lb[0]:lb[1]], base[0][lb[0]:lb[1]],
                               atol=1e-3)
        break
    assert found_swap, "hand-swap+mirror never triggered in 50 draws"


def test_augment_never_swaps_when_not_mirror_ok():
    rng = np.random.default_rng(5)
    frames = _window_frames(5)
    base = F.extract_window(frames)
    lb = F.LAYOUT["hand_left"]
    pres = F.HAND_LAYOUT["presence"][0]
    for _ in range(30):
        aug = T.augment_window(frames, rng, mirror_ok=False, t=5)
        got = F.extract_window(aug)
        # left slot stays populated (present flag unchanged)
        assert got[0][lb[0] + pres] == base[0][lb[0] + pres]


def test_augment_time_warp_keeps_length():
    rng = np.random.default_rng(9)
    for t in (10, 45):
        aug = T.augment_window(_window_frames(7), rng, mirror_ok=False, t=t)
        assert len(aug) == t


# ── clip parity: storage round trip must not change features ──────────────────
def test_clip_roundtrip_feature_parity():
    frames = [
        make_frame([make_hand(cx=0.3 + 0.002 * i, label="Left"),
                    make_hand(cx=0.7, label="Right")], pose=make_pose())
        for i in range(12)
    ]
    rows = COL.frames_to_clip(frames)
    back = COL.clip_to_frames(rows)
    np.testing.assert_allclose(
        F.extract_window(frames), F.extract_window(back), atol=1e-5
    )


# ── confused_pairs / augment_pairs ────────────────────────────────────────────
def test_confused_pairs_symmetric_and_sorted():
    cm = np.array([
        [10, 3, 0],
        [1, 8, 5],
        [0, 2, 7],
    ], dtype=int)
    pairs = T.confused_pairs(cm, ["A", "B", "C"], k=10)
    assert pairs[0] == ("B", "C", 7)     # 5 + 2
    assert pairs[1] == ("A", "B", 4)     # 3 + 1
    assert all(p[2] >= q[2] for p, q in zip(pairs, pairs[1:]))


def test_augment_pairs_adds_requested_copies():
    frames = _window_frames(6)
    x = F.extract_window(frames)
    item = T.WindowItem(x, "AAA", "alice", "_001")
    out = T.augment_pairs([(item, frames)],
                          signs_by={},
                          window_t=6,
                          aug_per_window=3,
                          seed=0)
    assert len(out) == 4
    assert sum(1 for i in out if i.aug) == 3
