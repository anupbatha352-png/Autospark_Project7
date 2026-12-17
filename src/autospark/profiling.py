"""Validated local CSV ingestion; only bounded results leave Spark."""
from contextlib import contextmanager
import csv
import io
from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark.sql import functions as F
from pyspark.sql.types import NumericType, FloatType, DoubleType

from autospark.cleaning import clean_frame, missing_condition
from autospark.outliers import outlier_profile

MAX_BYTES = 20 * 1024 * 1024
MAX_COLUMNS = 200


class CSVValidationError(ValueError):
    """An input problem that can be shown directly to the user."""


def validate_csv(content: bytes) -> list[str]:
    if not content or len(content) > MAX_BYTES:
        raise CSVValidationError("Choose a non-empty CSV file no larger than 20 MiB.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise CSVValidationError("Save the CSV with UTF-8 encoding and try again.") from error
    if "\x00" in text:
        raise CSVValidationError("The file contains binary characters. Choose a text CSV.")
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        headers = next(reader, [])
        headers = [name.strip() for name in headers]
        if not headers or any(not name for name in headers):
            raise CSVValidationError("Every column needs a non-empty header.")
        if len(headers) > MAX_COLUMNS:
            raise CSVValidationError("This local prototype supports at most 200 columns.")
        if len(set(name.casefold() for name in headers)) != len(headers):
            raise CSVValidationError("Column headers must be unique, ignoring letter case and surrounding spaces.")
        count = 0
        for row in reader:
            if not row:  # Ignore physically blank lines, matching Spark.
                continue
            if len(row) != len(headers):
                raise CSVValidationError(f"CSV record ending at line {reader.line_num} has {len(row)} fields; expected {len(headers)}.")
            count += 1
        if not count:
            raise CSVValidationError("The CSV has headers but no data rows.")
        return headers
    except csv.Error as error:
        raise CSVValidationError(f"The CSV could not be parsed: {error}") from error


@contextmanager
def dataset_frame(spark, content: bytes, cleaning_plan=None, fill_counts=None):
    headers = validate_csv(content)
    # Parsing and validation use the same normalized dialect. Original bytes are
    # never retained; the temporary CSV exists only while Spark evaluates it.
    with TemporaryDirectory(prefix="autospark-") as folder:
        source = Path(folder) / "dataset.csv"
        reader = csv.reader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
        next(reader)
        with source.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow([f"c{i}" for i in range(len(headers))])
            writer.writerows(row for row in reader if row)
        frame = (spark.read.option("header", True).option("inferSchema", True)
                 .option("multiLine", True).option("escape", '"')
                 .option("mode", "FAILFAST").csv(str(source)))
        fills = {}
        if cleaning_plan is not None:
            frame, fills = clean_frame(frame, headers, cleaning_plan, fill_counts)
        frame = frame.cache()
        try:
            yield frame, headers, fills
        finally:
            frame.unpersist()


def profile_csv(spark, content: bytes, cleaning_plan=None) -> dict:
    fill_counts = {}
    with dataset_frame(spark, content, cleaning_plan, fill_counts) as (frame, headers, fills):
        rows = frame.count()
        missing_exprs = []
        for field in frame.schema:
            value = F.col(field.name)
            missing = value.isNull() | (F.trim(value.cast("string")) == "")
            if isinstance(field.dataType, (FloatType, DoubleType)):
                missing = missing | F.isnan(value)
            missing_exprs.append(F.sum(F.when(missing, 1).otherwise(0)).alias(field.name))
        missing_counts = frame.agg(*missing_exprs).first().asDict()
        columns = [dict(column=name, data_type=field.dataType.simpleString(),
                        missing=int(missing_counts[field.name] or 0),
                        missing_percent=round(100 * (missing_counts[field.name] or 0) / rows, 2) if rows else 0.0)
                   for name, field in zip(headers, frame.schema)]
        numeric = [field.name for field in frame.schema if isinstance(field.dataType, NumericType)]
        statistics = []
        for key in numeric:
            value = F.col(key)
            clean = F.when(F.isnan(value.cast("double")), None).otherwise(value)
            stats = frame.agg(F.count(clean).alias("count"), F.mean(clean).alias("mean"),
                              F.stddev_samp(clean).alias("stddev"), F.min(clean).alias("min"),
                              F.max(clean).alias("max")).first().asDict()
            statistics.append({"column": headers[int(key[1:])], **stats})
        preview = [dict(zip(headers, row)) for row in frame.limit(50).collect()]
        return {"rows": rows, "column_count": len(headers),
                "duplicate_rows": rows - frame.dropDuplicates().count(),
                "missing_cells": sum(item["missing"] for item in columns),
                "columns": columns, "statistics": statistics, "preview": preview,
                "fill_values": fills, "fill_counts": fill_counts, "outliers": outlier_profile(frame, headers, rows)}
