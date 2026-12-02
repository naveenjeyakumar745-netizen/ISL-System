import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc = docx.Document(doc_path)

body = doc._body._body
sec_idx = 0
for idx, child in enumerate(body):
    tag = child.tag.split('}')[-1]
    sectPr = None
    if tag == 'p':
        sectPr = child.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pPr/{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr')
        txt = child.itertext()
        text_str = "".join(txt).strip()[:40]
    elif tag == 'sectPr':
        sectPr = child
        text_str = "[FINAL BODY sectPr]"
    else:
        text_str = f"[{tag}]"
    
    if sectPr is not None:
        top = sectPr.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pgMar')
        top_val = top.attrib.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}top') if top is not None else "None"
        print(f"Section {sec_idx} ends at elem {idx:03d} ({tag}): top={top_val} dxa. Preceding text: '{text_str}'")
        sec_idx += 1
