# Databricks notebook source
# MAGIC %md
# MAGIC # Store a decision once and reuse it across jobs
# MAGIC Upload the approved v0.5.0 wheel to a read-only volume. Adjust the path.
# MAGIC Use dedicated x86-64 Linux workers with AVX2 and native process execution.

# COMMAND ----------

# MAGIC %pip install /Volumes/main/default/brdocs/rattle_br_docs-0.5.0-py3-none-linux_x86_64.whl

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from brdocs.spark import add_validation, can_reuse
from pyspark.sql import functions as F

bronze = spark.createDataFrame(
    [(1, "100.000.987-44", "12.ABC.345/01DE-35"),
     (2, "10000098745", "12abc34501de36"),
     (3, None, "11.222.333/0001-81")],
    "event_id long, cpf string, cnpj string",
)
silver = add_validation(add_validation(bronze, "cpf", "cpf"), "cnpj", "cnpj")

# Only for these three synthetic rows. Production jobs should write Delta directly.
previous = spark.createDataFrame(silver.collect(), silver.schema)
assert [tuple(row) for row in previous.orderBy("event_id").select("cpf_valid", "cnpj_valid").collect()] == [
    (True, True), (False, False), (None, True),
]

# COMMAND ----------

# MAGIC %md
# MAGIC ## Production pattern
# MAGIC Use a fresh, access-controlled table. Read that snapshot in the next job.
# MAGIC Keep the identifier and decision together. Use unique keys on both sides.

# COMMAND ----------

# table = "main.default.brdocs_sample_v050"
# silver.write.format("delta").mode("errorifexists").saveAsTable(table)
# previous = spark.table(table)

# COMMAND ----------

# New delivery. Rows 1 and 2 are unchanged, 3 changed and 4 is new.
incoming = spark.createDataFrame(
    [(1, "100.000.987-44"), (2, "10000098745"), (3, "01234567890"), (4, "00000000000")],
    "event_id long, new_cpf string",
)
joined = incoming.join(previous, "event_id", "left")
eligible = can_reuse("cpf", F.col("new_cpf"), F.col("cpf"), F.col("cpf_valid"),
                     F.col("cpf_rule"), F.col("cpf_policy"))
hits = joined.filter(eligible).select("event_id", "cpf", "cpf_valid", "cpf_rule", "cpf_policy")
misses = joined.filter(~eligible).select("event_id", F.col("new_cpf").alias("cpf"))
fresh = add_validation(misses, "cpf", "cpf")
updated = (hits.withColumn("reused", F.lit(True))
           .unionByName(fresh.withColumn("reused", F.lit(False))))
assert [tuple(row) for row in updated.orderBy("event_id").select("cpf_valid", "reused").collect()] == [
    (True, True), (False, True), (True, False), (False, False),
]
print("Reused two decisions and checked two inputs.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Keep decision history
# MAGIC Use a stable, increasing source version per key. Store only fresh decisions.
# MAGIC These two small deliveries use versions 1 and 2. A replay must keep its version.

# COMMAND ----------

columns = ["event_id", "cpf", "cpf_valid", "cpf_rule", "cpf_policy"]
initial = previous.select(*columns).withColumn("decision_version", F.lit(1))
changes = updated.filter(~F.col("reused")).select(*columns).withColumn("decision_version", F.lit(2))
history = initial.unionByName(changes)
assert [(r.event_id, r.decision_version, r.cpf_valid)
        for r in history.orderBy("event_id", "decision_version").collect()] == [
    (1, 1, True), (2, 1, False), (3, 1, None), (3, 2, True), (4, 2, False),
]
print("Two deliveries, five decisions. Event 3 retains its previous result.")
# For this demo only, choose a fresh table and save the complete history once.
# history.write.format("delta").mode("errorifexists").saveAsTable("main.default.cpf_history_demo")
