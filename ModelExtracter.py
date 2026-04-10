import json
import re
from pathlib import Path

VENDORS_FILE = "vendors.json"

def load_vendors():
    path = Path(VENDORS_FILE)
    if not path.exists():
        raise FileNotFoundError(f"{VENDORS_FILE} not found.")
    return json.loads(path.read_text(encoding="utf-8"))

def normalize(text: str):
    text = text.replace("\r", " ").replace("\t", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def detect_vendor(text: str, vendors):
    text_lower = text.lower()
    scores = []

    for vendor in vendors:
        score = 0
        # Match aliases
        for alias in vendor.get("aliases", []):
            if alias.lower() in text_lower:
                score += 3

        # Match GSTIN
        if vendor.get("gstin", "").lower() in text_lower:
            score += 4

        # Match keywords
        for kw in vendor.get("keywords", []):
            if kw.lower() in text_lower:
                score += 2

        # Match phone numbers
        for phone in vendor.get("phone_numbers", []):
            if phone.replace("-", "").replace(" ", "") in text.replace("-", "").replace(" ", ""):
                score += 3

        if score > 0:
            scores.append((vendor["name"], score))

    # sort by highest match score
    scores.sort(key=lambda x: x[1], reverse=True)

    if scores:
        top_vendor = scores[0][0]
        confidence = scores[0][1]
        return {"detected_vendor": top_vendor, "confidence_score": confidence, "ranking": scores}
    else:
        return {"detected_vendor": None, "confidence_score": 0, "ranking": []}

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Detect vendor from OCR text using vendors.json")
    parser.add_argument("--file", type=str, help="OCR text file path")
    parser.add_argument("--text", type=str, help="Raw OCR text directly")

    args = parser.parse_args()

    if not args.file and not args.text:
        print("Provide either --file or --text")
        exit(1)

    text = Path(args.file).read_text(encoding="utf-8") if args.file else args.text

    vendors = load_vendors()
    result = detect_vendor(normalize(text), vendors)

    print(json.dumps(result, indent=2, ensure_ascii=False))
