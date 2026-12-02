# Legacy files (not used by the current system)

- `train_model.py` — the original prototype trainer. It generated **synthetic**
  landmark data and reported ~99% accuracy on it. That number was meaningless
  for real recognition, so the trainer was replaced by `backend/train.py`,
  which trains only on real recorded clips.
- `model/isl_model.pkl` — the model produced by that synthetic trainer.
  Kept for reference only; the server never loads it.
- `requirements-backend-old.txt` — previous dependency list (eventlet-based).

Do not run or cite anything in this directory.
