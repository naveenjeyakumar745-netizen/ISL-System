import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

doc = Document()
s1 = doc.sections[0]
doc.add_paragraph('Section 1 text')

s2 = doc.add_section(WD_SECTION.NEW_PAGE)
s2.footer.is_linked_to_previous = False
sectPr2 = s2._sectPr
pgNumType2 = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="lowerRoman" w:start="3"/>')
sectPr2.append(pgNumType2)
p_foot2 = s2.footer.paragraphs[0]
p_foot2.alignment = WD_ALIGN_PARAGRAPH.CENTER
fld2 = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
p_foot2._p.append(fld2)
doc.add_paragraph('Section 2 text')

s3 = doc.add_section(WD_SECTION.NEW_PAGE)
s3.footer.is_linked_to_previous = False
sectPr3 = s3._sectPr
pgNumType3 = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="decimal" w:start="1"/>')
sectPr3.append(pgNumType3)
p_foot3 = s3.footer.paragraphs[0]
p_foot3.alignment = WD_ALIGN_PARAGRAPH.CENTER
fld3 = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
p_foot3._p.append(fld3)
doc.add_paragraph('Section 3 text')

doc.save('test_sect_ok.docx')
print('Success!')
