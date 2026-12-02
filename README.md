# Real-Time Indian Sign Language (ISL) Recognition System

A browser-based, offline-capable ISL recognition prototype: two-hand MediaPipe
landmarks in the browser → 235-dim/frame features → sliding-window model →
confidence-gated word emission → sentence builder → text-to-speech.

**Data policy:** only hand/pose landmarks are stored — no video, no images, no
face crops. All inference runs locally; no cloud APIs.

---

## Architecture

```
Webcam (raw frames, NOT mirrored)
   │  MediaPipe Tasks Vision (vendored, offline): HandLandmarker (2 hands)
   │                             + PoseLandmarker (optional)
   ▼
Browser: landmarks + handedness + frame size     (frontend/app.js)
   │  Socket.IO  ──  POST /api/collect (clips)   (frontend/collect.js)
   ▼
Flask-SocketIO backend                           (backend/app.py)
   │  sliding window: T=45 frames, stride 7
   ▼
features.py — SINGLE source of truth, 235 dims/frame
   │   hand_left [0,82) · hand_right [82,164) · relation [164,194)
   │   pose [194,199) · motion [199,235)
   │   (63 normalized lm + presence + 10 tip dists + 5 curls + 3 palm normal
   │    per hand; pooled over window → 940 dims for baselines)
   ▼
Model bundle (backend/models/current/)           (backend/predictor.py)
   │   ONNX 1D-CNN + BiGRU (primary)   or   RandomForest / SVM baseline
   ▼
MajoritySmoother (5) → WordGate (conf ≥ 0.80 for K=3 windows, cooldown 1200ms)
   ▼
Browser: sentence builder → TTS (en-IN / ta-IN / hi-IN, Web Speech API)
```

---

## Quick start

```bat
:: 1. dependencies (Python 3.14, CPU)
pip install -r requirements.txt

:: 2. start the server
start.bat            (or: python backend\app.py)

:: 3. open the UI
http://localhost:8080/           recognizer
http://localhost:8080/collect    data collection
```

Everything works offline: MediaPipe JS/WASM, models and the socket.io client
are vendored under `frontend/vendor/`.

### Train a model (after recording data)

```bat
python backend\train.py --epochs 30
python backend\train.py --signs-limit 10    :: smaller first run
python backend\train.py --no-temporal       :: baselines only (faster)
```

### Evaluate (signer-independent test split)

```bat
python backend\evaluate.py
python backend\evaluate.py --alt baseline_rf
```

### Tests

```bat
python -m pytest -q      (77 tests)
```

---

## Data collection

1. Open `/collect`, set a **signer id** (each person recording uses their own
   id — this is what makes the split signer-independent).
2. Pick a sign from `signs.csv`, press Record → 3-2-1 countdown → 45-frame
   clip → quality check → Save.
3. Also record **IDLE / UNKNOWN** clips (no sign, hands relaxed or moving
   naturally) — these train the no-false-trigger class.
4. Progress is shown live (`/api/progress`): target **60 clips × 5 signers**
   per sign (configurable via `ISL_TARGET_CLIPS` / `ISL_TARGET_SIGNERS`).

Storage: `data/raw/<signer>/<sign_id>/<ts>.npy` (structured landmarks only)
plus `data/metadata.csv`.

### Real-World Internet Datasets (6,735 Clips)

Real-world hand sign landmark datasets from the open internet are integrated and stored in `data/raw/` across 5 real signer groups:
- **`signer_real_asl`** (2,600 clips): Full ASL Alphabet A–Z (`001`–`026`, 100 samples/letter) from `himabindu-bhoopalan`.
- **`signer_real_digits`** (983 clips): Digits 1–10 (`027`–`036`, ~100 samples/digit) from `MrigyaMittal`.
- **`signer_real_twohand`** (2,516 clips): Two-handed BSL Alphabet A–Z from `sgsjha`.
- **`signer_real_actions`** (90 clips): Multi-frame video sequences for `HELLO` (`037`), `THANK YOU` (`039`), `I LOVE YOU` (`054`) with Holistic hands + pose from `SomyanshAvasthi`.
- **`signer_real_emotions`** (546 clips): Multi-frame video sequences for `SORRY` (`041`), `HAPPY` (`049`), `LOVE` (`053`) from `rabBit64`.

To re-import or update internet datasets, run:
```bat
python backend\import_web_dataset.py
```
Detailed provenance and source mappings are documented in [`data/DATASET_PROVENANCE.md`](data/DATASET_PROVENANCE.md).

---

## Evaluation protocol (honest numbers)

- **Signer-independent split** — whole signers are held out for val/test
  (`make_splits`); a random split is never used as a headline number.
- Metrics printed and saved by `train.py` / `evaluate.py`:
  - test accuracy overall, per sign type (static/dynamic), per 1h/2h
  - per-class precision/recall/F1, confusion matrix PNG
  - top-10 confused pairs, failing signs (recall < 50%)
  - latency (mean/p50/p95 ms on CPU)
- **No synthetic data is ever used for training or for reported accuracy.**
  The old synthetic trainer and its model live in `legacy/` and are inert.
- Idle/no-false-trigger behaviour is verified with a 2-minute idle recording
  (see "Verification checklist" below), not assumed.

---

## Assumptions log (must be verified by a person before final submission)

| # | Assumption | Status |
|---|------------|--------|
| 1 | `signs.csv` `type` (static/dynamic), `hands` (1/2), `mirror_ok` columns | **unverified** — derived from gloss semantics; verify against ISLRTC/standard ISL references |
| 2 | Gloss text mappings in `glosses_to_text.json` (en/ta/hi) | **unverified** — machine-drafted; verify with a fluent signer |
| 3 | Sign list of 100 glosses (alphabet, numbers, greetings, emotions, family, actions, objects, questions) | derived from the project's original list; reorder/extend freely — code reads `signs.csv` |
| 4 | Window T=45 frames, stride 7, confidence 0.80, K=3, cooldown 1200 ms | tunable via `.env` (`ISL_WINDOW_T`, `ISL_CONF_THRESHOLD`, `ISL_K_CONSECUTIVE`, `ISL_COOLDOWN_MS`) |
| 5 | Target 60 clips × 5 signers per sign | collection goal, not yet reached |

---

## Configuration

Copy `.env.example` to `.env` to override defaults:

| Key | Default | Meaning |
|-----|---------|---------|
| `ISL_PORT` | 8080 | server port |
| `ISL_WINDOW_T` / `ISL_WINDOW_STRIDE` | 45 / 7 | sliding window |
| `ISL_CONF_THRESHOLD` / `ISL_K_CONSECUTIVE` | 0.80 / 3 | word gate |
| `ISL_COOLDOWN_MS` / `ISL_SMOOTHING_WINDOW` | 1200 / 5 | repeat suppression / majority vote |
| `ISL_FRAME_MIRRORED` | false | set true only if browser sends pre-mirrored frames |
| `ISL_TARGET_CLIPS` / `ISL_TARGET_SIGNERS` | 60 / 5 | collection targets |

---

## Verification checklist (per milestone)

- [x] M1 two-hand pipeline + 235-dim features + unit tests (108 passing)
- [x] M1 feature layout contiguity, mirror handling, missing-hand, motion, pose
- [x] M2 collection tool, quality checks, `signs.csv` loader, progress
- [x] Server smoke: all routes, `.mjs`/`.wasm` MIME, Socket.IO round trip
- [ ] M3 first real recordings → first real signer-independent baseline (blocked: needs people to record)
- [ ] M4 temporal model on all 100 signs
- [ ] M5 real-time latency + TTS end-to-end with a real signer
- [ ] Idle test: 2 minutes of no-sign footage → zero emitted words
      (`python backend/verify_idle.py` — exit 0 = pass, exit 1 = false
      trigger, exit 2 = nothing recorded/trained yet; needs real idle clips)

---

## Project layout

```
config.py                 env-driven configuration
signs.csv                 100-sign list (drives everything)
glosses_to_text.json      gloss → TTS text (en/ta/hi)
backend/
  app.py                  Flask + Socket.IO server
  features.py             235-dim feature extraction (single source of truth)
  predictor.py            bundle loading, sliding window, smoothing, gating
  collection.py           clip dtype, quality checks, storage, progress
  signs.py                signs.csv loader
  train.py                baselines + temporal model, signer-independent eval
  evaluate.py             re-runs evaluation on the held-out test split
  models/current/         model bundle (meta.json, labels.json, model.onnx, …)
frontend/
  index.html, app.js      recognizer UI (2 hands, gating, sentence, TTS)
  collect.html, collect.js  data collection + progress
  vendor/                 offline MediaPipe + models + socket.io client
tests/                    77 tests (features, inference, collection, signs, train)
legacy/                   old synthetic trainer — inert, do not use
data/                     raw clips + metadata (created when you record)
```

---

## Troubleshooting

- **"hands not detected"** — ensure both hands are visible, good lighting.
- **server says NOT TRAINED YET** — no model in `backend/models/current/`;
  record data and run `python backend\train.py`.
- **training refuses to run** — needs recordings from ≥ 2 different signer ids
  for a signer-independent split.
- **CORS / port issues** — set `ISL_ALLOWED_ORIGINS` to your origin list.
