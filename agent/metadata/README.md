# agent metadata

After `dbt docs generate` succeeds (Session 4), copy both files here:

    copy dbt_insurance\target\manifest.json agent\metadata\
    copy dbt_insurance\target\catalog.json agent\metadata\

manifest.json + catalog.json describe every dbt model, column and test -
this is everything the agent "knows" about the warehouse. They contain
metadata only, never data rows.

For local runs that is all you need. For the Streamlit Cloud deployment
(Session 7) we will remove these two names from .gitignore so the cloud
app can read them from the repo.
