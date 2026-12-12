# Insurance Data Platform + DQ Rule Agent

A complete insurance data platform built on **free tiers only - no credit
card anywhere**:

- **Batch**: Kaggle insurance claims CSVs loaded with Informatica Cloud Data
  Integration - Free (Secure Agent runs on your own laptop)
- **Streaming**: a Python event generator writes policy events into a Unity
  Catalog volume; Databricks Auto Loader ingests them
- **Warehouse**: Databricks Free Edition, medallion architecture - bronze
  (raw), silver (dbt staging + intermediate), gold (dbt marts)
- **Data quality**: dbt tests (built-in + dbt_utils + dbt_expectations) with
  failing rows stored for review; bad records are flagged in silver and kept
  out of gold so one bad event never stops the pipeline
- **Agent**: a Streamlit app where a business analyst types a DQ rule in
  plain English; a Gemini-powered advisor checks the idea against the dbt
  metadata, proposes the dbt test or custom SQL, and dry-runs the count of
  failing rows before anything is applied. Human review is always the last
  step.

## Architecture

```mermaid
flowchart LR
    K["Kaggle CSVs (batch)"] -->|"Informatica CDI-Free"| B[("bronze")]
    E["Python event generator (streaming)"] -->|"files into UC volume + Auto Loader"| B
    B -->|"dbt staging + intermediate"| S[("silver")]
    S -->|"dbt marts"| G[("gold")]
    M["dbt manifest + catalog (metadata only)"] --> A
    A["Streamlit DQ rule agent"] --> L["Gemini free tier"]
    A -->|"dry-run: count failing rows"| G
    A -->|"proposed dbt test / SQL"| U["analyst reviews before merge"]
```

## Stack and free-tier limits

| Layer | Tool | Free tier note |
| --- | --- | --- |
| Ingestion (batch) | Informatica CDI-Free | 20M rows / 10 compute hours per month; Secure Agent needs 4 cores + 16 GB on your laptop |
| Ingestion (stream) | Python producer + Auto Loader | free; Kafka/Redpanda upgrade optional (see producer/kafka_*.py) |
| Warehouse | Databricks Free Edition | serverless only, one 2X-Small warehouse, daily quota, restricted outbound internet, non-commercial use |
| Transformation | dbt Core + dbt-databricks | open source |
| DQ advisor LLM | Gemini API free tier | receives dbt metadata only, never data rows |
| UI | Streamlit local (later Community Cloud) | free |

## Repo layout

```text
insurance-dq/
  data/              Kaggle CSVs (gitignored - download them in Session 1)
  producer/          generate_events.py (streaming), kafka_*.py (optional Session 6)
  databricks/        setup.sql, smoke_test.py, check_headers.py,
                     copy_into_batch.sql (Informatica fallback),
                     autoload_events.py (notebook source)
  dbt_insurance/     dbt project: models/{staging,intermediate,marts},
                     macros, sources, tests, packages
  agent/             app.py (Streamlit DQ advisor), requirements.txt,
                     metadata/ (dbt manifest + catalog land here)
```

## Build order (one session at a time)

- [ ] 1. Accounts, repo, first query - see `SETUP_SESSION_1.md`
- [ ] 2. Batch load into bronze (Informatica, or COPY INTO fallback)
- [ ] 3. Streaming load into bronze (producer + Auto Loader)
- [ ] 4. dbt silver + gold, DQ tests, `dbt docs generate`
- [ ] 5. DQ agent running locally
- [ ] 6. Optional Kafka/Redpanda upgrade
- [ ] 7. Streamlit Cloud deploy, README polish, demo video

## Common commands (repo root, venv active)

```text
.venv\Scripts\activate
python producer/generate_events.py          # stream events
python databricks/smoke_test.py              # verify connectivity
cd dbt_insurance
  dbt deps
  dbt build
  dbt source freshness
  dbt docs generate
cd ..\agent
  streamlit run app.py
```

## Data credit

Kaggle: [Insurance Claims Fraud Data](https://www.kaggle.com/datasets/mastmustu/insurance-claims-fraud-data)
by mastmustu. Used for learning/portfolio purposes only. The files contain
name/address/bank-style columns; they are dropped or hashed in the dbt
staging layer, never loaded into silver.

## Security notes

- `.env` holds all tokens and is gitignored - it never leaves your laptop
- the agent sends dbt **metadata** (table/column descriptions and types)
  to Gemini, never data rows
- every agent proposal is dry-run and reviewed by a human before it enters
  the dbt project
