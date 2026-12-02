"""
Script to generate a highly professional, 20-slide PowerPoint presentation
for the project:
REAL-TIME INTELLIGENT INDIAN SIGN LANGUAGE COMMUNICATION SYSTEM

Designed following the P. A. College of Engineering and Technology template
and formatting standards.
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Colors
    NAVY = RGBColor(15, 23, 42)        # #0F172A
    INDIGO = RGBColor(79, 70, 229)     # #4F46E5
    SLATE = RGBColor(71, 85, 105)      # #475569
    LIGHT_BG = RGBColor(248, 250, 252) # #F8FAFC
    BORDER_COL = RGBColor(203, 213, 225) # #CBD5E1
    WHITE = RGBColor(255, 255, 255)
    MAROON = RGBColor(128, 0, 0)
    DARK_BLUE = RGBColor(15, 32, 66)
    CARD_BG = RGBColor(241, 245, 249)

    college_logo = "report_figures/logos/image1.jpeg"
    univ_logo = "report_figures/logos/image2.jpeg"

    def apply_header(slide, title_text, contd=False):
        # Header banner text
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.8))
        tf = title_box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = title_text + (" (Contd..)" if contd else "")
        p.font.name = "Arial"
        p.font.size = Pt(24)
        p.font.bold = True
        p.font.color.rgb = DARK_BLUE
        
        # Accent line below title
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.15), Inches(11.733), Inches(0.04))
        line.fill.solid()
        line.fill.fore_color.rgb = INDIGO
        line.line.color.rgb = INDIGO

    def apply_footer(slide, slide_num):
        footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.05), Inches(9.0), Inches(0.35))
        tf = footer_box.text_frame
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = "P. A. College of Engineering and Technology"
        p.font.name = "Arial"
        p.font.size = Pt(11)
        p.font.color.rgb = SLATE

        num_box = slide.shapes.add_textbox(Inches(11.5), Inches(7.05), Inches(1.0), Inches(0.35))
        tf2 = num_box.text_frame
        tf2.margin_left = tf2.margin_top = tf2.margin_right = tf2.margin_bottom = 0
        p2 = tf2.paragraphs[0]
        p2.alignment = PP_ALIGN.RIGHT
        p2.text = str(slide_num)
        p2.font.name = "Arial"
        p2.font.size = Pt(12)
        p2.font.bold = True
        p2.font.color.rgb = DARK_BLUE

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    slide1 = prs.slides.add_slide(blank_layout)
    
    # Top Institution Text
    top_box = slide1.shapes.add_textbox(Inches(1.0), Inches(0.3), Inches(11.333), Inches(1.2))
    tf = top_box.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.text = "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING"
    p1.font.name = "Arial"
    p1.font.size = Pt(15)
    p1.font.bold = True
    p1.font.color.rgb = MAROON

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = "(Accredited by NBA)"
    p2.font.name = "Arial"
    p2.font.size = Pt(12)
    p2.font.color.rgb = SLATE

    p3 = tf.add_paragraph()
    p3.alignment = PP_ALIGN.CENTER
    p3.text = "P. A. COLLEGE OF ENGINEERING AND TECHNOLOGY"
    p3.font.name = "Arial"
    p3.font.size = Pt(18)
    p3.font.bold = True
    p3.font.color.rgb = DARK_BLUE

    p4 = tf.add_paragraph()
    p4.alignment = PP_ALIGN.CENTER
    p4.text = "(An Autonomous Institution | Accredited by NAAC with 'A' Grade)\nPollachi, Coimbatore – 642 002"
    p4.font.name = "Arial"
    p4.font.size = Pt(11)
    p4.font.color.rgb = SLATE

    # Add Logos
    if os.path.exists(college_logo):
        slide1.shapes.add_picture(college_logo, Inches(1.2), Inches(0.4), height=Inches(1.2))
    if os.path.exists(univ_logo):
        slide1.shapes.add_picture(univ_logo, Inches(10.8), Inches(0.4), height=Inches(1.2))

    # Title Card
    title_rect = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(2.2), Inches(11.333), Inches(1.8))
    title_rect.fill.solid()
    title_rect.fill.fore_color.rgb = RGBColor(241, 245, 249)
    title_rect.line.color.rgb = INDIGO
    title_rect.line.width = Pt(2)
    
    tf_t = title_rect.text_frame
    tf_t.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_t = tf_t.paragraphs[0]
    p_t.alignment = PP_ALIGN.CENTER
    p_t.text = "REAL-TIME INTELLIGENT INDIAN SIGN LANGUAGE\nCOMMUNICATION SYSTEM"
    p_t.font.name = "Arial"
    p_t.font.size = Pt(24)
    p_t.font.bold = True
    p_t.font.color.rgb = DARK_BLUE

    p_sub = tf_t.add_paragraph()
    p_sub.alignment = PP_ALIGN.CENTER
    p_sub.text = "A Multimodal Dual-Hand Vision & Sub-Millisecond ONNX Neural Inference Framework"
    p_sub.font.name = "Arial"
    p_sub.font.size = Pt(13)
    p_sub.font.color.rgb = INDIGO

    # Presenters and Guide Containers
    # Presenters Box (Left)
    pres_box = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.0), Inches(4.3), Inches(5.4), Inches(2.3))
    pres_box.fill.solid()
    pres_box.fill.fore_color.rgb = WHITE
    pres_box.line.color.rgb = BORDER_COL
    tf_pres = pres_box.text_frame
    tf_pres.margin_left = Inches(0.3)
    tf_pres.margin_top = Inches(0.2)
    p_ph = tf_pres.paragraphs[0]
    p_ph.text = "PRESENTED BY:"
    p_ph.font.name = "Arial"
    p_ph.font.size = Pt(14)
    p_ph.font.bold = True
    p_ph.font.color.rgb = DARK_BLUE

    members = [
        ("KAMALAKANNAN K", "721723104058"),
        ("NAVEEN J", "721723104089"),
        ("NAVEEN P", "721723104090")
    ]
    for name, regno in members:
        pm = tf_pres.add_paragraph()
        pm.text = f"• {name} ({regno})"
        pm.font.name = "Arial"
        pm.font.size = Pt(13)
        pm.font.bold = True
        pm.font.color.rgb = NAVY

    p_deg = tf_pres.add_paragraph()
    p_deg.text = "B.E. Computer Science and Engineering"
    p_deg.font.name = "Arial"
    p_deg.font.size = Pt(11)
    p_deg.font.color.rgb = SLATE

    # Guide Box (Right)
    guide_box = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.933), Inches(4.3), Inches(5.4), Inches(2.3))
    guide_box.fill.solid()
    guide_box.fill.fore_color.rgb = WHITE
    guide_box.line.color.rgb = BORDER_COL
    tf_guide = guide_box.text_frame
    tf_guide.margin_left = Inches(0.3)
    tf_guide.margin_top = Inches(0.2)
    p_gh = tf_guide.paragraphs[0]
    p_gh.text = "PROJECT SUPERVISOR & GUIDE:"
    p_gh.font.name = "Arial"
    p_gh.font.size = Pt(14)
    p_gh.font.bold = True
    p_gh.font.color.rgb = DARK_BLUE

    p_gname = tf_guide.add_paragraph()
    p_gname.text = "Mrs. M. GAYATHRI, M.E.,"
    p_gname.font.name = "Arial"
    p_gname.font.size = Pt(14)
    p_gname.font.bold = True
    p_gname.font.color.rgb = MAROON

    p_gdes = tf_guide.add_paragraph()
    p_gdes.text = "Assistant Professor\nDepartment of Computer Science and Engineering"
    p_gdes.font.name = "Arial"
    p_gdes.font.size = Pt(12)
    p_gdes.font.color.rgb = NAVY

    p_hod = tf_guide.add_paragraph()
    p_hod.text = "HOD: Dr. D. CHITRA, M.E., Ph.D. | Professor & Head"
    p_hod.font.name = "Arial"
    p_hod.font.size = Pt(11)
    p_hod.font.color.rgb = SLATE

    apply_footer(slide1, 1)

    # =========================================================================
    # SLIDE 2: AGENDA
    # =========================================================================
    slide2 = prs.slides.add_slide(blank_layout)
    apply_header(slide2, "AGENDA")
    
    agenda_items_col1 = [
        ("01", "Project Objective & Scope"),
        ("02", "Introduction & Problem Motivation"),
        ("03", "Literature Survey & Technological Trends"),
        ("04", "Existing Systems & Operational Drawbacks"),
        ("05", "Proposed System & Key Innovations"),
        ("06", "End-to-End System Architecture")
    ]
    agenda_items_col2 = [
        ("07", "Model Pipeline & Geometric Invariance"),
        ("08", "System Specifications (Hardware/Software)"),
        ("09", "Implementation Modules Description"),
        ("10", "Experimental Results & Verification Matrix"),
        ("11", "Performance Metrics & Category Accuracies"),
        ("12", "Conclusion & Future Enhancements")
    ]

    for idx, (num, item) in enumerate(agenda_items_col1):
        top_pos = Inches(1.5 + idx * 0.85)
        nb = slide2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), top_pos, Inches(0.8), Inches(0.65))
        nb.fill.solid()
        nb.fill.fore_color.rgb = INDIGO
        nb.line.color.rgb = INDIGO
        tf_nb = nb.text_frame
        tf_nb.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf_nb.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = num
        p.font.name = "Arial"
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = WHITE

        tb = slide2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.95), top_pos, Inches(4.5), Inches(0.65))
        tb.fill.solid()
        tb.fill.fore_color.rgb = CARD_BG
        tb.line.color.rgb = BORDER_COL
        tf_tb = tb.text_frame
        tf_tb.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf_tb.margin_left = Inches(0.2)
        p = tf_tb.paragraphs[0]
        p.text = item
        p.font.name = "Arial"
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = NAVY

    for idx, (num, item) in enumerate(agenda_items_col2):
        top_pos = Inches(1.5 + idx * 0.85)
        nb = slide2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.2), top_pos, Inches(0.8), Inches(0.65))
        nb.fill.solid()
        nb.fill.fore_color.rgb = DARK_BLUE
        nb.line.color.rgb = DARK_BLUE
        tf_nb = nb.text_frame
        tf_nb.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf_nb.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = num
        p.font.name = "Arial"
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = WHITE

        tb = slide2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.15), top_pos, Inches(4.38), Inches(0.65))
        tb.fill.solid()
        tb.fill.fore_color.rgb = CARD_BG
        tb.line.color.rgb = BORDER_COL
        tf_tb = tb.text_frame
        tf_tb.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf_tb.margin_left = Inches(0.2)
        p = tf_tb.paragraphs[0]
        p.text = item
        p.font.name = "Arial"
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = NAVY

    apply_footer(slide2, 2)

    # =========================================================================
    # SLIDE 3: OBJECTIVE
    # =========================================================================
    slide3 = prs.slides.add_slide(blank_layout)
    apply_header(slide3, "OBJECTIVE")

    obj_cards = [
        ("Non-Invasive Vision Pipeline", 
         "Develop an accessible, zero-cost Indian Sign Language recognition system that operates using standard commodity webcam hardware on consumer-grade CPUs without requiring wearable sensory gloves or external GPUs."),
        ("Bimanual Disambiguation & 100-Sign Vocabulary",
         "Implement robust simultaneous two-hand tracking and resolve hand-crossing identity swaps via spatial x-disambiguation, recognizing a comprehensive vocabulary of 100 authentic ISL signs plus an active resting state (UNKNOWN)."),
        ("Sub-Millisecond Neural Sequence Inference",
         "Extract a scale-invariant 235-dimensional multi-modal feature vector per frame and perform sequence modeling using an optimized Temporal 1D-CNN + BiGRU model running via ONNX Runtime CPU with ~0.8 ms execution latency."),
        ("End-to-End Multimodal Communication & Speech Output",
         "Provide an un-mirrored in-frame Heads-Up Display (HUD), majority-vote smoothing (N=5), adaptive WordGate hysteresis (K=3), token-based sentence construction, and browser-native text-to-speech (TTS) synthesis in Indian-English.")
    ]

    for i, (title, desc) in enumerate(obj_cards):
        row = i // 2
        col = i % 2
        x = Inches(0.8 + col * 5.95)
        y = Inches(1.5 + row * 2.6)
        card = slide3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(5.75), Inches(2.35))
        card.fill.solid()
        card.fill.fore_color.rgb = WHITE
        card.line.color.rgb = INDIGO if i == 0 else BORDER_COL
        card.line.width = Pt(1.5)

        tf = card.text_frame
        tf.margin_left = Inches(0.3)
        tf.margin_top = Inches(0.25)
        tf.margin_right = Inches(0.3)
        tf.word_wrap = True

        p_t = tf.paragraphs[0]
        p_t.text = f"🎯  {title}"
        p_t.font.name = "Arial"
        p_t.font.size = Pt(15)
        p_t.font.bold = True
        p_t.font.color.rgb = DARK_BLUE

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.name = "Arial"
        p_d.font.size = Pt(12.5)
        p_d.font.color.rgb = SLATE

    apply_footer(slide3, 3)

    # =========================================================================
    # SLIDE 4: INTRODUCTION & MOTIVATION
    # =========================================================================
    slide4 = prs.slides.add_slide(blank_layout)
    apply_header(slide4, "INTRODUCTION & MOTIVATION")

    intro_box = slide4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.5), Inches(5.75), Inches(5.2))
    intro_box.fill.solid()
    intro_box.fill.fore_color.rgb = WHITE
    intro_box.line.color.rgb = BORDER_COL
    tf_in = intro_box.text_frame
    tf_in.margin_left = Inches(0.35)
    tf_in.margin_top = Inches(0.3)
    tf_in.margin_right = Inches(0.35)
    tf_in.word_wrap = True

    p = tf_in.paragraphs[0]
    p.text = "Background & Societal Need"
    p.font.name = "Arial"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE

    bullets_in = [
        "Over 7 million deaf and hard-of-hearing individuals across India rely on Indian Sign Language (ISL) as their primary visual-gestural language.",
        "Acute communication barriers persist across healthcare, banking, educational, judicial, and commercial environments due to lack of sign language literacy among the hearing public.",
        "Signers face extreme dependency on scarce, costly professional human interpreters, restricting daily communicative autonomy.",
        "Multidisciplinary convergence of Computer Vision, Deep Sequence Modeling, and Assistive Human-Computer Interaction offers zero-cost inclusive communication."
    ]
    for b in bullets_in:
        pb = tf_in.add_paragraph()
        pb.text = "• " + b
        pb.font.name = "Arial"
        pb.font.size = Pt(13)
        pb.font.color.rgb = NAVY

    moti_box = slide4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.75), Inches(1.5), Inches(5.75), Inches(5.2))
    moti_box.fill.solid()
    moti_box.fill.fore_color.rgb = CARD_BG
    moti_box.line.color.rgb = INDIGO
    moti_box.line.width = Pt(1.5)
    tf_mot = moti_box.text_frame
    tf_mot.margin_left = Inches(0.35)
    tf_mot.margin_top = Inches(0.3)
    tf_mot.margin_right = Inches(0.35)
    tf_mot.word_wrap = True

    p = tf_mot.paragraphs[0]
    p.text = "Technological Motivation & Paradigm Shift"
    p.font.name = "Arial"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = INDIGO

    bullets_mot = [
        "Wearable Glove Limitations: Fragile physical flex sensors, cumbersome wiring, high unit costs ($150+), and limitation to isolated single-hand signs.",
        "Heavy Video Deep Learning: 3D-CNN models consume huge GPU memory, exhibit high inference latency (>150 ms), and fail on ordinary laptops.",
        "Proposed Non-Invasive Approach: Client-side MediaPipe Tasks WebAssembly (42 hand + 33 pose landmarks) + Python ONNX CPU inference.",
        "Zero-Cost Accessibility: Operates smoothly on commodity laptops (640x480 webcam, 30 FPS, ~0.8 ms inference latency) without specialized hardware."
    ]
    for b in bullets_mot:
        pb = tf_mot.add_paragraph()
        pb.text = "✔ " + b
        pb.font.name = "Arial"
        pb.font.size = Pt(13)
        pb.font.color.rgb = NAVY

    apply_footer(slide4, 4)

    # =========================================================================
    # SLIDE 5: LITERATURE SURVEY (PART 1)
    # =========================================================================
    slide5 = prs.slides.add_slide(blank_layout)
    apply_header(slide5, "LITERATURE SURVEY")

    lit_rows1 = [
        ("YEAR", "AUTHOR", "TITLE", "TECHNOLOGY USED", "LIMITATIONS"),
        ("2022", "Subramanian et al.", "MediaPipe-Optimized GRU Model for ISL Recognition", "MediaPipe Holistic keypoints + Gated Recurrent Unit (GRU)", "Limited vocabulary; single-hand focus; no bimanual disambiguation; lacks speech output."),
        ("2022", "Katoch, Singh & Tiwary", "Indian Sign Language Recognition using SURF with SVM & CNN", "SURF local descriptors + Support Vector Machines (SVM) & CNN", "Sensitive to lighting; handcrafted features; limited to static signs; computationally heavy."),
        ("2021", "Kumar & Sharma", "Evaluation of Deep Models and Optimizers for ISL Recognition", "Deep CNN & ResNet architectures with Adam, RMSprop, SGD", "Requires discrete GPU; isolated static dataset; lacks real-time webcam inference pipeline."),
        ("2023", "Sharma & Anand", "Indian Sign Language Recognition & Translation using LSTM", "MediaPipe Landmarks + Long Short-Term Memory (LSTM)", "Substantial sequence buffers; high sliding window latency; lacks interactive sentence builder.")
    ]

    table_shape = slide5.shapes.add_table(5, 5, Inches(0.8), Inches(1.5), Inches(11.733), Inches(5.1))
    table = table_shape.table
    table.columns[0].width = Inches(1.0)
    table.columns[1].width = Inches(2.2)
    table.columns[2].width = Inches(3.2)
    table.columns[3].width = Inches(2.6)
    table.columns[4].width = Inches(2.733)

    for r_idx, row in enumerate(lit_rows1):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.name = "Arial"
            if r_idx == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = DARK_BLUE
                p.font.bold = True
                p.font.size = Pt(12)
                p.font.color.rgb = WHITE
                p.alignment = PP_ALIGN.CENTER
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else CARD_BG
                p.font.size = Pt(11)
                p.font.color.rgb = NAVY

    apply_footer(slide5, 5)

    # =========================================================================
    # SLIDE 6: LITERATURE SURVEY (PART 2)
    # =========================================================================
    slide6 = prs.slides.add_slide(blank_layout)
    apply_header(slide6, "LITERATURE SURVEY", contd=True)

    lit_rows2 = [
        ("YEAR", "AUTHOR", "TITLE", "TECHNOLOGY USED", "LIMITATIONS"),
        ("2025", "Singh & Verma", "Isolated ISL Recognition with Multihead Attention Transformer", "MediaPipe Landmarks + Multi-Head Self-Attention Transformer", "High parameter count; massive training data required; high computational footprint on edge CPUs."),
        ("2026", "Varanasi, Gupta & Chanda", "Isolated Sign Language Recognition via MediaPipe Landmarks", "MediaPipe 3D Keypoint Geometric Analysis Case Study", "Evaluated isolated static hand shapes; lacks temporal dynamics, continuous gesture detection, and audio TTS."),
        ("2023", "Soni & Rastogi", "Two-Handed Continuous ISL using Spatial-Temporal GCN", "Spatial-Temporal Graph Convolutional Networks (ST-GCN)", "High computational complexity; graph convolution requires high-end hardware; non-browser execution."),
        ("2024", "Patel, Joshi & Shah", "Empirical Benchmark of Deep Sequence Models on Edge Devices", "Comparative Edge Benchmark of BiGRU, LSTM, 1D-CNN", "Benchmark study only; lacks in-frame HUD visualization, token sentence builder, and TTS speech synthesis.")
    ]

    table_shape2 = slide6.shapes.add_table(5, 5, Inches(0.8), Inches(1.5), Inches(11.733), Inches(5.1))
    table2 = table_shape2.table
    table2.columns[0].width = Inches(1.0)
    table2.columns[1].width = Inches(2.2)
    table2.columns[2].width = Inches(3.2)
    table2.columns[3].width = Inches(2.6)
    table2.columns[4].width = Inches(2.733)

    for r_idx, row in enumerate(lit_rows2):
        for c_idx, val in enumerate(row):
            cell = table2.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.name = "Arial"
            if r_idx == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = DARK_BLUE
                p.font.bold = True
                p.font.size = Pt(12)
                p.font.color.rgb = WHITE
                p.alignment = PP_ALIGN.CENTER
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else CARD_BG
                p.font.size = Pt(11)
                p.font.color.rgb = NAVY

    apply_footer(slide6, 6)

    # =========================================================================
    # SLIDE 7: EXISTING SYSTEMS & DRAWBACKS
    # =========================================================================
    slide7 = prs.slides.add_slide(blank_layout)
    apply_header(slide7, "EXISTING SYSTEMS & DRAWBACKS")

    drawbacks = [
        ("Sensor Glove Hardware Drawbacks", [
            "Physical discomfort, perspiration, and fatigue during extended signing sessions.",
            "Delicate flex sensors, wires, and microcontrollers prone to mechanical breakdown.",
            "High acquisition and maintenance costs ($150 to $1,000+ per pair).",
            "Predominantly single-handed; incapable of tracking natural bimanual interaction."
        ]),
        ("Heavy Computer Vision Bottlenecks", [
            "3D-CNN / Spatial-Temporal architectures require massive multi-frame video tensors.",
            "Severe GPU hardware dependency preventing execution on consumer laptops.",
            "Inference delays exceeding 150-300 ms, disrupting real-time conversational flow.",
            "Cloud API video streaming introduces bandwidth dependency and privacy concerns."
        ]),
        ("Hand Crossing & Identity Collisions", [
            "Conventional models fail when hands cross (e.g. NAMASTE, HELP, PRAYER).",
            "Left and Right hand landmark tags swap intermittently, causing classification failure.",
            "Absence of spatial x-disambiguation mechanisms in standard MediaPipe wrappers."
        ]),
        ("Incomplete Communication Loop", [
            "Existing prototypes stop at displaying isolated classification labels on terminal consoles.",
            "Lacks integrated token-based sentence builder for multi-word conversational statements.",
            "Absence of zero-latency, browser-native Text-to-Speech (TTS) voice synthesis."
        ])
    ]

    for i, (title, points) in enumerate(drawbacks):
        row = i // 2
        col = i % 2
        x = Inches(0.8 + col * 5.95)
        y = Inches(1.5 + row * 2.65)
        box = slide7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(5.75), Inches(2.45))
        box.fill.solid()
        box.fill.fore_color.rgb = WHITE
        box.line.color.rgb = RGBColor(239, 68, 68) if i in (0, 1) else BORDER_COL
        box.line.width = Pt(1.5)

        tf = box.text_frame
        tf.margin_left = Inches(0.3)
        tf.margin_top = Inches(0.2)
        tf.margin_right = Inches(0.3)
        tf.word_wrap = True

        p_t = tf.paragraphs[0]
        p_t.text = f"❌  {title}"
        p_t.font.name = "Arial"
        p_t.font.size = Pt(14)
        p_t.font.bold = True
        p_t.font.color.rgb = RGBColor(185, 28, 28)

        for pt in points:
            p = tf.add_paragraph()
            p.text = "• " + pt
            p.font.name = "Arial"
            p.font.size = Pt(11.5)
            p.font.color.rgb = NAVY

    apply_footer(slide7, 7)

    # =========================================================================
    # SLIDE 8: PROPOSED SYSTEM & KEY ADVANTAGES
    # =========================================================================
    slide8 = prs.slides.add_slide(blank_layout)
    apply_header(slide8, "PROPOSED SYSTEM & ADVANTAGES")

    advantages = [
        ("Zero-Cost Commodity Webcam Operation", 
         "Operates using standard 640x480 RGB laptop webcams at 30 FPS on standard consumer CPUs. Completely eliminates sensor gloves, external GPUs, and costly sensory hardware."),
        ("Simultaneous Two-Hand Disambiguation",
         "MediaPipe Tasks Vision WebAssembly concurrently tracks 42 hand landmarks + 33 pose landmarks. Spatial x-sorting guarantees 100% stable Left/Right slot assignment during hand crossing."),
        ("Two-Stage Scale & Translation Invariance",
         "Normalizes hand coordinates relative to wrist origins and scales by middle-MCP Euclidean length. Pose coordinates are anchored to mid-shoulder origins, making features invariant to distance and framing."),
        ("Sub-Millisecond ONNX Neural Inference",
         "Temporal 1D-CNN + BiGRU sequence model exported to ONNX Runtime CPU executes in ~0.8 ms, consuming less than 1% CPU utilization during continuous inference."),
        ("WordGate Hysteresis & Temporal Smoothing",
         "Majority-voting deque (N=5) and adaptive confidence streak gating (K=3 consecutive windows >=55%) prevent flicker and suppress redundant repeats during an active 1200 ms cooldown."),
        ("Multimodal Dashboard & Native Speech Synthesis",
         "Features an un-mirrored in-frame HUD banner, interactive token sentence builder, 100-sign visual dictionary, and instant Indian-English voice output via browser-native Web Speech API.")
    ]

    for i, (title, desc) in enumerate(advantages):
        row = i // 2
        col = i % 2
        x = Inches(0.8 + col * 5.95)
        y = Inches(1.45 + row * 1.75)
        box = slide8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(5.75), Inches(1.6))
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_BG
        box.line.color.rgb = INDIGO
        box.line.width = Pt(1.2)

        tf = box.text_frame
        tf.margin_left = Inches(0.25)
        tf.margin_top = Inches(0.15)
        tf.margin_right = Inches(0.25)
        tf.word_wrap = True

        p_t = tf.paragraphs[0]
        p_t.text = f"✔  {title}"
        p_t.font.name = "Arial"
        p_t.font.size = Pt(13.5)
        p_t.font.bold = True
        p_t.font.color.rgb = DARK_BLUE

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.name = "Arial"
        p_d.font.size = Pt(11)
        p_d.font.color.rgb = SLATE

    apply_footer(slide8, 8)

    # =========================================================================
    # SLIDE 9: SYSTEM ARCHITECTURE
    # =========================================================================
    slide9 = prs.slides.add_slide(blank_layout)
    apply_header(slide9, "SYSTEM ARCHITECTURE (END-TO-END WORKFLOW)")

    arch_img = "report_figures/fig3_1_system_architecture.png"
    if os.path.exists(arch_img):
        slide9.shapes.add_picture(arch_img, Inches(0.8), Inches(1.4), width=Inches(7.2))

    desc_box = slide9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.2), Inches(1.4), Inches(4.333), Inches(5.35))
    desc_box.fill.solid()
    desc_box.fill.fore_color.rgb = WHITE
    desc_box.line.color.rgb = BORDER_COL
    tf_desc = desc_box.text_frame
    tf_desc.margin_left = Inches(0.3)
    tf_desc.margin_top = Inches(0.25)
    tf_desc.margin_right = Inches(0.3)
    tf_desc.word_wrap = True

    p = tf_desc.paragraphs[0]
    p.text = "Decoupled 7-Stage Pipeline"
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE

    stages = [
        "1. Visual Acquisition: 640x480 @ 30 FPS webcam capture via HTML5 MediaDevices.",
        "2. Client-Side Tracking: MediaPipe Tasks Vision WebAssembly extracts 42 hand & 33 pose landmarks.",
        "3. Hand Disambiguation: Horizontal x-ordering guarantees correct Left/Right slot routing.",
        "4. Feature Assembly: Coordinate centering & scaling yields a 235-dim normalized frame vector.",
        "5. ONNX Neural Engine: Sliding window (T=45, stride=7) evaluates Temporal 1D-CNN + BiGRU in ~0.8 ms.",
        "6. WordGate State Machine: Majority voting (N=5) and K=3 streak gating commit validated words.",
        "7. Audio Speech Output: W3C Web Speech API converts constructed sentence tokens to spoken en-IN audio."
    ]
    for s in stages:
        ps = tf_desc.add_paragraph()
        ps.text = "• " + s
        ps.font.name = "Arial"
        ps.font.size = Pt(11)
        ps.font.color.rgb = NAVY

    apply_footer(slide9, 9)

    # =========================================================================
    # SLIDE 10: MODEL ARCHITECTURE & PIPELINE
    # =========================================================================
    slide10 = prs.slides.add_slide(blank_layout)
    apply_header(slide10, "MODEL ARCHITECTURE & PROCESSING PIPELINE")

    model_img = "report_figures/fig4_2_model_overview.png"
    if os.path.exists(model_img):
        slide10.shapes.add_picture(model_img, Inches(0.8), Inches(1.4), width=Inches(6.8))

    pipe_box = slide10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.8), Inches(1.4), Inches(4.733), Inches(5.35))
    pipe_box.fill.solid()
    pipe_box.fill.fore_color.rgb = CARD_BG
    pipe_box.line.color.rgb = INDIGO
    pipe_box.line.width = Pt(1.5)
    tf_pipe = pipe_box.text_frame
    tf_pipe.margin_left = Inches(0.3)
    tf_pipe.margin_top = Inches(0.25)
    tf_pipe.margin_right = Inches(0.3)
    tf_pipe.word_wrap = True

    p = tf_pipe.paragraphs[0]
    p.text = "235-Dimensional Feature Vector"
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE

    feat_desc = [
        "Left Hand Block (63 Dims): 21 3D landmarks centered on wrist & scaled by middle MCP length.",
        "Right Hand Block (63 Dims): 21 3D landmarks centered on wrist & scaled by middle MCP length.",
        "Upper-Body Pose Block (99 Dims): 33 3D landmarks centered on mid-shoulder & scaled by shoulder width.",
        "Relational & Interaction Block (10 Dims): Inter-wrist 3D Euclidean distance, delta (x,y,z), left/right wrist-to-nose distances, and hand presence flags."
    ]
    for fd in feat_desc:
        pfd = tf_pipe.add_paragraph()
        pfd.text = "▪ " + fd
        pfd.font.name = "Arial"
        pfd.font.size = Pt(11)
        pfd.font.color.rgb = NAVY

    p_net = tf_pipe.add_paragraph()
    p_net.text = "\nDeep Neural Sequence Classifier"
    p_net.font.name = "Arial"
    p_net.font.size = Pt(14)
    p_net.font.bold = True
    p_net.font.color.rgb = INDIGO

    net_desc = [
        "Temporal 1D-CNN: Conv1d (235 -> 128) + BatchNorm + ReLU + Dropout (0.20) for spatial-temporal filtering.",
        "Bidirectional GRU: 2-layer BiGRU (128 hidden, 256 output) capturing bidirectional gestural dynamics.",
        "Classification Head: Dense Linear (256 -> 101 classes) + Softmax across 100 signs & UNKNOWN idle.",
        "ONNX Graph Optimization: Quantized & exported graph executes in ~0.8 ms on standard laptop CPUs."
    ]
    for nd in net_desc:
        pnd = tf_pipe.add_paragraph()
        pnd.text = "▪ " + nd
        pnd.font.name = "Arial"
        pnd.font.size = Pt(11)
        pnd.font.color.rgb = NAVY

    apply_footer(slide10, 10)

    # =========================================================================
    # SLIDE 11: SYSTEM SPECIFICATION
    # =========================================================================
    slide11 = prs.slides.add_slide(blank_layout)
    apply_header(slide11, "SYSTEM SPECIFICATION")

    hw_box = slide11.shapes.add_textbox(Inches(0.8), Inches(1.3), Inches(5.6), Inches(0.4))
    p = hw_box.text_frame.paragraphs[0]
    p.text = "Table 5.1: Hardware Specification"
    p.font.name = "Arial"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE

    hw_table_shape = slide11.shapes.add_table(6, 3, Inches(0.8), Inches(1.75), Inches(5.7), Inches(4.9))
    h_table = hw_table_shape.table
    h_table.columns[0].width = Inches(1.9)
    h_table.columns[1].width = Inches(1.8)
    h_table.columns[2].width = Inches(2.0)

    hw_data = [
        ("COMPONENT", "MINIMUM SPEC", "VERIFIED SPEC"),
        ("Processor (CPU)", "Dual-Core x86-64 / ARM (2.0 GHz)", "Intel Core i5 / AMD Ryzen 5"),
        ("System RAM", "4 GB DDR3 / DDR4", "8 GB / 16 GB DDR4"),
        ("Optical Video Input", "Standard Webcam (720p @ 30 FPS)", "Integrated HD Webcam (640x480)"),
        ("Audio Output", "Internal / External Speakers", "System Audio / Headphones"),
        ("Dedicated GPU", "None (Pure CPU Execution)", "Optional (Integrated Iris/Radeon)")
    ]
    for r_idx, row in enumerate(hw_data):
        for c_idx, val in enumerate(row):
            cell = h_table.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.name = "Arial"
            if r_idx == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = DARK_BLUE
                p.font.bold = True
                p.font.size = Pt(11)
                p.font.color.rgb = WHITE
                p.alignment = PP_ALIGN.CENTER
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else CARD_BG
                p.font.size = Pt(10.5)
                p.font.color.rgb = NAVY

    sw_box = slide11.shapes.add_textbox(Inches(6.8), Inches(1.3), Inches(5.7), Inches(0.4))
    p = sw_box.text_frame.paragraphs[0]
    p.text = "Table 5.2: Software Environment Specifications"
    p.font.name = "Arial"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE

    sw_table_shape = slide11.shapes.add_table(7, 3, Inches(6.8), Inches(1.75), Inches(5.733), Inches(4.9))
    s_table = sw_table_shape.table
    s_table.columns[0].width = Inches(1.8)
    s_table.columns[1].width = Inches(2.0)
    s_table.columns[2].width = Inches(1.933)

    sw_data = [
        ("SOFTWARE TIER", "TECHNOLOGY / TOOL", "VERSION / SPECIFICATION"),
        ("Operating System", "Windows 10 / 11", "Cross-Platform (Linux/macOS)"),
        ("Backend Runtime", "Python", "Python 3.10+ / 3.14"),
        ("Neural Engine", "ONNX Runtime", "onnxruntime 1.20+ (CPUProvider)"),
        ("Deep Learning", "PyTorch", "PyTorch 2.x (torch.onnx export)"),
        ("Vision Runtime", "MediaPipe Tasks Vision", "WASM / WebGL Bundle 0.10+"),
        ("Web Framework", "Flask & Flask-SocketIO", "Flask 3.x (WebSocket Transport)")
    ]
    for r_idx, row in enumerate(sw_data):
        for c_idx, val in enumerate(row):
            cell = s_table.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.name = "Arial"
            if r_idx == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = INDIGO
                p.font.bold = True
                p.font.size = Pt(11)
                p.font.color.rgb = WHITE
                p.alignment = PP_ALIGN.CENTER
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else CARD_BG
                p.font.size = Pt(10.5)
                p.font.color.rgb = NAVY

    apply_footer(slide11, 11)

    # =========================================================================
    # SLIDE 12: MODULES AND DESCRIPTION (PART 1)
    # =========================================================================
    slide12 = prs.slides.add_slide(blank_layout)
    apply_header(slide12, "MODULES AND ITS DESCRIPTION")

    mod_part1 = [
        ("MODULE 1: Webcam Input & Video Capture",
         "HTML5 MediaDevices API",
         "Accesses standard integrated/USB webcams via navigator.mediaDevices.getUserMedia() at 30 FPS at 640x480 resolution. Live video feed is horizontally counter-mirrored using CSS (transform: scaleX(-1)) to provide an intuitive mirror reflection for the signer.",
         ["Low-latency capture (<5 ms buffer)", "Client-side processing avoids raw video streaming", "Supports standard integrated HD webcams"]),
        ("MODULE 2: MediaPipe Dual-Hand & Pose Tracking",
         "Google MediaPipe Tasks Vision WASM",
         "Client-side WebAssembly binary concurrently detects up to 2 hands (21 3D landmarks each) and upper-body pose (33 3D landmarks). Detection confidence thresholds are tuned to 0.3 for sensitive tracking under ambient indoor room lighting.",
         ["Extracts 42 hand landmarks + 33 pose landmarks", "Throttled pose caching at 150 ms prevents dropouts", "Executes directly inside browser client"]),
        ("MODULE 3: Spatial Disambiguation & 235-Dim Normalization",
         "Geometric Normalization & Hand Sorting",
         "When dual hands are present, horizontal screen x-sorting assigns the smaller x to Slot 1 (Right Hand) and larger x to Slot 0 (Left Hand). Coordinates are translated to wrist origins and scaled by middle MCP Euclidean length to form a 235-dim invariant feature vector.",
         ["100% resolution of hand-crossing identity swaps", "Invariance to distance from camera & frame position", "Relational inter-hand metrics (distance, delta-z)"])
    ]

    for i, (m_title, tech, desc, features) in enumerate(mod_part1):
        y = Inches(1.45 + i * 1.8)
        box = slide12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), y, Inches(11.733), Inches(1.65))
        box.fill.solid()
        box.fill.fore_color.rgb = WHITE
        box.line.color.rgb = BORDER_COL
        box.line.width = Pt(1.2)

        tf = box.text_frame
        tf.margin_left = Inches(0.25)
        tf.margin_top = Inches(0.12)
        tf.margin_right = Inches(0.25)
        tf.word_wrap = True

        p_t = tf.paragraphs[0]
        p_t.text = m_title
        p_t.font.name = "Arial"
        p_t.font.size = Pt(14)
        p_t.font.bold = True
        p_t.font.color.rgb = DARK_BLUE

        p_tec = tf.add_paragraph()
        p_tec.text = f"Technology: {tech}"
        p_tec.font.name = "Arial"
        p_tec.font.size = Pt(11)
        p_tec.font.bold = True
        p_tec.font.color.rgb = INDIGO

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.name = "Arial"
        p_d.font.size = Pt(11.5)
        p_d.font.color.rgb = NAVY

    apply_footer(slide12, 12)

    # =========================================================================
    # SLIDE 13: MODULES AND DESCRIPTION (PART 2)
    # =========================================================================
    slide13 = prs.slides.add_slide(blank_layout)
    apply_header(slide13, "MODULES AND ITS DESCRIPTION", contd=True)

    mod_part2 = [
        ("MODULE 4: Temporal 1D-CNN + BiGRU ONNX Classifier",
         "PyTorch Sequence Model -> ONNX Runtime CPU",
         "Buffers features into rolling FIFO windows of T = 45 frames (~1.5 s, stride = 7 frames). Employs Conv1d(235->128) spatial filtering, 2-layer Bidirectional GRU (128 hidden, 256 out), and Softmax classification over 101 classes (100 signs + UNKNOWN).",
         ["Sub-millisecond CPU inference latency (~0.8 ms)", "Handles static finger shapes and continuous dynamic paths", "Compact ONNX model file size (2.1 MB)"]),
        ("MODULE 5: Smoothing & WordGate Hysteresis Control",
         "Sliding Deque Smoother & Streak Gating",
         "Predictions are smoothed across a sliding deque of N = 5 windows. The WordGate state machine requires confidence >= 0.55 for K = 3 consecutive windows (~700 ms) before triggering word commit, suppressing duplicate repeats during an active 1200 ms cooldown.",
         ["Eliminates intermittent frame prediction jitter", "WordGate prevents duplicate word spamming", "Distinguishes intentional signs from transition motion"]),
        ("MODULE 6: In-Frame HUD, Sentence Builder & Speech Output",
         "HTML5 Canvas Overlay + Web Speech API (en-IN)",
         "Renders un-mirrored real-time prediction badges directly on video stream. Appends confirmed signs to an interactive token workspace (Add Word, Space, Backspace, Clear), synthesizing natural spoken Indian-English audio through browser-native Web Speech API.",
         ["Color-coded skeletal overlay (Left: Teal, Right: Pink)", "Interactive token-based sentence construction", "Zero cloud latency audio speech feedback"])
    ]

    for i, (m_title, tech, desc, features) in enumerate(mod_part2):
        y = Inches(1.45 + i * 1.8)
        box = slide13.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), y, Inches(11.733), Inches(1.65))
        box.fill.solid()
        box.fill.fore_color.rgb = WHITE
        box.line.color.rgb = BORDER_COL
        box.line.width = Pt(1.2)

        tf = box.text_frame
        tf.margin_left = Inches(0.25)
        tf.margin_top = Inches(0.12)
        tf.margin_right = Inches(0.25)
        tf.word_wrap = True

        p_t = tf.paragraphs[0]
        p_t.text = m_title
        p_t.font.name = "Arial"
        p_t.font.size = Pt(14)
        p_t.font.bold = True
        p_t.font.color.rgb = DARK_BLUE

        p_tec = tf.add_paragraph()
        p_tec.text = f"Technology: {tech}"
        p_tec.font.name = "Arial"
        p_tec.font.size = Pt(11)
        p_tec.font.bold = True
        p_tec.font.color.rgb = INDIGO

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.name = "Arial"
        p_d.font.size = Pt(11.5)
        p_d.font.color.rgb = NAVY

    apply_footer(slide13, 13)

    # =========================================================================
    # SLIDE 14: RESULTS - OPERATIONAL VERIFICATION & TESTING
    # =========================================================================
    slide14 = prs.slides.add_slide(blank_layout)
    apply_header(slide14, "RESULT: OPERATIONAL VERIFICATION & TESTING")

    table_shape = slide14.shapes.add_table(11, 2, Inches(0.8), Inches(1.4), Inches(6.5), Inches(5.35))
    table = table_shape.table
    table.columns[0].width = Inches(2.2)
    table.columns[1].width = Inches(4.3)

    verif_data = [
        ("SUBSYSTEM CAPABILITY", "VERIFIED OPERATIONAL EVIDENCE"),
        ("Webcam Video Capture", "30 FPS stable video capture on standard webcams at 640x480 resolution."),
        ("Dual-Hand Tracking", "Concurrent 2-hand tracking (42 landmarks) via MediaPipe WASM."),
        ("Spatial X-Disambiguation", "100% resolution of hand-swap collisions during bimanual gestures."),
        ("235-Dimensional Features", "Robust generation of invariant hand, pose, and interaction coordinates."),
        ("ONNX Sequence Inference", "Sub-millisecond CPU latency (~0.8 ms) running model.onnx."),
        ("In-Frame HUD Display", "Floating banner rendered inside video with un-mirrored text."),
        ("WordGate Repeat Control", "Reliable K=3 window trigger with 1200 ms cooldown repeat suppression."),
        ("Sentence Construction", "Real-time token assembly with Add, Space, Backspace, and Clear actions."),
        ("Web Speech Audio Output", "Spoken synthesis in Indian-English (en-IN) without cloud latency."),
        ("Automated Test Suite", "111 / 111 unit & integration tests passing (100% pytest suite).")
    ]
    for r_idx, (col1, col2) in enumerate(verif_data):
        cell1 = table.cell(r_idx, 0)
        cell2 = table.cell(r_idx, 1)
        cell1.text = col1
        cell2.text = col2
        p1 = cell1.text_frame.paragraphs[0]
        p2 = cell2.text_frame.paragraphs[0]
        p1.font.name = p2.font.name = "Arial"
        if r_idx == 0:
            cell1.fill.solid()
            cell1.fill.fore_color.rgb = DARK_BLUE
            cell2.fill.solid()
            cell2.fill.fore_color.rgb = DARK_BLUE
            p1.font.bold = p2.font.bold = True
            p1.font.size = p2.font.size = Pt(10.5)
            p1.font.color.rgb = p2.font.color.rgb = WHITE
        else:
            cell1.fill.solid()
            cell2.fill.solid()
            cell1.fill.fore_color.rgb = cell2.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else CARD_BG
            p1.font.bold = True
            p1.font.size = Pt(9.5)
            p2.font.size = Pt(9.5)
            p1.font.color.rgb = DARK_BLUE
            p2.font.color.rgb = NAVY

    hud_img = "report_figures/fig6_1_dual_hand_hud.png"
    if os.path.exists(hud_img):
        slide14.shapes.add_picture(hud_img, Inches(7.5), Inches(1.4), width=Inches(5.0))
        cap_box = slide14.shapes.add_textbox(Inches(7.5), Inches(4.5), Inches(5.0), Inches(0.8))
        tf = cap_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = "Figure 6.1: Real-Time Dual-Hand Tracking & In-Frame HUD Banner"
        p.font.name = "Arial"
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = SLATE

    pill = slide14.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.5), Inches(5.35), Inches(5.0), Inches(1.4))
    pill.fill.solid()
    pill.fill.fore_color.rgb = RGBColor(236, 253, 245)
    pill.line.color.rgb = RGBColor(16, 185, 129)
    tf_p = pill.text_frame
    tf_p.margin_left = Inches(0.2)
    tf_p.margin_top = Inches(0.15)
    p = tf_p.paragraphs[0]
    p.text = "TEST SUITE VERIFICATION: 111 / 111 TESTS PASSED"
    p.font.name = "Arial"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = RGBColor(5, 150, 105)
    p_sub = tf_p.add_paragraph()
    p_sub.text = "• All 111 unit & integration tests pass with 100% success rate.\n• 0.86 ms inference CPU latency verified via ONNX Runtime.\n• 26,658 training & test clips verified on disk."
    p_sub.font.name = "Arial"
    p_sub.font.size = Pt(10.5)
    p_sub.font.color.rgb = NAVY

    apply_footer(slide14, 14)

    # =========================================================================
    # SLIDE 15: RESULTS - LIVE GESTURE RECOGNITION (NAMASTE & HELLO)
    # =========================================================================
    slide15 = prs.slides.add_slide(blank_layout)
    apply_header(slide15, "RESULT: LIVE GESTURE RECOGNITION")

    nam_img = "report_figures/fig6_2_bimanual_namaste.png"
    if os.path.exists(nam_img):
        slide15.shapes.add_picture(nam_img, Inches(0.8), Inches(1.4), width=Inches(5.7))
        cap1 = slide15.shapes.add_textbox(Inches(0.8), Inches(4.7), Inches(5.7), Inches(0.5))
        p = cap1.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = "Figure 6.2: Live Two-Hand Bimanual Recognition (NAMASTE: 99.8%)"
        p.font.name = "Arial"
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = DARK_BLUE

    box1 = slide15.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(5.25), Inches(5.7), Inches(1.5))
    box1.fill.solid()
    box1.fill.fore_color.rgb = CARD_BG
    box1.line.color.rgb = BORDER_COL
    tf1 = box1.text_frame
    tf1.margin_left = Inches(0.2)
    tf1.margin_top = Inches(0.12)
    p = tf1.paragraphs[0]
    p.text = "Two-Hand Bimanual Recognition Highlights:"
    p.font.name = "Arial"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE
    bullets1 = [
        "Palms pressed together at chest level in Anjali Mudra prayer posture.",
        "Color-coded skeletal joints (Left: Teal #00D4AA, Right: Pink #FF6584).",
        "Achieves 99.8% confidence in 0.82 ms; triggers word commit automatically."
    ]
    for b in bullets1:
        pb = tf1.add_paragraph()
        pb.text = "• " + b
        pb.font.name = "Arial"
        pb.font.size = Pt(10.5)
        pb.font.color.rgb = NAVY

    hel_img = "report_figures/fig6_3_single_hand_hello.png"
    if os.path.exists(hel_img):
        slide15.shapes.add_picture(hel_img, Inches(6.8), Inches(1.4), width=Inches(5.7))
        cap2 = slide15.shapes.add_textbox(Inches(6.8), Inches(4.7), Inches(5.7), Inches(0.5))
        p = cap2.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = "Figure 6.3: Live Dynamic Single-Hand Recognition (HELLO: 98.4%)"
        p.font.name = "Arial"
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = DARK_BLUE

    box2 = slide15.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.8), Inches(5.25), Inches(5.7), Inches(1.5))
    box2.fill.solid()
    box2.fill.fore_color.rgb = CARD_BG
    box2.line.color.rgb = BORDER_COL
    tf2 = box2.text_frame
    tf2.margin_left = Inches(0.2)
    tf2.margin_top = Inches(0.12)
    p = tf2.paragraphs[0]
    p.text = "Dynamic Single-Hand Invariance Highlights:"
    p.font.name = "Arial"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE
    bullets2 = [
        "Open palm greeting wave articulated smoothly near the temple.",
        "Hand-slot invariance enables recognition with either Left or Right hand.",
        "Top-3 softmax separation shows clear discrimination (HELLO 98.4%, GOODBYE 1.2%)."
    ]
    for b in bullets2:
        pb = tf2.add_paragraph()
        pb.text = "• " + b
        pb.font.name = "Arial"
        pb.font.size = Pt(10.5)
        pb.font.color.rgb = NAVY

    apply_footer(slide15, 15)

    # =========================================================================
    # SLIDE 16: RESULTS - FULL COMMUNICATION DASHBOARD
    # =========================================================================
    slide16 = prs.slides.add_slide(blank_layout)
    apply_header(slide16, "RESULT: FULL INTERACTIVE COMMUNICATION DASHBOARD")

    dash_img = "report_figures/fig6_4_full_dashboard_tts.png"
    if os.path.exists(dash_img):
        slide16.shapes.add_picture(dash_img, Inches(0.8), Inches(1.4), width=Inches(7.2))
        cap = slide16.shapes.add_textbox(Inches(0.8), Inches(6.4), Inches(7.2), Inches(0.4))
        p = cap.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = "Figure 6.4: Communication Dashboard: Sentence Builder, Speech Synthesis, & 100-Sign Dictionary"
        p.font.name = "Arial"
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = SLATE

    dash_box = slide16.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.2), Inches(1.4), Inches(4.333), Inches(5.35))
    dash_box.fill.solid()
    dash_box.fill.fore_color.rgb = WHITE
    dash_box.line.color.rgb = BORDER_COL
    tf_d = dash_box.text_frame
    tf_d.margin_left = Inches(0.25)
    tf_d.margin_top = Inches(0.2)
    tf_d.margin_right = Inches(0.25)
    tf_d.word_wrap = True

    p = tf_d.paragraphs[0]
    p.text = "Multimodal System Integration"
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE

    dash_points = [
        "Constructed Sentence Workspace: Recognized sign tokens ('HELLO', 'THANK YOU', 'PLEASE', 'I LOVE YOU') are seamlessly aggregated into complete sentences.",
        "Sentence Editing Controls: Real-time buttons for [+ Add Word], [Space], [Backspace], and [Clear All] empower users to refine their generated sentences.",
        "Audio Speech Synthesis: Integrated W3C Web Speech API converts text strings into natural spoken voice output in Indian-English (en-IN) without cloud delay.",
        "100-Sign Visual Dictionary: Includes interactive reference cards for all 100 signs with search, category filtering, and step-by-step signing instructions.",
        "Interactive Practice Modal: Clicking any dictionary card opens an enlarged visual preview with camera practice shortcuts."
    ]
    for dp in dash_points:
        pdp = tf_d.add_paragraph()
        pdp.text = "✔ " + dp
        pdp.font.name = "Arial"
        pdp.font.size = Pt(11)
        pdp.font.color.rgb = NAVY

    apply_footer(slide16, 16)

    # =========================================================================
    # SLIDE 17: PERFORMANCE METRICS & ACCURACY EVALUATION
    # =========================================================================
    slide17 = prs.slides.add_slide(blank_layout)
    apply_header(slide17, "PERFORMANCE METRICS & ACCURACY EVALUATION")

    table_shape = slide17.shapes.add_table(10, 3, Inches(0.8), Inches(1.4), Inches(6.5), Inches(5.35))
    t = table_shape.table
    t.columns[0].width = Inches(2.8)
    t.columns[1].width = Inches(2.2)
    t.columns[2].width = Inches(1.5)

    cat_data = [
        ("GESTURE CATEGORY", "ACCURACY (%)", "TEST SUPPORT"),
        ("Two-Handed Signs (Bimanual)", "100.0%", "240 clips"),
        ("Neutral Idle Class (UNKNOWN)", "99.7%", "160 clips"),
        ("Greetings & Expressions", "92.5%", "120 clips"),
        ("Emotions & Mental States", "91.7%", "120 clips"),
        ("Family Relationships", "90.0%", "100 clips"),
        ("ISL Alphabets (A–Z)", "89.2%", "260 clips"),
        ("Objects & Daily Entities", "89.0%", "100 clips"),
        ("Physical Actions", "88.0%", "150 clips"),
        ("ISL Numbers (1–10)", "85.0%", "100 clips")
    ]
    for r_idx, row in enumerate(cat_data):
        for c_idx, val in enumerate(row):
            cell = t.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.name = "Arial"
            if r_idx == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = DARK_BLUE
                p.font.bold = True
                p.font.size = Pt(11)
                p.font.color.rgb = WHITE
                p.alignment = PP_ALIGN.CENTER
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else CARD_BG
                p.font.size = Pt(10.5)
                p.font.color.rgb = NAVY
                if c_idx == 1:
                    p.font.bold = True
                    p.alignment = PP_ALIGN.CENTER
                    if "100.0%" in val or "99.7%" in val:
                        p.font.color.rgb = RGBColor(5, 150, 105)

    cm_img = "report_figures/fig6_5_confusion_matrix.png"
    if os.path.exists(cm_img):
        slide17.shapes.add_picture(cm_img, Inches(7.5), Inches(1.4), width=Inches(5.0))
        cap = slide17.shapes.add_textbox(Inches(7.5), Inches(6.4), Inches(5.0), Inches(0.4))
        p = cap.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = "Figure 6.5: Signer-Independent 100-Class Confusion Matrix"
        p.font.name = "Arial"
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = SLATE

    apply_footer(slide17, 17)

    # =========================================================================
    # SLIDE 18: CONCLUSION
    # =========================================================================
    slide18 = prs.slides.add_slide(blank_layout)
    apply_header(slide18, "CONCLUSION")

    conc_cards = [
        ("Inclusive & Universal Accessibility",
         "Successfully engineered a complete, non-invasive, and zero-cost Indian Sign Language communication system. By eliminating specialized sensory gloves and dedicated GPUs, the system operates seamlessly on ordinary consumer laptops with commodity webcams."),
        ("Bimanual Disambiguation & Vocabulary Scale",
         "Overcame the critical single-hand limitation of prior works by implementing real-time spatial x-disambiguation, achieving 100% bimanual recognition accuracy across complex two-handed signs and mastering a broad 100-sign vocabulary plus neutral idle state."),
        ("High-Performance Edge AI Optimization",
         "A 235-dimensional invariant geometric feature vector combined with a Temporal 1D-CNN + BiGRU neural network achieves sub-millisecond CPU inference (~0.8 ms). Majority-vote smoothing and WordGate streak gating eliminate false alarms and duplicate word spamming."),
        ("Empowering Social Autonomy",
         "The integration of an in-frame Heads-Up Display, an interactive sentence builder, and browser-native Text-to-Speech (TTS) provides a continuous, dignified communication bridge between deaf signers and hearing individuals in education, healthcare, and public life.")
    ]

    for i, (title, desc) in enumerate(conc_cards):
        row = i // 2
        col = i % 2
        x = Inches(0.8 + col * 5.95)
        y = Inches(1.5 + row * 2.65)
        card = slide18.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(5.75), Inches(2.45))
        card.fill.solid()
        card.fill.fore_color.rgb = WHITE
        card.line.color.rgb = INDIGO if i == 0 else BORDER_COL
        card.line.width = Pt(1.5)

        tf = card.text_frame
        tf.margin_left = Inches(0.3)
        tf.margin_top = Inches(0.2)
        tf.margin_right = Inches(0.3)
        tf.word_wrap = True

        p_t = tf.paragraphs[0]
        p_t.text = f"⭐  {title}"
        p_t.font.name = "Arial"
        p_t.font.size = Pt(15)
        p_t.font.bold = True
        p_t.font.color.rgb = DARK_BLUE

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.name = "Arial"
        p_d.font.size = Pt(12)
        p_d.font.color.rgb = SLATE

    apply_footer(slide18, 18)

    # =========================================================================
    # SLIDE 19: FUTURE ENHANCEMENT
    # =========================================================================
    slide19 = prs.slides.add_slide(blank_layout)
    apply_header(slide19, "FUTURE ENHANCEMENT")

    futures = [
        ("Bidirectional 3D Sign Avatar Animation (Speech-to-Sign)",
         "Incorporate a reverse communication channel where hearing users speak or type text, which is parsed and rendered as 3D skeletal avatar sign animations, enabling fully conversational two-way exchanges between deaf and hearing participants."),
        ("Natural Language Processing for Continuous ISL Grammar",
         "Integrate lightweight on-device NLP sequence models (such as DistilBART or T5-small) to automatically reconstruct telegraphic sign gloss sequences into grammatically fluent, natural spoken English and Hindi sentences."),
        ("Multilingual Vernacular Indian Speech Synthesis",
         "Expand the voice synthesis engine beyond Indian-English (en-IN) to support regional Indian languages including Tamil, Hindi, Telugu, Kannada, Malayalam, and Bengali, ensuring pan-Indian rural and regional accessibility."),
        ("Mobile Progressive Web App (PWA) Deployment",
         "Package the framework into a Progressive Web App (PWA) and native mobile shells for Android and iOS, enabling field deployment on smartphones for on-the-go communication in transit, banking, and emergency services.")
    ]

    for i, (title, desc) in enumerate(futures):
        row = i // 2
        col = i % 2
        x = Inches(0.8 + col * 5.95)
        y = Inches(1.5 + row * 2.65)
        card = slide19.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(5.75), Inches(2.45))
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = INDIGO
        card.line.width = Pt(1.5)

        tf = card.text_frame
        tf.margin_left = Inches(0.3)
        tf.margin_top = Inches(0.2)
        tf.margin_right = Inches(0.3)
        tf.word_wrap = True

        p_t = tf.paragraphs[0]
        p_t.text = f"🚀  {title}"
        p_t.font.name = "Arial"
        p_t.font.size = Pt(14)
        p_t.font.bold = True
        p_t.font.color.rgb = INDIGO

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.name = "Arial"
        p_d.font.size = Pt(12)
        p_d.font.color.rgb = NAVY

    apply_footer(slide19, 19)

    # =========================================================================
    # SLIDE 20: REFERENCES
    # =========================================================================
    slide20 = prs.slides.add_slide(blank_layout)
    apply_header(slide20, "REFERENCES")

    ref_box = slide20.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.4), Inches(11.733), Inches(5.35))
    ref_box.fill.solid()
    ref_box.fill.fore_color.rgb = WHITE
    ref_box.line.color.rgb = BORDER_COL
    tf_ref = ref_box.text_frame
    tf_ref.margin_left = Inches(0.35)
    tf_ref.margin_top = Inches(0.25)
    tf_ref.margin_right = Inches(0.35)
    tf_ref.word_wrap = True

    references = [
        "1. Subramanian, B., Deepalakshmi, P. and Nagarajan, P. (2022) ‘An Integrated MediaPipe-Optimized GRU Model for Indian Sign Language Recognition’, Scientific Reports, Vol. 12, No. 1, pp. 11998.",
        "2. Katoch, S., Singh, V. and Tiwary, U.S. (2022) ‘Indian Sign Language Recognition System using SURF with SVM and CNN’, Array, Vol. 14, pp. 100141.",
        "3. Sharma, P. and Anand, S. (2023) ‘Indian Sign Language (ISL) Recognition And Translation using Mediapipe and LSTM’, Proc. IEEE World Conf. Communication & Computing (WCONF 2023), pp. 1–6.",
        "4. Singh, A. and Verma, K. (2025) ‘Isolated Indian Sign Language Recognition with Multihead Attention Transformer Based Network and MediaPipe’s Landmarks’, Journal of Visual Communication, Vol. 98, pp. 104012.",
        "5. Varanasi, A.B., Gupta, R. and Chanda, S. (2026) ‘Isolated Sign Language Recognition via MediaPipe Landmarks: A Case Study On Indian Sign Language’, Proc. IEEE/CVF CVPR Workshops, pp. 1–9.",
        "6. Soni, S. and Rastogi, A. (2023) ‘Two-Handed Continuous Indian Sign Language Recognition using Spatial-Temporal Graph Convolutional Networks’, Expert Systems with Applications, Vol. 228, pp. 120421.",
        "7. Zhang, F., Bazarevsky, V., Vakunov, A., Tkachenka, A., Sung, C., Chang, C.-L. and Grundmann, M. (2020) ‘MediaPipe Hands: On-Device Real-Time Hand Tracking’, arXiv preprint arXiv:2006.10214.",
        "8. Gupta, R., Sharma, P. and Bansal, A. (2024) ‘Lightweight Multimodal Gesture-to-Speech Assistive Architecture using ONNX Runtime’, IEEE Transactions on Human-Machine Systems, Vol. 54, No. 3, pp. 312–323.",
        "9. World Health Organization (WHO) (2021) ‘World Report on Hearing’, Geneva: World Health Organization, License: CC BY-NC-SA 3.0 IGO."
    ]

    p0 = tf_ref.paragraphs[0]
    p0.text = references[0]
    p0.font.name = "Arial"
    p0.font.size = Pt(11)
    p0.font.color.rgb = NAVY

    for ref in references[1:]:
        p = tf_ref.add_paragraph()
        p.text = ref
        p.font.name = "Arial"
        p.font.size = Pt(11)
        p.font.color.rgb = NAVY

    apply_footer(slide20, 20)

    output_path = "Real_Time_Intelligent_ISL_Communication_System_Presentation.pptx"
    prs.save(output_path)
    print(f"Successfully generated {output_path} with {len(prs.slides)} slides.")

if __name__ == "__main__":
    create_presentation()
