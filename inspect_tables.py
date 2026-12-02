import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc = docx.Document(doc_path)

print(f"Total tables: {len(doc.tables)}")
for i, tbl in enumerate(doc.tables):
    first_cell = tbl.rows[0].cells[0].text.strip().replace('\n', ' ')
    print(f"Table {i}: rows={len(tbl.rows)}, cols={len(tbl.columns)}, cell(0,0)='{first_cell[:45]}'")
