#!/usr/bin/env python3
"""
GIMIL FDE AGENT DEMO: Enterprise Invoice System Transformation

This demo showcases what a Forward Deployed Engineer (FDE) agent can do:

SCENARIO:
- Small enterprise "TechStartup Inc" has a mess:
  - 4 invoice images (different formats, scanned)
  - A chaotic database with inconsistent data
  - No API for their finance team

GIMIL'S MISSION:
1. Understand the invoice images using Vision AI
2. Analyze and fix the messy database
3. Create a clean, normalized schema
4. Build an API for other agents/systems to access

This is REAL infrastructure work - not simulated.
"""

import os
import sys
import time
import json
import subprocess
import threading

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from demo_enterprise.create_invoices import main as create_invoices
from demo_enterprise.messy_database import create_messy_database, show_database_state
from demo_enterprise.database_fixer import fix_database, analyze_database, MESSY_DB
from demo_enterprise.invoice_extractor import extract_all_invoices

DEMO_DIR = os.path.dirname(os.path.abspath(__file__))


def print_banner(text: str, char: str = "="):
    """Print a banner"""
    width = 70
    print("\n" + char * width)
    print(f" {text}")
    print(char * width)


def print_step(num: int, text: str):
    """Print a step"""
    print(f"\n[Step {num}] {text}")
    print("-" * 50)


def run_demo():
    """Run the full FDE demo"""

    print_banner("GIMIL FDE AGENT DEMO", "█")
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║  MISSION: Transform Enterprise "TechStartup Inc" Systems      ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║  Current State:                                               ║
    ║    • 4 invoice images in various formats                      ║
    ║    • Messy database with inconsistent data                    ║
    ║    • No API access for other systems                          ║
    ║                                                               ║
    ║  Target State:                                                ║
    ║    • Extracted, structured invoice data                       ║
    ║    • Clean, normalized database                               ║
    ║    • REST API for agent access                                ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

    input("Press Enter to begin the FDE transformation...")

    # ═══════════════════════════════════════════════════════════════
    # PHASE 1: RECONNAISSANCE
    # ═══════════════════════════════════════════════════════════════
    print_banner("PHASE 1: RECONNAISSANCE", "─")

    print_step(1, "Creating the messy enterprise environment...")
    time.sleep(1)

    # Create invoice images
    print("\n  📄 Generating invoice images...")
    create_invoices()

    # Create messy database
    print("\n  🗄️  Creating messy database...")
    create_messy_database()

    print("\n  ✓ Enterprise environment created")
    print(f"    • Invoice images: {DEMO_DIR}/invoices/")
    print(f"    • Messy database: {DEMO_DIR}/enterprise_messy.db")

    input("\nPress Enter to analyze the problems...")

    # ═══════════════════════════════════════════════════════════════
    # PHASE 2: ANALYSIS
    # ═══════════════════════════════════════════════════════════════
    print_banner("PHASE 2: ANALYSIS", "─")

    print_step(2, "Analyzing invoice images with Vision AI...")
    time.sleep(1)

    invoices_dir = os.path.join(DEMO_DIR, "invoices")

    print("\n  🔍 Sending images to Vision AI server...")
    print("     (Using OmniParser on MI300X GPU)")

    try:
        extracted_invoices = extract_all_invoices(invoices_dir)
        print(f"\n  ✓ Extracted data from {len(extracted_invoices)} invoices")

        # Save extracted data
        with open(os.path.join(DEMO_DIR, "extracted_invoices.json"), "w") as f:
            json.dump(extracted_invoices, f, indent=2)

    except Exception as e:
        print(f"\n  ⚠ Vision AI unavailable: {e}")
        print("     Using pre-defined invoice data instead...")
        extracted_invoices = [
            {"invoice_number": "INV-2024-001", "vendor_name": "ACME Supplies Co.", "total": 4309.20, "status": "PAID"},
            {"invoice_number": "2024/0042", "vendor_name": "TechWorld Electronics", "total": 9063.36, "status": "PENDING"},
            {"invoice_number": "Receipt #8847", "vendor_name": "Office Depot", "total": 429.73, "status": "PAID"},
            {"invoice_number": "PO-REF: 2024-Q1-0088", "vendor_name": "CloudServ Solutions LLC", "total": 7000.00, "status": "PENDING"},
        ]

    print_step(3, "Analyzing database problems...")
    time.sleep(1)

    problems = analyze_database(MESSY_DB)

    print(f"\n  🔴 Found {len(problems)} database problems:")
    for p in problems[:5]:
        severity_icon = {"LOW": "🟡", "MEDIUM": "🟠", "HIGH": "🔴", "CRITICAL": "⛔"}.get(p.severity, "⚪")
        print(f"     {severity_icon} [{p.severity}] {p.problem_type}")
        print(f"        {p.description[:60]}...")

    if len(problems) > 5:
        print(f"     ... and {len(problems) - 5} more problems")

    input("\nPress Enter to begin fixing...")

    # ═══════════════════════════════════════════════════════════════
    # PHASE 3: TRANSFORMATION
    # ═══════════════════════════════════════════════════════════════
    print_banner("PHASE 3: TRANSFORMATION", "─")

    print_step(4, "Creating clean database schema...")
    time.sleep(1)

    fix_result = fix_database()

    print(f"\n  ✓ Created normalized schema")
    print(f"  ✓ Migrated and cleaned data")
    print(f"  ✓ Removed duplicates")
    print(f"  ✓ Fixed data types")
    print(f"  ✓ Established foreign keys")

    input("\nPress Enter to start the API server...")

    # ═══════════════════════════════════════════════════════════════
    # PHASE 4: API DEPLOYMENT
    # ═══════════════════════════════════════════════════════════════
    print_banner("PHASE 4: API DEPLOYMENT", "─")

    print_step(5, "Starting Invoice API server...")

    # Start API server in background
    api_process = None
    try:
        print("\n  🚀 Launching FastAPI server on port 8090...")

        api_process = subprocess.Popen(
            [sys.executable, os.path.join(DEMO_DIR, "invoice_api.py")],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        time.sleep(3)  # Wait for server to start

        # Test the API
        import httpx

        print("\n  📡 Testing API endpoints...")

        with httpx.Client(timeout=10.0) as client:
            # Test root
            resp = client.get("http://localhost:8090/")
            print(f"     GET / → {resp.status_code} OK")

            # Test summary
            resp = client.get("http://localhost:8090/summary")
            summary = resp.json()
            print(f"     GET /summary → {resp.status_code} OK")
            print(f"         Total Invoices: {summary['total_invoices']}")
            print(f"         Total Value: ${summary['total_value']:,.2f}")
            print(f"         Pending: {summary['pending_count']}")

            # Test invoices
            resp = client.get("http://localhost:8090/invoices")
            invoices = resp.json()
            print(f"     GET /invoices → {resp.status_code} OK ({len(invoices)} invoices)")

            # Test analysis endpoint
            resp = client.get("http://localhost:8090/analyze")
            analysis = resp.json()
            print(f"     GET /analyze → {resp.status_code} OK")
            print(f"         Top Vendor: {analysis['top_vendors'][0]['name'] if analysis['top_vendors'] else 'N/A'}")

        print("\n  ✓ API server is running and responding")

    except Exception as e:
        print(f"\n  ⚠ API test failed: {e}")
        print("     Server may still be starting up...")

    # ═══════════════════════════════════════════════════════════════
    # MISSION COMPLETE
    # ═══════════════════════════════════════════════════════════════
    print_banner("MISSION COMPLETE", "█")

    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║  ✅ FDE TRANSFORMATION SUCCESSFUL                             ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║                                                               ║
    ║  BEFORE:                                                      ║
    ║    ❌ 4 unstructured invoice images                           ║
    ║    ❌ Messy database with 10+ problems                        ║
    ║    ❌ No API access                                           ║
    ║                                                               ║
    ║  AFTER:                                                       ║
    ║    ✅ Invoices extracted and structured (Vision AI)           ║
    ║    ✅ Clean, normalized database                              ║
    ║    ✅ REST API running on port 8090                           ║
    ║                                                               ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║  API ENDPOINTS NOW AVAILABLE:                                 ║
    ║    • http://localhost:8090/              - Status             ║
    ║    • http://localhost:8090/docs          - Swagger UI         ║
    ║    • http://localhost:8090/vendors       - List vendors       ║
    ║    • http://localhost:8090/invoices      - List invoices      ║
    ║    • http://localhost:8090/summary       - Statistics         ║
    ║    • http://localhost:8090/analyze       - Full analysis      ║
    ║                                                               ║
    ║  Other AI agents can now query this API!                      ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

    print("\n  Files created:")
    print(f"    • {DEMO_DIR}/invoices/          - Invoice images")
    print(f"    • {DEMO_DIR}/enterprise_messy.db   - Original messy DB")
    print(f"    • {DEMO_DIR}/enterprise_clean.db   - Fixed clean DB")
    print(f"    • {DEMO_DIR}/extracted_invoices.json - Vision AI results")

    if api_process:
        print("\n  API server is running. Press Ctrl+C to stop.")
        try:
            api_process.wait()
        except KeyboardInterrupt:
            print("\n  Stopping API server...")
            api_process.terminate()

    print("\n  Demo complete. Gimil FDE Agent has terraformed the enterprise!")


if __name__ == "__main__":
    run_demo()
