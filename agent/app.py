"""Streamlit DQ Rule Advisor (Session 5).

The LLM only PROPOSES; this app checks the names, dry-runs the SQL and
waits for the analyst to approve. Flow:

  1. Analyst types a rule in plain English.
  2. The model receives the rule plus dbt metadata - no data rows.
  3. It returns a fixed structure with a verdict: dbt built-in,
     dbt package, custom SQL, Python needed, not feasible, or a
     clarifying question.
  4. The app rejects unknown tables/columns.
  5. It counts the rows that would fail, then offers the dbt YAML or SQL
     for download and review.

Run from the agent folder:
    streamlit run app.py
"""
import json
import os
from pathlib import Path
from typing import Literal

import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Verdict(BaseModel):
    feasibility: Literal[
        "dbt_builtin",
        "dbt_package",
        "custom_sql",
        "python_needed",
        "not_feasible",
        "need_clarification",
    ]
    model: str
    columns: list[str]
    explanation: str
    question: str
    failing_rows_sql: str
    dbt_code: str


@st.cache_data
def load_metadata():
    folder = Path(__file__).parent / "metadata"
    manifest = json.loads((folder / "manifest.json").read_text())
    catalog = json.loads((folder / "catalog.json").read_text())
    out = {}
    for uid, node in manifest["nodes"].items():
        if node["resource_type"] == "model":
            cols = catalog["nodes"].get(uid, {}).get("columns", {})
            out[node["name"]] = {
                "table": node["relation_name"],
                "description": node["description"],
                "columns": {
                    c: {
                        "type": v["type"],
                        "description": node["columns"].get(c, {}).get("description", ""),
                    }
                    for c, v in cols.items()
                },
            }
    return out


SYSTEM = """You are a data quality advisor for an insurance warehouse on Databricks with dbt.
Use only the models and columns in METADATA. List in 'columns' only columns of 'model'.
Packages installed: dbt_utils, dbt_expectations.
failing_rows_sql is one SELECT returning the rows that break the rule, using the full table names.
If the data needed does not exist, answer not_feasible and say what is missing.
If the rule is ambiguous, answer need_clarification and ask one question.
For python_needed, put draft Python code in dbt_code.
Leave unused fields empty."""


def ask(history, meta):
    from google import genai

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    reply = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=f"METADATA:\n{json.dumps(meta)}\n\nCONVERSATION:\n{history}",
        config={
            "system_instruction": SYSTEM,
            "response_mime_type": "application/json",
            "response_schema": Verdict,
        },
    )
    return reply.parsed


def count_failures(query):
    from databricks import sql

    query = query.strip().rstrip(";")
    if not query.lower().startswith(("select", "with")) or ";" in query:
        raise ValueError("Only a single SELECT is allowed")
    host = os.environ["DATABRICKS_HOST"].removeprefix("https://").removeprefix("http://")
    with sql.connect(
        server_hostname=host,
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM (\n{query}\n) AS t")
            return cur.fetchone()[0]


st.title("Insurance DQ Rule Advisor")
meta = load_metadata()
chat = st.session_state.setdefault("chat", [])
for role, text in chat:
    st.chat_message(role).write(text)

if rule := st.chat_input("Describe the data quality rule"):
    chat.append(("user", rule))
    st.chat_message("user").write(rule)
    v = ask("\n".join(f"{r}: {t}" for r, t in chat), meta)
    answer = v.question if v.feasibility == "need_clarification" else v.explanation
    chat.append(("assistant", answer))
    with st.chat_message("assistant"):
        st.write(f"**{v.feasibility}**: {answer}")
        if v.feasibility == "python_needed" and v.dbt_code:
            st.code(v.dbt_code, language="python")
        if v.feasibility in ("dbt_builtin", "dbt_package", "custom_sql"):
            unknown = v.model not in meta or any(
                c not in meta[v.model]["columns"] for c in v.columns
            )
            if unknown:
                st.error("The suggestion uses a table or column that does not exist.")
            else:
                st.code(v.dbt_code)
                st.code(v.failing_rows_sql, language="sql")
                try:
                    st.metric("Rows failing today", count_failures(v.failing_rows_sql))
                    st.download_button(
                        "Download for review", v.dbt_code, "proposed_rule.txt"
                    )
                except Exception as err:  # noqa: BLE001
                    st.error(f"Dry run failed: {err}")
