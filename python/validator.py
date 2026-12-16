import re
import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class ValidationReport:
    """Structured QA output for profiling datasets prior to modeling or reporting."""
    row_count: int
    col_count: int
    duplicate_rows: int
    missing_summary: pd.DataFrame
    outliers: Dict[str, int] = field(default_factory=dict)
    rule_failures: Dict[str, int] = field(default_factory=dict)


def profile_dataframe(df: pd.DataFrame, key_cols: Optional[List[str]] = None) -> ValidationReport:
    """Generates a comprehensive quality profile of a DataFrame."""
    missing_counts = df.isna().sum()
    missing_pct = (missing_counts / max(len(df), 1) * 100).round(2)
    missing_df = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "missing_count": missing_counts,
        "missing_pct": missing_pct,
        "n_unique": df.nunique(dropna=True)
    }).sort_values(by="missing_pct", ascending=False)

    dup_count = int(df.duplicated(subset=key_cols).sum()) if key_cols else int(df.duplicated().sum())

    return ValidationReport(
        row_count=len(df),
        col_count=df.shape[1],
        duplicate_rows=dup_count,
        missing_summary=missing_df
    )


def standardize_strings(df: pd.DataFrame, cols: List[str], lowercase: bool = True) -> pd.DataFrame:
    """Cleans whitespace, normalizes nulls, and standardizes casing for entity matching."""
    cleaned = df.copy()
    null_tokens = {"", "na", "n/a", "null", "none", "nan", "unknown", "-"}
    for col in cols:
        if col in cleaned.columns:
            series = cleaned[col].astype("string").str.strip()
            series = series.str.replace(r"\s+", " ", regex=True)
            if lowercase:
                series = series.str.lower()
            cleaned[col] = series.where(~series.str.lower().isin(null_tokens), pd.NA)
    return cleaned


def normalize_phone_e164(df: pd.DataFrame, phone_col: str, default_country_code: str = "1") -> pd.DataFrame:
    """Strips formatting from phone numbers and flags invalid lengths (relevant for telecom data)."""
    cleaned = df.copy()
    digits = cleaned[phone_col].astype("string").str.replace(r"\D+", "", regex=True)
    
    def _format_num(val: str) -> Optional[str]:
        if pd.isna(val) or len(val) < 10:
            return pd.NA
        if len(val) == 10:
            return f"+{default_country_code}{val}"
        if len(val) == 11 and val.startswith(default_country_code):
            return f"+{val}"
        return f"+{val}" if len(val) <= 15 else pd.NA

    cleaned[f"{phone_col}_clean"] = digits.apply(_format_num)
    cleaned[f"{phone_col}_is_valid"] = cleaned[f"{phone_col}_clean"].notna()
    return cleaned


def detect_iqr_outliers(df: pd.DataFrame, numeric_cols: List[str], factor: float = 1.5) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Flags numeric outliers using the Interquartile Range method and returns outlier counts."""
    flagged = df.copy()
    outlier_counts = {}
    for col in numeric_cols:
        if col not in flagged.columns:
            continue
        q1 = flagged[col].quantile(0.25)
        q3 = flagged[col].quantile(0.75)
        iqr = q3 - q1
        lower, upper = q1 - factor * iqr, q3 + factor * iqr
        is_outlier = (flagged[col] < lower) | (flagged[col] > upper)
        flagged[f"{col}_outlier"] = is_outlier.fillna(False)
        outlier_counts[col] = int(is_outlier.sum())
    return flagged, outlier_counts


def validate_schema_and_rules(
    df: pd.DataFrame,
    required_cols: List[str],
    regex_rules: Optional[Dict[str, str]] = None
) -> Dict[str, object]:
    """Validates expected columns and regex patterns (e.g., domains, emails, IDs)."""
    missing_cols = [c for c in required_cols if c not in df.columns]
    pattern_failures = {}

    if regex_rules:
        for col, pattern in regex_rules.items():
            if col in df.columns:
                non_null = df[col].dropna().astype(str)
                invalid_count = int((~non_null.str.match(pattern)).sum())
                pattern_failures[col] = invalid_count

    return {
        "schema_valid": len(missing_cols) == 0,
        "missing_columns": missing_cols,
        "pattern_failures": pattern_failures
    }
