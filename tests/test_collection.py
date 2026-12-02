"""
Tests for backend/collection.py: clip dtype, quality checks, save/load round
trip, progress. Uses temp directories; never touches the real data/ tree.
"""

import numpy as np
import pytest

import config as C
from backend import collection as COL
from tests.test_features import make_frame, make_hand, make_pose


def _frames(n=40, hands=("Right",), with_pose=True):
    return [
        make_frame(
            [make_hand(cx=0.4 + 0.001 * i, label=l) for l in hands],
            pose=make_pose() if with_pose else None,
        )
        for i in range(n)
    ]


@pytest.fixture
def tmp_data(tmp_path, monkeypatch):
    """Point the config at a temp data tree for the duration of a test."""
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(C, "METADATA_CSV", tmp_path / "metadata.csv")
    return tmp_path


# ── frames_to_clip / clip_to_frames round trip ────────────────────────────────
def test_round_trip_preserves_landmarks_slots_and_pose():
    frames = _frames(10, hands=("Left", "Right"))
    rows = COL.frames_to_clip(frames)
    assert rows is not None and len(rows) == 10
    assert rows.dtype == COL.CLIP_DTYPE
    assert rows["present"].all(axis=0).all()
    assert rows["pose_present"].all()

    back = COL.clip_to_frames(rows)
    assert len(back) == 10
    orig, got = frames[0], back[0]
    assert got["w"] == orig["w"] and got["h"] == orig["h"]
    labels = sorted(h["label"] for h in got["hands"])
    assert labels == ["Left", "Right"]
    lm = next(h for h in got["hands"] if h["label"] == "Left")["landmarks"]
    ref = next(h for h in orig["hands"] if h["label"] == "Left")["landmarks"]
    np.testing.assert_allclose(np.asarray(lm), np.asarray(ref), atol=1e-6)
    assert got["pose"] is not None
    np.testing.assert_allclose(
        np.asarray(got["pose"]["landmarks"]), np.asarray(make_pose()["landmarks"]),
        atol=1e-6,
    )


def test_frame_mirrored_flag_swaps_slots():
    right_only = _frames(5, hands=("Right",))
    raw = COL.frames_to_clip(right_only, frame_mirrored=False)
    mirrored = COL.frames_to_clip(right_only, frame_mirrored=True)
    assert raw["present"][:, 0].sum() == 0 and raw["present"][:, 1].sum() == 5
    assert mirrored["present"][:, 0].sum() == 5 and mirrored["present"][:, 1].sum() == 0


def test_invalid_frames_return_none():
    assert COL.frames_to_clip([]) is None
    assert COL.frames_to_clip([{"hands": [], "w": 0, "h": 0}]) is None


def test_non_finite_landmarks_dropped():
    bad = make_frame([make_hand(label="Right")])
    bad["hands"][0]["landmarks"][3] = [float("nan")] * 3
    rows = COL.frames_to_clip([bad])
    assert not rows["present"][0, 1]          # right slot stays empty


# ── quality_check ─────────────────────────────────────────────────────────────
def test_quality_rejects_too_few_frames():
    rows = COL.frames_to_clip(_frames(5))
    ok, detail = COL.quality_check(rows, required_hands=1, min_visibility=0.5,
                                   min_frames=30)
    assert not ok and "too few frames" in detail["reason"]


def test_quality_rejects_low_hand_visibility():
    frames = _frames(40, hands=("Right",))
    for i in range(30):           # hand missing in 75% of frames
        frames[i]["hands"] = []
    rows = COL.frames_to_clip(frames)
    ok, detail = COL.quality_check(rows, required_hands=1, min_visibility=0.8,
                                   min_frames=10)
    assert not ok and "visible" in detail["reason"]


def test_quality_rejects_empty():
    ok, detail = COL.quality_check(None, required_hands=1)
    assert not ok and detail["reason"] == "empty clip"


def test_quality_accepts_good_clip():
    rows = COL.frames_to_clip(_frames(40, hands=("Left", "Right")))
    ok, detail = COL.quality_check(rows, required_hands=2, min_visibility=0.8,
                                   min_frames=30)
    assert ok and detail["reason"] == "ok"
    assert detail["hands_frac"] == 1.0


# ── save / load round trip ────────────────────────────────────────────────────
def test_save_and_load_clip(tmp_data):
    rows = COL.frames_to_clip(_frames(45))
    path = COL.save_clip(rows, signer_id="s1", sign_id="_001", gloss="TEST")
    assert path.exists()
    loaded = COL.load_clip(path)
    assert len(loaded) == 45
    np.testing.assert_allclose(loaded["landmarks"], rows["landmarks"], atol=1e-6)
    assert (C.METADATA_CSV).exists()
    content = (C.METADATA_CSV).read_text(encoding="utf-8")
    assert "s1" in content and "_001" in content


def test_save_clip_sanitises_path_components(tmp_data):
    rows = COL.frames_to_clip(_frames(35))
    path = COL.save_clip(rows, signer_id="a/b", sign_id="c:d", gloss="X")
    assert path.exists()
    assert "a_b" in str(path) and "c_d" in str(path)


# ── progress ──────────────────────────────────────────────────────────────────
def test_progress_counts_clips_per_signer(tmp_data):
    from backend.signs import load_signs

    rows = COL.frames_to_clip(_frames(40))
    COL.save_clip(rows, signer_id="alice", sign_id="001", gloss="A")
    COL.save_clip(rows, signer_id="bob", sign_id="001", gloss="A")
    COL.save_clip(rows, signer_id="alice", sign_id="002", gloss="B")

    signs = load_signs(C.SIGNERS_CSV)
    prog = COL.progress(signs, target_clips=2, target_signers=2)
    by_id = {row["id"]: row for row in prog["per_sign"]}
    assert by_id["001"]["clips"] == 2
    assert by_id["001"]["signers"] == 2
    assert by_id["001"]["complete"] is True
    assert by_id["002"]["clips"] == 1 and by_id["002"]["complete"] is False
    assert prog["signs_total"] == 100
