# sql-python-data-validation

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

pip install -r requirements.txt

import pandas as pd
from python.validator import profile_dataframe, standardize_strings, normalize_phone_e164

df = pd.read_csv("sample_partners.csv")
df = standardize_strings(df, cols=["company_name", "domain"])
df = normalize_phone_e164(df, phone_col="contact_phone")

report = profile_dataframe(df, key_cols=["entity_id"])
print(report.missing_summary)
