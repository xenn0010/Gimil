"""
Invoice Extraction Tool using Vision AI
Extracts structured data from invoice images using the OmniParser vision server.
"""

import base64
import httpx
import json
import re
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from pathlib import Path

VISION_SERVER = "http://165.245.133.196:8081"


@dataclass
class InvoiceLineItem:
    description: str
    quantity: int
    unit_price: float
    total: float


@dataclass
class ExtractedInvoice:
    invoice_number: str
    vendor_name: str
    date: str
    line_items: List[Dict]
    subtotal: float
    tax: float
    total: float
    status: str
    raw_text: str


def encode_image(image_path: str) -> str:
    """Encode image to base64"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def extract_invoice_with_vision(image_path: str) -> Dict:
    """
    Use Vision AI to extract invoice data from an image.
    Returns structured invoice data.
    """
    print(f"  Processing: {image_path}")

    image_base64 = encode_image(image_path)

    # Call vision server for OCR/understanding
    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                f"{VISION_SERVER}/analyze",
                json={
                    "image": image_base64,
                    "task": "Extract all text and data from this invoice. Identify: invoice number, vendor name, date, line items with quantities and prices, subtotal, tax, total amount, and payment status."
                }
            )
            response.raise_for_status()
            result = response.json()

    except Exception as e:
        print(f"    Vision API error: {e}")
        # Fallback: Try describe endpoint
        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(
                    f"{VISION_SERVER}/describe",
                    json={"image": image_base64}
                )
                response.raise_for_status()
                result = {"description": response.json().get("description", "")}
        except Exception as e2:
            return {"error": str(e2), "raw_text": ""}

    raw_text = result.get("description", result.get("text", str(result)))

    # Parse the extracted text into structured data
    extracted = parse_invoice_text(raw_text)
    extracted["raw_text"] = raw_text[:500]
    extracted["source_file"] = str(image_path)

    return extracted


def parse_invoice_text(text: str) -> Dict:
    """
    Parse raw OCR text into structured invoice data.
    Handles various formats commonly seen in invoices.
    """
    data = {
        "invoice_number": None,
        "vendor_name": None,
        "date": None,
        "line_items": [],
        "subtotal": 0.0,
        "tax": 0.0,
        "total": 0.0,
        "status": "UNKNOWN"
    }

    lines = text.split('\n')

    # Extract invoice number (various patterns)
    inv_patterns = [
        r'INV[A-Z\-]*[\d\-]+',
        r'Invoice[:#]?\s*([\w\-/]+)',
        r'Receipt\s*#?\s*(\d+)',
        r'PO[:\-\s]*([\w\-]+)',
        r'REF[:\-\s]*([\w\-]+)',
        r'(\d{4}[/\-]\d+)',
    ]
    for pattern in inv_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            data["invoice_number"] = match.group(0) if '(' not in pattern else match.group(1)
            break

    # Extract vendor (usually first prominent text)
    vendor_patterns = [
        r'^([A-Z][A-Za-z\s]+(?:Co\.?|LLC|Inc\.?|Corp\.?|Ltd\.?))',
        r'From:\s*(.+)',
        r'Vendor:\s*(.+)',
    ]
    for pattern in vendor_patterns:
        match = re.search(pattern, text, re.MULTILINE)
        if match:
            data["vendor_name"] = match.group(1).strip()
            break

    # Extract date (various formats)
    date_patterns = [
        r'(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
        r'(\d{4}[/\-]\d{1,2}[/\-]\d{1,2})',
        r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})',
        r'((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})',
    ]
    for pattern in date_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            data["date"] = match.group(1)
            break

    # Extract money amounts
    money_pattern = r'\$?([\d,]+\.?\d*)'

    # Look for total
    total_match = re.search(r'(?:total|amount due|grand total)[:\s]*\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
    if total_match:
        data["total"] = parse_money(total_match.group(1))

    # Look for subtotal
    subtotal_match = re.search(r'subtotal[:\s]*\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
    if subtotal_match:
        data["subtotal"] = parse_money(subtotal_match.group(1))

    # Look for tax
    tax_match = re.search(r'tax[:\s]*\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
    if tax_match:
        data["tax"] = parse_money(tax_match.group(1))

    # Extract status
    if re.search(r'\bPAID\b', text, re.IGNORECASE):
        data["status"] = "PAID"
    elif re.search(r'\bPENDING\b', text, re.IGNORECASE):
        data["status"] = "PENDING"
    elif re.search(r'\bDUE\b', text, re.IGNORECASE):
        data["status"] = "PENDING"
    elif re.search(r'NET\s*\d+', text, re.IGNORECASE):
        data["status"] = "PENDING"

    # Extract line items (simplified - looks for description + price patterns)
    item_pattern = r'([A-Za-z][\w\s\(\)\"]+)\s+(?:x\s*)?(\d+)?\s*[@\$]?\s*([\d,]+\.?\d*)'
    for match in re.finditer(item_pattern, text):
        desc, qty, price = match.groups()
        if len(desc) > 3 and price:
            data["line_items"].append({
                "description": desc.strip(),
                "quantity": int(qty) if qty else 1,
                "unit_price": parse_money(price),
            })

    return data


def parse_money(value: str) -> float:
    """Convert money string to float"""
    if not value:
        return 0.0
    # Remove $ and commas
    cleaned = re.sub(r'[$,]', '', str(value))
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def extract_all_invoices(invoices_dir: str) -> List[Dict]:
    """Extract data from all invoice images in a directory"""
    invoices_path = Path(invoices_dir)
    results = []

    for img_file in sorted(invoices_path.glob("*.png")):
        print(f"\nExtracting from: {img_file.name}")
        data = extract_invoice_with_vision(str(img_file))
        results.append(data)
        print(f"  → Invoice: {data.get('invoice_number', 'Unknown')}")
        print(f"  → Vendor: {data.get('vendor_name', 'Unknown')}")
        print(f"  → Total: ${data.get('total', 0):.2f}")

    return results


if __name__ == "__main__":
    import os

    invoices_dir = os.path.join(os.path.dirname(__file__), "invoices")

    print("="*60)
    print("INVOICE EXTRACTION TEST")
    print("="*60)

    results = extract_all_invoices(invoices_dir)

    print("\n" + "="*60)
    print("EXTRACTION SUMMARY")
    print("="*60)

    for i, inv in enumerate(results, 1):
        print(f"\nInvoice {i}:")
        print(f"  Number: {inv.get('invoice_number')}")
        print(f"  Vendor: {inv.get('vendor_name')}")
        print(f"  Date: {inv.get('date')}")
        print(f"  Total: ${inv.get('total', 0):.2f}")
        print(f"  Status: {inv.get('status')}")

    # Save to JSON for later use
    output_file = os.path.join(os.path.dirname(__file__), "extracted_invoices.json")
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved to: {output_file}")
