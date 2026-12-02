import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc = docx.Document(doc_path)

# Find all chapter start paragraphs
chapters = []
for i, p in enumerate(doc.paragraphs):
    txt = p.text.strip().upper()
    if txt.startswith("CHAPTER ") or txt == "REFERENCES" or txt == "ACKNOWLEDGEMENT" or txt == "ABSTRACT" or txt == "TABLE OF CONTENTS" or txt == "LIST OF TABLES" or txt == "LIST OF FIGURES" or txt == "LIST OF ABBREVIATIONS" or "BONAFIDE" in txt:
        chapters.append((i, p.text.strip()))

for c in chapters:
    print(f"P{c[0]:03d}: {c[1]}")
