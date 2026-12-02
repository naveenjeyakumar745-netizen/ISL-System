import re

with open('cleaned_user_report.txt', 'r', encoding='utf-8') as f:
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
    for m in re.finditer(r'\bI\b', line):
        matches.append((line_no, 'I', stripped))

    # check 'we' outside ACKNOWLEDGEMENT
    if not in_ack:
        for m in re.finditer(r'\bwe\b', line, re.IGNORECASE):
            matches.append((line_no, m.group(), stripped))

print(f"=== VERIFICATION RESULTS ===")
print(f"Remaining forbidden matches: {len(matches)}")
for lno, w, txt in matches:
    print(f"Line {lno:3d} [{w}]: {txt[:90]}")
