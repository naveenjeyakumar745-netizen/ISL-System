import sys
import time
from backend.train import main

t0 = time.time()
print("Starting ISL Model Training with genuine datasets and smoothed class weights...")
sys.argv = [
    "train.py",
    "--no-baselines",
    "--epochs", "15",
    "--batch", "64",
    "--aug", "0",
    "--lr", "0.001",
]
ret = main(sys.argv[1:])
print(f"Training completed in {time.time() - t0:.1f}s with exit code {ret}")
