import sys
import time
from backend.train import main

t0 = time.time()
print("Starting training of Original 8-Sign ISL Model into backend/models/model_8...")
# Original 8 signs:
# 037: HELLO, 096: YES, 097: NO, 039: THANK YOU, 040: PLEASE, 076: HELP, 054: I LOVE YOU, 100: GOOD
sys.argv = [
    "train.py",
    "--signs", "037,096,097,039,040,076,054,100",
    "--out", "backend/models/model_8",
    "--epochs", "25",
    "--batch", "32",
    "--aug", "1",
    "--lr", "0.001",
]
ret = main(sys.argv[1:])
print(f"8-Sign Training completed in {time.time() - t0:.1f}s with exit code {ret}")
