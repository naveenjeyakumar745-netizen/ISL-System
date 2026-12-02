"""
Feature extraction — SINGLE SOURCE OF TRUTH for training and inference.

Both `train.py` and the live Socket.IO predictor call the functions in this
module. There is no JavaScript feature code: the browser sends raw MediaPipe
landmarks, and all math happens here.

INPUT CONTRACT (one frame, as sent by the browser)
---------------------------------------------------
frame = {
    "hands": [
        {"label": "Left" | "Right",          # MediaPipe handedness
         "landmarks": [[x, y, z] * 21]},     # normalized image coords
        ...                                   # 0, 1 or 2 entries
    ],
    "w": 640,                                 # real frame width  (px)
    "h": 480,                                 # real frame height (px)
    "pose": {"landmarks": [[x, y, z] * 33]}   # optional PoseLandmarker output
          or None,
}

MediaPipe coordinate semantics:
  x, y are normalized by width / height separately (so we multiply by the
  REAL w / h to recover pixels — this fixes the old aspect-ratio bug),
  z is depth expressed in the same scale as x (so multiplied by w).

OUTPUT
------
`extract_frame(frame, prev_frame=None)` -> np.float32[FEATURE_DIM] = 235
`extract_window(frames)`                -> np.float32[T, FEATURE_DIM]

FEATURE LAYOUT (documented constant; tests assert exact positions)
-----------------------------------------------------------------
hand_left   [  0,  82)  LEFT  hand block   (zeros if absent)
hand_right  [ 82, 164)  RIGHT hand block   (zeros if absent)
relation    [164, 194)  two-hand relational features (zeros unless BOTH present)
pose        [194, 199)  wrist vs face/shoulders      (zeros if no pose)
motion      [199, 235)  frame-to-frame velocities    (zeros on first frame)

Per-hand block (82 floats), slot order is anatomical LEFT then RIGHT:
  [ 0, 63)   21 landmarks x (x, y, z), wrist-centered, scaled by
             wrist->middle-MCP distance, computed in PIXEL space
  [63, 64)   presence flag (0/1)
  [64, 74)   10 fingertip-to-fingertip distances (tips 4,8,12,16,20; i<j)
  [74, 79)   5 finger curl angles in radians (0 = straight, pi = fully bent)
  [79, 82)   palm normal vector (unit; zeros if degenerate)

Relation block (30 floats):
  [164,167)  (wrist_R - wrist_L) / scale_mean           (3)
  [167,168)  |wrist_R - wrist_L| / scale_mean           (1)
  [168,193)  25 cross-hand fingertip distances          (25)
  [193,194)  dot(palm_normal_L, palm_normal_R)          (1)

Pose block (5 floats):
  [194,196)  (wrist_L - face) / shoulder_width          (2: dx, dy)
  [196,198)  (wrist_R - face) / shoulder_width          (2: dx, dy)
  [198,199)  pose present flag (0/1)

Motion block (36 floats): velocities are per-frame deltas in units of the
current hand scale (assumes roughly constant camera frame rate)
  [199,217)  LEFT : wrist velocity (3) + 5 fingertip velocities (15)
  [217,235)  RIGHT: wrist velocity (3) + 5 fingertip velocities (15)
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

import numpy as np

# ── Constants ─────────────────────────────────────────────────────────────────
N_LANDMARKS = 21
N_SLOTS = 2                      # slot 0 = anatomical LEFT, slot 1 = RIGHT
SLOT_LABELS = ("Left", "Right")

WRIST = 0
TIPS = (4, 8, 12, 16, 20)
TIP_PAIRS = tuple(
    (TIPS[i], TIPS[j]) for i in range(len(TIPS)) for j in range(i + 1, len(TIPS))
)                               # 10 ordered pairs
# (outer, vertex, inner) triples; vertex = IP joint for thumb, PIP for fingers
CURL_JOINTS = ((1, 2, 3), (5, 6, 7), (9, 10, 11), (13, 14, 15), (17, 18, 19))

# Pose landmark indices (MediaPipe Pose, 33 points)
POSE_NOSE = 0
POSE_SHOULDER_L = 11
POSE_SHOULDER_R = 12
MIN_POSE_INDEX = 13

# Block sizes
HAND_LM_SIZE = 63
HAND_PRESENCE_SIZE = 1
HAND_TIP_SIZE = 10
HAND_CURL_SIZE = 5
HAND_PALM_SIZE = 3
HAND_BLOCK = (
    HAND_LM_SIZE + HAND_PRESENCE_SIZE + HAND_TIP_SIZE
    + HAND_CURL_SIZE + HAND_PALM_SIZE
)                                                     # 82
RELATION_BLOCK = 3 + 1 + 25 + 1                       # 30
POSE_BLOCK = 5
MOTION_BLOCK = 2 * (3 + 5 * 3)                        # 36

_OFFSET_HAND0 = 0
_OFFSET_HAND1 = HAND_BLOCK                          # 82
_OFFSET_RELATION = _OFFSET_HAND1 + HAND_BLOCK       # 164
_OFFSET_POSE = _OFFSET_RELATION + RELATION_BLOCK       # 194
_OFFSET_MOTION = _OFFSET_POSE + POSE_BLOCK             # 199
FEATURE_DIM = _OFFSET_MOTION + MOTION_BLOCK            # 235

# Slice table — asserted by tests; keep in sync with the docstring above.
LAYOUT: Dict[str, tuple] = {
    "hand_left": (_OFFSET_HAND0, _OFFSET_HAND0 + HAND_BLOCK),
    "hand_right": (_OFFSET_HAND1, _OFFSET_HAND1 + HAND_BLOCK),
    "relation": (_OFFSET_RELATION, _OFFSET_RELATION + RELATION_BLOCK),
    "pose": (_OFFSET_POSE, _OFFSET_POSE + POSE_BLOCK),
    "motion": (_OFFSET_MOTION, _OFFSET_MOTION + MOTION_BLOCK),
}

# Sub-slices inside one hand block (offsets relative to block start)
HAND_LAYOUT: Dict[str, tuple] = {
    "landmarks": (0, HAND_LM_SIZE),
    "presence": (HAND_LM_SIZE, HAND_LM_SIZE + HAND_PRESENCE_SIZE),
    "tip_dists": (
        HAND_LM_SIZE + HAND_PRESENCE_SIZE,
        HAND_LM_SIZE + HAND_PRESENCE_SIZE + HAND_TIP_SIZE,
    ),
    "curls": (
        HAND_LM_SIZE + HAND_PRESENCE_SIZE + HAND_TIP_SIZE,
        HAND_LM_SIZE + HAND_PRESENCE_SIZE + HAND_TIP_SIZE + HAND_CURL_SIZE,
    ),
    "palm_normal": (
        HAND_LM_SIZE + HAND_PRESENCE_SIZE + HAND_TIP_SIZE + HAND_CURL_SIZE,
        HAND_BLOCK,
    ),
}

_EPS = 1e-9
_SCALE_FLOOR = 1e-6


# ── Handedness ────────────────────────────────────────────────────────────────
def label_to_slot(label: str, frame_mirrored: bool = False) -> int:
    """Map a MediaPipe handedness label to a fixed slot.

    The browser feeds RAW (non-mirrored) frames to MediaPipe, so labels are
    already anatomically correct and `frame_mirrored` stays False. If a
    pipeline ever sends pre-mirrored frames, set ISL_FRAME_MIRRORED=true and
    left/right are swapped here — in exactly one place.
    """
    is_left = str(label).strip().lower().startswith("l")
    if frame_mirrored:
        is_left = not is_left
    return 0 if is_left else 1


# ── Small numeric helpers ─────────────────────────────────────────────────────
def _to_pixels(landmarks: np.ndarray, w: float, h: float) -> np.ndarray:
    """Normalized (x, y, z) -> pixels. y is scaled by height, z by width."""
    return landmarks * np.array([w, h, w], dtype=np.float64)


def _angle_at(a: np.ndarray, v: np.ndarray, b: np.ndarray) -> float:
    u1, u2 = a - v, b - v
    n1, n2 = float(np.linalg.norm(u1)), float(np.linalg.norm(u2))
    if n1 < _EPS or n2 < _EPS:
        return 0.0
    cos = float(np.dot(u1, u2) / (n1 * n2))
    return float(np.arccos(np.clip(cos, -1.0, 1.0)))


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    if n < _EPS:
        return np.zeros(3, dtype=np.float64)
    return v / n


def _valid_hand(raw: Sequence[Sequence[float]], w: float, h: float) -> Optional[np.ndarray]:
    """Return (21, 3) pixel-space landmarks, or None if the hand is unusable."""
    try:
        lm = np.asarray(raw, dtype=np.float64)
    except (TypeError, ValueError):
        return None
    if lm.shape != (N_LANDMARKS, 3) or not np.all(np.isfinite(lm)):
        return None
    px = _to_pixels(lm, w, h)
    if not np.all(np.isfinite(px)):
        return None
    if float(np.linalg.norm(px[9] - px[WRIST])) < _SCALE_FLOOR:
        return None
    return px


def _empty_hand_block() -> np.ndarray:
    return np.zeros(HAND_BLOCK, dtype=np.float64)


# ── Per-hand geometry ─────────────────────────────────────────────────────────
class _HandGeom:
    """Pixel-space geometry of one detected hand."""

    __slots__ = ("px", "norm", "scale", "palm")

    def __init__(self, px: np.ndarray):
        self.px = px
        wrist = px[WRIST]
        self.scale = float(np.linalg.norm(px[9] - wrist))
        self.norm = (px - wrist) / self.scale
        self.palm = _unit(np.cross(px[5] - wrist, px[17] - wrist))


def _hand_block(geom: _HandGeom) -> np.ndarray:
    """82-float block for one present hand."""
    block = np.zeros(HAND_BLOCK, dtype=np.float64)

    # [0, 63) normalized landmarks
    block[0:HAND_LM_SIZE] = geom.norm.reshape(-1)
    # [63, 64) presence
    block[HAND_LM_SIZE] = 1.0

    # [64, 74) fingertip-to-fingertip distances (in hand-scale units)
    off = HAND_LM_SIZE + HAND_PRESENCE_SIZE
    for k, (i, j) in enumerate(TIP_PAIRS):
        block[off + k] = float(np.linalg.norm(geom.norm[i] - geom.norm[j]))

    # [74, 79) curl angles
    off += HAND_TIP_SIZE
    for k, (a, v, b) in enumerate(CURL_JOINTS):
        block[off + k] = _angle_at(geom.norm[a], geom.norm[v], geom.norm[b])

    # [79, 82) palm normal
    block[HAND_LAYOUT["palm_normal"][0]:HAND_LAYOUT["palm_normal"][1]] = geom.palm
    return block


# ── Frame extraction ──────────────────────────────────────────────────────────
def _collect_hands(
    frame: dict, w: float, h: float, frame_mirrored: bool
) -> Dict[int, _HandGeom]:
    raw_entries = frame.get("hands") or []
    valid_hands = []
    for entry in raw_entries:
        landmarks = entry.get("landmarks")
        if landmarks is None:
            continue
        px = _valid_hand(landmarks, w, h)
        if px is not None:
            label = entry.get("label") or "Right"
            slot = label_to_slot(label, frame_mirrored)
            valid_hands.append((slot, px))

    if not valid_hands:
        return {}

    hands: Dict[int, _HandGeom] = {}
    if len(valid_hands) == 1:
        hands[valid_hands[0][0]] = _HandGeom(valid_hands[0][1])
    else:
        s0, p0 = valid_hands[0]
        s1, p1 = valid_hands[1]
        if s0 != s1:
            hands[s0] = _HandGeom(p0)
            hands[s1] = _HandGeom(p1)
        else:
            # Duplicate label/slot: disambiguate spatially by wrist x
            w0_x = p0[WRIST, 0]
            w1_x = p1[WRIST, 0]
            # Unmirrored: signer's right is at smaller x (slot 1), left is at larger x (slot 0)
            slot_min_x, slot_max_x = (1, 0) if not frame_mirrored else (0, 1)
            if w0_x <= w1_x:
                hands[slot_min_x] = _HandGeom(p0)
                hands[slot_max_x] = _HandGeom(p1)
            else:
                hands[slot_max_x] = _HandGeom(p0)
                hands[slot_min_x] = _HandGeom(p1)
    return hands


def _relation_block(hands: Dict[int, _HandGeom]) -> np.ndarray:
    out = np.zeros(RELATION_BLOCK, dtype=np.float64)
    if 0 not in hands or 1 not in hands:
        return out
    L, R = hands[0], hands[1]
    scale_mean = (L.scale + R.scale) / 2.0
    if scale_mean < _SCALE_FLOOR:
        return out

    d_px = R.px[WRIST] - L.px[WRIST]
    out[0:3] = d_px / scale_mean
    out[3] = float(np.linalg.norm(d_px)) / scale_mean

    k = 4
    for t in TIPS:                       # t: right-hand tip
        for u in TIPS:                   # u: left-hand tip
            out[k] = float(np.linalg.norm(R.px[t] - L.px[u])) / scale_mean
            k += 1
    out[29] = float(np.dot(L.palm, R.palm))
    return out


def _pose_block(frame: dict, hands: Dict[int, _HandGeom], w: float, h: float) -> np.ndarray:
    out = np.zeros(POSE_BLOCK, dtype=np.float64)
    pose = frame.get("pose")
    if not pose:
        return out
    raw = pose.get("landmarks")
    if not raw or len(raw) < MIN_POSE_INDEX:
        return out
    try:
        pm = np.asarray(raw, dtype=np.float64)
    except (TypeError, ValueError):
        return out
    if pm.shape[0] < MIN_POSE_INDEX or not np.all(np.isfinite(pm[:MIN_POSE_INDEX])):
        return out

    ppx = _to_pixels(pm, w, h)
    face = ppx[POSE_NOSE]
    shoulder_w = float(np.linalg.norm(ppx[POSE_SHOULDER_L] - ppx[POSE_SHOULDER_R]))
    if shoulder_w < _SCALE_FLOOR:
        return out

    for slot, base in ((0, 0), (1, 2)):
        geom = hands.get(slot)
        if geom is None:
            continue
        d = (geom.px[WRIST] - face) / shoulder_w
        out[base] = d[0]
        out[base + 1] = d[1]
    out[4] = 1.0
    return out


def _motion_block(
    hands: Dict[int, _HandGeom], prev: Optional[Dict[int, _HandGeom]]
) -> np.ndarray:
    out = np.zeros(MOTION_BLOCK, dtype=np.float64)
    if prev is None:
        return out
    for slot in (0, 1):
        cur, pre = hands.get(slot), prev.get(slot)
        if cur is None or pre is None:
            continue
        base = slot * 18                      # 18 floats per hand (3 + 15)
        out[base:base + 3] = (cur.px[WRIST] - pre.px[WRIST]) / cur.scale
        k = base + 3
        for t in TIPS:
            out[k:k + 3] = (cur.px[t] - pre.px[t]) / cur.scale
            k += 3
    return out


def extract_frame(
    frame: dict,
    prev_frame: Optional[dict] = None,
    frame_mirrored: bool = False,
) -> np.ndarray:
    """Build the FEATURE_DIM (235) float32 vector for one frame."""
    w = float(frame.get("w") or 0)
    h = float(frame.get("h") or 0)
    if w <= 0 or h <= 0:
        raise ValueError("frame must include positive 'w' and 'h' (pixels)")

    hands = _collect_hands(frame, w, h, frame_mirrored)
    prev_hands = None
    if prev_frame is not None:
        try:
            prev_hands = _collect_hands(prev_frame, w, h, frame_mirrored)
        except Exception:
            prev_hands = None

    out = np.zeros(FEATURE_DIM, dtype=np.float64)

    for slot in (0, 1):
        geom = hands.get(slot)
        if geom is None:
            continue
        base = LAYOUT["hand_left"][0] + slot * HAND_BLOCK
        out[base:base + HAND_BLOCK] = _hand_block(geom)

    out[LAYOUT["relation"][0]:LAYOUT["relation"][1]] = _relation_block(hands)
    out[LAYOUT["pose"][0]:LAYOUT["pose"][1]] = _pose_block(frame, hands, w, h)

    motion = _motion_block(hands, prev_hands)
    m0 = LAYOUT["motion"][0]
    out[m0:m0 + MOTION_BLOCK] = motion

    res = out.astype(np.float32)
    assert res.shape == (FEATURE_DIM,), f"Feature dimension mismatch: got {res.shape}, expected ({FEATURE_DIM},)"
    if not np.all(np.isfinite(res)):
        res = np.nan_to_num(res, nan=0.0, posinf=0.0, neginf=0.0)
    return res


def extract_window(
    frames: Sequence[dict],
    frame_mirrored: bool = False,
) -> np.ndarray:
    """Stack per-frame features into a (len(frames), FEATURE_DIM) window."""
    if not frames:
        raise ValueError("empty window")
    rows = []
    for i, fr in enumerate(frames):
        prev = frames[i - 1] if i > 0 else None
        rows.append(extract_frame(fr, prev, frame_mirrored=frame_mirrored))
    return np.stack(rows).astype(np.float32)


# ── Window pooling (baselines) ────────────────────────────────────────────────
POOL_STATS = ("mean", "std", "min", "max")
POOLED_DIM = FEATURE_DIM * len(POOL_STATS)            # 940


def pool_window(window: np.ndarray) -> np.ndarray:
    """(T, F) -> (4F,) mean/std/min/max over time. Shared by train and serve."""
    window = np.asarray(window, dtype=np.float64)
    if window.ndim != 2 or window.shape[1] != FEATURE_DIM:
        raise ValueError(f"expected (T, {FEATURE_DIM}), got {window.shape}")
    parts = [
        window.mean(axis=0),
        window.std(axis=0),
        window.min(axis=0),
        window.max(axis=0),
    ]
    return np.concatenate(parts).astype(np.float32)
