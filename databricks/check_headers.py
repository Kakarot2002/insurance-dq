"""Print the real column names and sample rows for each Kaggle CSV.

Run this in Session 1 right after downloading the data, and paste the
output into the chat - we align the dbt staging models with it:

    python databricks/check_headers.py
"""
from pathlib import Path

import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 250)

DATA = Path(__file__).resolve().parents[1] / "data"
FILES = ["insurance_data.csv", "employee_data.csv", "vendor_data.csv"]

for name in FILES:
    path = DATA / name
    print("=" * 80)
    if not path.exists():
        print(f"{name}: NOT FOUND in data/ - download the Kaggle dataset first")
        continue
    df = pd.read_csv(path)
    print(f"{name}: {len(df)} rows x {len(df.columns)} columns")
    print("-" * 80)
    for c in df.columns:
        print(f"  {c:<32} {str(df[c].dtype)}")
    print("-" * 80)
    print(df.head(3).to_string(index=False))
    print()
