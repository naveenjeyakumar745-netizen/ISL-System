import json, sys

path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.system_generated\logs\transcript.jsonl'
with open(path, 'r', encoding='utf-8') as f:
    for idx, line in enumerate(f):
        if 1621 <= idx <= 1645:
            d = json.loads(line)
            src = d.get('source', '')
            content = str(d.get('content', ''))
            if src in ['USER_EXPLICIT', 'MODEL'] and content.strip():
                sys.stdout.buffer.write(f"\n--- [{idx}] {src} ---\n".encode('utf-8'))
                sys.stdout.buffer.write(content[:600].encode('utf-8'))
                sys.stdout.buffer.write(b"\n")
