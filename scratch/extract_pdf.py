import sys
sys.stdout.reconfigure(encoding='utf-8')

import pypdf

def extract_text(pdf_path):
    with open(pdf_path, 'rb') as f:
        reader = pypdf.PdfReader(f)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text

pdf_file = "report/hyperspectral_crop_stress_detection_report (1).pdf"
try:
    content = extract_text(pdf_file)
    print("--- CONTENT START ---")
    print(content)
    print("--- CONTENT END ---")
except Exception as e:
    print(f"Error: {e}")
