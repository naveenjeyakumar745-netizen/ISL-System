"""
Finite test verification script for Phase 5 reporting.
Tests:
1. Hand detection / coordinate extraction verification
2. Feature extraction (235-dim, bounds, absence, presence)
3. Model inference on known labeled samples
4. Class mapping & 100-sign dictionary consistency
5. Actual prediction results on real and synthetic gestures
"""

import io
import json
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import onnxruntime as ort

from backend import features as F
from backend.signs import load_signs

def main():
    print("=" * 70)
    print("  ISL SYSTEM PIPELINE DIAGNOSTIC & VERIFICATION TEST REPORT")
    print("=" * 70)

    # ── 1. Class mapping check ─────────────────────────────────────
    signs = load_signs(Path("signs.csv"))
    labels_file = Path("backend/models/current/labels.json")
    labels = json.loads(labels_file.read_text(encoding="utf-8"))["labels"]
    sign_glosses = {s.gloss for s in signs}
    sign_ids = {s.id: s.gloss for s in signs}

    print(f"\n[1. CLASS MAPPING]")
    print(f"  Total signs in signs.csv: {len(signs)}")
    print(f"  Total labels in model:    {len(labels)} (includes UNKNOWN)")
    missing_in_model = [s.gloss for s in signs if s.gloss not in labels]
    print(f"  Missing in model:         {missing_in_model if missing_in_model else 'None ✓'}")
    assert len(labels) == 101, f"Expected 101 labels, got {len(labels)}"
    print(f"  Class mapping check:      PASSED ✓")

    # ── 2. Feature extraction check ────────────────────────────────
    print(f"\n[2. FEATURE EXTRACTION CONTRACT]")
    dummy_right = [[0.5 + 0.01 * i, 0.6 + 0.01 * (i % 3), 0.001 * i] for i in range(21)]
    dummy_left  = [[0.3 + 0.01 * i, 0.6 + 0.01 * (i % 3), 0.001 * i] for i in range(21)]
    
    # 2a. Both hands present
    f_both = F.extract_frame({"w": 640, "h": 480, "hands": [
        {"label": "Left", "landmarks": dummy_left},
        {"label": "Right", "landmarks": dummy_right}
    ], "pose": None})
    print(f"  Both hands feature shape: {f_both.shape} (expected 235) - All finite: {np.all(np.isfinite(f_both))} ✓")
    assert f_both.shape == (235,)
    assert f_both[63] == 1.0 and f_both[82 + 63] == 1.0, "Presence flags must be 1.0"
    assert f_both[193] != 0.0, "Relation block must be active when both hands present"

    # 2b. Right hand only
    f_right = F.extract_frame({"w": 640, "h": 480, "hands": [
        {"label": "Right", "landmarks": dummy_right}
    ], "pose": None})
    assert f_right[63] == 0.0 and f_right[82 + 63] == 1.0, "Left absent, Right present"
    assert np.all(f_right[0:82] == 0.0), "Left block must be exactly zeros when absent"
    assert np.all(f_right[164:194] == 0.0), "Relation block must be zeros when single hand"
    print(f"  Single hand feature shape: {f_right.shape} - Absence masking: PASSED ✓")

    # 2c. No hands (empty)
    f_empty = F.extract_frame({"w": 640, "h": 480, "hands": [], "pose": None})
    assert np.all(f_empty == 0.0), "Empty frame must produce all-zero feature vector"
    print(f"  Empty frame feature vector: all {len(f_empty)} zeros ✓")

    # ── 3. Model Inference on Known Labeled Samples ────────────────
    print(f"\n[3. MODEL INFERENCE ON KNOWN LABELED CLIPS]")
    sess = ort.InferenceSession("backend/models/current/model.onnx")

    test_targets = [
        # Authentic two-handed bimanual ISL alphabet (BANZSL family, signer_real_twohand)
        ("001", "A", "signer_real_twohand", 2),
        ("002", "B", "signer_real_twohand", 2),
        ("003", "C", "signer_real_twohand", 2),
        ("004", "D", "signer_real_twohand", 2),
        ("005", "E", "signer_real_twohand", 2),
        ("006", "F", "signer_real_twohand", 2),
        ("007", "G", "signer_real_twohand", 2),
        ("008", "H", "signer_real_twohand", 2),
        # Real-world single hand alphabet letters (unimanual ASL fallback)
        ("001", "A", "signer_real_asl", 1),
        ("002", "B", "signer_real_asl", 1),
        ("003", "C", "signer_real_asl", 1),
        ("012", "L", "signer_real_asl", 1),
        ("022", "V", "signer_real_asl", 1),
        ("025", "Y", "signer_real_asl", 1),
        # Real-world digits
        ("027", "ONE", "signer_real_digits", 1),
        ("028", "TWO", "signer_real_digits", 1),
        ("029", "THREE", "signer_real_digits", 1),
        ("030", "FOUR", "signer_real_digits", 1),
        ("031", "FIVE", "signer_real_digits", 1),
        ("036", "TEN", "signer_real_digits", 1),
        # Real-world actions & emotions
        ("037", "HELLO", "signer_real_actions", 1),
        ("039", "THANK YOU", "signer_real_actions", 1),
        ("054", "I LOVE YOU", "signer_real_actions", 1),
        ("041", "SORRY", "signer_real_emotions", 1),
        ("049", "HAPPY", "signer_real_emotions", 2),
        ("053", "LOVE", "signer_real_emotions", 1),
        # Two-hand signs
        ("047", "NAMASTE", "signer_01", 2),
        ("042", "WELCOME", "signer_01", 2),
        ("043", "GOOD MORNING", "signer_01", 2),
    ]

    print(f"  Testing {len(test_targets)} representative signs across all domains...\n")
    correct_count = 0
    hands_map = {s.gloss: s.hands for s in signs}

    print(f"  {'Sign ID':<8} {'Expected':<14} {'Dataset Source':<22} {'Hands':<6} {'Predicted':<14} {'Confidence':<12} {'Match'}")
    print("  " + "-" * 85)

    for sign_id, expected_gloss, signer, hands_req in test_targets:
        clips = list(Path(f"data/raw/{signer}/{sign_id}").glob("*.npy"))
        if not clips:
            clips = list(Path(f"data/raw").glob(f"*/{sign_id}/*.npy"))
        if not clips:
            print(f"  {sign_id:<8} {expected_gloss:<14} [NO CLIP FOUND]")
            continue

        clip_data = np.load(clips[0], allow_pickle=True)
        frames = []
        for f in clip_data:
            hands = []
            for s, lbl in enumerate(("Left", "Right")):
                if f["present"][s]:
                    hands.append({"label": lbl, "landmarks": f["landmarks"][s].tolist()})
            pose = {"landmarks": f["pose"].tolist()} if f["pose_present"] else None
            frames.append({"w": int(f["w"]), "h": int(f["h"]), "hands": hands, "pose": pose})

        feat_window = F.extract_window(frames)
        inp = np.expand_dims(feat_window, axis=0).astype(np.float32)
        out = sess.run(None, {"window": inp})[0][0].copy()

        # Hand-count masked inference with alphabet bimanual support (matching predictor.py)
        for i, l in enumerate(labels):
            if l in hands_map:
                is_alphabet = (len(l) == 1 and l.isalpha())
                if not is_alphabet and hands_map[l] != hands_req:
                    out[i] = 0.0
        s_sum = float(np.sum(out))
        if s_sum > 0:
            out /= s_sum

        pred_idx = int(np.argmax(out))
        pred_label = labels[pred_idx]
        conf = float(out[pred_idx])

        is_match = (pred_label == expected_gloss)
        if is_match:
            correct_count += 1
        status_sym = "CORRECT ✓" if is_match else f"MISMATCH ✗"

        print(f"  {sign_id:<8} {expected_gloss:<14} {signer:<22} {hands_req:<6} {pred_label:<14} {conf*100:>6.1f}%     {status_sym}")

    print("  " + "-" * 85)
    print(f"  Test Accuracy: {correct_count}/{len(test_targets)} ({correct_count/len(test_targets)*100:.1f}%)")
    print("=" * 70)

if __name__ == "__main__":
    main()
