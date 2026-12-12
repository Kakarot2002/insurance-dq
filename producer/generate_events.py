"""Streaming event generator (Session 3).

Reads policy numbers from data/insurance_data.csv, builds JSON events and
drops them as small files into /Volumes/workspace/bronze/landing/events,
where Auto Loader picks them up.

About 5% of events are broken ON PURPOSE (null or unknown policy number,
negative amount, bad event type) and every file carries one duplicate -
that is what the dbt DQ rules will catch later. If your CSV uses a
different column name than POLICY_NUMBER, change it in main() only.

Run from the repo root with the venv active:

    python producer/generate_events.py                    # 30 files x 50 events
    python producer/generate_events.py --files 3 --batch 10   # quick test
"""
import argparse
import io
import json
import random
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

REPO = Path(__file__).resolve().parents[1]
VOLUME = "/Volumes/workspace/bronze/landing/events"
EVENT_TYPES = ("claim_reported", "premium_paid", "policy_change")


def build_event(policies: list) -> dict:
    e = {
        "event_id": str(uuid.uuid4()),
        "event_type": random.choice(EVENT_TYPES),
        "policy_number": random.choice(policies),
        "amount": round(random.uniform(100, 20000), 2),
        "event_ts": datetime.now(timezone.utc).isoformat(),
    }
    if random.random() < 0.05:  # deliberate bad records for the DQ demos
        field, bad = random.choice(
            [
                ("policy_number", None),
                ("policy_number", "FAKE001"),
                ("amount", -500.0),
                ("event_type", "unknwon"),
            ]
        )
        e[field] = bad
    return e


def main(files: int, batch: int, sleep: int) -> None:
    load_dotenv(REPO / ".env")
    csv = REPO / "data" / "insurance_data.csv"
    if not csv.exists():
        raise SystemExit(
            "data/insurance_data.csv not found - Kaggle download first "
            "(SETUP_SESSION_1.md, step 4)."
        )

    policies = pd.read_csv(csv)["POLICY_NUMBER"].dropna().tolist()
    from databricks.sdk import WorkspaceClient  # needs DATABRICKS_HOST/TOKEN

    w = WorkspaceClient()
    try:
        w.files.create_directory(VOLUME)
    except Exception:
        pass  # already exists

    print(f"Writing {files} files x {batch} events into {VOLUME}")
    for _ in range(files):
        rows = [build_event(policies) for _ in range(batch)]
        rows.append(rows[0])  # one duplicate per file, on purpose
        body = "\n".join(json.dumps(r) for r in rows).encode()
        w.files.upload(f"{VOLUME}/{uuid.uuid4().hex}.json", io.BytesIO(body))
        print(f"  wrote {batch + 1} events")
        time.sleep(sleep)
    print("Done. Run the Auto Loader notebook next (databricks/autoload_events.py).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", type=int, default=30)
    ap.add_argument("--batch", type=int, default=50)
    ap.add_argument("--sleep", type=int, default=10)
    main(**vars(ap.parse_args()))
