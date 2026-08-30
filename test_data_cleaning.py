"""
test_data_cleaning.py
======================
Verification test for text standardization, date parsing, missing value handling,
and data quality score calculation.
"""

import pandas as pd
from data_cleaning import (
    standardize_text,
    map_category_synonyms,
    parse_date_safe,
    clean_currency_to_float,
    calculate_data_quality_score,
    SECTOR_SYNONYMS,
    STAGE_SYNONYMS,
    clean_deals_data
)


def test_text_standardization():
    print("Testing text standardization...")
    assert standardize_text("  Acme   Energy  ") == "acme energy"
    assert standardize_text("N/A") is None
    assert standardize_text("  ") is None
    print("[PASS] Text standardization works as expected.")


def test_synonym_mapping():
    print("Testing category synonym mapping...")
    assert map_category_synonyms("energy sector", SECTOR_SYNONYMS) == "Energy"
    assert map_category_synonyms("oil & gas", SECTOR_SYNONYMS) == "Energy"
    assert map_category_synonyms("fintech banking", SECTOR_SYNONYMS) == "Finance"
    assert map_category_synonyms("won deal", STAGE_SYNONYMS) == "Closed-Won"
    print("[PASS] Category mapping works as expected.")


def test_safe_date_parsing():
    print("Testing safe date parsing...")
    assert parse_date_safe("2026-07-15T10:00:00Z") == "2026-07-15"
    assert parse_date_safe("2026/08/30") == "2026-08-30"
    assert parse_date_safe("invalid-date") is None
    assert parse_date_safe(None) is None
    print("[PASS] Safe date parsing works as expected.")


def test_currency_cleaning():
    print("Testing currency cleaning...")
    assert clean_currency_to_float("$150,000.00") == 150000.0
    assert clean_currency_to_float("85000 USD") == 85000.0
    assert clean_currency_to_float("   ") == 0.0
    assert clean_currency_to_float(None) == 0.0
    print("[PASS] Currency cleaning works as expected.")


def test_quality_score_calculation():
    print("Testing Data Quality Score...")
    sample_df = pd.DataFrame({
        "deal_name": ["Acme", "Beta", "Gamma"],
        "deal_value": [100000.0, 0.0, 50000.0],
        "close_date": ["2026-07-15", None, "2026-08-01"],
        "stage": ["Closed-Won", "Unknown", "Negotiation"]
    })
    
    report = calculate_data_quality_score(sample_df)
    print("Quality Report:", report)
    assert "quality_score" in report
    assert "missing_percentage" in report
    assert report["total_cells"] == 12
    print("[PASS] Data Quality Score calculated successfully.")


if __name__ == "__main__":
    test_text_standardization()
    test_synonym_mapping()
    test_safe_date_parsing()
    test_currency_cleaning()
    test_quality_score_calculation()
    print("\n[SUCCESS] All data cleaning unit tests passed!\n")
