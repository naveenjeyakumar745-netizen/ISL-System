import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc = docx.Document(doc_path)

print("Checking empty paragraphs and page breaks:")
for i, p in enumerate(doc.paragraphs):
    has_pb = any('w:br' in r._r.xml and 'page' in r._r.xml for r in p.runs)
    has_sectPr = p._p.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pPr/{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr') is not None
    is_empty = len(p.text.strip()) == 0
    if has_pb or has_sectPr or is_empty:
        print(f"P{i:03d}: empty={is_empty}, has_pb={has_pb}, has_sectPr={has_sectPr}, text='{p.text[:30]}'")
