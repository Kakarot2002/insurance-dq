"""OPTIONAL - Session 6 (Kafka upgrade). Do NOT run before the basic
pipeline works end to end.

Consumes the Kafka topic written by kafka_producer.py and writes the same
micro-files into the Databricks volume, so NOTHING downstream changes -
Auto Loader, dbt models and the agent keep working untouched. This is the
nice part of the design: swapping the transport does not touch the lake.

    pip install kafka-python-ng
    python producer/kafka_to_volume.py
"""
import io
import json
import uuid
from pathlib import Path

from dotenv import load_dotenv
from kafka import KafkaConsumer

REPO = Path(__file__).resolve().parents[1]
VOLUME = "/Volumes/workspace/bronze/landing/events"

load_dotenv(REPO / ".env")

consumer = KafkaConsumer(
    "insurance-events",
    bootstrap_servers="localhost:9092",
    auto_offset_reset="latest",
    group_id="volume-writer",
    consumer_timeout_ms=10000,
)

from databricks.sdk import WorkspaceClient  # noqa: E402

w = WorkspaceClient()
try:
    w.files.create_directory(VOLUME)
except Exception:
    pass  # already exists

buffer = []
for msg in consumer:
    buffer.append(json.loads(msg.value))
    if len(buffer) >= 50:
        body = "\n".join(json.dumps(x) for x in buffer).encode()
        w.files.upload(f"{VOLUME}/{uuid.uuid4().hex}.json", io.BytesIO(body))
        print(f"  wrote {len(buffer)} events")
        buffer = []

if buffer:  # flush the remainder
    body = "\n".join(json.dumps(x) for x in buffer).encode()
    w.files.upload(f"{VOLUME}/{uuid.uuid4().hex}.json", io.BytesIO(body))
    print(f"  wrote {len(buffer)} events")
