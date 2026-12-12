# Session 1 - Accounts, local setup, first query

Goal: by the end you run one query against your Databricks workspace from
your own laptop. Nothing here needs a card - if any sign-up page asks for
one, stop and paste a screenshot into the chat instead.

Budget: 2-3 hours. Prerequisite: Windows laptop, 16 GB RAM, ~10 GB free disk.

## 0. Unzip the starter kit (5 min)

Unzip `insurance-dq-starter.zip` to a path **without spaces**, e.g.
`C:\projects\insurance-dq`. Everything below assumes you are in that folder.

## 1. GitHub - you already have the account (15 min)

1. On github.com create a new repository named `insurance-dq`, **private**.
   Do NOT tick "Add a README" or ".gitignore" - the kit already has them.
2. Easiest: install [GitHub Desktop](https://desktop.github.com) >
   File > Add local repository > choose `C:\projects\insurance-dq` >
   "Publish repository" (keep it private; we make it public later, at the
   portfolio stage).

   CLI alternative (Git for Windows, if you prefer):

   ```bat
   cd C:\projects\insurance-dq
   git init
   git add .
   git commit -m "Initial project skeleton"
   git branch -M main
   git remote add origin https://github.com/<your-user>/insurance-dq.git
   git push -u origin main
   ```

   Git asks you to log in - choose the browser option.

## 2. Python environment (20 min)

1. Check: `python --version` - you want 3.11 or 3.12. If missing/older,
   install from python.org/downloads and **tick "Add python.exe to PATH"**
   during setup.
2. Create the environment and install everything:

   ```bat
   cd C:\projects\insurance-dq
   python -m venv .venv
   .venv\Scripts\activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

   If PowerShell blocks the activation script, either run
   `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use
   Command Prompt (cmd) instead of PowerShell.

3. Verify:

   ```bat
   dbt --version          :: must list dbt core + dbt-databricks
   streamlit --version
   ```

## 3. Databricks Free Edition (25 min)

1. Go to <https://www.databricks.com/learn/free-edition> and sign up with
   your **personal email**.
2. If you are offered a "Premium" / 14-day trial at any point, skip it -
   you want the **Free Edition**. Trials expire and then want a card.
3. Workspace opens. Left sidebar > **SQL Warehouses**: you will see one
   serverless warehouse (Free Edition allows only this one). Open it >
   **Connection details** tab and copy:
   - Server hostname
   - HTTP path
4. Create a token: bottom-left your name > **Settings > Developer >
   Access tokens > Manage > Generate new token**. Copy the `dapi...` value
   (shown only once).
5. In the repo folder: `copy .env.example .env`, open `.env` in Notepad,
   paste hostname, HTTP path and token.
6. Left sidebar > **+ New > SQL editor**: paste all of
   `databricks/setup.sql` and run it (Ctrl+Enter). Every statement must
   succeed.

## 4. Kaggle data (15 min)

1. Sign in to <https://www.kaggle.com> (a Google account works).
2. Open the dataset:
   <https://www.kaggle.com/datasets/mastmustu/insurance-claims-fraud-data>
3. Download (top right), unzip, move the three CSVs into `data/`:
   `insurance_data.csv`, `employee_data.csv`, `vendor_data.csv`.
4. Run and keep the output:

   ```bat
   python databricks/check_headers.py
   ```

   This prints every real column name plus 3 sample rows per file - we use
   it to confirm the dbt staging models match the CSVs exactly.

## 5. Gemini API key (5 min)

1. <https://aistudio.google.com> - sign in with the same Google account.
2. "Get API key" > "Create API key". No billing needed for the free tier.
3. Put it in `.env` as `GEMINI_API_KEY=...`.

## 6. Informatica account - registration only (10 min)

The Secure Agent install is Session 2; today only the account.

- If your Databricks workspace shows **Partner Connect** (left sidebar),
  open it and choose Informatica.
- Otherwise register directly: informatica.com > Products > Data
  Integration > Cloud Data Integration **Free**.
- Use the personal email. If it refuses a personal address, tell me - we
  then use the `databricks/copy_into_batch.sql` fallback for batch and keep
  Informatica out of the project (the pipeline result is identical).

## 7. Smoke test (5 min)

```bat
python databricks/smoke_test.py
```

Expected end of output: `SMOKE TEST PASSED`. If the warehouse was stopped,
start it first (SQL Warehouses > Start) and wait for "Running".

## 8. Session 1 is done when

- [ ] repo pushed to GitHub
- [ ] `dbt --version` works
- [ ] `setup.sql` ran without errors
- [ ] `.env` filled with host, HTTP path, token, Gemini key
- [ ] 3 CSVs in `data/`
- [ ] `smoke_test.py` prints PASSED

## 9. Paste back into the chat

1. `dbt --version` output
2. `check_headers.py` output (so I align the dbt models with the real
   column names before Session 2)
3. `smoke_test.py` output
4. any error message you hit, exactly as printed

## Troubleshooting quick table

| Symptom | Fix |
| --- | --- |
| venv activation blocked in PowerShell | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or use cmd |
| `git push` asks for password | that is the browser login prompt - use it, or GitHub Desktop |
| smoke test: connection refused / timeout | warehouse stopped - SQL Warehouses > Start, wait for "Running" |
| smoke test: token invalid | re-generate in Settings > Developer > Access tokens, update `.env` |
| smoke test: catalog `workspace` not found | paste the error - the default catalog name differs in your workspace |
| any page asking for a card | stop, screenshot, paste it into the chat |
