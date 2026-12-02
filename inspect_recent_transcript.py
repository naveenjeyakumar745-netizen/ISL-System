import json

path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.system_generated\logs\transcript.jsonl'
with open(path, 'r', encoding='utf-8') as f:
    for idx, line in enumerate(f):
        if idx >= 1515:
            d = json.loads(line)
            src = d.get('source', '')
            content = str(d.get('content', ''))
            if src in ['USER_EXPLICIT', 'MODEL']:
                first_line = content.split('\n')[0][:100]
                print(f"[{idx}] {src}: {first_line}")
