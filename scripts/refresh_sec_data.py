"""Optional data refresh: SEC EDGAR -> derived CSVs in data/.

Not needed to run the notebook. Run this only to regenerate the derived
history/reconciliation tables from fresh SEC data:

    SEC_CONTACT_EMAIL=you@example.com python scripts/refresh_sec_data.py

SEC fair-access rules ask automated clients to identify themselves with a
contact email; supply your own via the environment variable. If you already
have a downloaded Company Facts JSON, drop it at
data/costco_companyfacts_full.json and run `python -m src.costco_data`
instead -- no network or email required.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.costco_data import refresh_sec_facts, write_derived_csvs

if __name__ == "__main__":
    facts = refresh_sec_facts()
    for path in write_derived_csvs(facts):
        print("Wrote", path)
