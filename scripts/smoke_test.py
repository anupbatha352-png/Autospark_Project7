"""Run from the project root: python scripts/smoke_test.py."""

from pathlib import Path
import platform
import sys

import pandas as pd
from pyspark.sql import functions as F

from autospark.spark import create_session


def main() -> None:
    source = Path(__file__).resolve().parents[1] / "data/sample/sales.csv"
    spark = create_session("AutoSpark smoke test")
    try:
        frame = spark.read.option("header", True).option("inferSchema", True).csv(str(source))
        assert frame.count() == 5, "CSV row count differs"
        assert frame.filter(F.col("amount").isNull()).count() == 1, "Null detection failed"
        assert frame.count() - frame.dropDuplicates().count() == 1, "Duplicate detection failed"
        frame.createOrReplaceTempView("sales")
        total = spark.sql("SELECT SUM(amount) AS total FROM sales").first().total
        assert total == 60, f"Unexpected SQL total: {total}"
        assert total == pd.read_csv(source)["amount"].sum(), "Pandas result differs"
        # Exercise a Python worker as well as JVM-only DataFrame operations.
        assert spark.sparkContext.parallelize([1, 2, 3], 2).map(lambda n: n * 2).collect() == [2, 4, 6]
        print(f"PASS: Python {sys.version.split()[0]}, {platform.machine()}, Spark {spark.version}")
        print("CSV, nulls, duplicates, SQL aggregation, Pandas parity and Python workers passed.")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
