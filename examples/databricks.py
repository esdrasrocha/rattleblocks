# Databricks notebook source
# MAGIC %md
# MAGIC # CPF and CNPJ validation with Rattle
# MAGIC Use an approved Linux x86-64 dedicated cluster that permits native subprocesses.
# MAGIC Upload the wheel and brcheck from the release to one read-only Unity Catalog volume.
# MAGIC Edit the two volume paths below. Use synthetic data for the smoke test.

# COMMAND ----------

# MAGIC %pip install /Volumes/main/default/brdocs/v0_3_0/rattle_br_docs-0.3.0-py3-none-any.whl

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from brdocs.spark import add_validation
from pyspark.sql import functions as F

# Release v0.3.0. If building from source, approve and pin your own build digest.
artifact = dict(
    binary="/Volumes/main/default/brdocs/v0_3_0/brcheck",
    sha256="d04a9d9ef5db64657ce617cce4b2264b2456d7212afda88cd09c4fd4fac491d8",
)
bronze = spark.createDataFrame(
    [(1, "100.000.987-44", "12.ABC.345/01DE-35"),
     (2, "10000098745", "12abc34501de36"),
     (3, None, "11.222.333/0001-81")],
    "event_id long, cpf string, cnpj string",
)
checked = add_validation(bronze, "cpf", "cpf", **artifact)
silver = add_validation(checked, "cnpj", "cnpj", **artifact)
summary = silver.select("event_id", "cpf_valid", "cnpj_valid").orderBy("event_id")
assert [tuple(row) for row in summary.collect()] == [
    (1, True, True), (2, False, False), (3, None, True),
]
print("Worker execution and row alignment passed.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optional materialization
# MAGIC Use a fresh, access-controlled table for this synthetic example.
# MAGIC Uncomment the next block only after selecting the target schema.
# MAGIC The smoke test above is a separate action. In a real job write the table
# MAGIC directly, then run quality checks against that snapshot.

# COMMAND ----------

# table = "main.default.brdocs_sample_v030"
# silver.write.format("delta").mode("errorifexists").saveAsTable(table)
# persisted = spark.table(table)
# gold = persisted.filter(F.col("cpf_valid") & F.col("cnpj_valid")).select("event_id")
# display(gold)
