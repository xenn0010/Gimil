"""
FDA FAERS Data Ingestion Pipeline
Gimil-generated data pipeline for normalizing FDA adverse event data.
"""

import os
import zipfile
import requests
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional
import logging
from datetime import datetime
import sqlite3

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FAERS_Pipeline")

# ============================================================================
# Configuration
# ============================================================================

DATA_DIR = Path("./data")
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DB_PATH = DATA_DIR / "faers.db"

# FDA FAERS data URLs (quarterly releases)
# Note: In production, we'd scrape the FDA site to get all available quarters
FAERS_BASE_URL = "https://fis.fda.gov/content/Exports"
AVAILABLE_QUARTERS = [
    "faers_ascii_2024q1.zip",
    "faers_ascii_2024q2.zip", 
    "faers_ascii_2024q3.zip",
]

# Column name normalization (FDA changes these across years)
COLUMN_MAPPINGS = {
    # Drug table mappings
    "primaryid": "primary_id",
    "PRIMARYID": "primary_id",
    "caseid": "case_id",
    "CASEID": "case_id",
    "drug_seq": "drug_sequence",
    "DRUG_SEQ": "drug_sequence",
    "drugname": "drug_name",
    "DRUGNAME": "drug_name",
    "prod_ai": "active_ingredient",
    "PROD_AI": "active_ingredient",
    "route": "administration_route",
    "ROUTE": "administration_route",
    "dose_vbm": "dose",
    "DOSE_VBM": "dose",
    
    # Reaction table mappings
    "pt": "reaction_term",
    "PT": "reaction_term",
    "drug_rec_act": "drug_reaction_action",
    "DRUG_REC_ACT": "drug_reaction_action",
    
    # Demographics table mappings
    "event_dt": "event_date",
    "EVENT_DT": "event_date",
    "age": "patient_age",
    "AGE": "patient_age",
    "age_cod": "age_unit",
    "AGE_COD": "age_unit",
    "sex": "patient_sex",
    "SEX": "patient_sex",
    "wt": "patient_weight",
    "WT": "patient_weight",
    "wt_cod": "weight_unit",
    "WT_COD": "weight_unit",
    "occr_country": "country",
    "OCCR_COUNTRY": "country",
    "rept_dt": "report_date",
    "REPT_DT": "report_date",
    "occp_cod": "reporter_occupation",
    "OCCP_COD": "reporter_occupation",
}


# ============================================================================
# Pipeline Steps
# ============================================================================

def download_quarter(quarter_file: str) -> Path:
    """Download a quarterly FAERS data file."""
    url = f"{FAERS_BASE_URL}/{quarter_file}"
    local_path = RAW_DIR / quarter_file
    
    if local_path.exists():
        logger.info(f"Already downloaded: {quarter_file}")
        return local_path
    
    logger.info(f"Downloading: {url}")
    response = requests.get(url, stream=True)
    response.raise_for_status()
    
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with open(local_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    
    logger.info(f"Downloaded: {local_path}")
    return local_path


def extract_quarter(zip_path: Path) -> Path:
    """Extract a quarterly zip file."""
    extract_dir = PROCESSED_DIR / zip_path.stem
    
    if extract_dir.exists():
        logger.info(f"Already extracted: {zip_path.stem}")
        return extract_dir
    
    logger.info(f"Extracting: {zip_path}")
    extract_dir.mkdir(parents=True, exist_ok=True)
    
    with zipfile.ZipFile(zip_path, 'r') as zf:
        zf.extractall(extract_dir)
    
    logger.info(f"Extracted to: {extract_dir}")
    return extract_dir


def find_data_files(quarter_dir: Path) -> Dict[str, Path]:
    """Find the relevant data files in extracted directory."""
    files = {}
    
    # Look for key files (they're in nested folders sometimes)
    for pattern, key in [
        ("**/DRUG*.txt", "drugs"),
        ("**/drug*.txt", "drugs"),
        ("**/REAC*.txt", "reactions"),
        ("**/reac*.txt", "reactions"),
        ("**/DEMO*.txt", "demographics"),
        ("**/demo*.txt", "demographics"),
        ("**/INDI*.txt", "indications"),
        ("**/indi*.txt", "indications"),
        ("**/OUTC*.txt", "outcomes"),
        ("**/outc*.txt", "outcomes"),
    ]:
        matches = list(quarter_dir.glob(pattern))
        if matches and key not in files:
            files[key] = matches[0]
    
    return files


def normalize_dataframe(df: pd.DataFrame, file_type: str) -> pd.DataFrame:
    """Normalize column names and data types."""
    # Rename columns using our mapping
    df.columns = [COLUMN_MAPPINGS.get(col, col.lower().replace(" ", "_")) for col in df.columns]
    
    # Type conversions
    for col in df.columns:
        if col.endswith("_date") or col.endswith("_dt"):
            df[col] = pd.to_datetime(df[col], format="%Y%m%d", errors="coerce")
        elif col.endswith("_id") or col.endswith("_sequence"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
    
    # Clean string columns
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].str.strip() if hasattr(df[col], 'str') else df[col]
    
    return df


def load_quarter_to_db(quarter_dir: Path, conn: sqlite3.Connection):
    """Load a quarter's data into SQLite."""
    files = find_data_files(quarter_dir)
    
    for file_type, file_path in files.items():
        logger.info(f"Processing {file_type}: {file_path}")
        
        try:
            # Read with $ delimiter (FAERS uses this)
            df = pd.read_csv(file_path, sep='$', encoding='latin-1', low_memory=False)
            df = normalize_dataframe(df, file_type)
            
            # Append to database
            df.to_sql(file_type, conn, if_exists='append', index=False)
            logger.info(f"Loaded {len(df)} rows to {file_type} table")
            
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")


def create_indexes(conn: sqlite3.Connection):
    """Create indexes for fast querying."""
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_drugs_name ON drugs(drug_name)",
        "CREATE INDEX IF NOT EXISTS idx_drugs_primary_id ON drugs(primary_id)",
        "CREATE INDEX IF NOT EXISTS idx_reactions_primary_id ON reactions(primary_id)",
        "CREATE INDEX IF NOT EXISTS idx_reactions_term ON reactions(reaction_term)",
        "CREATE INDEX IF NOT EXISTS idx_demographics_primary_id ON demographics(primary_id)",
    ]
    
    for idx in indexes:
        try:
            conn.execute(idx)
            logger.info(f"Created index: {idx[:50]}...")
        except Exception as e:
            logger.warning(f"Index creation warning: {e}")
    
    conn.commit()


def create_summary_views(conn: sqlite3.Connection):
    """Create materialized views for common queries."""
    
    # Drug-event summary view
    conn.execute("""
        CREATE VIEW IF NOT EXISTS drug_event_summary AS
        SELECT 
            d.drug_name,
            r.reaction_term,
            COUNT(*) as report_count,
            COUNT(DISTINCT d.primary_id) as unique_cases
        FROM drugs d
        JOIN reactions r ON d.primary_id = r.primary_id
        GROUP BY d.drug_name, r.reaction_term
    """)
    
    # Drug statistics view
    conn.execute("""
        CREATE VIEW IF NOT EXISTS drug_stats AS
        SELECT 
            drug_name,
            COUNT(DISTINCT primary_id) as total_cases,
            COUNT(DISTINCT reaction_term) as unique_reactions
        FROM drugs d
        LEFT JOIN reactions r USING(primary_id)
        GROUP BY drug_name
        ORDER BY total_cases DESC
    """)
    
    conn.commit()
    logger.info("Created summary views")


# ============================================================================
# Main Pipeline
# ============================================================================

def run_pipeline(quarters: Optional[List[str]] = None):
    """Run the full data ingestion pipeline."""
    quarters = quarters or AVAILABLE_QUARTERS
    
    logger.info("=" * 60)
    logger.info("FAERS DATA PIPELINE - Starting")
    logger.info("=" * 60)
    
    # Initialize directories
    DATA_DIR.mkdir(exist_ok=True)
    
    # Initialize database
    conn = sqlite3.connect(DB_PATH)
    
    for quarter_file in quarters:
        logger.info(f"\n--- Processing: {quarter_file} ---")
        
        try:
            # Download
            zip_path = download_quarter(quarter_file)
            
            # Extract
            quarter_dir = extract_quarter(zip_path)
            
            # Load to DB
            load_quarter_to_db(quarter_dir, conn)
            
        except Exception as e:
            logger.error(f"Failed to process {quarter_file}: {e}")
            continue
    
    # Post-processing
    logger.info("\n--- Creating indexes and views ---")
    create_indexes(conn)
    create_summary_views(conn)
    
    # Summary
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    logger.info(f"\nPipeline complete! Tables created: {[t[0] for t in tables]}")
    
    for table in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table[0]}").fetchone()[0]
        logger.info(f"  - {table[0]}: {count:,} rows")
    
    conn.close()
    return DB_PATH


if __name__ == "__main__":
    run_pipeline()
