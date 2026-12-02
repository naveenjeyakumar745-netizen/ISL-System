import json
from pathlib import Path
import numpy as np
import onnxruntime as ort

from backend.predictor import ModelBundle
from backend import collection as COL
from backend import features as F
from backend.train import pad_or_window

def main():
    print("=" * 75)
    print("  VERIFYING ORIGINAL 8-SIGN RECOGNITION PIPELINE")
    print("=" * 75)

    bundle = ModelBundle("backend/models/current")
    print(f"Loaded Active Model: {bundle.model_file} ({bundle.model_type})")
    print(f"Total Model Classes: {len(bundle.labels)} -> {bundle.labels}\n")
    assert len(bundle.labels) == 8, f"Expected exactly 8 labels, got {len(bundle.labels)}"

    target_signs = [
        ("037", "HELLO", "signer_real_actions"),
        ("096", "YES", "signer_01"),
        ("097", "NO", "signer_01"),
        ("039", "THANK YOU", "signer_real_actions"),
        ("040", "PLEASE", "signer_01"),
        ("076", "HELP", "signer_01"),
        ("054", "I LOVE YOU", "signer_real_actions"),
        ("100", "GOOD", "signer_01"),
    ]

    print(f"{'ID':<6} {'Expected Sign':<14} {'Source':<22} {'Predicted':<14} {'Confidence':<12} {'Status'}")
    print("-" * 75)

    correct = 0
    total = 0

    for sign_id, expected_gloss, signer in target_signs:
        clips = list(Path(f"data/raw/{signer}/{sign_id}").glob("*.npy"))
        if not clips:
            clips = list(Path(f"data/raw").glob(f"*/{sign_id}/*.npy"))
        if not clips:
            print(f"{sign_id:<6} {expected_gloss:<14} [NO CLIP FOUND]")
            continue

        # Test first 5 clips for each sign to check stability
        sign_correct = 0
        sign_total = 0
        conf_sum = 0.0
        first_pred = None
        first_conf = 0.0

        for p in clips[:10]:
            rows = COL.load_clip(p)
            frames = COL.clip_to_frames(rows)
            wins = pad_or_window(frames, 45, 22)
            if not wins:
                continue
            x = F.extract_window(wins[0])
            top = bundle.top_k(x, k=3)
            pred_gloss, conf = top[0]
            if first_pred is None:
                first_pred = pred_gloss
                first_conf = conf

            if pred_gloss == expected_gloss:
                sign_correct += 1
            conf_sum += conf
            sign_total += 1

        match = (sign_correct >= sign_total // 2)
        if match:
            correct += 1
        total += 1
        avg_conf = (conf_sum / sign_total) * 100 if sign_total > 0 else 0.0
        status = "CORRECT ✓" if match else "MISMATCH ✗"

        print(f"{sign_id:<6} {expected_gloss:<14} {signer:<22} {first_pred:<14} {first_conf*100:>6.1f}% (avg {avg_conf:.1f}%) {status}")

    print("-" * 75)
    print(f"Original 8-Sign Verification Accuracy: {correct}/{total} ({correct/total*100:.1f}%)")
    print("=" * 75)

if __name__ == "__main__":
    main()
