import docx
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

p1 = "Indian Sign Language (ISL) serves as the primary visual-gestural language for millions of deaf and hard-of-hearing individuals across India. Because the overwhelming majority of the hearing population possesses no knowledge of sign language, an acute communication barrier persists across daily educational, vocational, medical, and commercial interactions. While conventional technological solutions have explored wearable electronic gloves with physical flex sensors or image-heavy deep neural architectures, these approaches frequently suffer from severe practical limitations including physical discomfort, expensive maintenance, and intense computational bottlenecks requiring dedicated graphics hardware."

p2 = "The present work presents the design, implementation, and empirical verification of a Real-Time Intelligent Indian Sign Language Communication System designed to operate using an ordinary commodity webcam on consumer CPU hardware. Moving beyond isolated single-hand prototypes, the proposed system achieves simultaneous two-hand detection (bimanual disambiguation) and recognizes an extensive vocabulary of 100 Indian Sign Language signs (covering alphabets A-Z, numbers 1-10, greetings, emotions, family, actions, objects, and questions) alongside an active neutral resting state."

p3 = "The computer vision pipeline leverages Google MediaPipe Tasks Vision WebAssembly directly within the client browser to extract 21 three-dimensional landmarks per hand (42 hand landmarks) and 33 upper-body pose landmarks in real time. Coordinates are translated relative to wrist and mid-shoulder origins and scaled relative to metacarpophalangeal (MCP) and inter-shoulder baselines, producing a compact 235-dimensional invariant feature vector per frame. Temporal dynamics are evaluated using a Temporal 1D-CNN + Bidirectional Gated Recurrent Unit (BiGRU) sequence neural network running via local ONNX Runtime CPU inference with sub-millisecond execution latency (~0.8 ms). Predictions are stabilized using a majority-voting smoother (N=5) and an adaptive confidence streak gate (K=3, cooldown=1200 ms). An un-mirrored real-time in-frame Heads-Up Display (HUD) renders recognized signs directly inside the live video frame. An interactive sentence builder aggregates recognized signs into coherent statements, and speech synthesis is generated directly through the browser-native Web Speech API configured with an Indian-English (en-IN) voice profile."

doc = docx.Document()
section = doc.sections[0]
section.page_width = Inches(8.27)
section.page_height = Inches(11.69)
section.top_margin = Inches(1.0)
section.bottom_margin = Inches(1.0)
section.left_margin = Inches(1.5)
section.right_margin = Inches(1.0)

# Configure lowerRoman numbering starting at iii
sectPr = section._sectPr
pgNumType = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="lowerRoman" w:start="3"/>')
sectPr.append(pgNumType)
p_foot = section.footer.paragraphs[0]
p_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
p_foot._p.append(fld)

# Title
p_title = doc.add_paragraph()
p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_title.paragraph_format.space_before = Pt(0)
p_title.paragraph_format.space_after = Pt(18)
r_title = p_title.add_run("ABSTRACT")
r_title.font.name = "Times New Roman"
r_title.font.size = Pt(16)
r_title.font.bold = True

for text in [p1, p2, p3]:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Inches(0.5)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.35
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)

doc.save("Abstract_Single_Page.docx")
print("Successfully generated Abstract_Single_Page.docx")
