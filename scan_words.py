import re

with open('raw_user_report.txt', 'r', encoding='utf-8') as f:
    lines = f.readlines()

in_ack = False
matches = []

for line_no, line in enumerate(lines, 1):
    stripped = line.strip()
    if 'ACKNOWLEDGEMENT' in stripped:
        in_ack = True
    elif 'ABSTRACT' in stripped:
        in_ack = False

    # 'this project'
    for m in re.finditer(r'\bthis project\b', line, re.IGNORECASE):
        matches.append((line_no, m.group(), stripped))

    # words: what, when, where, they, you
    for word in ['what', 'when', 'where', 'they', 'you']:
        for m in re.finditer(rf'\b{word}\b', line, re.IGNORECASE):
            matches.append((line_no, m.group(), stripped))

    # check 'I' as pronoun
    # Ignore signs like 'I' and 'I LOVE YOU' if in signs list, but check where it appears
    for m in re.finditer(r'\bI\b', line):
        matches.append((line_no, 'I', stripped))

    # check 'we' outside ACKNOWLEDGEMENT
    if not in_ack:
        for m in re.finditer(r'\bwe\b', line, re.IGNORECASE):
            matches.append((line_no, m.group(), stripped))

with open('scan_results.txt', 'w', encoding='utf-8') as out:
    out.write(f"Total matches: {len(matches)}\n")
    for lno, w, txt in matches:
        out.write(f"Line {lno:3d} [{w}]: {txt}\n")

print(f"Done. Found {len(matches)} matches. Written to scan_results.txt")
