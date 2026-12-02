"""
Idle / no-false-trigger verification.

Replays recorded IDLE/UNKNOWN clips through the exact serving pipeline
(features -> sliding window -> smoothing -> word gate) and counts emitted
word triggers. Zero triggers = no words were invented while nobody signed.

    python backend/verify_idle.py
    python backend/verify_idle.py --model-dir backend/models/current
    python backend/verify_idle.py --sign-id _unknown --max-clips 50

Exit codes: 0 = zero triggers, 1 = false trigger(s) emitted,
            2 = nothing to verify (no model / no idle clips).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config as C  # noqa: E402
from backend import collection as COL  # noqa: E402
from backend.predictor import (  # noqa: E402
    SlidingWindowPredictor,
    WordGate,
    try_load_bundle,
)


def collect_clips(sign_id: str, limit: int) -> List[Path]:
    if not C.RAW_DIR.exists():
        return []
    clips = sorted(C.RAW_DIR.glob(f"*/{sign_id}/*.npy"))
    return clips[:limit] if limit > 0 else clips


def verify_clip(path: Path, bundle) -> Dict[str, object]:
    """Feed one clip through a fresh predictor; return what it emitted."""
    rows = COL.load_clip(path)
    frames = COL.clip_to_frames(rows)
    gate = WordGate(
        threshold=C.CONFIDENCE_THRESHOLD,
        k=C.K_CONSECUTIVE,
        cooldown_ms=C.COOLDOWN_MS,
    )
    pred = SlidingWindowPredictor(
        bundle=bundle,
        window_t=C.WINDOW_T,
        stride=C.WINDOW_STRIDE,
        frame_mirrored=C.FRAME_MIRRORED,
        smoother_n=C.SMOOTHING_WINDOW,
        gate=gate,
    )
    triggers: List[Dict[str, object]] = []
    latencies: List[float] = []
    for i, frame in enumerate(frames):
        out = pred.feed(frame)
        if out.get("latency_ms"):
            latencies.append(float(out["latency_ms"]))
        if out.get("trigger"):
            triggers.append({
                "frame": i,
                "word": out["trigger"],
                "confidence": out.get("confidence"),
            })
    return {
        "clip": str(path.relative_to(C.ROOT)) if path.is_relative_to(C.ROOT)
        else str(path),
        "frames": len(frames),
        "triggers": triggers,
        "mean_latency_ms": round(sum(latencies) / len(latencies), 2)
        if latencies else None,
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Replay idle footage; fail if any word was emitted")
    p.add_argument("--model-dir", default=str(C.MODEL_DIR))
    p.add_argument("--sign-id", default="_unknown",
                   help="clip directory to replay (default: _unknown)")
    p.add_argument("--max-clips", type=int, default=0,
                   help="limit number of clips (0 = all)")
    args = p.parse_args(argv)

    bundle = try_load_bundle(args.model_dir)
    if bundle is None:
        print("No trained model - record data and run: python backend/train.py")
        return 2

    clips = collect_clips(args.sign_id, args.max_clips)
    if not clips:
        print(f"No clips under {C.RAW_DIR}/*/{args.sign_id}/ - record some "
              "IDLE/UNKNOWN footage via /collect first.")
        return 2

    print(f"[idle-test] {len(clips)} clip(s) - model={args.model_dir} - "
          f"window={C.WINDOW_T} stride={C.WINDOW_STRIDE} "
          f"gate>={C.CONFIDENCE_THRESHOLD}x{C.K_CONSECUTIVE}")

    total_frames = 0
    total_triggers: List[Dict[str, object]] = []
    per_clip_rows = []
    for clip in clips:
        res = verify_clip(clip, bundle)
        total_frames += res["frames"]
        total_triggers.extend(res["triggers"])
        mark = "OK  " if not res["triggers"] else "FAIL"
        detail = "" if not res["triggers"] else \
            f"  emitted: {', '.join(str(t['word']) for t in res['triggers'])}"
        per_clip_rows.append(f"  [{mark}] {res['clip']} "
                             f"({res['frames']} frames){detail}")

    print("\n".join(per_clip_rows))
    print("-" * 60)
    print(f"  frames replayed : {total_frames}")
    print(f"  false triggers  : {len(total_triggers)}")
    if total_triggers:
        words: Dict[str, int] = {}
        for t in total_triggers:
            words[str(t["word"])] = words.get(str(t["word"]), 0) + 1
        print(f"  words emitted   : {words}")
        print("  RESULT: FAIL - words were emitted on idle footage. "
              "Raise ISL_CONF_THRESHOLD and/or record more idle clips, "
              "then retrain.")
        return 1
    print("  RESULT: PASS - no words emitted while idle.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
