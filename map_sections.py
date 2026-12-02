import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc = docx.Document(doc_path)

# Let's map paragraphs to sections
# In python-docx, section breaks are stored inside the pPr of the paragraph that precedes the section break, or at the end of the body.
# Let's see the text in each section by inspecting the document body elements.

body = doc._body._body
sections_info = []
current_sec_idx = 0

p_idx = 0
tbl_idx = 0

for child in body:
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        p = doc.paragraphs[p_idx]
        sectPr = child.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pPr/{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr')
        has_pb = any('w:br' in r._r.xml and 'page' in r._r.xml for r in p.runs)
        
        # print first 50 chars of paragraph if important or sectPr
        text_snippet = p.text.strip().replace('\n', ' ')[:45]
        if sectPr is not None:
            print(f"P{p_idx:03d} [SECTION BREAK -> Section {current_sec_idx + 1}]: text='{text_snippet}'")
            current_sec_idx += 1
        elif has_pb:
            print(f"P{p_idx:03d} [PAGE BREAK]: text='{text_snippet}'")
        elif any(k in p.text.upper() for k in ["CHAPTER", "ABSTRACT", "ACKNOWLEDGEMENT", "CONTENTS", "BONAFIDE", "REAL-TIME", "REFERENCES"]):
            print(f"P{p_idx:03d} [HEADING in Sec {current_sec_idx}]: text='{text_snippet}'")
        p_idx += 1
    elif tag == 'tbl':
        tbl = doc.tables[tbl_idx]
        print(f"TBL{tbl_idx:02d} [in Sec {current_sec_idx}]: rows={len(tbl.rows)}, cols={len(tbl.columns)}, cell(0,0)='{tbl.rows[0].cells[0].text.strip()[:30]}'")
        tbl_idx += 1
    elif tag == 'sectPr':
        print(f"FINAL sectPr -> Section {current_sec_idx}")
