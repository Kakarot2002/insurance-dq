"""Session 1 smoke test - proves your .env credentials reach Databricks.

Run from the repo root with the venv active:

    python databricks/smoke_test.py

Paste the full output into the chat, pass or fail.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO = Path(__file__).resolve().parents[1]
load_dotenv(REPO / ".env")

REQUIRED = ("DATABRICKS_HOST", "DATABRICKS_HTTP_PATH", "DATABRICKS_TOKEN")
missing = [k for k in REQUIRED if not os.getenv(k)]
if missing:
    sys.exit(
        f"Missing {missing} in .env - copy .env.example to .env and fill it in."
    )

from databricks import sql  # noqa: E402

host = os.environ["DATABRICKS_HOST"].removeprefix("https://").removeprefix("http://")

try:
    with sql.connect(
        server_hostname=host,
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_catalog(), current_user()")
            catalog, user = cursor.fetchone()
            print(f"[1/3] connected as {user} (catalog: {catalog})")

            cursor.execute("SHOW SCHEMAS IN workspace")
            schemas = [r[0] for r in cursor.fetchall()]
            print(f"[2/3] schemas: {', '.join(sorted(schemas))}")
            need = {"bronze", "silver", "gold"}
            if not need.issubset(schemas):
                sys.exit(
                    f"      missing {need - set(schemas)} - "
                    "run databricks/setup.sql in the SQL editor first"
                )

            cursor.execute("DESCRIBE VOLUME workspace.bronze.landing")
            cursor.fetchall()
            print("[3/3] landing volume workspace.bronze.landing is reachable")
except Exception as err:  # noqa: BLE001
    sys.exit(
        f"Connection failed: {err}\n"
        "Check host (no trailing /), HTTP path and token in .env, and that "
        "the warehouse is running (SQL Warehouses > Start)."
    )

print()
print("SMOKE TEST PASSED - paste this output into the chat.")
