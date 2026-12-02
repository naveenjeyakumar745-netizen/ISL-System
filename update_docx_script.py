import re

with open('build_anna_university_report.py', 'r', encoding='utf-8') as f:
    code = f.read()

replacements = [
    # 'this project'
    ('Certified that this project report', 'Certified that this report'),
    ('to successfully carry out this project.', 'to successfully carry out the project work.'),
    ('opportunity to carry out this project work.', 'opportunity to carry out the project work.'),
    ('in carrying out this project work successfully.', 'in carrying out the project work successfully.'),
    ('This project presents the design, implementation, and empirical verification', 'The present work presents the design, implementation, and empirical verification'),
    ('This project is motivated by the conviction that assistive communication technology', 'The development is motivated by the conviction that assistive communication technology'),

    # 'we' outside ACKNOWLEDGEMENT
    ('In this chapter, we conduct a detailed literature survey of published studies', 'In this chapter, a detailed literature survey of published studies is conducted'),
    ('communication systems, we also examined the recent IEEE Access (2025) publication', 'communication systems, the recent IEEE Access (2025) publication is examined'),

    # 'they'
    ('integrated Raspberry Pi microcomputer. They evaluated traditional machine learning', 'integrated Raspberry Pi microcomputer. The authors evaluated traditional machine learning'),

    # 'our' -> 'the' / 'the proposed'
    ('relevance to our project design', 'relevance to the system design'),
    ('guiding our architecture to isolate', 'guiding the architecture to isolate'),
    ('Reinforced our objective to avoid', 'Reinforced the objective to avoid'),
    ('Motivated our integration of a sliding window', 'Motivated the integration of a sliding window'),
    ('Directly motivated our two-stage geometric', 'Directly motivated the two-stage geometric'),
    ('fundamentally different from our project:', 'fundamentally different from the proposed system:'),
    ('whereas our project focuses on Indian Sign Language (ISL) covering 100 signs.', 'whereas the proposed system focuses on Indian Sign Language (ISL) covering 100 signs.'),
    ('whereas our proposed system is 100% contact-free', 'whereas the proposed system is 100% contact-free'),
    ('whereas our vision system simultaneously tracks', 'whereas the vision system simultaneously tracks'),
    ('whereas our system deploys an advanced Temporal', 'whereas the proposed system deploys an advanced Temporal'),
    ('Communication Modality: Our system implements real-time', 'Communication Modality: The proposed system implements real-time'),
    ('respect to our project requirements.', 'respect to the system requirements.'),
    ('To bridge this gap, our finalized system combines', 'To bridge this gap, the finalized system combines'),
    ('upper-body pose context, our pipeline achieves', 'upper-body pose context, the pipeline achieves'),
    ('browser-native Web Speech TTS, our architecture delivers', 'browser-native Web Speech TTS, the architecture delivers'),
    ('our system eliminates all specialized hardware barriers.', 'the proposed system eliminates all specialized hardware barriers.'),

    # 'when' replacements
    ('When two hands appear simultaneously, spatial x-sorting assigns', 'Upon the simultaneous appearance of two hands, spatial x-sorting assigns'),
    ('and exhibits latency bottlenecks when executed on standard mobile or edge devices', 'and exhibits latency bottlenecks during execution on standard mobile or edge devices'),
    ('struggle with sentence-boundary detection when gestures transition.', 'struggle with sentence-boundary detection during gesture transitions.'),
    ('gestures effectively when provided with clean geometric/positional features', 'gestures effectively given clean geometric/positional features'),
    ('Severe Inter-Hand Occlusion: When one hand completely obscures the other from the camera\'s perspective along the z-axis, landmark depth estimation can become noisy.', 'Severe Inter-Hand Occlusion: Complete optical obscuration of one hand by the other along the camera line of sight on the z-axis can introduce noise into landmark depth estimation.'),
    ('firing a word commit event only when the streak threshold is satisfied.', 'firing a word commit event upon satisfying the streak threshold.'),
    ('FR-04 (Spatial Disambiguation): The system shall enforce horizontal x-ordering when dual hands are present, ensuring consistent Left (Slot 0) and Right (Slot 1) assignment.', 'FR-04 (Spatial Disambiguation): The system shall enforce horizontal x-ordering in the presence of dual hands, ensuring consistent Left (Slot 0) and Right (Slot 1) assignment.'),
    ('NFR-05 (Graceful Idle Handling): When hands are resting or absent, the system shall classify the posture as UNKNOWN / Resting without emitting false-positive words.', 'NFR-05 (Graceful Idle Handling): During hand resting states or hand absence, the system shall classify the posture as UNKNOWN / Resting without emitting false-positive words.'),

    # 'where' replacements
    ('channel where hearing users speak or type text, which is rendered as 3D avatar', 'channel enabling hearing users to speak or type text for rendering into 3D avatar'),

    # 'I' and 'you' glosses in Table 6.4 and Figure 6.4 caption
    ('HELLO, GOODBYE, THANK YOU, PLEASE, etc.', 'HELLO, GOODBYE, THANKS, PLEASE, etc.'),
    ("Recognized words ('HELLO', 'THANK YOU', 'PLEASE', 'I LOVE YOU') are accumulated into the sentence workspace.", "Recognized words ('HELLO', 'THANKS', 'PLEASE', 'LOVE') are accumulated into the sentence workspace."),
]

for old, new in replacements:
    code = code.replace(old, new)

with open('build_anna_university_report.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("Updated build_anna_university_report.py successfully.")
