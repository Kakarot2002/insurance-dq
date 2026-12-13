"""Insurance DQ Rule Advisor & Deployer.

Run from the project root:  streamlit run agent/app.py
"""
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Literal

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel

AGENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = AGENT_DIR.parent
DBT_DIR = ROOT_DIR / "dbt_insurance"
RULES_DIR = DBT_DIR / "tests" / "dq_rules"
LOG_FILE = AGENT_DIR / "agent.log"
DBT_RULES = ("dbt_builtin", "dbt_package", "custom_sql")

load_dotenv(ROOT_DIR / ".env")

log = logging.getLogger("dq_agent")
if not log.handlers:  # Streamlit reruns the script, so add handlers only once
    log.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    for handler in (logging.StreamHandler(), logging.FileHandler(LOG_FILE, encoding="utf-8")):
        handler.setFormatter(formatter)
        log.addHandler(handler)


class Verdict(BaseModel):
    feasibility: Literal[
        "dbt_builtin", "dbt_package", "custom_sql", "python_needed",
        "not_feasible", "need_clarification", "data_query"
    ]
    model: str
    columns: list[str]
    explanation: str
    question: str
    failing_rows_sql: str
    dbt_code: str


SYSTEM = """You are a data quality advisor AND data explorer for an insurance warehouse on Databricks with dbt.
Use only the models and columns in METADATA. List in 'columns' only columns of 'model'.
Packages installed: dbt_utils, dbt_expectations.
failing_rows_sql is one SELECT returning the rows that BREAK the rule. Write table names exactly as given
in METADATA 'table'. No semicolon, no LIMIT, no Jinja.
If the data needed does not exist, answer not_feasible and say what is missing.
If the rule is ambiguous, answer need_clarification and ask one question.
For python_needed, put draft Python code in dbt_code.
If the user asks to SEE data, set feasibility to 'data_query' and put a SELECT query in 'failing_rows_sql'.
Never use SHOW TABLES, DESCRIBE or any non-SELECT statement. To list tables use:
SELECT table_schema, table_name FROM workspace.information_schema.tables
WHERE table_schema IN ('gold', 'silver') ORDER BY table_schema, table_name
Leave unused fields empty."""


# ---------- metadata and AI ----------
@st.cache_data
def load_metadata(modified):  # 'modified' refreshes the cache after dbt docs generate
    folder = AGENT_DIR / "metadata"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    catalog = json.loads((folder / "catalog.json").read_text(encoding="utf-8"))
    models = {}
    for uid, node in manifest["nodes"].items():
        if node["resource_type"] != "model" or not node.get("relation_name"):
            continue
        columns = catalog["nodes"].get(uid, {}).get("columns", {})
        described = {name.lower(): col for name, col in node["columns"].items()}
        models[node["name"]] = {
            "table": node["relation_name"],
            "description": node["description"],
            "columns": {
                name.lower(): {"type": col["type"],
                               "description": described.get(name.lower(), {}).get("description", "")}
                for name, col in columns.items()
            },
        }
    return models


def ask(history, meta):
    from google import genai
    client = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY"))
    reply = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=f"METADATA:\n{json.dumps(meta)}\n\nCONVERSATION:\n{history}",
        config={"system_instruction": SYSTEM,
                "response_mime_type": "application/json",
                "response_schema": Verdict},
    )
    if reply.parsed is None:
        raise RuntimeError("Gemini did not return a usable answer. Try rewording.")
    return reply.parsed


# ---------- Databricks ----------
def clean_host():
    host = os.environ.get("DATABRICKS_HOST", "")
    return host.removeprefix("https://").removeprefix("http://").rstrip("/")


def check_select(query):
    query = query.strip().rstrip(";").strip()
    if not query.lower().startswith(("select", "with")) or ";" in query:
        raise ValueError("Only a single SELECT is allowed")
    return query


def run_sql(query):
    from databricks import sql
    with sql.connect(server_hostname=clean_host(),
                     http_path=os.environ["DATABRICKS_HTTP_PATH"],
                     access_token=os.environ["DATABRICKS_TOKEN"]) as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            columns = [d[0] for d in cur.description]
            return pd.DataFrame(cur.fetchall(), columns=columns)


def count_failures(query):
    return int(run_sql(f"SELECT COUNT(*) AS n FROM (\n{check_select(query)}\n) AS t").iloc[0, 0])


# ---------- dbt ----------
def to_dbt_sql(query, meta):
    """Swap full table names for {{ ref() }} so dbt knows which model the rule tests."""
    query = check_select(query)
    if any(mark in query for mark in ("{{", "{%", "{#")):
        raise ValueError("The SQL must not contain Jinja")
    for name, model in meta.items():
        parts = [part.strip('`"') for part in model["table"].split(".")]
        pattern = r"\.".join(rf'[`"]?{re.escape(part)}[`"]?' for part in parts)
        query = re.sub(rf"(?<![\w.]){pattern}(?!\w)", f"{{{{ ref('{name}') }}}}", query, flags=re.IGNORECASE)
    if "{{ ref(" not in query:
        raise ValueError("The SQL does not use any dbt model from the metadata")
    return query


def rule_name(model, rule_text, test_sql):
    slug = re.sub(r"[^a-z0-9]+", "_", rule_text.lower()).strip("_")[:40]
    return f"dq_{model}_{slug}_{hashlib.sha1(test_sql.encode()).hexdigest()[:6]}"


def test_file_text(rule_text, severity, test_sql):
    note = " ".join(rule_text.split()).replace("{", "(").replace("}", ")")
    return f"-- Rule: {note}\n{{{{ config(severity='{severity}', store_failures=true) }}}}\n\n{test_sql}\n"


def dbt_executable():
    local = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    found = str(local) if local.exists() else shutil.which("dbt")
    if not found:
        raise FileNotFoundError("dbt not found. Activate your .venv, then start Streamlit again.")
    return found


def run_dbt_test(name, show):
    """Run one dbt test, streaming its output. Returns (result or None, full output)."""
    results_file = DBT_DIR / "target" / "run_results.json"
    results_file.unlink(missing_ok=True)  # never read the result of an older run
    env = dict(os.environ, PYTHONUTF8="1", DATABRICKS_HOST=clean_host())
    command = [dbt_executable(), "test", "--select", name]
    log.info("Running %s in %s", " ".join(command), DBT_DIR)
    lines = []
    with subprocess.Popen(command, cwd=DBT_DIR, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace") as process:
        for line in process.stdout:
            log.info(line.rstrip())
            lines.append(line)
            show("".join(lines[-30:]))
    log.info("dbt exit code %s", process.returncode)
    if results_file.exists():
        for result in json.loads(results_file.read_text(encoding="utf-8"))["results"]:
            if result["unique_id"].split(".")[-1] == name:
                return result, "".join(lines)
    return None, "".join(lines)


def deploy(name, content):
    """Write the test file and run it. Remove the file again if dbt cannot run it."""
    path = RULES_DIR / f"{name}.sql"
    with st.status("Deploying rule...", expanded=True) as status:
        live = st.empty()
        try:
            RULES_DIR.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            status.write(f"Wrote `{path}`")
            log.info("Wrote %s", path)
            status.write("Running `dbt test`...")
            result, output = run_dbt_test(name, lambda text: live.code(text, language="text"))
        except Exception as err:
            log.exception("Deploy failed")
            result, output = None, str(err)

        state = result["status"] if result else "error"
        if state == "pass":
            level, message = "success", "Deployed. All rows pass."
        elif state in ("warn", "fail"):
            level, message = "warning", f"Deployed. {result.get('failures')} rows break the rule."
        else:
            path.unlink(missing_ok=True)  # a broken file would break every later dbt build
            level, message = "error", "dbt could not run the rule, so the file was removed. See the output."
        status.update(label=message, state="error" if level == "error" else "complete")
    log.info("Deploy result: %s", message)
    return level, message, output


# ---------- UI ----------
st.title("Insurance DQ Rule Advisor & Deployer")

manifest_file = AGENT_DIR / "metadata" / "manifest.json"
if not manifest_file.exists():
    st.error("No metadata found. Run `dbt docs generate` and copy manifest.json and catalog.json to agent/metadata.")
    st.stop()
meta = load_metadata(manifest_file.stat().st_mtime)

chat = st.session_state.setdefault("chat", [])
for role, text in chat:
    st.chat_message(role).write(text)

# Part 1: handle a new request and SAVE the outcome in session_state
if rule := st.chat_input("Describe the DQ rule (e.g., 'Claim amounts must be less than 5000')"):
    st.session_state.pop("result", None)
    chat.append(("user", rule))
    st.chat_message("user").write(rule)

    with st.status("Working on it...", expanded=True) as status:
        try:
            status.write("Asking Gemini...")
            v = ask("\n".join(f"{r}: {t}" for r, t in chat), meta)
            log.info("Request: %s | verdict: %s | model: %s", rule, v.feasibility, v.model)
        except Exception as err:
            log.exception("Gemini call failed")
            st.error(f"Failed to contact Gemini: {err}")
            st.stop()

        result = {"verdict": v, "rule": rule, "error": None}
        try:
            if v.feasibility in DBT_RULES:
                status.write("Checking table and column names...")
                if v.model not in meta:
                    raise ValueError(f"Model '{v.model}' does not exist")
                unknown = [c for c in v.columns if c.lower() not in meta[v.model]["columns"]]
                if unknown:
                    raise ValueError(f"Columns do not exist: {unknown}")
                result["test_sql"] = to_dbt_sql(v.failing_rows_sql, meta)
                status.write("Counting failing rows on Databricks...")
                result["count"] = count_failures(v.failing_rows_sql)
            elif v.feasibility == "data_query":
                status.write("Fetching data...")
                result["data"] = run_sql(check_select(v.failing_rows_sql))
        except Exception as err:
            log.exception("Check or query failed")
            result["error"] = str(err)
        status.update(label="Done", state="error" if result["error"] else "complete")

    answer = v.question if v.feasibility == "need_clarification" else v.explanation
    chat.append(("assistant", f"**{v.feasibility}**: {answer}"))
    st.chat_message("assistant").write(chat[-1][1])
    st.session_state["result"] = result

# Part 2: show the saved outcome on EVERY rerun, so the Deploy button keeps working
result = st.session_state.get("result")
if result:
    v = result["verdict"]
    if result["error"]:
        st.error(result["error"])
    elif v.feasibility == "data_query":
        st.dataframe(result["data"])
    elif v.feasibility == "python_needed" and v.dbt_code:
        st.code(v.dbt_code, language="python")
    elif v.feasibility in DBT_RULES:
        st.metric("Rows failing today", result["count"])
        st.divider()
        st.subheader("Approve & Deploy")
        severity = st.radio("When rows break this rule", ["warn", "error"], horizontal=True,
                            help="warn keeps dbt build running. error stops the models that depend on it.")
        name = rule_name(v.model, result["rule"], result["test_sql"])
        content = test_file_text(result["rule"], severity, result["test_sql"])
        st.write(f"This will create `dbt_insurance/tests/dq_rules/{name}.sql`:")
        st.code(content, language="sql")
        if st.button("🚀 Deploy this rule to dbt", type="primary"):
            log.info("Deploy clicked: %s", name)
            result["outcome"] = deploy(name, content)
            st.rerun()
        if "outcome" in result:
            level, message, output = result["outcome"]
            getattr(st, level)(message)
            with st.expander("dbt output", expanded=level == "error"):
                st.code(output, language="text")
