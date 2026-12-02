import csv, os
from collections import defaultdict

sign_counts_real = defaultdict(int)
sign_counts_synth = defaultdict(int)

with open('signs.csv', 'r') as f:
    signs = {r['id']: r['gloss'] for r in csv.DictReader(f)}

for root, dirs, files in os.walk('data/raw'):
    is_real = 'signer_real_' in root
    for d in dirs:
        if d.isdigit() and d in signs:
            npy_files = [f for f in os.listdir(os.path.join(root, d)) if f.endswith('.npy')]
            if is_real:
                sign_counts_real[d] += len(npy_files)
            else:
                sign_counts_synth[d] += len(npy_files)

print(f"{'ID':4s} {'Gloss':15s} {'Real Clips':12s} {'Synthetic Clips':16s} {'Total Clips':12s}")
print("-" * 65)
for s_id in sorted(signs.keys()):
    r_count = sign_counts_real[s_id]
    s_count = sign_counts_synth[s_id]
    tot = r_count + s_count
    print(f"{s_id:4s} {signs[s_id]:15s} {r_count:10d}   {s_count:14d}   {tot:10d}")
