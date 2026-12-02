import docx

doc_path = r'C:\Users\navee\.gemini\antigravity\brain\96e6cee4-25de-4a8b-8184-eb7e247a11fa\.user_uploaded\media_1792044912793_0bf6263f.docx'
doc_user = docx.Document(doc_path)
user_text = "\n".join(p.text.strip() for p in doc_user.paragraphs if p.text.strip())

with open('build_anna_university_report.py', 'r', encoding='utf-8') as f:
    script_text = f.read()

# Check for key sections from user prompt in script
key_phrases = [
    "First and foremost, we thank the GOD ALMIGHTY",
    "Dr. P. APPUKUTTY",
    "Dr. T. MANIGANDAN",
    "Dr. D. CHITRA",
    "Mrs. M. GAYATHRI",
    "Dr. S. SURESHKUMAR",
    "Indian Sign Language (ISL) serves as the primary visual-gestural language",
    "The proposed project falls under the multidisciplinary domain",
    "Automated sign language recognition has been an active area",
    "The proposed system establishes an end-to-end, contact-free",
    "The proposed model architecture serves as an intelligent",
    "A primary engineering objective of this work is zero hardware",
    "The finalized Real-Time Intelligent Indian Sign Language Communication System",
    "The created system, Real-Time Intelligent Indian Sign Language Communication System, offers",
    "Starner, T. and Pentland, A. (1995)",
    "Varanasi, A.B., Gupta, R. and Chanda, S. (2026)"
]

print("Checking presence of key phrases in build script:")
for kp in key_phrases:
    found = kp in script_text
    print(f"  '{kp[:35]}...': {found}")
