import docx

doc = docx.Document('Real_Time_Intelligent_ISL_Communication_System_Report_30_Refs.docx')

print("Paragraphs overview around breaks:")
for i, p in enumerate(doc.paragraphs):
    has_pb = any('w:br' in r._r.xml and 'page' in r._r.xml for r in p.runs)
    if has_pb or len(p.text.strip()) == 0 and i < 35:
        print(f"P{i:02d}: text='{p.text[:30]}' | has_pb={has_pb}")

print("\nSections overview:")
for i, s in enumerate(doc.sections):
    print(f"Section {i}: start_type={s.start_type}, top={s.top_margin.inches}in, bottom={s.bottom_margin.inches}in, left={s.left_margin.inches}in, right={s.right_margin.inches}in")
    print(f"  Header text: {[p.text for p in s.header.paragraphs]}")
    print(f"  Footer text: {[p.text for p in s.footer.paragraphs]}")
