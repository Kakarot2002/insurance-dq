"""OPTIONAL - Session 6 (Kafka upgrade). Do NOT run before the basic
pipeline works end to end (Sessions 1-5).

Same event logic as generate_events.py, but publishes to a local Redpanda
container instead of writing files directly. Redpanda is a much lighter
one-container Kafka than Apache Kafka itself - it fits a 16 GB laptop.

1. Start Docker Desktop, then start Redpanda once:

   docker run -d --name redpanda -p 9092:9092 redpandadata/redpanda:latest ^
     redpanda start --overprovisioned --smp 1 --memory 1G ^
     --kafka-addr PLAINTEXT://0.0.0.0:29092,PLAINTEXT_HOST://0.0.0.0:9092 ^
     --advertise-kafka-addr PLAINTEXT://redpanda:29092,PLAINTEXT_HOST://localhost:9092

   (in cmd use ^, in PowerShell use ` as line continuation)

2. Install the client and run the producer:

   pip install kafka-python-ng
   python producer/kafka_producer.py
"""
import json
import random
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from kafka import KafkaProducer

REPO = Path(__file__).resolve().parents[1]
TOPIC = "insurance-events"
EVENT_TYPES = ("claim_reported", "premium_paid", "policy_change")

policies = (
    pd.read_csv(REPO / "data" / "insurance_data.csv")["POLICY_NUMBER"]
    .dropna()
    .tolist()
)


def build_event() -> dict:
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


producer = KafkaProducer(
    bootstrap_servers="localhost:9092",
    value_serializer=lambda v: json.dumps(v).encode(),
)

print(f"Publishing to topic {TOPIC} - Ctrl+C to stop")
try:
    while True:
        for _ in range(50):
            producer.send(TOPIC, build_event())
        producer.flush()
        print("  published 50 events")
        time.sleep(10)
except KeyboardInterrupt:
    print("Stopped.")
