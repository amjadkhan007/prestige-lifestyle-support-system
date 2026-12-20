from pathlib import Path


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Main project directories
DATA_DIR = PROJECT_ROOT / "data"
AI_ANALYSIS_DIR = PROJECT_ROOT / "ai_analysis"
REPORTS_DIR = PROJECT_ROOT / "reports"
LOGS_DIR = PROJECT_ROOT / "logs"

# Input dataset
COMPLAINTS_FILE = DATA_DIR / "customer_complaints.csv"