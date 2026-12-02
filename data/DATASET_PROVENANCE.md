# Real-World Sign Language Dataset Provenance & Integration

This document details the open-source internet datasets integrated into the ISL Recognition System, mapping the most universally common hand signs (alphabets, numbers, greetings, emotions, and common phrases) into the system's native format.

---

## 1. Summary of Added Real-World Datasets

A total of **6,735 real-world hand sign clips** were retrieved from open-source research repositories, converted to the native `CLIP_DTYPE` format (`shape (45,)`), and registered in `data/metadata.csv`.

| Signer ID | Source Repository / Author | Hand Configuration | Signs Included | Total Clips | Format |
|---|---|---|---|---|---|
| `signer_real_asl` | [himabindu-bhoopalan/American-Sign-Language-Hand-Recognition](https://github.com/himabindu-bhoopalan/American-Sign-Language-Hand-Recognition) | Single Hand (Right) | Alphabet A–Z (`001`–`026`) | **2,600** (100 per letter) | 21 MediaPipe Landmarks, 45-frame sequence clips |
| `signer_real_digits` | [MrigyaMittal/asl-digit-recognizer](https://github.com/MrigyaMittal/asl-digit-recognizer) | Single Hand (Right) | Digits 1–10 (`027`–`036`) | **983** (~100 per digit) | 21 MediaPipe Landmarks, 45-frame sequence clips |
| `signer_real_twohand` | [sgsjha/british-sign-language-detector-python](https://github.com/sgsjha/british-sign-language-detector-python) | Two Hands (Dual Interaction) | BSL Alphabet A–Z (`001`–`026`) | **2,516** | 42/84 MediaPipe Landmarks (Left + Right slots) |
| `signer_real_actions` | [SomyanshAvasthi/Sign-Language-Detection-using-MediaPipe](https://github.com/SomyanshAvasthi/Sign-Language-Detection-using-MediaPipe) | Dual Hands + Holistic Pose | `HELLO` (`037`), `THANK YOU` (`039`), `I LOVE YOU` (`054`) | **90** (30 video sequences each) | Full 1662 MediaPipe Holistic (Hands + 33-point Pose) |
| `signer_real_emotions` | [rabBit64/Sign-language-recognition-with-RNN-and-Mediapipe](https://github.com/rabBit64/Sign-language-recognition-with-RNN-and-Mediapipe) | Single Hand Sequences | `SORRY` (`041`), `HAPPY` (`049`), `LOVE` (`053`) | **546** (147–204 video sequences each) | 30–120 frame continuous video sequences resampled to 45 frames |

**Total Clips on Disk**: **12,324** (5,589 synthetic multi-signer baseline + 6,735 real-world internet clips).

---

## 2. Source Archives & Local Storage

Original downloaded datasets and archives are preserved under `data/downloads/` for reproducibility:
- `data/downloads/asl_alphabet_himabindu.pickle`: 1.0 MB
- `data/downloads/asl_digits_mrigya.pickle`: 380 KB
- `data/downloads/bsl_alphabet_sgsjha.pickle`: 1.48 MB
- `data/downloads/somyansh_actions.zip`: 71.6 MB
- `data/downloads/rabbit64_signs.zip`: 8.48 MB
- `data/downloads/hand_signs_tkarim.pickle`: 569 KB

---

## 3. Storage Schema & Integration Specifications

Every clip is stored as a structured NumPy file:
- **Location**: `data/raw/<signer_id>/<sign_id>/<timestamp>-<seq>.npy`
- **Data Type**: `CLIP_DTYPE`
  - `landmarks`: `(2, 21, 3)` `float32` (Slot 0 = anatomical Left, Slot 1 = anatomical Right)
  - `present`: `(2,)` `bool` (per-hand visibility mask)
  - `pose`: `(33, 3)` `float32` (optional MediaPipe Pose body keypoints)
  - `pose_present`: `bool`
  - `w`: `640`
  - `h`: `480`
- **Metadata**: Each clip is indexed in `data/metadata.csv` with fields:
  `timestamp, signer_id, sign_id, gloss, frames, hands_frac, lighting, notes, w, h`

---

## 4. Quality Verification & Test Suite

All imported real clips were verified through the system's pipeline:
1. `backend/collection.py`: `COL.quality_check` passed with `hands_frac == 1.0` and `frames == 45`.
2. `backend/features.py`: `F.extract_window` successfully computed 235-dimensional feature vectors with **0 NaNs and 0 Infs**.
3. `backend/train.py`: `discover_clips()` automatically catalogs all 12,324 clips.
4. `pytest`: Full test suite executed with **111 passed** tests.
