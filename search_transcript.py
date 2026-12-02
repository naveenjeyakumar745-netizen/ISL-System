import json

path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.system_generated\logs\transcript.jsonl'
with open(path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        data = json.loads(line)
        content = str(data.get('content', ''))
        src = data.get('source', '')
        if any(w in content.lower() for w in ['19059', 'import_web_dataset', 'clips']):
            if src in ['USER_EXPLICIT', 'MODEL']:
                print(f"Line {line_idx} ({src}): {content[:140]}")
