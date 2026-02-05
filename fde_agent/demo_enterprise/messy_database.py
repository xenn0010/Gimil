"""
Create a messy SQLite database simulating a real enterprise's chaotic data.
This is what Gimil will need to understand and fix.
"""

import sqlite3
import os
import random
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "enterprise_messy.db")


def create_messy_database():
    """Create a realistically messy enterprise database"""

    # Remove existing
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # --- Problem 1: Inconsistent table naming ---
    # Some tables use camelCase, some snake_case, some are abbreviated

    # Table 1: invoices (but poorly designed)
    cur.execute("""
        CREATE TABLE Invoices_2024 (
            id INTEGER PRIMARY KEY,
            invNum TEXT,           -- inconsistent naming
            vendorName TEXT,       -- should be normalized
            invDate TEXT,          -- inconsistent date formats stored
            totalAmt TEXT,         -- stored as text, not decimal!
            stat TEXT,             -- abbreviated column
            notes TEXT,
            created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table 2: Old invoices with different schema (legacy)
    cur.execute("""
        CREATE TABLE old_inv (
            recid INTEGER PRIMARY KEY,
            invoice_number VARCHAR(50),
            vendor VARCHAR(200),
            dt VARCHAR(20),
            amount REAL,
            paid INTEGER  -- 1/0 instead of proper status
        )
    """)

    # Table 3: Vendors but duplicates and inconsistencies
    cur.execute("""
        CREATE TABLE tblVendors (
            ID INTEGER PRIMARY KEY,
            Name TEXT,
            name_alt TEXT,  -- alternate names (messy)
            addr TEXT,
            phone TEXT,
            email TEXT,
            active TEXT  -- 'Y'/'N' instead of boolean
        )
    """)

    # Table 4: Line items with no foreign keys
    cur.execute("""
        CREATE TABLE lineItems (
            line_id INTEGER PRIMARY KEY,
            inv_ref TEXT,  -- Text reference instead of FK
            descr TEXT,
            qty INTEGER,
            price TEXT,  -- Text again!
            subtot TEXT
        )
    """)

    # --- Insert messy data ---

    # Vendors with duplicates and inconsistencies
    vendors = [
        (1, "ACME Supplies Co.", "ACME Supplies", "123 Main St", "555-1234", "acme@email.com", "Y"),
        (2, "Acme Supplies Co", None, "123 Main Street", "5551234", "sales@acme.com", "Y"),  # Duplicate!
        (3, "TechWorld Electronics", "Tech World", "456 Tech Blvd", "555-5678", "info@techworld.com", "Y"),
        (4, "Office Depot", "OfficeDepot", "789 Office Park", None, None, "Y"),
        (5, "CloudServ Solutions LLC", "CloudServ", "Cloud Way 1", "555-CLOUD", "support@cloudserv.io", "Y"),
        (6, "CLOUDSERV SOLUTIONS", None, None, None, "hello@cloudserv.io", "N"),  # Another duplicate!
    ]
    cur.executemany("INSERT INTO tblVendors VALUES (?, ?, ?, ?, ?, ?, ?)", vendors)

    # Current year invoices (messy formats)
    invoices_2024 = [
        (1, "INV-2024-001", "ACME Supplies Co.", "Jan 15, 2024", "$4,309.20", "PAID", None),
        (2, "2024/0042", "TechWorld Electronics", "2024-01-22", "$9,063.36", "PENDING", "Due Feb 22"),
        (3, "Receipt #8847", "Office Depot", "01/28/24", "429.73", "PAID", "cash payment"),
        (4, "PO-REF: 2024-Q1-0088", "CloudServ Solutions LLC", "February 1st, 2024", "7000", "NET30", None),
        # Some duplicates/errors
        (5, "INV-2024-001", "Acme Supplies", "2024-01-15", "4309.20", "PAID", "duplicate?"),
        (6, None, "Unknown Vendor", "2024-02-01", "150.00", None, "what is this?"),
    ]
    cur.executemany("INSERT INTO Invoices_2024 VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)", invoices_2024)

    # Old invoices (different schema)
    old_invoices = [
        (1, "2023-INV-0891", "ACME SUPPLIES", "12/15/23", 2500.00, 1),
        (2, "2023-INV-0892", "Tech World Electronics", "12/20/23", 5000.00, 1),
        (3, "2023-INV-0901", "OFFICE DEPOT", "12/28/23", 350.00, 0),  # Unpaid
        (4, "INV-NOV-445", "Acme", "11/05/23", 1200.00, 1),
    ]
    cur.executemany("INSERT INTO old_inv VALUES (?, ?, ?, ?, ?, ?)", old_invoices)

    # Line items (unlinked, messy)
    line_items = [
        (1, "INV-2024-001", "Office Chairs (x5)", 5, "$250.00", "$1,250.00"),
        (2, "INV-2024-001", "Standing Desks (x3)", 3, "700", "2100"),
        (3, "INV-2024-001", "Monitor Arms (x8)", 8, "80.00", "640.00"),
        (4, "2024/0042", "MacBook Pro 14\"", 3, "$2,499.00", "$7,497.00"),
        (5, "2024/0042", "USB-C Hubs", 10, "45", "450"),
        (6, "2024/0042", "Webcams HD", 5, "89.00", "445.00"),
        (7, "Receipt #8847", "Paper A4 (10 reams)", 10, "8.99", "89.90"),
        (8, "Receipt #8847", "Ink Cartridges HP", 2, "117.25", "234.50"),
        (9, "PO-REF: 2024-Q1-0088", "AWS Credits - Enterprise", 1, "5000", "5000"),
        (10, "PO-REF: 2024-Q1-0088", "Support Package", 1, "1200.00", "1200"),
        (11, "ORPHAN-REF", "Mystery Item", 1, "99.99", "99.99"),  # Orphan record
    ]
    cur.executemany("INSERT INTO lineItems VALUES (?, ?, ?, ?, ?, ?)", line_items)

    conn.commit()
    conn.close()

    print(f"Created messy database: {DB_PATH}")
    print("\nProblems in this database:")
    print("  1. Inconsistent table naming (camelCase, snake_case, abbreviations)")
    print("  2. Duplicate vendor records with slight variations")
    print("  3. Dates stored in multiple formats (text)")
    print("  4. Money stored as text with/without $ and commas")
    print("  5. No foreign key relationships")
    print("  6. Orphan records")
    print("  7. Duplicate invoices")
    print("  8. Legacy table with different schema")
    print("  9. Inconsistent status values (PAID, PENDING, 1/0, NET30)")
    print(" 10. NULL values where there shouldn't be")

    return DB_PATH


def show_database_state():
    """Display current database state for debugging"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("\n" + "="*60)
    print("CURRENT DATABASE STATE")
    print("="*60)

    # List tables
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cur.fetchall()
    print(f"\nTables: {[t[0] for t in tables]}")

    for table in tables:
        table_name = table[0]
        print(f"\n--- {table_name} ---")
        cur.execute(f"SELECT * FROM {table_name} LIMIT 5")
        rows = cur.fetchall()
        cur.execute(f"PRAGMA table_info({table_name})")
        columns = [col[1] for col in cur.fetchall()]
        print(f"Columns: {columns}")
        for row in rows:
            print(f"  {row}")

    conn.close()


if __name__ == "__main__":
    create_messy_database()
    show_database_state()
