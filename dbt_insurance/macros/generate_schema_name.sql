{#
  Keeps schema names EXACTLY as written. Without this dbt would create
  names like workspace.silver_gold for marts; with it, staging models go
  to silver and marts go to gold, matching the medallion architecture.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
  {{ custom_schema_name | trim if custom_schema_name else target.schema }}
{%- endmacro %}
