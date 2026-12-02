with open('build_anna_university_report.py', 'r', encoding='utf-8') as f:
    code = f.read()

old_abs = '''    # Abstract (Section 3.3: One page synopsis, Double line spacing, Font size 14, Times New Roman)
    p_abs_h = doc.add_paragraph()
    p_abs_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abs_h.paragraph_format.space_before = Pt(20)
    p_abs_h.paragraph_format.space_after = Pt(20)
    r = p_abs_h.add_run("ABSTRACT")
    r.font.name = 'Times New Roman'; r.font.size = Pt(16); r.font.bold = True

    add_general_text(doc, "Indian Sign Language (ISL) serves as the primary visual-gestural language for millions of deaf and hard-of-hearing individuals across India. Because the overwhelming majority of the hearing population possesses no knowledge of sign language, an acute communication barrier persists across daily educational, vocational, medical, and commercial interactions. While conventional technological solutions have explored wearable electronic gloves with physical flex sensors or image-heavy deep neural architectures, these approaches frequently suffer from severe practical limitations including physical discomfort, expensive maintenance, and intense computational bottlenecks requiring dedicated graphics hardware.", line_spacing=2.0)
    add_general_text(doc, "The present work presents the design, implementation, and empirical verification of a Real-Time Intelligent Indian Sign Language Communication System designed to operate using an ordinary commodity webcam on consumer CPU hardware. Moving beyond isolated single-hand prototypes, the proposed system achieves simultaneous two-hand detection (bimanual disambiguation) and recognizes an extensive vocabulary of 100 Indian Sign Language signs (covering alphabets A-Z, numbers 1-10, greetings, emotions, family, actions, objects, and questions) alongside an active neutral resting state.", line_spacing=2.0)
    add_general_text(doc, "The computer vision pipeline leverages Google MediaPipe Tasks Vision WebAssembly directly within the client browser to extract 21 three-dimensional landmarks per hand (42 hand landmarks) and 33 upper-body pose landmarks in real time. Coordinates are translated relative to wrist and mid-shoulder origins and scaled relative to metacarpophalangeal (MCP) and inter-shoulder baselines, producing a compact 235-dimensional invariant feature vector per frame. Temporal dynamics are evaluated using a Temporal 1D-CNN + Bidirectional Gated Recurrent Unit (BiGRU) sequence neural network running via local ONNX Runtime CPU inference with sub-millisecond execution latency (~0.8 ms). Predictions are stabilized using a majority-voting smoother (N=5) and an adaptive confidence streak gate (K=3, cooldown=1200 ms). An un-mirrored real-time in-frame Heads-Up Display (HUD) renders recognized signs directly inside the live video frame. An interactive sentence builder aggregates recognized signs into coherent statements, and speech synthesis is generated directly through the browser-native Web Speech API configured with an Indian-English (en-IN) voice profile. Evaluated on a signer-independent dataset of 5,588 clips, the model achieves 100.0% accuracy on two-handed gestures and sub-millisecond inference on pure CPU hardware.", line_spacing=2.0)'''

new_abs = '''    # Abstract (Section 3.3: Exactly One Page Synopsis, 12pt Times New Roman, Justified, 1.35 Line Spacing)
    p_abs_h = doc.add_paragraph()
    p_abs_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abs_h.paragraph_format.space_before = Pt(12)
    p_abs_h.paragraph_format.space_after = Pt(12)
    r = p_abs_h.add_run("ABSTRACT")
    r.font.name = 'Times New Roman'; r.font.size = Pt(16); r.font.bold = True

    abs_paras = [
        "Indian Sign Language (ISL) serves as the primary visual-gestural language for millions of deaf and hard-of-hearing individuals across India. Because the overwhelming majority of the hearing population possesses no knowledge of sign language, an acute communication barrier persists across daily educational, vocational, medical, and commercial interactions. While conventional technological solutions have explored wearable electronic gloves with physical flex sensors or image-heavy deep neural architectures, these approaches frequently suffer from severe practical limitations including physical discomfort, expensive maintenance, and intense computational bottlenecks requiring dedicated graphics hardware.",
        "The present work presents the design, implementation, and empirical verification of a Real-Time Intelligent Indian Sign Language Communication System designed to operate using an ordinary commodity webcam on consumer CPU hardware. Moving beyond isolated single-hand prototypes, the proposed system achieves simultaneous two-hand detection (bimanual disambiguation) and recognizes an extensive vocabulary of 100 Indian Sign Language signs (covering alphabets A-Z, numbers 1-10, greetings, emotions, family, actions, objects, and questions) alongside an active neutral resting state.",
        "The computer vision pipeline leverages Google MediaPipe Tasks Vision WebAssembly directly within the client browser to extract 21 three-dimensional landmarks per hand (42 hand landmarks) and 33 upper-body pose landmarks in real time. Coordinates are translated relative to wrist and mid-shoulder origins and scaled relative to metacarpophalangeal (MCP) and inter-shoulder baselines, producing a compact 235-dimensional invariant feature vector per frame. Temporal dynamics are evaluated using a Temporal 1D-CNN + Bidirectional Gated Recurrent Unit (BiGRU) sequence neural network running via local ONNX Runtime CPU inference with sub-millisecond execution latency (~0.8 ms). Predictions are stabilized using a majority-voting smoother (N=5) and an adaptive confidence streak gate (K=3, cooldown=1200 ms). An un-mirrored real-time in-frame Heads-Up Display (HUD) renders recognized signs directly inside the live video frame. An interactive sentence builder aggregates recognized signs into coherent statements, and speech synthesis is generated directly through the browser-native Web Speech API configured with an Indian-English (en-IN) voice profile. Evaluated on a signer-independent dataset of 5,588 clips, the model achieves 100.0% accuracy on two-handed gestures and sub-millisecond inference on pure CPU hardware."
    ]

    for p_text in abs_paras:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Inches(0.5)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.35
        r = p.add_run(p_text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(12)'''

if old_abs in code:
    code = code.replace(old_abs, new_abs)
    with open('build_anna_university_report.py', 'w', encoding='utf-8') as f:
        f.write(code)
    print("Updated build_anna_university_report.py with 1-page abstract settings.")
else:
    print("Could not find old_abs block in code.")
