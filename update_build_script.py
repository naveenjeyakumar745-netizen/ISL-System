import re

with open('build_anna_university_report.py', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Add Cm import if not present
if 'from docx.shared import Inches, Pt, RGBColor' in code:
    code = code.replace(
        'from docx.shared import Inches, Pt, RGBColor',
        'from docx.shared import Inches, Pt, Cm, RGBColor'
    )

# 2. Update add_chapter_heading to have 56.7 pt space_before (2.0 cm)
# Since top margin is 3.0 cm, 3.0 cm + 2.0 cm = exactly 5.0 cm at the start of each chapter!
old_chap_h = '''def add_chapter_heading(doc, chapter_num, chapter_title):
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_before = Pt(28)'''

new_chap_h = '''def add_chapter_heading(doc, chapter_num, chapter_title):
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # First page of chapter top spacing: Section top margin is 3.0 cm.
    # 5.0 cm - 3.0 cm = 2.0 cm = 56.7 pt space_before!
    p1.paragraph_format.space_before = Pt(56.7)'''

if old_chap_h in code:
    code = code.replace(old_chap_h, new_chap_h)
    print("Updated add_chapter_heading space_before to Pt(56.7)")
else:
    print("Warning: old_chap_h not matched directly, checking regex")

# 3. Update Section 1 margins (Cover & Bonafide)
old_s1 = '''    s1 = doc.sections[0]
    s1.top_margin = Inches(1.0)
    s1.bottom_margin = Inches(1.0)
    s1.left_margin = Inches(1.5)  # 38 mm binding specification
    s1.right_margin = Inches(1.0)'''

new_s1 = '''    s1 = doc.sections[0]
    s1.top_margin = Cm(3.0)
    s1.bottom_margin = Cm(2.0)
    s1.left_margin = Cm(3.5)
    s1.right_margin = Cm(2.5)
    s1.header.is_linked_to_previous = False
    s1.footer.is_linked_to_previous = False'''

if old_s1 in code:
    code = code.replace(old_s1, new_s1)
    print("Updated Section 1 margins")

# 4. Insert logos on cover page before college name
old_cover_bottom = '''    p_btech = doc.add_paragraph()
    p_btech.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_btech.paragraph_format.space_after = Pt(4)
    p_btech.paragraph_format.line_spacing = 1.5
    r = p_btech.add_run("BACHELOR OF ENGINEERING\\nIN\\nCOMPUTER SCIENCE AND ENGINEERING")
    r.font.name = 'Times New Roman'; r.font.size = Pt(16); r.font.bold = True

    p_inst = doc.add_paragraph()'''

new_cover_bottom = '''    p_btech = doc.add_paragraph()
    p_btech.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_btech.paragraph_format.space_after = Pt(12)
    p_btech.paragraph_format.line_spacing = 1.5
    r = p_btech.add_run("BACHELOR OF ENGINEERING\\nIN\\nCOMPUTER SCIENCE AND ENGINEERING")
    r.font.name = 'Times New Roman'; r.font.size = Pt(16); r.font.bold = True

    # College and Anna University Logos side by side
    tbl_logos = doc.add_table(rows=1, cols=2)
    tbl_logos.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_logos.autofit = False
    tbl_logos.columns[0].width = Inches(2.9)
    tbl_logos.columns[1].width = Inches(2.9)

    c0 = tbl_logos.cell(0, 0).paragraphs[0]
    c0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if os.path.exists("report_figures/logos/image1.jpeg"):
        r0 = c0.add_run()
        r0.add_picture("report_figures/logos/image1.jpeg", width=Inches(1.25))

    c1 = tbl_logos.cell(0, 1).paragraphs[0]
    c1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if os.path.exists("report_figures/logos/image2.jpeg"):
        r1 = c1.add_run()
        r1.add_picture("report_figures/logos/image2.jpeg", width=Inches(1.25))

    p_inst = doc.add_paragraph()'''

if old_cover_bottom in code:
    code = code.replace(old_cover_bottom, new_cover_bottom)
    print("Added logos to cover page")

# 5. Update Bonafide candidate names formatting if needed
# 6. Update Section 2 (Preliminaries)
old_s2_setup = '''    # -------------------------------------------------------------
    # SECTION 2: ABSTRACT & LISTS (Roman Numerals starting at iii)
    # -------------------------------------------------------------
    s2 = doc.add_section(WD_SECTION.NEW_PAGE)
    s2.top_margin = Inches(1.0)
    s2.bottom_margin = Inches(1.0)
    s2.left_margin = Inches(1.5)
    s2.right_margin = Inches(1.0)
    s2.footer.is_linked_to_previous = False
    
    # Configure lowerRoman numbering starting at iii
    sectPr2 = s2._sectPr
    pgNumType2 = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="lowerRoman" w:start="3"/>')
    sectPr2.append(pgNumType2)
    p_foot2 = s2.footer.paragraphs[0]
    p_foot2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld2 = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
    p_foot2._p.append(fld2)'''

new_s2_setup = '''    # -------------------------------------------------------------
    # SECTION 2: ACKNOWLEDGEMENT, ABSTRACT & LISTS (Roman Numerals starting at ii)
    # -------------------------------------------------------------
    s2 = doc.add_section(WD_SECTION.NEW_PAGE)
    s2.top_margin = Cm(3.0)
    s2.bottom_margin = Cm(2.0)
    s2.left_margin = Cm(3.5)
    s2.right_margin = Cm(2.5)
    s2.header_distance = Cm(1.5)
    s2.header.is_linked_to_previous = False
    s2.footer.is_linked_to_previous = False
    
    # Page numbers in top right corner (header right-aligned)
    sectPr2 = s2._sectPr
    pgNumType2 = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="lowerRoman" w:start="2"/>')
    sectPr2.append(pgNumType2)
    p_head2 = s2.header.paragraphs[0]
    p_head2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fld2 = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"><w:r><w:rPr><w:rFonts {nsdecls("w")} w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz {nsdecls("w")} w:val="24"/></w:rPr><w:t>ii</w:t></w:r></w:fldSimple>')
    p_head2._p.append(fld2)

    # Acknowledgement
    p_ack_h = doc.add_paragraph()
    p_ack_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ack_h.paragraph_format.space_before = Pt(20)
    p_ack_h.paragraph_format.space_after = Pt(20)
    r = p_ack_h.add_run("ACKNOWLEDGEMENT")
    r.font.name = 'Times New Roman'; r.font.size = Pt(16); r.font.bold = True

    ack_paras = [
        "First and foremost, we thank the GOD ALMIGHTY for blessing us with the mental strength that was needed to carry out the project work. We thank our Chairman Dr. P. APPUKUTTY, M.E., FIE., FIV., for his extensive support to successfully carry out this project.",
        "We take privilege in expressing our sincere and heartfelt thanks and gratitude to our beloved Principal Dr. T. MANIGANDAN, M.E., Ph.D., for providing us an opportunity to carry out this project work.",
        "We express our heartfelt thanks to Dr. D. CHITRA, M.E., Ph.D., Professor and Head, Department of Computer Science and Engineering, for her technical guidance and constructive suggestions provided throughout the project work.",
        "We take pride in expressing our sincere and deepest thanks to our project guide Mrs. M. GAYATHRI, M.E., Assistant Professor, Department of Computer Science and Engineering, for her technical guidance, constructive criticism and many valuable suggestions provided throughout the project work.",
        "We take this opportunity to thank and pay gratitude to our project Coordinator Dr. S. SURESHKUMAR, M.E., Ph.D., Associate Professor, Department of Computer Science and Engineering, and all teaching and non-teaching staff members of our department for their encouragement and valuable suggestions.",
        "We also express our gratitude to our parents, friends, family and all others whose support and love have always been with us in carrying out this project work successfully."
    ]

    for p_text in ack_paras:
        add_general_text(doc, p_text, space_after=8, line_spacing=1.5)

    doc.add_page_break()'''

if old_s2_setup in code:
    code = code.replace(old_s2_setup, new_s2_setup)
    print("Updated Section 2 with Acknowledgement and top-right header page number")

# 7. Update Section 3 (Body Chapters)
old_s3_setup = '''    # -------------------------------------------------------------
    # SECTION 3: CHAPTERS 1-7 & REFERENCES (Arabic Numerals starting at 1)
    # -------------------------------------------------------------
    s3 = doc.add_section(WD_SECTION.NEW_PAGE)
    s3.top_margin = Inches(1.0)
    s3.bottom_margin = Inches(1.0)
    s3.left_margin = Inches(1.5)
    s3.right_margin = Inches(1.0)
    s3.footer.is_linked_to_previous = False

    sectPr3 = s3._sectPr
    pgNumType3 = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="decimal" w:start="1"/>')
    sectPr3.append(pgNumType3)
    p_foot3 = s3.footer.paragraphs[0]
    p_foot3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld3 = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
    p_foot3._p.append(fld3)'''

new_s3_setup = '''    # -------------------------------------------------------------
    # SECTION 3: CHAPTERS 1-7 & REFERENCES (Arabic Numerals starting at 1)
    # -------------------------------------------------------------
    s3 = doc.add_section(WD_SECTION.NEW_PAGE)
    # Anna University Thesis Margins: Top 3.0 cm, Bottom 2.0 cm, Left 3.5 cm, Right 2.5 cm
    s3.top_margin = Cm(3.0)
    s3.bottom_margin = Cm(2.0)
    s3.left_margin = Cm(3.5)
    s3.right_margin = Cm(2.5)
    s3.header_distance = Cm(1.5)
    s3.header.is_linked_to_previous = False
    s3.footer.is_linked_to_previous = False

    # Page numbers in top right corner (header right-aligned)
    sectPr3 = s3._sectPr
    pgNumType3 = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="decimal" w:start="1"/>')
    sectPr3.append(pgNumType3)
    p_head3 = s3.header.paragraphs[0]
    p_head3.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fld3 = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"><w:r><w:rPr><w:rFonts {nsdecls("w")} w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz {nsdecls("w")} w:val="24"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>')
    p_head3._p.append(fld3)'''

if old_s3_setup in code:
    code = code.replace(old_s3_setup, new_s3_setup)
    print("Updated Section 3 with top-right header page number and exact margins")

# 8. Add page breaks before Chapter 2, 3, 4, 5, 6, 7, and References
chapters_to_break = [
    ('# CHAPTER 2\n    # =========================================================\n    add_chapter_heading(doc, "2"', 'doc.add_page_break()\n\n    # CHAPTER 2\n    # =========================================================\n    add_chapter_heading(doc, "2"'),
    ('# CHAPTER 3\n    # =========================================================\n    add_chapter_heading(doc, "3"', 'doc.add_page_break()\n\n    # CHAPTER 3\n    # =========================================================\n    add_chapter_heading(doc, "3"'),
    ('# CHAPTER 4\n    # =========================================================\n    add_chapter_heading(doc, "4"', 'doc.add_page_break()\n\n    # CHAPTER 4\n    # =========================================================\n    add_chapter_heading(doc, "4"'),
    ('# CHAPTER 5\n    # =========================================================\n    add_chapter_heading(doc, "5"', 'doc.add_page_break()\n\n    # CHAPTER 5\n    # =========================================================\n    add_chapter_heading(doc, "5"'),
    ('# CHAPTER 6\n    # =========================================================\n    add_chapter_heading(doc, "6"', 'doc.add_page_break()\n\n    # CHAPTER 6\n    # =========================================================\n    add_chapter_heading(doc, "6"'),
    ('# CHAPTER 7\n    # =========================================================\n    add_chapter_heading(doc, "7"', 'doc.add_page_break()\n\n    # CHAPTER 7\n    # =========================================================\n    add_chapter_heading(doc, "7"'),
]

for old_c, new_c in chapters_to_break:
    if old_c in code:
        code = code.replace(old_c, new_c)
        print(f"Added page break before {old_c.split()[1]}")

# 9. Update References heading to start on a new page and have 56.7 pt space_before (5.0 cm top space)
old_ref_h = '''    # References (Section 3.10: Bold 16 pt Centered, Arabic numerals)
    p_ref_h = doc.add_paragraph()
    p_ref_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ref_h.paragraph_format.space_before = Pt(28)'''

new_ref_h = '''    doc.add_page_break()

    # References (Section 3.10: Bold 16 pt Centered, Arabic numerals)
    p_ref_h = doc.add_paragraph()
    p_ref_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ref_h.paragraph_format.space_before = Pt(56.7)'''

if old_ref_h in code:
    code = code.replace(old_ref_h, new_ref_h)
    print("Updated References heading space_before to Pt(56.7) with page break")

# 10. Update output paths to include Real_Time_Intelligent_ISL_Communication_System_Report_Final.docx
old_save = '''    out_path = "Real_Time_Intelligent_ISL_Communication_System_Report.docx"
    alt_path = "Real_Time_Intelligent_ISL_Communication_System_Report_30_Refs.docx"
    try:
        doc.save(out_path)
        print(f"Successfully generated: {out_path}")
    except PermissionError:
        doc.save(alt_path)
        print(f"Note: {out_path} was open in Microsoft Word. Saved to: {alt_path}")'''

new_save = '''    out_path = "Real_Time_Intelligent_ISL_Communication_System_Report.docx"
    alt_path = "Real_Time_Intelligent_ISL_Communication_System_Report_30_Refs.docx"
    final_path = "Real_Time_Intelligent_ISL_Communication_System_Report_Final.docx"
    
    # Save to all accessible paths
    for p in [final_path, alt_path, out_path]:
        try:
            doc.save(p)
            print(f"Successfully generated: {p}")
        except PermissionError:
            print(f"File was locked (open in Word): {p}")'''

if old_save in code:
    code = code.replace(old_save, new_save)
    print("Updated save block")

with open('build_anna_university_report.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("Finished updating build_anna_university_report.py")
