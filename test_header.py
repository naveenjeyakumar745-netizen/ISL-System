import docx
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

doc = Document()
sec = doc.sections[0]
sec.top_margin = Cm(3.0)
sec.bottom_margin = Cm(2.0)
sec.left_margin = Cm(3.5)
sec.right_margin = Cm(2.5)

p_head = sec.header.paragraphs[0]
p_head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"><w:r><w:rPr><w:rFonts {nsdecls("w")} w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz {nsdecls("w")} w:val="24"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>')
p_head._p.append(fld)

p = doc.add_paragraph('Test paragraph in body')
doc.save('test_header.docx')
print('Successfully saved test_header.docx with formatted run')
