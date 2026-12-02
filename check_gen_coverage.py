import sys
sys.path.insert(0, '.')
sys.path.insert(0, 'backend')
from backend.signs import load_signs
import config as C

signs = load_signs(C.SIGNERS_CSV)
print('Total signs in signs.csv:', len(signs))

with open('backend/generate_dataset.py', 'r', encoding='utf-8') as f:
    text = f.read()

missing_in_gen = []
for s in signs:
    if f'"{s.gloss}"' not in text and f"'{s.gloss}'" not in text and s.id not in text:
        missing_in_gen.append((s.id, s.gloss))

print('Signs missing in generate_dataset:', len(missing_in_gen))
if missing_in_gen:
    print('Missing:', missing_in_gen[:10])
