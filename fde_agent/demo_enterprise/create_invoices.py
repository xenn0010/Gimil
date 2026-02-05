"""
Create realistic invoice images for the demo.
These simulate messy, real-world invoices that an enterprise might have.
"""

from PIL import Image, ImageDraw, ImageFont
import random
import os

# Invoice data - intentionally varied formats (messy real-world data)
INVOICES = [
    {
        "id": "INV-2024-001",
        "vendor": "ACME Supplies Co.",
        "date": "Jan 15, 2024",
        "items": [
            ("Office Chairs (x5)", "$1,250.00"),
            ("Standing Desks (x3)", "$2,100.00"),
            ("Monitor Arms (x8)", "$640.00"),
        ],
        "subtotal": "$3,990.00",
        "tax": "$319.20",
        "total": "$4,309.20",
        "status": "PAID",
        "style": "formal"
    },
    {
        "id": "2024/0042",
        "vendor": "TechWorld Electronics",
        "date": "2024-01-22",
        "items": [
            ("MacBook Pro 14\" - 3 units @ $2499", "$7,497"),
            ("USB-C Hubs - 10 units @ $45", "$450"),
            ("Webcams HD - 5 units @ $89", "$445"),
        ],
        "subtotal": "$8,392",
        "tax": "$671.36",
        "total": "$9,063.36",
        "status": "DUE: Feb 22",
        "style": "tech"
    },
    {
        "id": "Receipt #8847",
        "vendor": "Office Depot",
        "date": "01/28/24",
        "items": [
            ("Paper A4 (10 reams).....$89.90"),
            ("Ink Cartridges HP......$234.50"),
            ("Sticky Notes Bulk......$45.00"),
            ("Pens (box of 100)......$28.50"),
        ],
        "subtotal": "$397.90",
        "tax": "$31.83",
        "total": "$429.73",
        "status": "CASH",
        "style": "receipt"
    },
    {
        "id": "PO-REF: 2024-Q1-0088",
        "vendor": "CloudServ Solutions LLC",
        "date": "February 1st, 2024",
        "items": [
            ("AWS Credits - Enterprise", "$5,000.00"),
            ("Support Package - Premium", "$1,200.00"),
            ("Training Sessions (4hrs)", "$800.00"),
        ],
        "subtotal": "$7,000.00",
        "tax": "$0.00",
        "total": "$7,000.00",
        "status": "NET 30",
        "style": "corporate"
    },
]


def create_invoice_image(invoice_data: dict, output_path: str):
    """Create a realistic-looking invoice image"""

    # Create image with slight variations
    width = random.randint(800, 900)
    height = random.randint(1000, 1100)

    # Background color variations (slightly off-white to simulate scanned docs)
    bg_color = (
        random.randint(245, 255),
        random.randint(245, 255),
        random.randint(240, 250)
    )

    img = Image.new('RGB', (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    # Try to use system fonts, fallback to default
    try:
        font_large = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
        font_medium = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
        font_small = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()

    y_pos = 40
    style = invoice_data.get("style", "formal")

    # Add some "scan artifacts" - slight rotation and noise would be added in production

    if style == "formal":
        # Formal invoice style
        draw.text((50, y_pos), invoice_data["vendor"], fill=(0, 0, 100), font=font_large)
        y_pos += 50
        draw.line([(50, y_pos), (width-50, y_pos)], fill=(100, 100, 100), width=2)
        y_pos += 30
        draw.text((50, y_pos), f"Invoice: {invoice_data['id']}", fill=(0, 0, 0), font=font_medium)
        draw.text((width-250, y_pos), f"Date: {invoice_data['date']}", fill=(0, 0, 0), font=font_medium)

    elif style == "tech":
        # Tech company style - more modern
        draw.rectangle([(0, 0), (width, 80)], fill=(30, 30, 30))
        draw.text((50, 25), invoice_data["vendor"], fill=(255, 255, 255), font=font_large)
        y_pos = 100
        draw.text((50, y_pos), f"REF: {invoice_data['id']}", fill=(100, 100, 100), font=font_small)
        draw.text((width-200, y_pos), invoice_data['date'], fill=(100, 100, 100), font=font_small)

    elif style == "receipt":
        # Receipt style - centered, simple
        draw.text((width//2 - 100, y_pos), invoice_data["vendor"], fill=(0, 0, 0), font=font_medium)
        y_pos += 30
        draw.text((width//2 - 80, y_pos), invoice_data["id"], fill=(0, 0, 0), font=font_small)
        y_pos += 20
        draw.text((width//2 - 50, y_pos), invoice_data["date"], fill=(100, 100, 100), font=font_small)

    elif style == "corporate":
        # Corporate PO style
        draw.text((50, y_pos), "PURCHASE ORDER", fill=(0, 50, 100), font=font_large)
        y_pos += 40
        draw.text((50, y_pos), invoice_data["vendor"], fill=(0, 0, 0), font=font_medium)
        y_pos += 30
        draw.text((50, y_pos), invoice_data["id"], fill=(100, 100, 100), font=font_small)
        draw.text((width-250, y_pos), invoice_data["date"], fill=(100, 100, 100), font=font_small)

    y_pos += 60

    # Items section
    draw.text((50, y_pos), "ITEMS", fill=(0, 0, 0), font=font_medium)
    y_pos += 30
    draw.line([(50, y_pos), (width-50, y_pos)], fill=(200, 200, 200), width=1)
    y_pos += 15

    for item in invoice_data["items"]:
        if isinstance(item, tuple):
            draw.text((60, y_pos), item[0], fill=(50, 50, 50), font=font_small)
            draw.text((width-150, y_pos), item[1], fill=(50, 50, 50), font=font_small)
        else:
            # Receipt style - single string
            draw.text((60, y_pos), item, fill=(50, 50, 50), font=font_small)
        y_pos += 25

    y_pos += 20
    draw.line([(50, y_pos), (width-50, y_pos)], fill=(200, 200, 200), width=1)
    y_pos += 20

    # Totals
    draw.text((width-250, y_pos), f"Subtotal:", fill=(100, 100, 100), font=font_small)
    draw.text((width-100, y_pos), invoice_data["subtotal"], fill=(0, 0, 0), font=font_small)
    y_pos += 25

    draw.text((width-250, y_pos), f"Tax:", fill=(100, 100, 100), font=font_small)
    draw.text((width-100, y_pos), invoice_data["tax"], fill=(0, 0, 0), font=font_small)
    y_pos += 25

    draw.line([(width-250, y_pos), (width-50, y_pos)], fill=(0, 0, 0), width=2)
    y_pos += 10

    draw.text((width-250, y_pos), f"TOTAL:", fill=(0, 0, 0), font=font_medium)
    draw.text((width-100, y_pos), invoice_data["total"], fill=(0, 100, 0), font=font_medium)
    y_pos += 40

    # Status
    status = invoice_data["status"]
    if "PAID" in status:
        draw.rectangle([(width-200, y_pos), (width-50, y_pos+30)], fill=(0, 150, 0))
        draw.text((width-180, y_pos+5), "PAID", fill=(255, 255, 255), font=font_medium)
    elif "DUE" in status:
        draw.rectangle([(width-200, y_pos), (width-50, y_pos+30)], fill=(200, 100, 0))
        draw.text((width-190, y_pos+5), status, fill=(255, 255, 255), font=font_small)
    else:
        draw.text((width-200, y_pos), status, fill=(100, 100, 100), font=font_small)

    # Add some "noise" to simulate scan quality
    # (In production, would add slight blur, rotation, specks)

    img.save(output_path)
    print(f"Created: {output_path}")


def main():
    output_dir = os.path.dirname(os.path.abspath(__file__))
    invoices_dir = os.path.join(output_dir, "invoices")
    os.makedirs(invoices_dir, exist_ok=True)

    for i, invoice in enumerate(INVOICES, 1):
        output_path = os.path.join(invoices_dir, f"invoice_{i}.png")
        create_invoice_image(invoice, output_path)

    print(f"\nCreated {len(INVOICES)} invoice images in {invoices_dir}")


if __name__ == "__main__":
    main()
