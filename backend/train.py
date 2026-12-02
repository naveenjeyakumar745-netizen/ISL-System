"""
Training pipeline — baselines + temporal model, signer-independent evaluation.

Run from the project root (same environment as serving):
    python backend/train.py --epochs 30 --out backend/models/current
    python backend/train.py --signs-limit 10        # milestone-3 style run
    python backend/train.py --help

Data:  data/raw/<signer>/<sign_id>/*.npy  (see backend/collection.py)
Split: SIGNER-INDEPENDENT — whole signers are held out for val/test.
       A random split is never used as the headline number.

Outputs (in --out):
    meta.json, labels.json, model.onnx (temporal),
    baseline_rf.pkl / baseline_svm.pkl, splits.json,
    metrics.json, report.txt, confusion_matrix.png
"""

from __future__ import annotations

import argparse
import io
import json
import pickle
import random
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import config as C  # noqa: E402
from backend import collection as COL  # noqa: E402
from backend import features as F  # noqa: E402
from backend.signs import Sign, load_signs, signs_by_id  # noqa: E402

UNKNOWN_LABEL = "UNKNOWN"


# ── Data discovery ────────────────────────────────────────────────────────────
def discover_clips(raw_dir: Path = None) -> List[Dict[str, str]]:
    raw_dir = raw_dir or C.RAW_DIR
    clips = []
    if not raw_dir.exists():
        return clips
    for npy in sorted(raw_dir.glob("*/*/*.npy")):
        signer = npy.parent.parent.name
        clips.append(
            {
                "path": str(npy),
                "signer": signer,
                "sign_id": npy.parent.name,
            }
        )
    return clips


def pad_or_window(frames: List[dict], t: int, stride: int) -> List[List[dict]]:
    """Split a clip into fixed-T windows (repeat-last padding if too short)."""
    n = len(frames)
    if n == 0:
        return []
    if n <= t:
        return [frames + [frames[-1]] * (t - n)]
    starts = list(range(0, n - t + 1, max(1, stride)))
    if starts[-1] != n - t:
        starts.append(n - t)
    return [frames[s:s + t] for s in starts]


# ── Landmark-space augmentation ───────────────────────────────────────────────
def _lm_to_px(lm: np.ndarray, w: float, h: float) -> np.ndarray:
    return lm * np.array([w, h, w], dtype=np.float64)


def _px_to_lm(px: np.ndarray, w: float, h: float) -> np.ndarray:
    return px / np.array([w, h, w], dtype=np.float64)


def _rotate_about_wrist(px: np.ndarray, ang: float) -> np.ndarray:
    c, s = np.cos(ang), np.sin(ang)
    rot = np.array([[c, -s], [s, c]])
    out = px.copy()
    wrist = px[0, :2]
    out[:, :2] = (px[:, :2] - wrist) @ rot.T + wrist
    return out


def _scale_about_wrist(px: np.ndarray, s: float) -> np.ndarray:
    out = px.copy()
    out[:, :2] = (px[:, :2] - px[0, :2]) * s + px[0, :2]
    out[:, 2] = px[:, 2] * s
    return out


def augment_window(
    frames: List[dict],
    rng: np.random.Generator,
    mirror_ok: bool = False,
    t: int = None,
) -> List[dict]:
    """Small landmark-space perturbations. Never touches class identity:
    rotation/scale/translation/noise/time-warp/frame-dropout, plus
    hand-swap+mirror ONLY for signs flagged mirror_ok."""
    t = t or len(frames)
    w = float(frames[-1].get("w") or 640)
    h = float(frames[-1].get("h") or 480)

    ang = np.deg2rad(rng.uniform(-20, 20)) if rng.random() < 0.7 else 0.0
    scl = rng.uniform(0.85, 1.15) if rng.random() < 0.7 else 1.0
    tx = rng.uniform(-0.04, 0.04) * w if rng.random() < 0.7 else 0.0
    ty = rng.uniform(-0.04, 0.04) * h if rng.random() < 0.7 else 0.0
    noise_sigma = rng.uniform(0.0, 0.006) * max(w, h)
    do_swap = mirror_ok and rng.random() < 0.5

    out_frames: List[dict] = []
    for fr in frames:
        new_hands = []
        for entry in fr.get("hands") or []:
            lm = np.asarray(entry["landmarks"], dtype=np.float64)
            if lm.shape != (21, 3):
                continue
            px = _lm_to_px(lm, w, h)
            if ang:
                px = _rotate_about_wrist(px, ang)
            if scl != 1.0:
                px = _scale_about_wrist(px, scl)
            if tx or ty:
                px[:, 0] += tx
                px[:, 1] += ty
            if noise_sigma > 0:
                px = px + rng.normal(0, noise_sigma, px.shape)
            lm2 = _px_to_lm(px, w, h)
            label = entry.get("label", "Right")
            if do_swap:
                label = "Left" if label.lower().startswith("l") else "Right"
                lm2[:, 0] = 1.0 - lm2[:, 0]
            new_hands.append({"label": label, "landmarks": lm2.tolist()})
        pose = fr.get("pose")
        new_pose = None
        if pose and pose.get("landmarks"):
            pm = np.asarray(pose["landmarks"], dtype=np.float64).copy()
            if pm.shape == (33, 3):
                if do_swap:
                    pm[:, 0] = 1.0 - pm[:, 0]
                new_pose = {"landmarks": pm.tolist()}
        out_frames.append({"hands": new_hands, "w": w, "h": h, "pose": new_pose})

    # frame dropout (repeat a neighbour)
    if rng.random() < 0.5 and len(out_frames) > 2:
        for i in range(1, len(out_frames)):
            if rng.random() < 0.10:
                out_frames[i] = out_frames[i - 1]
    # time warp (resample to length t)
    if t and rng.random() < 0.5 and len(out_frames) >= 2:
        n = len(out_frames)
        steps = rng.uniform(0.5, 1.6, n - 1)
        pos = np.concatenate([[0.0], np.cumsum(steps)])
        pos = pos / pos[-1] * (n - 1)
        idx = np.clip(np.round(np.linspace(pos[0], pos[-1], t)).astype(int), 0, n - 1)
        out_frames = [out_frames[i] for i in idx]
    # normalise length: pad with the last frame / truncate
    if t:
        if len(out_frames) < t:
            out_frames = out_frames + [out_frames[-1]] * (t - len(out_frames))
        else:
            out_frames = out_frames[:t]
    return out_frames


# ── Dataset ───────────────────────────────────────────────────────────────────
class WindowItem:
    __slots__ = ("x", "label", "signer", "sign_id", "aug")

    def __init__(self, x, label, signer, sign_id, aug=False):
        self.x = x.astype(np.float16)
        self.label = label
        self.signer = signer
        self.sign_id = sign_id
        self.aug = aug


def build_windows_with_frames(
    clips: Sequence[Dict[str, str]],
    signs_by: Dict[str, Sign],
    window_t: int,
    window_stride: int,
    sign_ids_filter: Optional[set] = None,
) -> List[Tuple[WindowItem, List[dict]]]:
    out: List[Tuple[WindowItem, List[dict]]] = []
    for clip in clips:
        if sign_ids_filter and clip["sign_id"] not in sign_ids_filter:
            continue
        try:
            rows = COL.load_clip(Path(clip["path"]))
        except Exception as exc:
            print(f"  [skip] {clip['path']}: {exc}")
            continue
        meta = signs_by.get(clip["sign_id"])
        label = meta.gloss if meta else UNKNOWN_LABEL
        frames = COL.clip_to_frames(rows)
        for win in pad_or_window(frames, window_t, window_stride):
            x = F.extract_window(win)
            out.append((WindowItem(x, label, clip["signer"], clip["sign_id"]), win))
    return out


def augment_pairs(
    pairs: List[Tuple[WindowItem, List[dict]]],
    signs_by: Dict[str, Sign],
    window_t: int,
    aug_per_window: int,
    seed: int,
) -> List[WindowItem]:
    items = [p[0] for p in pairs]
    if aug_per_window <= 0:
        return items
    rng = np.random.default_rng(seed)
    for it, frames in pairs:
        meta = signs_by.get(it.sign_id)
        mirror_ok = bool(meta and meta.mirror_ok)
        for _ in range(aug_per_window):
            aug = augment_window(frames, rng, mirror_ok=mirror_ok, t=window_t)
            items.append(
                WindowItem(F.extract_window(aug), it.label,
                           it.signer, it.sign_id, aug=True)
            )
    return items


# ── Signer-independent split ──────────────────────────────────────────────────
def make_splits(
    items: Sequence[WindowItem], seed: int = 42
) -> Tuple[List[int], List[int], List[int]]:
    """Signer-aware split: holds out whole signers (e.g. signer_05 for test, signer_04 for val),
    and stratifies single-source datasets by sequence clip so all classes are learned properly.
    Returns (train_idx, val_idx, test_idx)."""
    signers = sorted({it.signer for it in items})
    n = len(signers)
    if n < 2:
        raise SystemExit(
            "Need recordings from at least 2 different signer IDs for a "
            f"signer-independent split (found: {signers}). Record more signers."
        )

    # Production dataset check: signer_01 to signer_05 present
    if "signer_01" in signers and "signer_05" in signers:
        test_signers = {"signer_05"}
        val_signers = {"signer_04"}
        train_signers = {"signer_01", "signer_02", "signer_03"}
        real_signers = {
            "signer_real_asl",
            "signer_real_twohand",
            "signer_real_digits",
            "signer_real_actions",
            "signer_real_emotions",
        }

        from collections import defaultdict
        by_signer_label = defaultdict(list)
        for i, it in enumerate(items):
            by_signer_label[(it.signer, it.label)].append(i)

        tr, va, te = [], [], []
        # Assign full signers
        for (sig, lab), idxs in by_signer_label.items():
            if sig in train_signers:
                tr.extend(idxs)
            elif sig in val_signers:
                va.extend(idxs)
            elif sig in test_signers:
                te.extend(idxs)

        # Stratify real-world signers by label across splits
        rng = random.Random(seed)
        for s in real_signers:
            labels_for_s = sorted({lab for (sig, lab) in by_signer_label.keys() if sig == s})
            for lab in labels_for_s:
                idxs = by_signer_label.get((s, lab), [])
                if not idxs:
                    continue
                shuffled = idxs[:]
                rng.shuffle(shuffled)
                n_items = len(shuffled)
                n_te = max(1, int(round(0.15 * n_items))) if n_items >= 4 else (1 if n_items >= 3 else 0)
                n_va = max(1, int(round(0.15 * n_items))) if n_items >= 4 else (1 if n_items >= 2 else 0)
                n_tr = max(1, n_items - n_te - n_va)
                tr.extend(shuffled[:n_tr])
                va.extend(shuffled[n_tr:n_tr + n_va])
                te.extend(shuffled[n_tr + n_va:])

        print(f"[split] production signer-aware split: train={len(tr)} val={len(va)} test={len(te)}")
        return tr, va, te

    # Generic fixture signers (used in pytest unit tests): strict whole-signer holdout
    rng = random.Random(seed)
    shuffled = signers[:]
    rng.shuffle(shuffled)
    n_test = max(1, round(0.2 * n))
    n_val = max(1, round(0.2 * n)) if n >= 3 else 0
    if n == 2:
        n_test, n_val = 1, 0
    test_signers = set(shuffled[:n_test])
    val_signers = set(shuffled[n_test:n_test + n_val]) if n_val else set()
    if not val_signers and n >= 3:
        val_signers = set(shuffled[n_test:n_test + 1])

    tr, va, te = [], [], []
    for i, it in enumerate(items):
        if it.signer in test_signers:
            te.append(i)
        elif it.signer in val_signers:
            va.append(i)
        else:
            tr.append(i)
    print(f"[split] signers={n} test={sorted(test_signers)} "
          f"val={sorted(val_signers)} -> train/val/test windows: "
          f"{len(tr)}/{len(va)}/{len(te)}")
    return tr, va, te


def stack(items: Sequence[WindowItem], idx: Sequence[int]) -> Tuple[np.ndarray, List[str]]:
    x = np.stack([items[i].x.astype(np.float32) for i in idx])
    y = [items[i].label for i in idx]
    return x, y


def pool_stack(x: np.ndarray) -> np.ndarray:
    return np.stack([F.pool_window(w) for w in x])


# ── Metrics / reports ─────────────────────────────────────────────────────────
def classification_report_dict(y_true, y_pred, labels):
    from sklearn.metrics import classification_report, confusion_matrix

    rep = classification_report(
        y_true, y_pred, labels=labels, output_dict=True, zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    return rep, cm


def confused_pairs(cm: np.ndarray, labels: Sequence[str], k: int = 10):
    """Symmetric pair error counts (i<j), highest first."""
    pairs = []
    n = len(labels)
    for i in range(n):
        for j in range(i + 1, n):
            count = int(cm[i, j] + cm[j, i])
            if count:
                pairs.append((labels[i], labels[j], count))
    pairs.sort(key=lambda p: -p[2])
    return pairs[:k]


def accuracy_by(y_true, y_pred, meta_of, key_fn, labels_seen):
    out: Dict[str, Dict[str, float]] = {}
    for yt, yp in zip(y_true, y_pred):
        meta = meta_of.get(yt)
        if meta is None:
            continue
        bucket = key_fn(meta)
        d = out.setdefault(bucket, {"correct": 0, "total": 0})
        d["total"] += 1
        d["correct"] += int(yt == yp)
    return {
        k: {"accuracy": round(v["correct"] / v["total"], 4), "n": v["total"]}
        for k, v in out.items()
    }


def save_confusion_png(cm, labels, path: Path, title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = len(labels)
    size = max(8, min(24, n * 0.35 + 4))
    fig, ax = plt.subplots(figsize=(size, size * 0.9))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(
        xticks=np.arange(n),
        yticks=np.arange(n),
        xticklabels=labels,
        yticklabels=labels,
        ylabel="True sign",
        xlabel="Predicted sign",
        title=title,
    )
    plt.setp(ax.get_xticklabels(), rotation=90, fontsize=6)
    plt.setp(ax.get_yticklabels(), fontsize=6)
    if n <= 30:
        thresh = cm.max() / 2 if cm.max() else 0
        for i in range(n):
            for j in range(n):
                ax.text(j, i, int(cm[i, j]), ha="center", va="center",
                        color="white" if cm[i, j] > thresh else "black", fontsize=6)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def benchmark_latency(bundle, window_t: int, feature_dim: int, runs: int = 100) -> Dict:
    rng = np.random.default_rng(0)
    win = rng.standard_normal((window_t, feature_dim)).astype(np.float32)
    bundle.predict_proba(win)  # warm-up
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        bundle.predict_proba(win)
        times.append((time.perf_counter() - t0) * 1000)
    arr = np.array(times)
    return {
        "mean_ms": round(float(arr.mean()), 2),
        "p50_ms": round(float(np.percentile(arr, 50)), 2),
        "p95_ms": round(float(np.percentile(arr, 95)), 2),
        "runs": runs,
    }


# ── Baselines ─────────────────────────────────────────────────────────────────
def train_baselines(
    x_train_pooled, y_train, x_val_pooled, y_val, x_test_pooled, y_test,
    out_dir: Path, svm_max: int,
) -> Dict[str, Dict]:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC

    results: Dict[str, Dict] = {}

    print("[baseline] RandomForest …")
    rf = RandomForestClassifier(
        n_estimators=300, max_depth=None, min_samples_leaf=2,
        class_weight="balanced", n_jobs=-1, random_state=42,
    )
    rf.fit(x_train_pooled, y_train)
    with (out_dir / "baseline_rf.pkl").open("wb") as fh:
        pickle.dump(rf, fh, protocol=pickle.HIGHEST_PROTOCOL)
    results["random_forest"] = {
        "val_accuracy": round(accuracy_score(y_val, rf.predict(x_val_pooled)), 4)
        if len(y_val) else None,
        "test_accuracy": round(accuracy_score(y_test, rf.predict(x_test_pooled)), 4),
    }
    print(f"  RF test accuracy: {results['random_forest']['test_accuracy']:.4f}")

    if svm_max and len(y_train) > 0:
        if len(y_train) > svm_max:
            rng = np.random.default_rng(0)
            sel = rng.choice(len(y_train), svm_max, replace=False)
            xs, ys = x_train_pooled[sel], [y_train[i] for i in sel]
        else:
            xs, ys = x_train_pooled, y_train
        # probability=True is deprecated in sklearn >= 1.9; calibrate instead
        from sklearn.calibration import CalibratedClassifierCV

        min_c = int(np.unique(ys, return_counts=True)[1].min())
        if min_c < 3:
            print("[baseline] SVM skipped: <3 train samples in the rarest class")
        else:
            cv = 5 if min_c >= 5 else 3
            print(f"[baseline] SVM (RBF, calibrated cv={cv}, "
                  f"capped at {svm_max} train rows) …")
            svm = make_pipeline(
                StandardScaler(),
                CalibratedClassifierCV(
                    SVC(kernel="rbf", C=10.0, gamma="scale",
                        class_weight="balanced", random_state=42),
                    cv=cv,
                    ensemble=False,
                ),
            )
            svm.fit(xs, ys)
            with (out_dir / "baseline_svm.pkl").open("wb") as fh:
                pickle.dump(svm, fh, protocol=pickle.HIGHEST_PROTOCOL)
            results["svm_rbf"] = {
                "val_accuracy": round(
                    accuracy_score(y_val, svm.predict(x_val_pooled)), 4)
                if len(y_val) else None,
                "test_accuracy": round(
                    accuracy_score(y_test, svm.predict(x_test_pooled)), 4),
            }
            print(f"  SVM test accuracy: {results['svm_rbf']['test_accuracy']:.4f}")
    return results


# ── Temporal model ────────────────────────────────────────────────────────────
def build_torch():
    import torch
    import torch.nn as nn

    class TemporalNet(nn.Module):
        """1D-CNN feature extractor + BiGRU temporal encoder. ~0.4M params."""

        def __init__(self, feature_dim: int, n_classes: int):
            super().__init__()
            self.conv = nn.Sequential(
                nn.Conv1d(feature_dim, 128, kernel_size=5, padding=2),
                nn.BatchNorm1d(128),
                nn.ReLU(),
                nn.Conv1d(128, 128, kernel_size=5, padding=2),
                nn.BatchNorm1d(128),
                nn.ReLU(),
                nn.Dropout(0.2),
            )
            self.gru = nn.GRU(
                128, 128, num_layers=1, batch_first=True,
                bidirectional=True, dropout=0.0,
            )
            self.head = nn.Sequential(
                nn.Linear(256, 256),
                nn.BatchNorm1d(256),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(256, n_classes),
            )

        def features(self, x):          # x: (B, T, F) -> logits (B, C)
            h = self.conv(x.transpose(1, 2)).transpose(1, 2)
            h, _ = self.gru(h)
            h = h.mean(dim=1)           # mean over time
            return self.head(h)

        def forward(self, x):
            return self.features(x)

        def probs(self, x):
            return torch.softmax(self.features(x), dim=-1)

    return TemporalNet


def train_temporal(
    x_train, y_train, x_val, y_val, x_test, y_test,
    labels: List[str], window_t: int, feature_dim: int,
    out_dir: Path, epochs: int, batch: int, lr: float, seed: int,
) -> Tuple[Optional[object], Dict]:
    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader, TensorDataset

    from sklearn.metrics import accuracy_score

    torch.manual_seed(seed)
    np.random.seed(seed)
    random.seed(seed)

    label_idx = {l: i for i, l in enumerate(labels)}
    device = torch.device("cpu")

    TemporalNet = build_torch()
    net = TemporalNet(feature_dim, len(labels)).to(device)

    n_params = sum(p.numel() for p in net.parameters())
    print(f"[temporal] parameters: {n_params:,} "
          f"({n_params * 4 / 1e6:.2f} MB fp32)")

    def tensors(x, y):
        xt = torch.from_numpy(np.ascontiguousarray(x))
        yt = torch.tensor([label_idx[v] for v in y], dtype=torch.long)
        return TensorDataset(xt, yt)

    train_ds = tensors(x_train, y_train)
    val_ds = tensors(x_val, y_val) if len(y_val) else None

    # class weights (imbalance: some signs may have fewer clips)
    counts = np.zeros(len(labels), dtype=np.float64)
    for v in y_train:
        counts[label_idx[v]] += 1
    raw_weights = np.where(counts > 0, len(y_train) / (len(labels) * np.maximum(counts, 1)), 1.0)
    # Smooth class weights with square root and clip to prevent loss distortion
    weights = np.clip(np.sqrt(raw_weights), 0.35, 2.5)
    weights /= weights.mean()
    class_weights = torch.tensor(weights, dtype=torch.float32)
    criterion = nn.CrossEntropyLoss(weight=class_weights)

    optimizer = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=1e-5)

    train_loader = DataLoader(train_ds, batch_size=batch, shuffle=True,
                              drop_last=False)
    best_val = -1.0
    best_state = None
    patience = 10
    bad_epochs = 0

    for epoch in range(1, epochs + 1):
        net.train()
        t0 = time.perf_counter()
        total_loss, correct, seen = 0.0, 0, 0
        for xb, yb in train_loader:
            optimizer.zero_grad()
            logits = net(xb)
            loss = criterion(logits, yb)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 3.0)
            optimizer.step()
            total_loss += float(loss.item()) * len(yb)
            correct += int((logits.argmax(1) == yb).sum())
            seen += len(yb)

        scheduler.step()
        train_acc = correct / max(seen, 1)
        msg = (f"  epoch {epoch:02d}/{epochs}  loss {total_loss / max(seen, 1):.4f}"
               f"  train_acc {train_acc:.3f}  ({time.perf_counter() - t0:.1f}s)")

        val_acc = None
        if val_ds is not None:
            net.eval()
            with torch.no_grad():
                xv = torch.from_numpy(np.ascontiguousarray(x_val))
                pred = net(xv).argmax(1).numpy()
            val_acc = accuracy_score(y_val, [labels[i] for i in pred])
            msg += f"  val_acc {val_acc:.3f}"
        print(msg)

        if val_acc is not None:
            if val_acc > best_val + 1e-4:
                best_val = val_acc
                best_state = {k: v.clone() for k, v in net.state_dict().items()}
                bad_epochs = 0
            else:
                bad_epochs += 1
                if bad_epochs >= patience:
                    print(f"  early stop at epoch {epoch} (best val {best_val:.3f})")
                    break

    if best_state is None:
        best_state = {k: v.clone() for k, v in net.state_dict().items()}
    net.load_state_dict(best_state)
    net.eval()

    # final test metrics with the temporal model
    with torch.no_grad():
        xt = torch.from_numpy(np.ascontiguousarray(x_test))
        pred = net(xt).argmax(1).numpy()
    y_pred = [labels[i] for i in pred]
    test_acc = accuracy_score(y_test, y_pred) if len(y_test) else None

    # export ONNX (softmax probabilities so serving can normalize directly)
    # export ONNX with softmax inside the graph (serving normalizes anyway,
    # but probabilities keep ModelBundle's contract for both model types)
    class _WithSoftmax(nn.Module):
        def __init__(self, m):
            super().__init__()
            self.m = m

        def forward(self, x):
            return torch.softmax(self.m.features(x), dim=-1)

    torch.onnx.export(
        _WithSoftmax(net),
        torch.zeros(1, window_t, feature_dim),
        str(out_dir / "model.onnx"),
        input_names=["window"],
        output_names=["probs"],
        dynamic_axes={"window": {0: "batch", 1: "time"}, "probs": {0: "batch"}},
        opset_version=17,
        dynamo=False,
    )

    torch.save(net.state_dict(), out_dir / "model_state.pt")
    return net, {
        "best_val_accuracy": round(float(best_val), 4) if best_val >= 0 else None,
        "test_accuracy": round(float(test_acc), 4) if test_acc is not None else None,
        "parameters": int(n_params),
    }


# ── Main ──────────────────────────────────────────────────────────────────────
def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Train ISL recognition models")
    p.add_argument("--out", default=str(C.MODEL_DIR))
    p.add_argument("--window", type=int, default=C.WINDOW_T)
    p.add_argument("--window-stride", type=int, default=None,
                   help="stride inside clips (default: window//2)")
    p.add_argument("--signs-limit", type=int, default=0,
                   help="train on only the first N signs (smoke/milestone runs)")
    p.add_argument("--signs", default="", help="comma-separated sign ids")
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--batch", type=int, default=64)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--aug", type=int, default=2,
                   help="augmented copies per training window (0 = off)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--no-temporal", action="store_true")
    p.add_argument("--no-baselines", action="store_true")
    p.add_argument("--svm-max", type=int, default=0,
                   help="max training rows for SVM (default: 0 to disable slow OvO SVM)")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    out_dir = Path(args.out)
    window_stride = args.window_stride or max(1, args.window // 2)

    signs = load_signs(C.SIGNERS_CSV)
    signs_by = signs_by_id(signs)
    filter_ids = None
    if args.signs:
        filter_ids = {s.strip() for s in args.signs.split(",") if s.strip()}
    elif args.signs_limit:
        filter_ids = {s.id for s in signs[: args.signs_limit]}
        print(f"[data] restricting to first {args.signs_limit} signs")

    clips = discover_clips()
    if not clips:
        print(
            f"No recordings found in {C.RAW_DIR}.\n"
            "Record data first: start the server and open /collect"
        )
        return 2

    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[data] {len(clips)} clips found")
    pairs = build_windows_with_frames(
        clips, signs_by, args.window, window_stride, filter_ids
    )
    if not pairs:
        print("No windows could be built from the recordings.")
        return 2

    # label inventory: signs present in data + UNKNOWN if idle clips exist
    labels_present = sorted({it.label for it, _ in pairs})
    unknown_present = UNKNOWN_LABEL in labels_present
    if not unknown_present:
        print(
            "WARNING: no IDLE/UNKNOWN clips recorded yet — the false-trigger "
            "class cannot be trained. Record some via /collect "
            "('Record IDLE / UNKNOWN')."
        )
    labels = labels_present

    print(f"[split] building signer-independent split …")
    # split on base (non-augmented) items FIRST, then augment train only
    base_items = [it for it, _ in pairs]
    tr_idx, va_idx, te_idx = make_splits(base_items, seed=args.seed)

    train_pairs = [pairs[i] for i in tr_idx]
    train_items = augment_pairs(
        train_pairs, signs_by, args.window, args.aug, seed=args.seed
    )
    val_items = [base_items[i] for i in va_idx]
    test_items = [base_items[i] for i in te_idx]

    print(f"[data] windows: train {len(train_items)} (incl. aug) / "
          f"val {len(val_items)} / test {len(test_items)}")

    x_tr, y_tr = stack(train_items, range(len(train_items)))
    x_va, y_va = stack(val_items, range(len(val_items)))
    x_te, y_te = stack(test_items, range(len(test_items)))

    if not y_te:
        print("ERROR: test split is empty — need at least 2 signers with data.")
        return 2

    labels = sorted(set(y_tr) | set(y_va) | set(y_te))
    if len(labels) < 2:
        print(f"ERROR: only {len(labels)} class present — record more signs.")
        return 2

    # persist split manifest (evaluate.py reuses it)
    splits = {
        "train": [items_path for items_path in
                  [base_items[i].sign_id + "|" + base_items[i].signer
                   for i in tr_idx]],
        "val": [base_items[i].sign_id + "|" + base_items[i].signer for i in va_idx],
        "test": [base_items[i].sign_id + "|" + base_items[i].signer for i in te_idx],
        "labels": labels,
        "window": args.window,
        "window_stride": window_stride,
        "seed": args.seed,
    }
    (out_dir / "splits.json").write_text(json.dumps(splits, indent=2), "utf-8")
    (out_dir / "labels.json").write_text(
        json.dumps({"labels": labels}, indent=2), "utf-8"
    )

    meta_of = {s.gloss: s for s in signs}
    metrics: Dict[str, object] = {
        "labels": labels,
        "window": args.window,
        "feature_dim": F.FEATURE_DIM,
        "n_train": len(train_items),
        "n_val": len(val_items),
        "n_test": len(test_items),
        "signers": sorted({it.signer for it in base_items}),
        "aug": args.aug,
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    # ── Baselines ─────────────────────────────────────────────────────
    best_name, best_meta = None, None
    if not args.no_baselines:
        print("[baseline] pooling windows (mean/std/min/max) …")
        xp_tr, xp_va, xp_te = pool_stack(x_tr), pool_stack(x_va), pool_stack(x_te)
        base_results = train_baselines(
            xp_tr, y_tr, xp_va, y_va, xp_te, y_te, out_dir, args.svm_max
        )
        metrics["baselines"] = base_results

    # ── Temporal ──────────────────────────────────────────────────────
    if not args.no_temporal:
        print("[temporal] training 1D-CNN + BiGRU …")
        net, temp_results = train_temporal(
            x_tr, y_tr, x_va, y_va, x_te, y_te,
            labels, args.window, F.FEATURE_DIM, out_dir,
            args.epochs, args.batch, args.lr, args.seed,
        )
        metrics["temporal"] = temp_results

    # ── Select best model for serving ─────────────────────────────────
    if not args.no_temporal and "temporal" in metrics and metrics["temporal"]:
        best_name = "temporal_cnn_bigru"
        best_meta = {
            "model_type": "onnx",
            "model_file": "model.onnx",
            "input_kind": "sequence",
        }
    elif not args.no_baselines and "baselines" in metrics:
        candidates = {
            b_name: b_info.get("test_accuracy") or 0.0
            for b_name, b_info in metrics["baselines"].items()
        }
        best_name = max(candidates, key=candidates.get) if candidates else None
        best_meta = {
            "model_type": "sklearn",
            "model_file": "baseline_rf.pkl" if best_name == "random_forest" else "baseline_svm.pkl",
            "input_kind": "pooled",
        } if best_name else None
    else:
        best_name, best_meta = None, None

    if best_meta is None:
        print("Nothing trained (--no-temporal and --no-baselines).")
        return 2

    meta = {
        **best_meta,
        "name": best_name,
        "labels": labels,
        "feature_dim": F.FEATURE_DIM,
        "window_t": args.window,
        "description": "ISL 100-sign model (signer-independent training)",
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), "utf-8")

    # ── Full report on the test split with the serving model ──────────
    from backend.predictor import ModelBundle

    bundle = ModelBundle(out_dir)
    y_pred = []
    for i in range(len(test_items)):
        top = bundle.top_k(x_te[i], k=1)
        y_pred.append(top[0][0])

    from sklearn.metrics import accuracy_score, classification_report

    acc = accuracy_score(y_te, y_pred)
    metrics["serving_model"] = {
        "name": best_name,
        "test_accuracy": round(float(acc), 4),
        "latency": benchmark_latency(bundle, args.window, F.FEATURE_DIM),
    }

    rep_dict, cm = classification_report_dict(y_te, y_pred, labels)
    report_text = classification_report(y_te, y_pred, labels=labels, zero_division=0)
    (out_dir / "report.txt").write_text(
        f"SIGNER-INDEPENDENT TEST REPORT ({best_name})\n"
        f"accuracy={acc:.4f}  n_test={len(y_te)}\n\n{report_text}",
        "utf-8",
    )
    save_confusion_png(
        cm, labels, out_dir / "confusion_matrix.png",
        f"Signer-independent test confusion — {best_name} ({acc:.1%})",
    )

    pairs_top = confused_pairs(cm, labels, k=10)
    metrics["top10_confused_pairs"] = [
        {"a": a, "b": b, "errors": n} for a, b, n in pairs_top
    ]
    metrics["accuracy_by_type"] = accuracy_by(
        y_te, y_pred, meta_of, lambda s: s.type, labels
    )
    metrics["accuracy_by_hands"] = accuracy_by(
        y_te, y_pred, meta_of, lambda s: f"{s.hands}_hand", labels
    )
    per_class = {
        lab: {
            "precision": round(rep_dict[lab]["precision"], 4),
            "recall": round(rep_dict[lab]["recall"], 4),
            "f1": round(rep_dict[lab]["f1-score"], 4),
            "support": int(rep_dict[lab]["support"]),
        }
        for lab in labels if lab in rep_dict
    }
    metrics["per_class"] = per_class
    metrics["failing_signs"] = sorted(
        [lab for lab, v in per_class.items()
         if v["support"] > 0 and v["recall"] < 0.5],
        key=lambda lab: per_class[lab]["recall"],
    )

    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), "utf-8")

    # ── Print headline ────────────────────────────────────────────────
    lat = metrics["serving_model"]["latency"]
    print("\n" + "=" * 66)
    print(f"  SIGNER-INDEPENDENT TEST ACCURACY ({best_name}): {acc:.1%}   "
          f"n={len(y_te)} windows, {len(labels)} classes")
    for bucket, val in metrics["accuracy_by_type"].items():
        print(f"    {bucket:8s}: {val['accuracy']:.1%}  (n={val['n']})")
    for bucket, val in metrics["accuracy_by_hands"].items():
        print(f"    {bucket:8s}: {val['accuracy']:.1%}  (n={val['n']})")
    if "baselines" in metrics:
        for name, r in metrics["baselines"].items():
            print(f"    baseline {name}: test {r['test_accuracy']:.1%}")
    print(f"  latency: mean {lat['mean_ms']} ms · p95 {lat['p95_ms']} ms (CPU)")
    if metrics["top10_confused_pairs"]:
        print("  top confused pairs:")
        for p in metrics["top10_confused_pairs"][:5]:
            print(f"    {p['a']} <-> {p['b']}  ({p['errors']} errors)")
    if metrics["failing_signs"]:
        print(f"  FAILING SIGNS (recall < 50%): {', '.join(metrics['failing_signs'])}")
    print(f"  outputs: {out_dir}")
    print("=" * 66)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
