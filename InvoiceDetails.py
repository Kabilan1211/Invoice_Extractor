import re
from typing import Optional, Dict, Any

# ---------- Helper utilities ----------
def normalize_text(text: str) -> str:
    """Normalize text for consistent regex parsing."""
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


# ---------- Invoice Number ----------
def extract_invoice_number(text: str) -> Optional[str]:
    patterns = [
        r"(?:tax\s*inv(?:oice)?(?:\.*)?\s*no\.?\s*[:\-]?\s*)([A-Za-z0-9\-\/\.]{3,40})",
        r"(?:inv(?:oice)?(?:\.*)?\s*no\.?\s*[:\-]?\s*)([A-Za-z0-9\-\/\.]{3,40})",
        r"(?:bill(?:\.*)?\s*no\.?\s*[:\-]?\s*)([A-Za-z0-9\-\/\.]{3,40})",
        r"(?:invoice\s*#\s*[:\-]?\s*)([A-Za-z0-9\-\/\.]{3,40})",
        r"(?:invoice\s*number\s*[:\-]?\s*)([A-Za-z0-9\-\/\.]{3,40})",
    ]
    text = normalize_text(text)
    for pat in patterns:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            val = match.group(1).strip(" .:-")
            if re.search(r"\d", val):
                return val
    return None


# ---------- Invoice Date ----------
def extract_invoice_date(text: str) -> Optional[str]:
    # Look for multiple date formats
    date_patterns = [
        r"(?:date\s*[:\-]?\s*)(\d{1,2}[\/\.\-\s]\d{1,2}[\/\.\-\s]\d{2,4})",
        r"(?:invoice\s*date\s*[:\-]?\s*)(\d{1,2}[\/\.\-\s]\d{1,2}[\/\.\-\s]\d{2,4})",
        r"(?:dated\s*[:\-]?\s*)(\d{1,2}[\/\.\-\s]\d{1,2}[\/\.\-\s]\d{2,4})"
    ]
    text = normalize_text(text)
    for pat in date_patterns:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).replace(" ", "").strip()
    return None


# ---------- Total Amount ----------
def extract_total_amount(text: str) -> Optional[str]:
    text = normalize_text(text)

    # patterns for total or net amount
    patterns = [
        r"(?:net\s*amount\s*[:\-]?\s*)([\d,]+\.?\d{0,2})",
        r"(?:total\s*amount\s*[:\-]?\s*)([\d,]+\.?\d{0,2})",
        r"(?:grand\s*total\s*[:\-]?\s*)([\d,]+\.?\d{0,2})",
        r"(?:amount\s*payable\s*[:\-]?\s*)([\d,]+\.?\d{0,2})",
    ]

    for pat in patterns:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).replace(",", "").strip()

    # fallback: if line starts with total
    fallback = re.search(r"total\s*[:\-]?\s*([\d,]+\.?\d{0,2})", text, flags=re.IGNORECASE)
    if fallback:
        return fallback.group(1).replace(",", "").strip()

    return None


# ---------- Total Tax Amount ----------
def extract_total_tax_amount(text: str) -> Optional[str]:
    text = normalize_text(text)

    patterns = [
        r"(?:total\s*tax\s*amount\s*[:\-]?\s*)([\d,]+\.?\d{0,2})",
        r"(?:total\s*gst\s*amount\s*[:\-]?\s*)([\d,]+\.?\d{0,2})",
        r"(?:tax\s*amt\s*[:\-]?\s*)([\d,]+\.?\d{0,2})",
        r"(?:gst\s*amt\s*[:\-]?\s*)([\d,]+\.?\d{0,2})",
    ]

    for pat in patterns:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).replace(",", "").strip()

    # fallback
    fallback = re.search(r"gst\s*[:\-]?\s*([\d,]+\.?\d{0,2})", text, flags=re.IGNORECASE)
    if fallback:
        return fallback.group(1).replace(",", "").strip()

    return None


# ---------- Main wrapper ----------
def extract_invoice_details(text: str) -> Dict[str, Any]:
    text = normalize_text(text)
    return {
        "invoice_number": extract_invoice_number(text),
        "invoice_date": extract_invoice_date(text),
        "total_amount": extract_total_amount(text),
        "total_tax_amount": extract_total_tax_amount(text),
    }


# ---------- Example usage ----------
if __name__ == "__main__":
    ocr_text = "================ OCR TEXT ================ --- Page 1 --- E-INVOICE DUPLICATE OFFICE COPY VIJAY PHARMACEUTICALS Cu. Code. 004890 86 Inv..No. : D67775 THE POPULAR DRUG HOUSE Date 02/08/2025 114,RAMACHANDRA ROAD 30/ HEAD POST OFFICE 42 B.KARTHIKEY R.S.PURAM KUMBAKONAM 0435-2422028 Rep. AN KUMBAKONAM-17845388693 Ord No 3692 COIMBATORE-641 002 Ord.Dt: 02/08/2025 00:0 Phone: 9790311112 Phone 9047788693 fssai Prepared By: G.SATHYA GST No. 33AAEFV2611CIZT DL. No. : TJT/239/20/21 DL No.: CBE/730/20B TJT/239/20/21 Time :15:56 Terms: CREDIT 1 CBE/669/21B fssai 12417003001402 GST 33AAEFT3103B1Z0 PAN: AAEFT3103B Page of2 MFR BATCH EX.DT DESCRIPTION QTY PKG Rate Amount M.R.P Disc% GST% HSN SGST CGST IGST GST AMOUNT 01 LUPIN JB01390 05-27 AJADUO: 25/5 TAB 5 10'S 148.43 742.15 207.80 5.00 12.00 30049099 42.30 42.30 0.00 84.60 789.64 01 LUPIN A25016SU 12-26 AKT2 5 10'S 98.36 491.80 137.70 5.00 12.00 30049057 28.03 28.03 0.00 56.06 523.27 01 LUPIN 14TLC141 09-26 CORCALI D400 10 10'S 149.15 1491.50 220.00 5.00 18.00 21061000 127.52 127.52 0.00 255.04 1671.96 01 ABBO 772011D7 04-28 DIGENE TAB [M] 9 15'S 20.86 187.74 29.20 5.00 12.00 30049032 10.70 10.70 0.00 21.40 199.75 ABBO 772011D7 04-28 DIGENE TAB [M] 1 15'S Free 29.20 12.00 30049032 21.40 02 INTAS N2501336 03-27 ARNEY 100MG 5 14'S 361.43 1807.15 506.00 5.00 12.00 30049099 103.01 103.01 0.00 206.02 1922.81 02 INTAS TF25B047 07-26 CLAVIX GOLD 20 10 15'S 102.50 1025.00 143.50 5.00 12.00 30049099 58.42 58.42 0.00 116.84 1090.59 03 MK Y9ALX140 11-26 CODISTAR NF COUGH SYS 4 100ML 120.91 483.64 169.27 5.00 12.00 30049099 27.57 27.57 0.00 55.14 514.60 MK Y9ALX140 11-26 CODISTAR NF COUGH SYS 2 100ML Free 169.27 12.00 30049099 55.14 04 MICR AVGS0002 02-27 ASTIN CV 10 6 10'S 101.43 608.58 142.00 5.00 12.00 30049079 34.69 34.69 0.00 69.38 647.53 04 AUR 5A043 12-26 AUROHOM 2 5ML 25.60 51.20 33.60 5.00 5.00 30049099 1.22 1.22 0.00 2.44 51.08 04 AUR 5D318 03-27 AUROPROST RT 10 2.5ML 289.52 2895.20 380.00 5.00 5.00 30049099 68.76 68.76 0.00 137.52 2887.96 AUR 5D318 03-27 AUROPROSTI RT 1 2.5ML Free 380.00 5.00 30049099 137.52 05 GEN2 2508CH6016 03-27 CETANIL 10MG 3 15'S 139.22 417.66 194.90 5.00 12.00 30049099 23.81 23.81 0.00 47.62 444.40 06 NUVE GT04745 02-27 ATORFIT CV 10CAP 5 15'S 244.29 1221.45 342.00 5.00 12.00 30049099 69.62 69.62 0.00 139.24 1299.62 07 ARIST MPD251362 03-27 ATCHOL 40MG TAB 5 10'S 78.38 391.90 109.74 5.00 12.00 30049099 22.34 22.34 0.00 44.68 416.98 07 WIN GD01825 09-26 BETADINE GARGLE 3 50ML 145.00 435.00 203.00 5.00 12.00 30049087 24.80 24.80 0.00 49.60 462.85 07 IDE LGN12/156/01 05-26 BIPLATT A-75 CAP 5 10'S 40.92 204.60 55.00 5.00 12.00 30049079 11.66 11.66 0.00 23.32 217.69 08 ALKE 25490576 08-26 ATOZNSDROPS 3 30ML 101.70 305.10 150.00 5.00 18.00 21069099 26.09 26.09 0.00 52.18 342.02 08 ICON MRT-114 01-27 CLOBIUM 10 5 10'S 76.43 382.15 107.00 5.00 12.00 30049088 21.78 21.78 0.00 43.56 406.60 08 MK 155Y002 02-27 CLONAFIT PLUS 22 10'S 117.86 2592.92 165.00 5.00 12.00 30049089 147.80 147.80 0.00 295.60 2758.87 MK 155Y002 02-27 CLONAFIT PLUS 2 10'S Free 165.00 12.00 30049089 295.60 09 ADCO CC5005 03-27 COSMELITE CREAM 3 20GM 254.28 762.84 355.99 5.00 12.00 30049099 43.48 43.48 0.00 86.96 811.66 ADCO CC5005 03-27 COSMELITE CREAM 1 20GM Free 355.99 12.00 30049099 86.96 10 RPG 37A25009 03-28 ALDACTONE 50MG 5 15'S 53.30 266.50 74.62 5.00 12.00 30049099 15.19 15.19 0.00 30.38 283.56 10 MERC M29RF25027 02-27 CONCOR T5 5MG+40MG 5 10'S 121.16 605.80 169.62 5.00 12.00 30049079 34.53 34.53 0.00 69.06 644.57 12 GLEN 05250667A 09-26 AIRZI FB DPI 2 30'S 427.50 855.00 598.50 5.00 12.00 30049091 48.74 48.74 0.00 97.48 909.73 12 INT 5NG011 01-27 ALLEGRA M 3 10'S 208.70 626.10 292.18 5.00 12.00 30049063 35.69 35.69 0.00 71.38 666.18 12 GLAD EFE07 04-27 ALLERONE! M 3 10'S 132.14 396.42 185.00 5.00 12.00 30049039 22.60 22.60 0.00 45.20 421.80 12 GRAC BD2TI405 03-26 BONI DK SHOT 8 5ML 81.07 648.56 113.50 5.00 12.00 30045036 36.97 36.97 0.00 73.94 690.07 14 GALD B5NA484 04-28 CETAPHIL GENTLE SKIN CLEAN 1 125ML 290.85 290.85 429.00 5.00 18.00 33049930 24.87 24.87 0.00 49.74 326.05 14 PROQ DSF024 09-26 CIBNA 5 15'S 123.05 615.25 181.50 5.00 18.00 21069099 52.60 52.60 0.00 105.20 689.69 15 TORR CJY8M007 01-27 DILZEM CD 90 3 10'S 102.86 308.58 144.00 5.00 12.00 30049079 17.59 17.59 0.00 35.18 328.33 --- Page 2 --- E-INVOICE DUPLICATE OFFICE COPY VIJAY PHARMACEUTICALS Cu. Code. 004890 86 Inv..No. : D67775 THE POPULAR DRUG HOUSE Date 02/08/2025 114,RAMACHANDRA ROAD 30/ HEAD POST OFFICE 42 B.KARTHIKEY R.S.PURAM KUMBAKONAM 0435-2422028 Rep. AN KUMBAKONAM-17845388693 Ord No 3692 COIMBATORE-641 002 Ord.Dt: 02/08/2025 00:0 Phone: 9790311112 Phone 9047788693 fssai Prepared By: G.SATHYA GST No. 33AAEFV2611CIZT DL. No. : TJT/239/20/21 DL No.: CBE/730/20B TJT/239/20/21 Time :15:56 Terms: CREDIT CBE/669/21B fssai 12417003001402 GST 33AAEFT3103B1Z0 PAN: AAEFT3103B Page 2 of2 MFR BATCH EX.DT DESCRIPTION QTY PKG Rate Amount M.R.P Disc% GST% HSN SGST CGST IGST GST AMOUNT 21 CIPLA 5KP0032 08-26 ADVENT DROPS 2 10ML 100.58 201.16 140.81 5.00 12.00 30049087 11.47 11.47 0.00 22.94 214.04 22 ABBO 793143D7 06-27 DUPHALAC LEMON SYP 2 450ML 450.00 900.00 590.62 5.00 5.00 30049039 21.38 21.38 0.00 42.76 897.76 FSSAI NO:12417003001402 Sales Value 22211.80 GST% PROD VAL SGST CGST IGST TOT.GST Discount @ 5.00 1110.60 0% GST 2430.46 5% 3654.08 91.36 91.36 182.72 12% 14879.56 892.79 892.79 1785.58 R/.Off 0.34 18% 2567.56 231.08 231.08 462.16 BILL AMOUNT 23,532.00 28% CR/DR : 21101.20 1215.23 1215.23 2430.46 NET AMOUNT 23532.00 E&OE Subject tto Coimbatore. Jurisdiction Tot. Item /Qty: 30 166 For VIJAY PHARMACEUTICALS IRN RUPEES TWENTY-THREE THOUSAND FIVE HUNDRED THIRTY-TWO ONLY PARTNER Ourl Bank Details: Alc No. 43505037550 Alc Name:VIJAY PHARMACEUTICALS. Bank: Standard Chartered BANK LTD. Branch.R.S.PURAM, IFSC : SCBL0036077 Outstanding D61288 21/07/2025 31081.00 D61290 21/07/2025 24,175.00 D61317 21/07/2025 3,183.00"

    result = extract_invoice_details(ocr_text)
    print("Extracted Invoice Data:")
    for k, v in result.items():
        print(f"  {k}: {v}")
