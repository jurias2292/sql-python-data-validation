# SQL & Python Data Validation Toolkit

A modular library of reusable SQL queries and Python functions designed for pre-modeling data profiling, entity deduplication, schema validation, and behavioral anomaly detection.

## Repository Structure

```text
sql-python-data-validation/
├── README.md
├── requirements.txt
├── sql/
│   └── validation_library.sql
└── python/
    └── validator.py
```

## Components

### 1. SQL Validation & Profiling Library (`sql/validation_library.sql`)
ANSI / Postgres / T-SQL-compatible diagnostic queries for investigating unfamiliar production tables:
* **Table Completeness & Null Audit:** Calculates row counts, distinct entity counts, and null percentages across key identifiers.
* **Duplicate & Entity Collision Detection:** Clusters records sharing phone numbers, domains, or tax IDs to uncover linked accounts.
* **Referential Integrity & Orphan Check:** Identifies event records tied to unregistered or missing partner IDs.
* **Temporal Anomaly & Velocity Spike Detection:** Uses rolling 14-day window functions (`AVG` and `STDEV`) to flag traffic spikes exceeding 3 standard deviations above baseline.

### 2. Python Data Cleaning & QA Module (`python/validator.py`)
Reusable `pandas` and `numpy` utilities built with type hints and structured reporting:
* `profile_dataframe()`: Generates a `ValidationReport` summarizing missingness, data types, cardinality, and key duplicates.
* `standardize_strings()`: Normalizes whitespace, casing, and common null tokens (`N/A`, `null`, `unknown`) prior to entity matching.
* `normalize_phone_e164()`: Strips formatting, validates digit length, and standardizes phone numbers to E.164 format.
* `detect_iqr_outliers()`: Flags numeric anomalies using the Interquartile Range (IQR) method and returns per-column counts.
* `validate_schema_and_rules()`: Verifies required schema columns and enforces regex pattern rules across string fields.

## Quick Start

```bash
pip install -r requirements.txt
```

```python
import pandas as pd
from python.validator import profile_dataframe, standardize_strings, normalize_phone_e164

df = pd.read_csv("sample_partners.csv")
df = standardize_strings(df, cols=["company_name", "domain"])
df = normalize_phone_e164(df, phone_col="contact_phone")

report = profile_dataframe(df, key_cols=["entity_id"])
print(report.missing_summary)
```
