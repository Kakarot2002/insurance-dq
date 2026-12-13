<a id="top"></a>

# Insurance Data Platform and DQ AI Agent

An end-to-end data engineering and AI project: batch and streaming insurance data flows through a **Bronze → Silver → Gold** pipeline on Databricks, and an AI agent lets a business analyst create, dry-run and deploy data quality rules in plain English. Built entirely on free tiers, with no credit card.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Databricks](https://img.shields.io/badge/Databricks-Free%20Edition-FF3621?logo=databricks&logoColor=white)
![dbt](https://img.shields.io/badge/dbt%20Core-1.12%2B-FF694B?logo=dbt&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Gemini](https://img.shields.io/badge/LLM-Gemini-4285F4?logo=googlegemini&logoColor=white)

## Contents

| Understand | Build and run | Use and maintain |
| --- | --- | --- |
| [Highlights](#highlights) | [Prerequisites](#prerequisites) | [Using the DQ agent](#using-the-dq-agent) |
| [Architecture](#architecture) | [Setup](#setup) | [Troubleshooting](#troubleshooting) |
| [Tech stack](#tech-stack) | [Run the pipeline](#run-the-pipeline) | [Security and limitations](#security-and-limitations) |
| [Project structure](#project-structure) | [Data model and quality](#data-model-and-quality) | [Roadmap](#roadmap) |

---

## Highlights

- **Two ingestion patterns:** batch CSV loads and streaming JSON events picked up by Auto Loader.
- **Medallion architecture** modelled with dbt: staging, intermediate and marts.
- **Quality built in:** dbt tests, custom macros, PII hashing and quarantine of bad events.
- **AI agent for analysts:** plain English in, a tested dbt data quality rule out.
- **Human approval:** nothing is added to the dbt project until someone clicks Deploy.

## Architecture

```mermaid
flowchart TD
    A["Kaggle CSVs<br/>claims, agents, vendors"] -->|"COPY INTO / Python SDK"| C
    B["Python event generator<br/>5% bad records on purpose"] -->|"JSON files"| V["Unity Catalog Volume"]
    V -->|"Auto Loader, availableNow"| C
    C["Bronze<br/>raw Delta tables"] --> D["Silver: staging<br/>types, renames, PII hashing"]
    D --> E["Silver: intermediate<br/>joins, metrics, quarantine"]
    E --> F["Gold: marts<br/>facts and dimensions"]
    F -.->|"manifest.json and catalog.json"| G["Streamlit DQ agent"]
    G <-->|"metadata and request"| H["Gemini API"]
    G -->|"approved rule as a dbt test"| T["dbt_insurance/tests/dq_rules"]
```

## Tech stack

| Area | Tool | Notes |
| --- | --- | --- |
| Warehouse | Databricks Free Edition | Serverless SQL warehouse |
| Storage | Unity Catalog Volumes | Raw CSV and streaming JSON |
| Batch ingestion | `COPY INTO` / Databricks Python SDK | 3 CSV files |
| Stream ingestion | Python generator and Auto Loader | Runs as micro-batches |
| Transformation | dbt Core with `dbt-databricks` | `dbt_utils`, `dbt_expectations` |
| LLM | Google Gemini (`gemini-3.5-flash-lite`) | Free tier |
| UI | Streamlit | Runs locally |
| Language | Python 3.12 | Developed on Windows |

## Project structure

<details>
<summary><b>Show the folder tree</b></summary>

```text
insurance-dq/
├── .env                      # Secrets, never committed
├── .gitignore
├── requirements.txt
├── data/                     # Kaggle CSVs, never committed
├── producer/
│   └── generate_events.py    # Streaming event generator
├── databricks/
│   ├── setup.sql             # Schemas and landing volume
│   ├── autoload_events.py    # Auto Loader ingestion
│   └── smoke_test.py         # Connection test
├── dbt_insurance/
│   ├── dbt_project.yml
│   ├── packages.yml
│   ├── models/
│   │   ├── sources.yml
│   │   ├── staging/          # stg_claims, stg_agents, stg_vendors, stg_events
│   │   ├── intermediate/     # int_claims_enriched, int_events_checked
│   │   ├── marts/            # fct_claims, fct_policy_events, dim_agent, dim_vendor
│   │   └── schema.yml        # Tests and descriptions
│   └── tests/dq_rules/       # Rules deployed by the agent
└── agent/
    ├── app.py                # Streamlit UI, Gemini, dbt deployment
    ├── metadata/             # manifest.json and catalog.json
    ├── agent.log             # Created when the agent runs
    └── requirements.txt
```

</details>

## Prerequisites

- [ ] Windows 10 or 11 with Python 3.12 and Git
- [ ] A [Databricks Free Edition](https://www.databricks.com/learn/free-edition) workspace
- [ ] A Gemini API key from [Google AI Studio](https://aistudio.google.com)
- [ ] The [Insurance Claims Fraud Data](https://www.kaggle.com/datasets/mastmustu/insurance-claims-fraud-data) set from Kaggle

## Setup

### 1. Clone and install

```powershell
git clone https://github.com/<your-username>/insurance-dq.git
cd insurance-dq
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Add your secrets

Create `.env` in the project root:

```ini
DATABRICKS_HOST=dbc-xxxxxxxx-xxxx.cloud.databricks.com
DATABRICKS_HTTP_PATH=/sql/1.0/warehouses/xxxxxxxxxxxxxxxx
DATABRICKS_TOKEN=your-token
GEMINI_API_KEY=your-key
# Optional
GEMINI_MODEL=gemini-3.5-flash-lite
```

<details>
<summary><b>Where to find these values</b></summary>

| Value | Location |
| --- | --- |
| Host and HTTP path | Databricks → SQL Warehouses → your warehouse → Connection details |
| Token | Databricks → Settings → Developer → Access tokens |
| Gemini key | Google AI Studio → Get API key |

</details>

### 3. Configure dbt

dbt reads the connection from `~/.dbt/profiles.yml` or from a `profiles.yml` in `dbt_insurance/`.

<details>
<summary><b>Example profiles.yml</b></summary>

```yaml
dbt_insurance:
  target: dev
  outputs:
    dev:
      type: databricks
      catalog: workspace
      schema: silver
      host: "{{ env_var('DATABRICKS_HOST') }}"
      http_path: "{{ env_var('DATABRICKS_HTTP_PATH') }}"
      token: "{{ env_var('DATABRICKS_TOKEN') }}"
```

</details>

Load `.env` into the current PowerShell window before running dbt by hand:

```powershell
Get-Content .env | Where-Object { $_ -match '^\s*[A-Za-z_]+=' } | ForEach-Object {
    $k, $v = $_ -split '=', 2
    [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process')
}
```

### 4. Prepare Databricks

Run `databricks/setup.sql` in the Databricks SQL editor, then test the connection:

```powershell
python databricks/smoke_test.py
```

## Run the pipeline

### Step 1: Batch load

Put `insurance_data.csv`, `employee_data.csv` and `vendor_data.csv` in `data/`, upload them to the landing volume and load them into Bronze.

<details>
<summary><b>Example COPY INTO for one file</b></summary>

Adjust the table name and volume path to match your workspace.

```sql
CREATE TABLE IF NOT EXISTS workspace.bronze.claims;

COPY INTO workspace.bronze.claims
FROM '/Volumes/workspace/bronze/landing/batch/insurance_data.csv'
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true', 'inferSchema' = 'true')
COPY_OPTIONS ('mergeSchema' = 'true');
```

</details>

### Step 2: Streaming load

```powershell
python producer/generate_events.py
```

Then run `databricks/autoload_events.py` as a Databricks notebook. It uses `availableNow=True`, so it processes the new files and stops.

### Step 3: Transform and test

```powershell
cd dbt_insurance
dbt deps
dbt build
dbt docs generate
Copy-Item target\manifest.json, target\catalog.json ..\agent\metadata\
cd ..
```

> [!IMPORTANT]
> Repeat the last two commands whenever a model or column changes. The agent only knows what is in those two files.

### Step 4: Start the agent

```powershell
streamlit run agent/app.py
```

[Back to top](#top)

## Data model and quality

| Layer | Models | What happens |
| --- | --- | --- |
| Bronze | dbt sources | Raw data as received |
| Silver: staging | `stg_claims`, `stg_agents`, `stg_vendors`, `stg_events` | Cast types, rename columns, hash PII with SHA-2 |
| Silver: intermediate | `int_claims_enriched`, `int_events_checked` | Join data, calculate metrics, quarantine bad events |
| Gold | `fct_claims`, `fct_policy_events`, `dim_agent`, `dim_vendor` | Business-ready facts and dimensions |

Quality checks live in three places:

| Where | What |
| --- | --- |
| `models/schema.yml` | `unique`, `not_null`, `accepted_values` and custom macro tests |
| `int_events_checked` | Separates bad streaming events from good ones |
| `tests/dq_rules/` | Rules created through the agent |

To browse lineage and column descriptions, run `dbt docs serve` inside `dbt_insurance/`.

## Using the DQ agent

```mermaid
sequenceDiagram
    actor BA as Business analyst
    participant UI as Streamlit agent
    participant AI as Gemini
    participant DB as Databricks
    participant DBT as dbt
    BA->>UI: Describe a rule
    UI->>AI: Request and dbt metadata
    AI-->>UI: Verdict and SQL
    UI->>UI: Check model and column names
    UI->>DB: Count failing rows (dry run)
    DB-->>UI: Row count
    UI-->>BA: Show rule, count and Deploy button
    BA->>UI: Choose severity and Deploy
    UI->>DBT: Write test file and run dbt test
    DBT-->>UI: Result and logs
    UI-->>BA: Pass, rows failing, or error
```

### Try asking

| Ask this | What to expect |
| --- | --- |
| `Claim ID must be unique` | A rule you can deploy |
| `Claim amounts must be less than 5000` | A rule with a failing row count |
| `Loss date cannot be before the policy start date` | A rule comparing two columns |
| `Claim amount should be reasonable` | A clarifying question |
| `Agent address must be a real postal address` | Needs Python or an outside service |
| `Show me the tables in gold and silver` | A table of results, no rule |

The answers come from an LLM, so wording and verdicts can vary.

<details>
<summary><b>All verdict types</b></summary>

| Verdict | Meaning | Deploy button |
| --- | --- | --- |
| `dbt_builtin` | Covered by a built-in dbt test | Yes |
| `dbt_package` | Covered by `dbt_utils` or `dbt_expectations` | Yes |
| `custom_sql` | Needs custom SQL | Yes |
| `python_needed` | SQL is not enough, a Python draft is shown | No |
| `not_feasible` | The required data does not exist | No |
| `need_clarification` | The agent asks a question first | No |
| `data_query` | You asked to see data | No |

The Deploy button appears only if the name checks and dry run succeed.

</details>

### What Deploy does

1. Writes `dbt_insurance/tests/dq_rules/dq_<model>_<rule>_<hash>.sql`, using the same SQL as the dry run.
2. Runs `dbt test --select` for that rule only.
3. Shows the dbt output and saves it to `agent/agent.log`.
4. Removes the file if dbt cannot run it.

| Severity | Effect on `dbt build` when rows fail |
| --- | --- |
| `warn` (default) | Reports a warning and carries on |
| `error` | Fails and skips the models that depend on it |

Failing rows are kept in an audit schema whose name ends in `dbt_test__audit`. To undo a rule, delete its `.sql` file.

[Back to top](#top)

## Troubleshooting

<details>
<summary><b>"No metadata found"</b></summary>

Run `dbt docs generate` and copy `manifest.json` and `catalog.json` into `agent/metadata/`.

</details>

<details>
<summary><b>"dbt not found" when deploying</b></summary>

Activate the virtual environment, then start Streamlit again.

</details>

<details>
<summary><b>dbt says an environment variable is required</b></summary>

Load `.env` into PowerShell using the snippet in <a href="#setup">Setup</a>.

</details>

<details>
<summary><b>"Columns do not exist"</b></summary>

The metadata may be out of date, so regenerate and copy it. Otherwise, name the column more clearly in your request.

</details>

<details>
<summary><b>Gemini errors</b></summary>

Check `GEMINI_API_KEY` and the model name. Free tier rate limits may require a short wait. If `GOOGLE_API_KEY` is also set, it is used instead.

</details>

<details>
<summary><b>Databricks stops responding</b></summary>

Free Edition has usage quotas. If you exceed them, compute is unavailable until the limit resets. Your data is kept.

</details>

## Security and limitations

- Keep `.env`, `data/` and `agent/agent.log` out of Git.
- Gemini receives your messages and the dbt metadata, not query results. Do not type personal data into the chat.
- Google may use free tier prompts to improve its products.
- The agent accepts a single `SELECT`, but this is not a full security boundary. It runs with your token's permissions.
- Review every rule before deploying it.
- Rules must refer to dbt models, not raw Bronze tables.
- Databricks Free Edition is for non-commercial use.

## Roadmap

- [x] Batch and streaming ingestion
- [x] Medallion models and dbt tests
- [x] DQ agent with dry run and deployment
- [ ] Kafka in front of the streaming load
- [ ] Informatica for batch ingestion
- [ ] Scheduled runs and a data quality dashboard
- [ ] CI with GitHub Actions running `dbt build`
- [ ] Agent opens a pull request for each new rule

## Author

**Prabhat**, Data Engineer

[Back to top](#top)
