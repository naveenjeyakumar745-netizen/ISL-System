"""
Standalone evaluation of a trained model dir on its held-out (signer-
independent) test split.

    python backend/evaluate.py                          # current model
    python backend/evaluate.py --model-dir backend/models/foo
    python backend/evaluate.py --alt baseline_rf        # evaluate an alternate
    python backend/evaluate.py --signs-limit 10

Rebuilds the exact windows from raw clips using the split manifest
(splits.json) written during training — same data, same windows, no
re-shuffling, so results are reproducible.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import config as C  # noqa: E402
from backend import train as T  # noqa: E402
from backend.predictor import ModelBundle  # noqa: E402
from backend.signs import load_signs, signs_by_id  # noqa: E402

ALTERNATES = {
    "baseline_rf": {"model_type": "sklearn",
                    "model_file": "baseline_rf.pkl", "input_kind": "pooled"},
    "baseline_svm": {"model_type": "sklearn",
                     "model_file": "baseline_svm.pkl", "input_kind": "pooled"},
}


def rebuild_test_items(
    model_dir: Path,
    window: int,
    window_stride: int,
) -> Tuple[List[T.WindowItem], List[str]]:
    """Re-derive test-split windows from raw clips using splits.json."""
    splits = json.loads((model_dir / "splits.json").read_text(encoding="utf-8"))
    signs = load_signs(C.SIGNERS_CSV)
    signs_by = signs_by_id(signs)

    test_keys = set(splits["test"])
    clips = T.discover_clips()
    items: List[T.WindowItem] = []
    for clip in clips:
        key = f"{clip['sign_id']}|{clip['signer']}"
        if key not in test_keys:
            continue
        rows = T.COL.load_clip(Path(clip["path"]))
        meta = signs_by.get(clip["sign_id"])
        label = meta.gloss if meta else T.UNKNOWN_LABEL
        frames = T.COL.clip_to_frames(rows)
        for w in T.pad_or_window(frames, window, window_stride):
            items.append(
                T.WindowItem(T.F.extract_window(w), label,
                             clip["signer"], clip["sign_id"])
            )
    return items, splits["labels"]


def evaluate_bundle(
    bundle: ModelBundle,
    items: List[T.WindowItem],
    labels: List[str],
    name: str,
    meta_of: Dict,
) -> Dict:
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

    x, y_true = T.stack(items, range(len(items)))
    y_pred = [bundle.top_k(w, k=1)[0][0] for w in x]
    acc = accuracy_score(y_true, y_pred)
    rep = classification_report(y_true, y_pred, labels=labels,
                                output_dict=True, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)

    per_class = {
        lab: {"precision": round(rep[lab]["precision"], 4),
              "recall": round(rep[lab]["recall"], 4),
              "f1": round(rep[lab]["f1-score"], 4),
              "support": int(rep[lab]["support"])}
        for lab in labels if lab in rep
    }
    out = {
        "name": name,
        "accuracy": round(float(acc), 4),
        "n_test": len(y_true),
        "latency": T.benchmark_latency(bundle, bundle.window_t, bundle.feature_dim),
        "by_type": T.accuracy_by(y_true, y_pred, meta_of, lambda s: s.type, labels),
        "by_hands": T.accuracy_by(y_true, y_pred, meta_of,
                                  lambda s: f"{s.hands}_hand", labels),
        "per_class": per_class,
        "failing_signs": sorted(
            [l for l, v in per_class.items() if v["support"] > 0 and v["recall"] < 0.5],
            key=lambda l: per_class[l]["recall"],
        ),
        "top10_confused_pairs": [
            {"a": a, "b": b, "errors": n}
            for a, b, n in T.confused_pairs(cm, labels, k=10)
        ],
    }
    return out


def print_result(res: Dict) -> None:
    print(f"\n  [{res['name']}]  SIGNER-INDEPENDENT TEST ACCURACY: "
          f"{res['accuracy']:.1%}  (n={res['n_test']})")
    for bucket, val in res["by_type"].items():
        print(f"    {bucket:8s}: {val['accuracy']:.1%}  (n={val['n']})")
    for bucket, val in res["by_hands"].items():
        print(f"    {bucket:8s}: {val['accuracy']:.1%}  (n={val['n']})")
    lat = res["latency"]
    print(f"    latency: mean {lat['mean_ms']} ms · p95 {lat['p95_ms']} ms")
    if res["top10_confused_pairs"]:
        print("    top confused pairs:")
        for p in res["top10_confused_pairs"][:5]:
            print(f"      {p['a']} <-> {p['b']}  ({p['errors']} errors)")
    if res["failing_signs"]:
        print(f"    FAILING SIGNS (recall < 50%): {', '.join(res['failing_signs'])}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Evaluate a trained ISL model")
    p.add_argument("--model-dir", default=str(C.MODEL_DIR))
    p.add_argument("--alt", default="", choices=sorted(ALTERNATES),
                   help="evaluate this alternate instead of the primary model")
    p.add_argument("--window", type=int, default=0,
                   help="override window length (default: from splits.json)")
    p.add_argument("--out", default="", help="write metrics JSON here")
    args = p.parse_args(argv)

    model_dir = Path(args.model_dir)
    if not (model_dir / "splits.json").exists():
        print(f"No split manifest in {model_dir} — train first "
              f"(python backend/train.py)")
        return 2

    splits = json.loads((model_dir / "splits.json").read_text(encoding="utf-8"))
    window = args.window or int(splits.get("window", C.WINDOW_T))
    window_stride = int(splits.get("window_stride", max(1, window // 2)))

    print(f"[eval] rebuilding test windows from {C.RAW_DIR} (window={window}) …")
    items, labels = rebuild_test_items(model_dir, window, window_stride)
    if not items:
        print("No test windows rebuilt — raw data missing or moved?")
        return 2
    print(f"[eval] {len(items)} test windows, {len(labels)} classes")

    if args.alt:
        alt = ALTERNATES[args.alt]
        meta = {**alt, "labels": labels, "feature_dim": T.F.FEATURE_DIM,
                "window_t": window, "name": args.alt}
        if not (model_dir / alt["model_file"]).exists():
            print(f"Alternate {alt['model_file']} not found in {model_dir}")
            return 2
        bundle = ModelBundle(model_dir, meta=meta)
        name = args.alt
    else:
        bundle = ModelBundle(model_dir)
        name = bundle.meta.get("name", bundle.model_type)

    meta_of = {s.gloss: s for s in load_signs(C.SIGNERS_CSV)}
    res = evaluate_bundle(bundle, items, labels, name, meta_of)

    print("\n" + "=" * 66)
    print_result(res)
    print("=" * 66)

    out_path = Path(args.out) if args.out else model_dir / f"eval_{name}.json"
    out_path.write_text(json.dumps(res, indent=2), "utf-8")
    print(f"[eval] wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
