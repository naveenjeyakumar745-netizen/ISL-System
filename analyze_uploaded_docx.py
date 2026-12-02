import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc = docx.Document(doc_path)

print(f"Total paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")
print(f"Total sections: {len(doc.sections)}")

for i, s in enumerate(doc.sections):
    print(f"\n--- Section {i} ---")
    print(f"Start type: {s.start_type}")
    print(f"Margins (cm): Top={s.top_margin.cm:.2f}, Bottom={s.bottom_margin.cm:.2f}, Left={s.left_margin.cm:.2f}, Right={s.right_margin.cm:.2f}")
    print(f"Different first page: {s.different_first_page_header_footer}")
    
    # Check headers
    h_text = " | ".join(p.text.strip() for p in s.header.paragraphs if p.text.strip())
    f_text = " | ".join(p.text.strip() for p in s.footer.paragraphs if p.text.strip())
    print(f"Header: {h_text}")
    print(f"Footer: {f_text}")
    
    # Check header XML for page fields
    for p in s.header.paragraphs:
        if 'w:fldSimple' in p._p.xml or 'w:instrText' in p._p.xml:
            print(f"  Header contains page field: {p._p.xml[:200]}")
    for p in s.footer.paragraphs:
        if 'w:fldSimple' in p._p.xml or 'w:instrText' in p._p.xml:
            print(f"  Footer contains page field: {p._p.xml[:200]}")

print("\n--- Non-empty paragraphs sample ---")
for idx, p in enumerate(doc.paragraphs):
    if any(k in p.text.upper() for k in ["CHAPTER", "ABSTRACT", "ACKNOWLEDGEMENT", "CONTENTS", "BONAFIDE", "REAL-TIME", "REFERENCES"]):
        print(f"P{idx:03d}: {p.text[:60]}")
