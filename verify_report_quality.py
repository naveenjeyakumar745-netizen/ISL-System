import docx
from docx.shared import Inches, Pt, Cm

doc_path = "Real_Time_Intelligent_ISL_Communication_System_Report_Final.docx"
doc = docx.Document(doc_path)

print(f"=== VERIFICATION OF {doc_path} ===")
print(f"Total sections: {len(doc.sections)}")
print(f"Total paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")

# 1. Sections and Margins
for i, s in enumerate(doc.sections):
    print(f"\n--- Section {i} ---")
    print(f"Margins (cm): Top={s.top_margin.cm:.2f}, Bottom={s.bottom_margin.cm:.2f}, Left={s.left_margin.cm:.2f}, Right={s.right_margin.cm:.2f}")
    print(f"Header distance: {s.header_distance.cm:.2f} cm")
    
    # Headers
    h_pars = s.header.paragraphs
    print(f"Header paragraphs count: {len(h_pars)}")
    for hp in h_pars:
        print(f"  Header text: '{hp.text}' | align={hp.alignment} | has_field={'w:fldSimple' in hp._p.xml}")
    
    # Footers
    f_pars = s.footer.paragraphs
    for fp in f_pars:
        if fp.text.strip() or 'w:fldSimple' in fp._p.xml:
            print(f"  Footer text: '{fp.text}' | align={fp.alignment}")

# 2. Check for blank paragraphs with page breaks
print("\n--- Checking for redundant/blank page breaks ---")
blank_breaks = []
for idx, p in enumerate(doc.paragraphs):
    has_pb = any('w:br' in r._r.xml and 'page' in r._r.xml for r in p.runs)
    is_empty = len(p.text.strip()) == 0
    if has_pb and is_empty:
        # Check if preceding or following paragraph is also empty
        prev_empty = idx > 0 and len(doc.paragraphs[idx-1].text.strip()) == 0
        next_empty = idx < len(doc.paragraphs) - 1 and len(doc.paragraphs[idx+1].text.strip()) == 0
        blank_breaks.append((idx, prev_empty, next_empty))

print(f"Empty paragraphs with page break: {len(blank_breaks)} (should be clean page breaks)")
for b in blank_breaks[:10]:
    print(f"  P{b[0]}: prev_empty={b[1]}, next_empty={b[2]}")

# 3. Check Body Font Size
font_sizes = {}
font_names = {}
for p in doc.paragraphs:
    for r in p.runs:
        sz = r.font.size.pt if r.font.size else "None"
        fn = r.font.name or "None"
        font_sizes[sz] = font_sizes.get(sz, 0) + 1
        font_names[fn] = font_names.get(fn, 0) + 1

print("\n--- Font verification ---")
print("Font names:", font_names)
print("Font sizes:", font_sizes)

# 4. Check chapter headings space_before
print("\n--- Chapter headings space_before verification ---")
for idx, p in enumerate(doc.paragraphs):
    if p.text.startswith("CHAPTER ") or p.text == "REFERENCES":
        sb = p.paragraph_format.space_before.pt if p.paragraph_format.space_before else 0
        print(f"  P{idx:03d} '{p.text[:25]}': space_before={sb:.1f} pt (2.0 cm = 56.7 pt -> Total top = {3.0 + sb/28.3465:.2f} cm)")

# 5. Check images
print("\n--- Images in document ---")
for r_id, rel in doc.part.rels.items():
    if 'image' in rel.target_ref:
        print(f"  Image rel: {r_id} -> {rel.target_ref}")
