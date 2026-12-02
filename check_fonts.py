import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc = docx.Document(doc_path)

font_sizes = {}
font_names = {}

for p in doc.paragraphs:
    for r in p.runs:
        sz = r.font.size.pt if r.font.size else "None"
        fn = r.font.name or "None"
        font_sizes[sz] = font_sizes.get(sz, 0) + 1
        font_names[fn] = font_names.get(fn, 0) + 1

print("Font names:", font_names)
print("Font sizes (pt):", font_sizes)
