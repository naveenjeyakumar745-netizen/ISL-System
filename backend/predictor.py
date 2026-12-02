"""
Real-time inference: model bundle loading, sliding window, smoothing, gating.

Everything that turns a stream of raw frames into a word decision lives here
so it can be unit tested without a browser.

Model bundle layout (backend/models/<name>/):
    meta.json     {model_type, model_file, input_kind, labels,
                   feature_dim, window_t, ...}
    labels.json   {"labels": [...]}          (must match meta.json)
    model.onnx    sequence/pooled ONNX model  (preferred)
    baseline.pkl  sklearn model               (fallback for baselines)
"""

from __future__ import annotations

import json
import pickle
import time
from collections import Counter, deque
from pathlib import Path
from typing import Deque, Dict, List, Optional, Tuple

import numpy as np

from backend import features as F

HANDS_MAP: Dict[str, int] = {}
try:
    import config as C
    from backend.signs import load_signs
    if hasattr(C, "SIGNERS_CSV") and C.SIGNERS_CSV.exists():
        HANDS_MAP = {s.gloss: s.hands for s in load_signs(C.SIGNERS_CSV)}
except Exception:
    pass


# ── Model bundle ──────────────────────────────────────────────────────────────
class ModelBundleError(RuntimeError):
    pass


class ModelBundle:
    """Loads a trained model and exposes predict_proba(window)."""

    def __init__(self, model_dir, meta: Optional[dict] = None):
        self.dir = Path(model_dir)
        if meta is not None:
            self.meta = dict(meta)
        else:
            meta_path = self.dir / "meta.json"
            if not meta_path.exists():
                raise ModelBundleError(f"meta.json not found in {self.dir}")
            self.meta = json.loads(meta_path.read_text(encoding="utf-8"))

        self.labels: List[str] = list(self.meta["labels"])
        self.feature_dim: int = int(self.meta.get("feature_dim", F.FEATURE_DIM))
        self.window_t: int = int(self.meta.get("window_t", 45))
        self.input_kind: str = self.meta.get("input_kind", "sequence")
        self.model_type: str = self.meta.get("model_type", "onnx")
        self.model_file: str = self.meta.get("model_file", "model.onnx")
        # sklearn baselines are fitted on pooled features by construction (unless single-frame 63-dim).
        if self.model_type == "sklearn":
            self.input_kind = "pooled" if self.feature_dim != 63 else "single_frame"

        if self.feature_dim not in (F.FEATURE_DIM, 63):
            raise ModelBundleError(
                f"model expects feature_dim={self.feature_dim}, "
                f"supported dimensions are {F.FEATURE_DIM} and 63"
            )

        labels_path = self.dir / "labels.json"
        if labels_path.exists():
            saved = json.loads(labels_path.read_text(encoding="utf-8"))["labels"]
            if list(saved) != self.labels:
                raise ModelBundleError("labels.json and meta.json disagree")

        self._session = None
        self._clf = None
        self._input_name = None
        self._load()

    def _load(self) -> None:
        path = self.dir / self.model_file
        if self.model_type == "onnx":
            if not path.exists():
                raise ModelBundleError(f"missing {path}")
            import onnxruntime as ort

            self._session = ort.InferenceSession(
                str(path), providers=["CPUExecutionProvider"]
            )
            self._input_name = self._session.get_inputs()[0].name
        elif self.model_type == "sklearn":
            if not path.exists():
                raise ModelBundleError(f"missing {path}")
            with path.open("rb") as fh:
                self._clf = pickle.load(fh)
        else:
            raise ModelBundleError(f"unknown model_type {self.model_type!r}")

    @property
    def n_classes(self) -> int:
        return len(self.labels)

    def _prepare(self, window: np.ndarray) -> np.ndarray:
        window = np.asarray(window, dtype=np.float32)
        if window.ndim == 1:
            window = window.reshape(1, -1)
        if window.shape[-1] != self.feature_dim:
            raise ValueError(
                f"window must have feature_dim={self.feature_dim}, got {window.shape}"
            )
        if self.feature_dim == 63:
            return window[-1:]
        if self.input_kind == "pooled":
            return F.pool_window(window)[None, :]
        # sequence input: enforce the trained window length
        t = window.shape[0]
        if t < self.window_t:
            pad = np.repeat(window[-1:], self.window_t - t, axis=0)
            window = np.concatenate([window, pad], axis=0)
        elif t > self.window_t:
            window = window[-self.window_t:]
        return window[None, :]

    def predict_proba(self, window: np.ndarray) -> np.ndarray:
        """(T, F) window -> probability vector over self.labels."""
        x = self._prepare(window)
        if self.model_type == "onnx":
            out = self._session.run(None, {self._input_name: x})[0]
            proba = np.asarray(out, dtype=np.float64)[0]
        else:
            proba = np.asarray(self._clf.predict_proba(x)[0], dtype=np.float64)
        if proba.shape[0] != self.n_classes:
            raise ModelBundleError(
                f"model returned {proba.shape[0]} scores for "
                f"{self.n_classes} labels"
            )
        s = float(proba.sum())
        if s > 0:
            proba = proba / s
        return proba

    def top_k(
        self,
        window: np.ndarray,
        k: int = 3,
        hands_count: Optional[int] = None,
        hands_map: Optional[Dict[str, int]] = None,
    ) -> List[Tuple[str, float]]:
        proba = self.predict_proba(window)
        h_map = hands_map or HANDS_MAP
        if self.feature_dim != 63 and hands_count in (1, 2) and h_map:
            masked = proba.copy()
            for i, l in enumerate(self.labels):
                if len(l) == 1 and l.isalpha():
                    continue
                req = h_map.get(l)
                if req is not None and req != hands_count:
                    masked[i] = 0.0
            sum_m = float(np.sum(masked))
            if sum_m > 1e-6:
                proba = masked / sum_m
        order = np.argsort(proba)[::-1][:k]
        return [(self.labels[i], float(proba[i])) for i in order]


def try_load_bundle(model_dir) -> Optional[ModelBundle]:
    """Best-effort load: any failure (missing, corrupt, incompatible pickle,
    bad ONNX) leaves the server running with `model not loaded` instead of
    crashing at import time."""
    try:
        return ModelBundle(model_dir)
    except Exception as exc:  # noqa: BLE001 - deliberate catch-all fallback
        print(f"[predictor] model not loaded: {exc}")
        return None


# ── Smoothing ─────────────────────────────────────────────────────────────────
class MajoritySmoother:
    """Majority vote over the last N predictions; confidence = mean of the
    winning class' confidences in that window."""

    def __init__(self, n: int = 5):
        self.n = max(1, int(n))
        self.buf: Deque[Tuple[str, float]] = deque(maxlen=self.n)

    def reset(self) -> None:
        self.buf.clear()

    def update(self, gloss: str, conf: float) -> Tuple[str, float, int]:
        self.buf.append((gloss, float(conf)))
        votes = Counter(g for g, _ in self.buf)
        # tie-break: higher mean confidence
        best = max(
            votes,
            key=lambda g: (
                votes[g],
                sum(c for gg, c in self.buf if gg == g) / votes[g],
            ),
        )
        confs = [c for g, c in self.buf if g == best]
        return best, float(np.mean(confs)), votes[best]


# ── Word trigger gating ───────────────────────────────────────────────────────
class WordGate:
    """Confidence gating: emit a word only when
       confidence >= threshold for >= K consecutive windows,
       then suppress repeats for `cooldown_ms`."""

    def __init__(
        self,
        threshold: float = 0.80,
        k: int = 3,
        cooldown_ms: int = 1200,
        clock=None,
    ):
        self.threshold = float(threshold)
        self.k = max(1, int(k))
        self.cooldown_ms = int(cooldown_ms)
        self._clock = clock or (lambda: time.monotonic() * 1000.0)
        self.streak = 0
        self.pending: Optional[str] = None
        self.cooldown_until = 0.0
        self.last_word: Optional[str] = None

    def reset(self) -> None:
        self.streak = 0
        self.pending = None
        self.cooldown_until = 0.0

    def update(self, gloss: str, conf: float) -> Dict[str, object]:
        now = self._clock()
        in_cooldown = now < self.cooldown_until
        if gloss == "UNKNOWN" or conf < self.threshold:
            self.streak = 0
            self.pending = None
            return {
                "trigger": None,
                "streak": 0,
                "cooldown_ms": int(self.cooldown_until - now) if in_cooldown else 0,
                "reason": "idle" if gloss == "UNKNOWN" else "below_threshold",
            }

        if gloss == self.pending:
            self.streak += 1
        else:
            self.pending = gloss
            self.streak = 1

        result: Dict[str, object] = {
            "trigger": None,
            "streak": self.streak,
            "needed": self.k,
            "cooldown_ms": int(self.cooldown_until - now) if in_cooldown else 0,
            "reason": "ok",
        }
        if in_cooldown:
            result["reason"] = "cooldown"
            return result
        if self.streak >= self.k:
            result["trigger"] = gloss
            result["reason"] = "fired"
            self.last_word = gloss
            self.streak = 0
            self.pending = None
            self.cooldown_until = now + self.cooldown_ms
        return result


# ── Sliding-window predictor (one per browser connection) ─────────────────────
class SlidingWindowPredictor:
    """Frame stream -> features -> model -> smoothing -> word gate."""

    def __init__(
        self,
        bundle: Optional[ModelBundle],
        window_t: int,
        stride: int,
        frame_mirrored: bool = False,
        smoother_n: int = 5,
        gate: Optional[WordGate] = None,
    ):
        self.bundle = bundle
        self.window_t = int(window_t)
        self.stride = max(1, int(stride))
        self.frame_mirrored = bool(frame_mirrored)
        self.smoother = MajoritySmoother(smoother_n)
        self.gate = gate or WordGate()
        self.buf: Deque[dict] = deque(maxlen=self.window_t)
        self.frames_seen = 0
        self._last: Optional[Dict[str, object]] = None
        self._since_pred = 0
        self.empty_frames_count = 0
        self.state = "IDLE"

    def reset(self) -> None:
        self.buf.clear()
        self.smoother.reset()
        self.gate.reset()
        self.frames_seen = 0
        self._last = None
        self._since_pred = 0
        self.empty_frames_count = 0
        self.state = "IDLE"

    def _count_hands(self, frame: dict) -> int:
        valid_count = 0
        for entry in frame.get("hands") or []:
            lm = entry.get("landmarks")
            if lm and len(lm) == F.N_LANDMARKS:
                valid_count += 1
        return min(2, valid_count)

    def _extract_63(self, frame: dict) -> Optional[np.ndarray]:
        """Extract canonical 63-dim normalized hand landmarks from the primary active hand."""
        hands_list = frame.get("hands") or []
        for h in hands_list:
            lms = h.get("landmarks")
            if lms and len(lms) == F.N_LANDMARKS:
                lm_arr = np.asarray(lms, dtype=np.float32)
                wrist = lm_arr[0].copy()
                shifted = lm_arr - wrist
                scale = float(np.linalg.norm(shifted[9]))
                if scale < 1e-6:
                    scale = 1.0
                normed = shifted / scale
                label = str(h.get("label", "")).lower()
                # If Left hand, mirror along x-axis so both hands map into canonical Right-hand space
                if label.startswith("l"):
                    normed[:, 0] = -normed[:, 0]
                return normed.flatten()
        return None

    def feed(self, frame: dict) -> Dict[str, object]:
        t0 = time.perf_counter()
        hands = self._count_hands(frame)
        self.buf.append(frame)
        self.frames_seen += 1

        if hands == 0:
            self.empty_frames_count += 1
            if self.empty_frames_count >= 2:
                prev_state = self.state
                self.state = "TRACKING_LOST" if prev_state in ("PREDICTING", "STABLE_PREDICTION", "SIGN_COMMITTED") else "IDLE"
            else:
                self.state = "IDLE"
        else:
            self.empty_frames_count = 0
            self.state = "TRACKING"

        out: Dict[str, object] = {
            "state": self.state,
            "hands": hands,
            "hands_warning": hands == 0,
            "ready": False,
            "progress": round(len(self.buf) / self.window_t, 3),
            "gloss": None,
            "confidence": 0.0,
            "trigger": None,
            "error": "warming up",
        }

        if self.bundle is None:
            out["error"] = "model not loaded"
            return out

        # Instant 63-dim single-hand pipeline (Original 8-sign mode)
        is_63 = getattr(self.bundle, "feature_dim", F.FEATURE_DIM) == 63
        if is_63:
            if hands == 0:
                self.buf.clear()
                out["error"] = "warming up"
                return out
            feat63 = self._extract_63(frame)
            if feat63 is None:
                out["error"] = "warming up"
                return out
            window = feat63.reshape(1, 63)
            out["ready"] = True
            out["progress"] = 1.0
        else:
            min_warmup = self.window_t
            if len(self.buf) < min_warmup:
                if hands > 0:
                    self.state = "COLLECTING_SEQUENCE"
                    out["state"] = self.state
                out["error"] = "warming up"
                out["progress"] = round(len(self.buf) / min_warmup, 3)
                return out

            self._since_pred += 1
            if self._since_pred < self.stride and self._last is not None:
                cached = dict(self._last)
                cached.update(
                    {"state": self.state, "hands": hands, "hands_warning": hands == 0, "ready": True,
                     "progress": 1.0}
                )
                return cached

            window = F.extract_window(list(self.buf), self.frame_mirrored)
        top = self.bundle.top_k(window, k=max(5, getattr(self.bundle, 'n_classes', 5)))
        if getattr(self.bundle, "feature_dim", F.FEATURE_DIM) != 63 and hands in (1, 2) and HANDS_MAP and len(top) > 5:
            matched = [
                item for item in top
                if HANDS_MAP.get(item[0]) == hands or (len(item[0]) == 1 and item[0].isalpha())
            ]
            if matched:
                sum_c = sum(c for _, c in matched)
                top = [(g, c / sum_c if sum_c > 0 else c) for g, c in matched[:5]]
            else:
                top = top[:5]
        else:
            top = top[:5]

        gloss, raw_conf = top[0]
        smooth_gloss, smooth_conf, votes = self.smoother.update(gloss, raw_conf)
        gate_info = self.gate.update(smooth_gloss, smooth_conf)
        latency_ms = (time.perf_counter() - t0) * 1000.0

        # State machine transition
        if hands == 0:
            self.state = "IDLE"
        elif gate_info.get("trigger"):
            self.state = "SIGN_COMMITTED"
        elif gate_info.get("reason") == "cooldown":
            self.state = "COOLDOWN"
        elif smooth_conf >= self.gate.threshold:
            self.state = "STABLE_PREDICTION"
        elif smooth_conf < 0.50 or smooth_gloss == "UNKNOWN":
            self.state = "UNCERTAIN"
        else:
            self.state = "PREDICTING"

        # Diagnostic log
        if hands > 0 and self.frames_seen % 15 == 0:
            top_str = " ".join(f"{g}:{c*100:.0f}%" for g, c in top)
            print(
                f"[PREDICT] hands={hands} buf={len(self.buf)}/{self.window_t} "
                f"top=[{top_str}] smooth={smooth_gloss}:{smooth_conf*100:.1f}% "
                f"state={self.state} lat={latency_ms:.1f}ms"
            )

        pred_idx = -1
        if self.bundle and hasattr(self.bundle, "labels") and gloss in self.bundle.labels:
            pred_idx = self.bundle.labels.index(gloss)

        self._since_pred = 0
        self._last = {
            "state": self.state,
            "ready": True,
            "progress": 1.0,
            "gloss": smooth_gloss,
            "raw_gloss": gloss,
            "predicted_index": pred_idx,
            "confidence": round(smooth_conf, 4),
            "feature_dim": getattr(self.bundle, "feature_dim", F.FEATURE_DIM),
            "buffer_status": ("Instant (1/1)" if getattr(self.bundle, "feature_dim", F.FEATURE_DIM) == 63 else f"{len(self.buf)}/{self.window_t}"),
            "top3": [
                {"gloss": g, "confidence": round(c, 4)} for g, c in top[:3]
            ],
            "top5": [
                {
                    "gloss": g,
                    "confidence": round(c, 4),
                    "index": self.bundle.labels.index(g) if self.bundle and hasattr(self.bundle, "labels") and g in self.bundle.labels else -1,
                }
                for g, c in top[:5]
            ],
            "votes": votes,
            "trigger": gate_info.get("trigger"),
            "gate": gate_info,
            "latency_ms": round(latency_ms, 2),
        }
        result = dict(self._last)
        result.update({"hands": hands, "hands_warning": hands == 0})
        return result
