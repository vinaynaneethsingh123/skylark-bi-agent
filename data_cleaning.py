"""
data_cleaning.py
================
Modular, Explainable Data Cleaning and Quality Assessment Engine.

Handles:
1. Text Standardization: Trim, lowercase, internal whitespace collapse, category mapping.
2. Safe Date Parsing: Converts mixed/corrupt date strings safely to 'YYYY-MM-DD'.
3. Missing Value Handling: Sensible type-specific defaults and missingness flags.
4. Data Quality Reporting:
   - Computes score (0.0 to 1.0)
   - Identifies specific missing fields (e.g. ['sector', 'date', 'deal_value'])
   - Emits executive data warnings
"""

import re
import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple


# =====================================================================
# 1. Text Normalization & Synonym Mapping
# =====================================================================

def standardize_text(val: Any) -> Optional[str]:
    """Strips whitespace, collapses internal spaces, lowercases, handles placeholders."""
    if val is None or pd.isna(val):
        return None

    s = re.sub(r"\s+", " ", str(val).strip())
    if not s or s.lower() in ("none", "null", "n/a", "na", "undefined", "-", "nan"):
        return None

    return s.lower()


def map_category_synonyms(text: Optional[str], synonym_map: Dict[str, List[str]]) -> str:
    """Maps free-text variations to canonical business categories."""
    if not text:
        return "Unknown"

    cleaned = text.lower().strip()
    for canonical_name, aliases in synonym_map.items():
        for alias in aliases:
            if alias in cleaned:
                return canonical_name

    return cleaned.title()


SECTOR_SYNONYMS = {
    "Energy": ["energy", "oil", "gas", "solar", "renewable", "renewables", "power", "utility"],
    "Finance": ["finance", "financial", "banking", "bank", "fintech", "insurance", "wealth"],
    "Healthcare": ["health", "healthcare", "pharma", "biotech", "hospital", "medical"],
    "Technology": ["tech", "technology", "software", "saas", "cloud", "it", "cyber"],
    "Retail": ["retail", "ecommerce", "consumer", "goods", "store"],
    "Manufacturing": ["manufacturing", "logistics", "supply chain", "industrial", "automotive"]
}

STAGE_SYNONYMS = {
    "Closed-Won": ["won", "closed won", "deal won", "signed"],
    "Closed-Lost": ["lost", "closed lost", "deal lost", "rejected"],
    "Negotiation": ["negotiat", "contract review", "legal"],
    "Proposal Sent": ["proposal", "quote", "pricing"],
    "Discovery": ["discovery", "qualif", "lead", "initial call"]
}

STATUS_SYNONYMS = {
    "Delivered": ["deliver", "complete", "completed", "done", "finished"],
    "Blocked": ["block", "blocked", "delay", "delayed", "stuck", "hold"],
    "In Progress": ["progress", "working", "active", "underway"]
}


# =====================================================================
# 2. Currency & Number Parsing
# =====================================================================

def clean_currency_to_float(val: Any, default: float = 0.0) -> float:
    """Converts strings with currency symbols and commas into float numbers."""
    if val is None or pd.isna(val):
        return default

    val_str = str(val).strip()
    if not val_str:
        return default

    cleaned = re.sub(r"[^\d.-]", "", val_str)
    try:
        return float(cleaned) if cleaned else default
    except ValueError:
        return default


# =====================================================================
# 3. Safe Date Parsing
# =====================================================================

def parse_date_safe(val: Any) -> Optional[str]:
    """Safely coerces mixed date strings into 'YYYY-MM-DD'. Returns None if invalid."""
    if val is None or pd.isna(val):
        return None

    val_str = str(val).strip()
    if not val_str or val_str.lower() in ("none", "null", "invalid-date", "n/a", "nat"):
        return None

    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%SZ", "%Y/%m/%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            target = val_str[:10] if "T" in fmt else val_str
            dt = datetime.strptime(target, fmt[:10] if "T" in fmt else fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    try:
        parsed = pd.to_datetime(val_str, errors="coerce")
        if pd.notnull(parsed):
            return parsed.strftime("%Y-%m-%d")
    except Exception:
        pass

    return None


# =====================================================================
# 4. Data Quality Reporting Engine
# =====================================================================

def calculate_data_quality_report(
    df: pd.DataFrame,
    key_fields: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Computes data quality completeness score and identifies fields with missing values.

    Returns:
    {
        "score": 0.92,
        "missing_fields": ["sector", "date", "deal_value"],
        "warning": "Some records had missing values which may affect insights",
        "overall_quality_score": 92.0
    }
    """
    if df.empty:
        return {
            "score": 1.0,
            "missing_fields": [],
            "warning": "Dataset is empty.",
            "overall_quality_score": 100.0
        }

    target_cols = key_fields if key_fields else [c for c in df.columns if not c.startswith("is_missing_")]
    target_df = df[target_cols]

    total_rows = len(target_df)
    total_cells = total_rows * len(target_cols)

    # Missing criteria: Nulls, NaNs, empty strings, 'Unknown', 'None', or 0.0 on key metrics
    missing_fields: List[str] = []
    total_missing_cells = 0

    for col in target_cols:
        series = target_df[col]
        # Identify missing or placeholder values
        if "value" in col or "cost" in col or "budget" in col:
            col_missing = (series.isna()) | (series == 0.0)
        else:
            col_missing = (series.isna()) | (series.astype(str).str.strip().isin(["", "Unknown", "None", "nan", "NaT"]))

        missing_count = int(col_missing.sum())
        total_missing_cells += missing_count

        if missing_count > 0:
            # Map column name to clean label (e.g. close_date -> date, deal_value -> deal_value)
            clean_label = col.replace("close_", "").replace("delivery_", "")
            if clean_label not in missing_fields:
                missing_fields.append(clean_label)

    completeness_ratio = round(max(0.0, 1.0 - (total_missing_cells / total_cells)), 2) if total_cells > 0 else 1.0
    quality_percentage = round(completeness_ratio * 100, 1)

    warning = (
        "Some records had missing values which may affect insights"
        if missing_fields or completeness_ratio < 0.95
        else "All records are complete."
    )

    return {
        "score": completeness_ratio,
        "missing_fields": missing_fields,
        "warning": warning,
        "overall_quality_score": quality_percentage
    }


# =====================================================================
# 5. Business Data Pipeline (Deals & Work Orders)
# =====================================================================

def extract_column_dict(column_values: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Flattens monday.com column_values list into a simple dictionary."""
    result = {}
    for col in column_values:
        col_id = col.get("id")
        text_val = col.get("text")
        val = col.get("value")
        result[col_id] = text_val if text_val is not None else val
    return result


def clean_deals_data(raw_items: List[Dict[str, Any]], flag_missing: bool = True) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Cleans raw Deals data and computes data quality report."""
    records = []
    for item in raw_items:
        cols = extract_column_dict(item.get("column_values", []))

        deal_id = str(item.get("id", "")).strip()
        deal_name = str(item.get("name", "Untitled Deal")).strip()
        
        raw_val = cols.get("deal_value") or cols.get("numbers") or cols.get("value")
        raw_stage = cols.get("stage") or cols.get("status")
        raw_date = cols.get("close_date") or cols.get("date")
        raw_owner = cols.get("owner") or cols.get("person")
        raw_sector = cols.get("sector") or cols.get("deal_type") or cols.get("industry")

        cleaned_value = clean_currency_to_float(raw_val, default=0.0)
        cleaned_date = parse_date_safe(raw_date)
        cleaned_stage = map_category_synonyms(raw_stage, STAGE_SYNONYMS)
        cleaned_sector = map_category_synonyms(raw_sector, SECTOR_SYNONYMS)
        cleaned_owner = str(raw_owner).strip().title() if raw_owner and str(raw_owner).strip() else "Unassigned"

        row = {
            "deal_id": deal_id,
            "deal_name": deal_name,
            "deal_value": cleaned_value,
            "stage": cleaned_stage,
            "sector": cleaned_sector,
            "date": cleaned_date,
            "close_date": cleaned_date,
            "owner": cleaned_owner,
            "updated_at": parse_date_safe(item.get("updated_at"))
        }

        if flag_missing:
            row["is_missing_value"] = (cleaned_value == 0.0)
            row["is_missing_close_date"] = (cleaned_date is None)

        records.append(row)

    df = pd.DataFrame(records)
    quality_report = calculate_data_quality_report(df, key_fields=["deal_name", "deal_value", "stage", "sector", "date", "owner"])
    return df, quality_report


def clean_work_orders_data(raw_items: List[Dict[str, Any]], flag_missing: bool = True) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Cleans raw Work Orders data and computes data quality report."""
    records = []
    for item in raw_items:
        cols = extract_column_dict(item.get("column_values", []))

        wo_id = str(item.get("id", "")).strip()
        wo_name = str(item.get("name", "Untitled Work Order")).strip()
        deal_link = str(cols.get("deal_link") or cols.get("link_to_deals") or "").strip()
        
        raw_status = cols.get("status") or cols.get("stage")
        raw_budget = cols.get("cost_budget") or cols.get("budget")
        raw_cost = cols.get("actual_cost") or cols.get("cost")
        raw_delivery = cols.get("delivery_date") or cols.get("date")
        raw_team = cols.get("team") or cols.get("assigned_team")

        cleaned_budget = clean_currency_to_float(raw_budget, default=0.0)
        cleaned_cost = clean_currency_to_float(raw_cost, default=0.0)
        cleaned_delivery = parse_date_safe(raw_delivery)
        cleaned_status = map_category_synonyms(raw_status, STATUS_SYNONYMS)
        cleaned_team = str(raw_team).strip().title() if raw_team and str(raw_team).strip() else "Unassigned"

        row = {
            "wo_id": wo_id,
            "wo_name": wo_name,
            "deal_id": deal_link,
            "status": cleaned_status,
            "cost_budget": cleaned_budget,
            "actual_cost": cleaned_cost,
            "delivery_date": cleaned_delivery,
            "date": cleaned_delivery,
            "team": cleaned_team,
            "updated_at": parse_date_safe(item.get("updated_at"))
        }

        if flag_missing:
            row["is_missing_delivery_date"] = (cleaned_delivery is None)
            row["is_missing_cost"] = (cleaned_cost == 0.0)

        records.append(row)

    df = pd.DataFrame(records)
    quality_report = calculate_data_quality_report(df, key_fields=["wo_name", "status", "cost_budget", "actual_cost", "date", "team"])
    return df, quality_report


def prepare_bi_dataset(raw_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main cleaning entrypoint:
    Cleans Deals and Work Orders, calculates data quality metrics,
    and returns a clean analytical bundle.
    """
    deals_df, deals_quality = clean_deals_data(raw_payload.get("deals", []))
    wo_df, wo_quality = clean_work_orders_data(raw_payload.get("work_orders", []))

    # Aggregate missing fields across datasets
    all_missing_fields = list(set(deals_quality.get("missing_fields", []) + wo_quality.get("missing_fields", [])))
    combined_score = round((deals_quality["score"] + wo_quality["score"]) / 2, 2)

    overall_quality = {
        "score": combined_score,
        "missing_fields": all_missing_fields,
        "warning": "Some records had missing values which may affect insights" if all_missing_fields else "All records are complete.",
        "overall_quality_score": round(combined_score * 100, 1),
        "deals_quality": deals_quality,
        "work_orders_quality": wo_quality
    }

    # Merge Deals with Work Orders for cross-board analytics
    if not deals_df.empty and not wo_df.empty:
        unified_df = pd.merge(
            deals_df,
            wo_df,
            on="deal_id",
            how="left",
            suffixes=("_deal", "_wo")
        )
    else:
        unified_df = deals_df.copy()

    return {
        "deals_df": deals_df,
        "work_orders_df": wo_df,
        "unified_df": unified_df,
        "data_quality": overall_quality
    }
