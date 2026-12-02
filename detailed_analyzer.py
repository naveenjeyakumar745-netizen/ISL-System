import re

with open('raw_user_report.txt', 'r', encoding='utf-8') as f:
    text = f.read()

words_to_check = ['what', 'when', 'where', 'i', 'we', 'they', 'you', 'this project']

print("=== EXACT OCCURRENCES REPORT ===")
for target in words_to_check:
    matches = list(re.finditer(rf'\b{target}\b', text, re.I))
    print(f"\nTarget '{target}': {len(matches)} occurrences")
    for m in matches:
        start = max(0, m.start() - 40)
        end = min(len(text), m.end() + 40)
        snippet = text[start:end].replace('\n', ' ')
        print(f"  [{m.group()}] at pos {m.start()}: ...{snippet}...")
