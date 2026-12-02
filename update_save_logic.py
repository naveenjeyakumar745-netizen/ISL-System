import re

with open('build_anna_university_report.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace save block so it saves to both or falls back
old_save = '''    out_path = "Real_Time_Intelligent_ISL_Communication_System_Report.docx"
    doc.save(out_path)
    print(f"Anna University compliant document successfully generated: {out_path}")'''

new_save = '''    out_path = "Real_Time_Intelligent_ISL_Communication_System_Report.docx"
    alt_path = "Real_Time_Intelligent_ISL_Communication_System_Report_30_Refs.docx"
    try:
        doc.save(out_path)
        print(f"Successfully generated: {out_path}")
    except PermissionError:
        doc.save(alt_path)
        print(f"Note: {out_path} was open in Microsoft Word. Saved to: {alt_path}")'''

if old_save in content:
    content = content.replace(old_save, new_save)
    with open('build_anna_university_report.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Save logic updated.")
else:
    print("Could not find old_save block.")
