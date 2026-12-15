"""One-command pipeline orchestrator for Sales Performance Dashboard."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = [
    ROOT / "src" / "01_clean_data.py",
    ROOT / "src" / "02_load_sql.py",
    ROOT / "src" / "03_analysis_charts.py",
]


def main() -> None:
    for script in SCRIPTS:
        print(f"\n=== Running {script.relative_to(ROOT)} ===")
        subprocess.run([sys.executable, str(script)], check=True)
    print("\nAll ETL, SQL warehouse, reconciliation, and chart scripts completed successfully!")


if __name__ == "__main__":
    main()
