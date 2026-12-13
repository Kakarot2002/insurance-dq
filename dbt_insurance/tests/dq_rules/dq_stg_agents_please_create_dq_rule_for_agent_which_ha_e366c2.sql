-- Rule: please create dq rule for agent which has hire date in the year of 1993. that row should be excluded from the table
{{ config(severity='warn', store_failures=true) }}

SELECT * FROM {{ ref('stg_agents') }} WHERE EXTRACT(YEAR FROM hire_date) = 1993
