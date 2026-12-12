# Databricks notebook source
# Auto Loader for streaming events (Session 3).
#
# How to use:
#   1. In your Databricks workspace: + New > Notebook > Python (attach the
#      default SQL/serverless environment - no cluster needed).
#   2. Paste this cell and run it.
#   3. Schedule it as a Job (Jobs > Create > Notebook task) every 15 minutes
#      to get micro-batch behaviour while respecting the daily free quota.
#
# availableNow = process everything that has arrived, then stop. That is the
# pattern that fits Free Edition (no always-on clusters).

from pyspark.sql import functions as F

src = "/Volumes/workspace/bronze/landing/events"
chk = "/Volumes/workspace/bronze/landing/_checkpoints/events"

(spark.readStream.format("cloudFiles")
  .option("cloudFiles.format", "json")
  .option("cloudFiles.schemaLocation", chk)
  .option("cloudFiles.inferColumnTypes", "true")
  .load(src)
  .select("*",
          F.col("_metadata.file_path").alias("_source_file"),
          F.current_timestamp().alias("_ingested_at"))
  .writeStream
  .option("checkpointLocation", chk)
  .trigger(availableNow=True)
  .toTable("workspace.bronze.policy_events"))

# COMMAND -----------
# Verification (run as a new %sql cell after the load):
#   SELECT event_type, count(*) AS cnt
#   FROM workspace.bronze.policy_events
#   GROUP BY 1
#   ORDER BY cnt DESC;
