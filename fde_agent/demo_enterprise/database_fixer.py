"""
Database Fixer Tool
Analyzes a messy database, identifies problems, and creates a clean normalized schema.
"""

import sqlite3
import os
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

MESSY_DB = os.path.join(os.path.dirname(__file__), "enterprise_messy.db")
CLEAN_DB = os.path.join(os.path.dirname(__file__), "enterprise_clean.db")


@dataclass
class DatabaseProblem:
    table: str
    column: Optional[str]
    problem_type: str
    description: str
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL


def analyze_database(db_path: str) -> List[DatabaseProblem]:
    """Analyze a database and identify problems"""
    problems = []
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Get all tables
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cur.fetchall()]

    print(f"\nAnalyzing {len(tables)} tables...")

    for table in tables:
        # Check table naming conventions
        if not table.islower() and '_' not in table:
            if table[0].isupper():
                problems.append(DatabaseProblem(
                    table=table, column=None,
                    problem_type="NAMING_CONVENTION",
                    description=f"Table '{table}' uses inconsistent naming (should be snake_case)",
                    severity="LOW"
                ))

        # Get columns
        cur.execute(f"PRAGMA table_info({table})")
        columns = cur.fetchall()

        for col in columns:
            col_name = col[1]
            col_type = col[2]

            # Check for abbreviated column names
            if len(col_name) < 4 and col_name not in ['id', 'ID', 'qty', 'dt']:
                problems.append(DatabaseProblem(
                    table=table, column=col_name,
                    problem_type="ABBREVIATED_NAME",
                    description=f"Column '{col_name}' is abbreviated and unclear",
                    severity="LOW"
                ))

            # Check for text fields that should be numeric
            if col_type.upper() in ['TEXT', 'VARCHAR']:
                cur.execute(f"SELECT DISTINCT [{col_name}] FROM {table} LIMIT 10")
                values = [v[0] for v in cur.fetchall() if v[0]]

                # Check if values look like money
                money_values = [v for v in values if v and re.match(r'^\$?[\d,]+\.?\d*$', str(v))]
                if len(money_values) > len(values) * 0.5:
                    problems.append(DatabaseProblem(
                        table=table, column=col_name,
                        problem_type="WRONG_TYPE",
                        description=f"Column '{col_name}' stores money as TEXT, should be DECIMAL",
                        severity="HIGH"
                    ))

                # Check for inconsistent date formats
                date_values = [v for v in values if v and re.search(r'\d{1,4}[/\-]\d{1,2}', str(v))]
                if date_values:
                    formats_found = set()
                    for dv in date_values:
                        if re.match(r'\d{4}-\d{2}-\d{2}', str(dv)):
                            formats_found.add('ISO')
                        elif re.match(r'\d{2}/\d{2}/\d{2}', str(dv)):
                            formats_found.add('US_SHORT')
                        elif re.match(r'[A-Za-z]+\s+\d', str(dv)):
                            formats_found.add('NATURAL')
                    if len(formats_found) > 1:
                        problems.append(DatabaseProblem(
                            table=table, column=col_name,
                            problem_type="INCONSISTENT_DATE",
                            description=f"Column '{col_name}' has multiple date formats: {formats_found}",
                            severity="MEDIUM"
                        ))

        # Check for potential duplicate records
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        total_rows = cur.fetchone()[0]

        # Find text columns for duplicate check
        text_cols = [c[1] for c in columns if c[2].upper() in ['TEXT', 'VARCHAR']][:2]
        if text_cols:
            check_col = text_cols[0]
            cur.execute(f"""
                SELECT [{check_col}], COUNT(*) as cnt
                FROM {table}
                WHERE [{check_col}] IS NOT NULL
                GROUP BY LOWER([{check_col}])
                HAVING cnt > 1
            """)
            duplicates = cur.fetchall()
            if duplicates:
                problems.append(DatabaseProblem(
                    table=table, column=check_col,
                    problem_type="DUPLICATES",
                    description=f"Potential duplicate records: {[d[0] for d in duplicates[:3]]}",
                    severity="HIGH"
                ))

    # Check for missing foreign keys
    if 'lineItems' in tables and 'Invoices_2024' in tables:
        cur.execute("SELECT DISTINCT inv_ref FROM lineItems")
        line_refs = set(r[0] for r in cur.fetchall())
        cur.execute("SELECT invNum FROM Invoices_2024")
        inv_nums = set(r[0] for r in cur.fetchall() if r[0])

        orphans = line_refs - inv_nums
        if orphans:
            problems.append(DatabaseProblem(
                table="lineItems", column="inv_ref",
                problem_type="ORPHAN_RECORDS",
                description=f"Line items reference non-existent invoices: {orphans}",
                severity="CRITICAL"
            ))

    conn.close()
    return problems


def create_clean_schema(clean_db_path: str):
    """Create a properly normalized database schema"""

    if os.path.exists(clean_db_path):
        os.remove(clean_db_path)

    conn = sqlite3.connect(clean_db_path)
    cur = conn.cursor()

    # Enable foreign keys
    cur.execute("PRAGMA foreign_keys = ON")

    # Vendors table - normalized
    cur.execute("""
        CREATE TABLE vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            address TEXT,
            phone TEXT,
            email TEXT,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Invoices table - properly typed
    cur.execute("""
        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT NOT NULL UNIQUE,
            vendor_id INTEGER NOT NULL,
            invoice_date DATE NOT NULL,
            subtotal DECIMAL(10,2) DEFAULT 0,
            tax DECIMAL(10,2) DEFAULT 0,
            total DECIMAL(10,2) NOT NULL,
            status TEXT CHECK(status IN ('PAID', 'PENDING', 'OVERDUE', 'CANCELLED')) DEFAULT 'PENDING',
            due_date DATE,
            notes TEXT,
            source_file TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (vendor_id) REFERENCES vendors(id)
        )
    """)

    # Line items table - with proper FK
    cur.execute("""
        CREATE TABLE invoice_line_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            quantity INTEGER DEFAULT 1,
            unit_price DECIMAL(10,2) NOT NULL,
            total DECIMAL(10,2) NOT NULL,
            FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
        )
    """)

    # Create indexes
    cur.execute("CREATE INDEX idx_invoices_vendor ON invoices(vendor_id)")
    cur.execute("CREATE INDEX idx_invoices_date ON invoices(invoice_date)")
    cur.execute("CREATE INDEX idx_invoices_status ON invoices(status)")
    cur.execute("CREATE INDEX idx_line_items_invoice ON invoice_line_items(invoice_id)")

    conn.commit()
    conn.close()

    print(f"Created clean schema: {clean_db_path}")


def migrate_data(messy_db: str, clean_db: str):
    """Migrate and clean data from messy to clean database"""

    messy_conn = sqlite3.connect(messy_db)
    clean_conn = sqlite3.connect(clean_db)

    messy_cur = messy_conn.cursor()
    clean_cur = clean_conn.cursor()

    print("\nMigrating data...")

    # 1. Migrate and deduplicate vendors
    messy_cur.execute("SELECT Name, addr, phone, email, active FROM tblVendors")
    vendors = messy_cur.fetchall()

    seen_vendors = {}  # normalized_name -> id
    for name, addr, phone, email, active in vendors:
        if not name:
            continue

        # Normalize vendor name for deduplication
        normalized = name.lower().strip()
        normalized = re.sub(r'\s+', ' ', normalized)
        normalized = re.sub(r'(co\.?|llc|inc\.?|corp\.?)$', '', normalized).strip()

        if normalized not in seen_vendors:
            is_active = 1 if active in ('Y', 'y', '1', 1, True) else 0
            clean_cur.execute("""
                INSERT INTO vendors (name, address, phone, email, is_active)
                VALUES (?, ?, ?, ?, ?)
            """, (name, addr, phone, email, is_active))
            seen_vendors[normalized] = clean_cur.lastrowid
            print(f"  Added vendor: {name}")

    # 2. Migrate invoices (current year)
    messy_cur.execute("""
        SELECT invNum, vendorName, invDate, totalAmt, stat, notes
        FROM Invoices_2024
        WHERE invNum IS NOT NULL
    """)

    seen_invoices = set()
    for inv_num, vendor_name, inv_date, total_amt, stat, notes in messy_cur.fetchall():
        # Skip duplicates
        if inv_num in seen_invoices:
            print(f"  Skipping duplicate: {inv_num}")
            continue
        seen_invoices.add(inv_num)

        # Find vendor
        vendor_id = None
        if vendor_name:
            normalized_vendor = vendor_name.lower().strip()
            normalized_vendor = re.sub(r'\s+', ' ', normalized_vendor)
            normalized_vendor = re.sub(r'(co\.?|llc|inc\.?|corp\.?)$', '', normalized_vendor).strip()

            for norm_name, vid in seen_vendors.items():
                if normalized_vendor.startswith(norm_name) or norm_name.startswith(normalized_vendor):
                    vendor_id = vid
                    break

            if not vendor_id:
                # Create new vendor
                clean_cur.execute("INSERT INTO vendors (name) VALUES (?)", (vendor_name,))
                vendor_id = clean_cur.lastrowid
                seen_vendors[normalized_vendor] = vendor_id

        # Parse date
        parsed_date = parse_date(inv_date)

        # Parse amount
        total = parse_money(total_amt)

        # Normalize status
        status = normalize_status(stat)

        clean_cur.execute("""
            INSERT INTO invoices (invoice_number, vendor_id, invoice_date, total, status, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (inv_num, vendor_id, parsed_date, total, status, notes))
        invoice_id = clean_cur.lastrowid
        print(f"  Migrated invoice: {inv_num} (${total:.2f})")

        # Migrate line items for this invoice
        messy_cur.execute("""
            SELECT descr, qty, price, subtot
            FROM lineItems
            WHERE inv_ref = ?
        """, (inv_num,))

        for descr, qty, price, subtot in messy_cur.fetchall():
            unit_price = parse_money(price)
            line_total = parse_money(subtot) or (unit_price * (qty or 1))

            clean_cur.execute("""
                INSERT INTO invoice_line_items (invoice_id, description, quantity, unit_price, total)
                VALUES (?, ?, ?, ?, ?)
            """, (invoice_id, descr, qty or 1, unit_price, line_total))

    # 3. Migrate old invoices
    messy_cur.execute("SELECT invoice_number, vendor, dt, amount, paid FROM old_inv")
    for inv_num, vendor, dt, amount, paid in messy_cur.fetchall():
        if inv_num in seen_invoices:
            continue
        seen_invoices.add(inv_num)

        # Find or create vendor
        vendor_id = None
        if vendor:
            normalized_vendor = vendor.lower().strip()
            for norm_name, vid in seen_vendors.items():
                if normalized_vendor.startswith(norm_name) or norm_name.startswith(normalized_vendor):
                    vendor_id = vid
                    break

            if not vendor_id:
                clean_cur.execute("INSERT INTO vendors (name) VALUES (?)", (vendor,))
                vendor_id = clean_cur.lastrowid
                seen_vendors[normalized_vendor] = vendor_id

        parsed_date = parse_date(dt)
        status = "PAID" if paid == 1 else "PENDING"

        clean_cur.execute("""
            INSERT INTO invoices (invoice_number, vendor_id, invoice_date, total, status)
            VALUES (?, ?, ?, ?, ?)
        """, (inv_num, vendor_id, parsed_date, amount or 0, status))
        print(f"  Migrated legacy invoice: {inv_num}")

    clean_conn.commit()
    messy_conn.close()
    clean_conn.close()

    print("\nMigration complete!")


def parse_date(date_str: str) -> str:
    """Parse various date formats to ISO format"""
    if not date_str:
        return datetime.now().strftime('%Y-%m-%d')

    date_str = str(date_str).strip()

    # ISO format
    if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return date_str

    # US format MM/DD/YY or MM/DD/YYYY
    match = re.match(r'^(\d{1,2})/(\d{1,2})/(\d{2,4})$', date_str)
    if match:
        m, d, y = match.groups()
        y = f"20{y}" if len(y) == 2 else y
        return f"{y}-{int(m):02d}-{int(d):02d}"

    # Natural format: Jan 15, 2024 or January 15th, 2024
    months = {
        'jan': '01', 'feb': '02', 'mar': '03', 'apr': '04',
        'may': '05', 'jun': '06', 'jul': '07', 'aug': '08',
        'sep': '09', 'oct': '10', 'nov': '11', 'dec': '12'
    }

    match = re.match(r'([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})', date_str)
    if match:
        month_name, day, year = match.groups()
        month_num = months.get(month_name[:3].lower(), '01')
        return f"{year}-{month_num}-{int(day):02d}"

    return datetime.now().strftime('%Y-%m-%d')


def parse_money(value) -> float:
    """Parse money string to float"""
    if not value:
        return 0.0
    cleaned = re.sub(r'[$,]', '', str(value))
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def normalize_status(status: str) -> str:
    """Normalize invoice status"""
    if not status:
        return "PENDING"

    status_upper = status.upper()

    if "PAID" in status_upper or "CASH" in status_upper:
        return "PAID"
    elif "CANCEL" in status_upper:
        return "CANCELLED"
    elif "OVERDUE" in status_upper:
        return "OVERDUE"
    else:
        return "PENDING"


def show_clean_database(db_path: str):
    """Display the clean database state"""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    print("\n" + "="*60)
    print("CLEAN DATABASE STATE")
    print("="*60)

    # Vendors
    cur.execute("SELECT id, name, is_active FROM vendors")
    print("\nVENDORS:")
    for row in cur.fetchall():
        print(f"  {row[0]}: {row[1]} (active: {row[2]})")

    # Invoices
    cur.execute("""
        SELECT i.id, i.invoice_number, v.name, i.invoice_date, i.total, i.status
        FROM invoices i
        JOIN vendors v ON i.vendor_id = v.id
        ORDER BY i.invoice_date DESC
    """)
    print("\nINVOICES:")
    for row in cur.fetchall():
        print(f"  {row[1]}: {row[2]} - ${row[4]:.2f} ({row[5]}) on {row[3]}")

    # Line items sample
    cur.execute("""
        SELECT li.description, li.quantity, li.unit_price, li.total
        FROM invoice_line_items li
        LIMIT 5
    """)
    print("\nSAMPLE LINE ITEMS:")
    for row in cur.fetchall():
        print(f"  {row[0]} x{row[1]} @ ${row[2]:.2f} = ${row[3]:.2f}")

    # Statistics
    cur.execute("SELECT COUNT(*) FROM vendors")
    vendor_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM invoices")
    invoice_count = cur.fetchone()[0]
    cur.execute("SELECT SUM(total) FROM invoices")
    total_value = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM invoices WHERE status = 'PENDING'")
    pending_count = cur.fetchone()[0]

    print(f"\nSTATISTICS:")
    print(f"  Unique Vendors: {vendor_count}")
    print(f"  Total Invoices: {invoice_count}")
    print(f"  Total Value: ${total_value:,.2f}")
    print(f"  Pending Invoices: {pending_count}")

    conn.close()


def fix_database():
    """Main function to analyze, create schema, and migrate"""

    print("="*60)
    print("DATABASE FIXER")
    print("="*60)

    # Step 1: Analyze problems
    print("\n[Step 1] Analyzing messy database...")
    problems = analyze_database(MESSY_DB)

    print(f"\nFound {len(problems)} problems:")
    for p in problems:
        print(f"  [{p.severity}] {p.table}.{p.column or '*'}: {p.problem_type}")
        print(f"          {p.description}")

    # Step 2: Create clean schema
    print("\n[Step 2] Creating clean normalized schema...")
    create_clean_schema(CLEAN_DB)

    # Step 3: Migrate data
    print("\n[Step 3] Migrating and cleaning data...")
    migrate_data(MESSY_DB, CLEAN_DB)

    # Step 4: Show results
    show_clean_database(CLEAN_DB)

    return {
        "problems_found": len(problems),
        "clean_db_path": CLEAN_DB,
        "problems": [{"table": p.table, "type": p.problem_type, "severity": p.severity} for p in problems]
    }


if __name__ == "__main__":
    fix_database()
