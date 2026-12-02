"""
Data collection: clip quality checks, .npy storage, metadata, progress.

Storage format (landmarks ONLY — no video, no face images):
    data/raw/<signer_id>/<sign_id>/<timestamp>.npy
        structured numpy array, shape (T,), dtype:
            landmarks : float32 (2, 21, 3)   slot 0 = LEFT, slot 1 = RIGHT
            present   : bool    (2,)
            w, h      : int32   frame size in pixels (for aspect-correct px)
    data/metadata.csv
        one row per clip: timestamp, signer_id, sign_id, gloss, frames,
        hands_frac, lighting, notes, w, h
"""

from __future__ import annotations

import csv
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

import config as C
from backend.features import N_LANDMARKS, N_SLOTS, label_to_slot

CLIP_DTYPE = np.dtype(
    [
        ("landmarks", "f4", (N_SLOTS, N_LANDMARKS, 3)),
        ("present", "?", (N_SLOTS,)),
        ("pose", "f4", (33, 3)),
        ("pose_present", "?"),
        ("w", "i4"),
        ("h", "i4"),
    ]
)

METADATA_FIELDS = [
    "timestamp",
    "signer_id",
    "sign_id",
    "gloss",
    "frames",
    "hands_frac",
    "lighting",
    "notes",
    "w",
    "h",
]


def frames_to_clip(
    frames: Sequence[dict], frame_mirrored: bool = False
) -> Optional[np.ndarray]:
    """Raw browser frames -> structured (T,) clip array. None if empty/invalid."""
    if not frames:
        return None
    rows = np.zeros(len(frames), dtype=CLIP_DTYPE)
    w = h = 0
    for i, fr in enumerate(frames):
        w = int(fr.get("w") or 0)
        h = int(fr.get("h") or 0)
        rows[i]["w"] = w
        rows[i]["h"] = h
        hand_entries = []
        for entry in fr.get("hands") or []:
            lm = entry.get("landmarks")
            if not lm or len(lm) != N_LANDMARKS:
                continue
            arr = np.asarray(lm, dtype=np.float32)
            if arr.shape != (N_LANDMARKS, 3) or not np.all(np.isfinite(arr)):
                continue
            slot = label_to_slot(entry.get("label") or "Right", frame_mirrored)
            hand_entries.append((slot, arr))

        if len(hand_entries) == 1:
            slot, arr = hand_entries[0]
            rows[i]["landmarks"][slot] = arr
            rows[i]["present"][slot] = True
        elif len(hand_entries) >= 2:
            s0, a0 = hand_entries[0]
            s1, a1 = hand_entries[1]
            if s0 != s1:
                rows[i]["landmarks"][s0] = a0
                rows[i]["present"][s0] = True
                rows[i]["landmarks"][s1] = a1
                rows[i]["present"][s1] = True
            else:
                w0_x, w1_x = a0[0, 0], a1[0, 0]
                slot_min_x, slot_max_x = (1, 0) if not frame_mirrored else (0, 1)
                if w0_x <= w1_x:
                    rows[i]["landmarks"][slot_min_x] = a0
                    rows[i]["present"][slot_min_x] = True
                    rows[i]["landmarks"][slot_max_x] = a1
                    rows[i]["present"][slot_max_x] = True
                else:
                    rows[i]["landmarks"][slot_max_x] = a0
                    rows[i]["present"][slot_max_x] = True
                    rows[i]["landmarks"][slot_min_x] = a1
                    rows[i]["present"][slot_min_x] = True
        pose = fr.get("pose")
        if pose and pose.get("landmarks"):
            pm = np.asarray(pose["landmarks"], dtype=np.float32)
            if pm.shape == (33, 3) and np.all(np.isfinite(pm)):
                rows[i]["pose"] = pm
                rows[i]["pose_present"] = True
    if w <= 0 or h <= 0:
        return None
    return rows


def clip_to_frames(rows: np.ndarray) -> list:
    """Structured clip -> raw frame dicts, exactly the input features.py expects.

    This is the parity path: training must reconstruct the same structure the
    browser sends, so there is only one feature implementation.
    """
    frames = []
    for row in rows:
        hands = []
        for slot in (0, 1):
            if not bool(row["present"][slot]):
                continue
            hands.append(
                {
                    "label": "Left" if slot == 0 else "Right",
                    "landmarks": row["landmarks"][slot].astype(float).tolist(),
                }
            )
        frames.append(
            {
                "hands": hands,
                "w": int(row["w"]),
                "h": int(row["h"]),
                "pose": (
                    {"landmarks": row["pose"].astype(float).tolist()}
                    if bool(row["pose_present"]) else None
                ),
            }
        )
    return frames


def hands_present_fraction(rows: np.ndarray, required_hands: int) -> float:
    """Fraction of frames where the required number of hands is visible."""
    if rows is None or len(rows) == 0:
        return 0.0
    counts = rows["present"].sum(axis=1)
    if required_hands == 2:
        ok = counts >= 2
    else:
        ok = counts >= 1
    return float(ok.mean())


def quality_check(
    rows: Optional[np.ndarray],
    required_hands: int,
    min_visibility: float = None,
    min_frames: int = None,
) -> Tuple[bool, Dict[str, object]]:
    """Reject clips where the required hand(s) are not visible enough."""
    min_visibility = (
        C.COLLECT_MIN_HAND_VISIBILITY if min_visibility is None else min_visibility
    )
    min_frames = C.CLIP_MIN_FRAMES if min_frames is None else min_frames
    detail: Dict[str, object] = {
        "required_hands": required_hands,
        "min_visibility": min_visibility,
        "min_frames": min_frames,
    }
    if rows is None or len(rows) == 0:
        detail.update(reason="empty clip", ok=False, frames=0)
        return False, detail
    frac = hands_present_fraction(rows, required_hands)
    frames = int(len(rows))
    detail.update(frames=frames, hands_frac=round(frac, 3))
    if frames < min_frames:
        detail.update(reason=f"too few frames ({frames} < {min_frames})", ok=False)
        return False, detail
    if frac < min_visibility:
        detail.update(
            reason=(
                f"required hand(s) visible in {frac:.0%} of frames "
                f"(< {min_visibility:.0%})"
            ),
            ok=False,
        )
        return False, detail
    detail.update(reason="ok", ok=True)
    return True, detail


def save_clip(
    rows: np.ndarray,
    signer_id: str,
    sign_id: str,
    gloss: str,
    lighting: str = "",
    notes: str = "",
) -> Path:
    """Persist one clip + append its metadata row. Returns the .npy path."""
    signer_id = _safe_component(signer_id)
    sign_id = _safe_component(sign_id)
    ts = time.strftime("%Y%m%d-%H%M%S")
    out_dir = C.RAW_DIR / signer_id / sign_id
    out_dir.mkdir(parents=True, exist_ok=True)

    path = out_dir / f"{ts}-{int(time.time() * 1000) % 1000:03d}.npy"
    n = 1
    while path.exists():
        path = out_dir / f"{ts}-{n:03d}.npy"
        n += 1
    np.save(path, rows, allow_pickle=False)

    _append_metadata(
        {
            "timestamp": ts,
            "signer_id": signer_id,
            "sign_id": sign_id,
            "gloss": gloss,
            "frames": len(rows),
            "hands_frac": round(float(hands_present_fraction(rows, 1)), 3),
            "lighting": lighting,
            "notes": notes,
            "w": int(rows["w"][0]),
            "h": int(rows["h"][0]),
        }
    )
    return path


def _safe_component(value: str) -> str:
    value = (value or "").strip()
    bad = set('/\\:*?"<>|,')
    cleaned = "".join("_" if c in bad else c for c in value)
    return cleaned or "unknown"


def _append_metadata(row: Dict[str, object]) -> None:
    C.DATA_DIR.mkdir(parents=True, exist_ok=True)
    exists = C.METADATA_CSV.exists()
    with C.METADATA_CSV.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=METADATA_FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in METADATA_FIELDS})


def progress(
    signs: Sequence,
    target_clips: int = None,
    target_signers: int = None,
) -> Dict[str, object]:
    """Clips per sign per signer with progress against collection targets."""
    target_clips = C.TARGET_CLIPS_PER_SIGN if target_clips is None else target_clips
    target_signers = C.TARGET_SIGNERS_PER_SIGN if target_signers is None else target_signers

    counts: Dict[str, Dict[str, int]] = {}
    unknown = 0
    if C.RAW_DIR.exists():
        for npy in sorted(C.RAW_DIR.glob("*/*/*.npy")):
            signer = npy.parent.parent.name
            sign = npy.parent.name
            if sign == "_unknown":
                unknown += 1
                continue
            counts.setdefault(sign, {}).setdefault(signer, 0)
            counts[sign][signer] += 1

    per_sign = []
    signs_done = 0
    for s in signs:
        per_signer = counts.get(s.id, {})
        total = sum(per_signer.values())
        signers = len(per_signer)
        done = total >= target_clips and signers >= target_signers
        signs_done += int(done)
        per_sign.append(
            {
                "id": s.id,
                "gloss": s.gloss,
                "category": s.category,
                "clips": total,
                "signers": signers,
                "per_signer": per_signer,
                "target_clips": target_clips,
                "target_signers": target_signers,
                "complete": done,
            }
        )
    return {
        "per_sign": per_sign,
        "signs_complete": signs_done,
        "signs_total": len(list(signs)),
        "unknown_clips": unknown,
        "target_clips": target_clips,
        "target_signers": target_signers,
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


def load_clip(path: Path) -> np.ndarray:
    return np.load(path, allow_pickle=False)
