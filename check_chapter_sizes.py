import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc = docx.Document(doc_path)

chapters = [
    ("Title & Bonafide", 0, 21),
    ("Acknowledgement", 22, 28),
    ("Abstract", 29, 31),
    ("TOC & Lists", 32, 40),
    ("Chapter 1", 41, 91),
    ("Chapter 2", 92, 106),
    ("Chapter 3", 107, 136),
    ("Chapter 4", 137, 161),
    ("Chapter 5", 162, 196),
    ("Chapter 6", 197, 260),
    ("Chapter 7", 261, 276),
    ("References", 277, 309),
]

for name, s_idx, e_idx in chapters:
    text_len = sum(len(doc.paragraphs[i].text.strip()) for i in range(s_idx, min(e_idx + 1, len(doc.paragraphs))))
    p_count = sum(1 for i in range(s_idx, min(e_idx + 1, len(doc.paragraphs))) if len(doc.paragraphs[i].text.strip()) > 0)
    print(f"{name:20s}: non-empty paragraphs={p_count:2d}, total chars={text_len:5d}")
