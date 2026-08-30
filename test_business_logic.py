"""
test_business_logic.py
=======================
Verification test suite for business intelligence functions:
- Pipeline Analysis (Sector, Time Range, Stage Distribution)
- Stuck Deals Detection (Inactivity, Overdue Dates, Missing Data)
"""

import pandas as pd
from business_logic import analyze_pipeline, detect_stuck_deals


def get_test_dataframe():
    return pd.DataFrame([
        {
            "deal_id": "D-1",
            "deal_name": "Acme Solar Expansion",
            "deal_value": 150000.0,
            "stage": "Closed-Won",
            "sector": "Energy",
            "owner": "Alice",
            "close_date": "2026-07-15",
            "updated_at": "2026-07-15"
        },
        {
            "deal_id": "D-2",
            "deal_name": "Fintech Core Platform",
            "deal_value": 85000.0,
            "stage": "Proposal Sent",
            "sector": "Finance",
            "owner": "Bob",
            "close_date": "2026-08-30",
            "updated_at": "2026-08-20"
        },
        {
            "deal_id": "D-3",
            "deal_name": "Energy Grid Overhaul",
            "deal_value": 220000.0,
            "stage": "Negotiation",
            "sector": "Energy",
            "owner": "Alice",
            "close_date": "2026-06-15",  # Overdue!
            "updated_at": "2026-05-10"   # Inactive > 30 days!
        },
        {
            "deal_id": "D-4",
            "deal_name": "Healthcare Portal",
            "deal_value": 0.0,  # Missing valuation!
            "stage": "Discovery",
            "sector": "Healthcare",
            "owner": "Charlie",
            "close_date": None,  # Missing close date!
            "updated_at": "2026-08-01"
        }
    ])


def test_pipeline_analysis():
    print("Testing Pipeline Analysis...")
    df = get_test_dataframe()

    # 1. Unfiltered pipeline analysis
    res_all = analyze_pipeline(df, as_of_date="2026-08-30")
    assert res_all["summary_metrics"]["total_deals"] == 4
    assert res_all["summary_metrics"]["total_pipeline_value"] == 455000.0
    assert len(res_all["stage_distribution"]) == 4
    print("[PASS] Total pipeline metrics and stage distribution verified.")

    # 2. Sector Filter (Energy only)
    res_energy = analyze_pipeline(df, sector="Energy", as_of_date="2026-08-30")
    assert res_energy["summary_metrics"]["total_deals"] == 2
    assert res_energy["summary_metrics"]["total_pipeline_value"] == 370000.0
    print("[PASS] Sector filtering (Energy) verified.")

    # 3. Time Range Filter ("this quarter" = Q3 2026: July - Sept)
    res_q3 = analyze_pipeline(df, time_range="this quarter", as_of_date="2026-08-30")
    assert res_q3["summary_metrics"]["total_deals"] == 2
    print("[PASS] Time range filtering ('this quarter') verified.")


def test_stuck_deals_detection():
    print("\nTesting Stuck Deals Detection...")
    df = get_test_dataframe()

    stuck_res = detect_stuck_deals(df, inactivity_threshold_days=30, as_of_date="2026-08-30")
    
    assert stuck_res["stuck_deals_count"] == 2
    assert stuck_res["total_at_risk_value"] == 220000.0

    stuck_ids = [d["deal_id"] for d in stuck_res["stuck_deals"]]
    assert "D-3" in stuck_ids  # Overdue & Inactive
    assert "D-4" in stuck_ids  # Missing date & value
    assert "D-1" not in stuck_ids  # Won deal should not be stuck

    print("[PASS] Stuck deals detection correctly identified stalled & unpriced deals.")


def test_empty_dataframe_safety():
    print("\nTesting Empty DataFrame Graceful Handling...")
    empty_df = pd.DataFrame()
    res_empty_pipe = analyze_pipeline(empty_df)
    assert res_empty_pipe["summary_metrics"]["total_deals"] == 0
    assert res_empty_pipe["summary_metrics"]["total_pipeline_value"] == 0.0

    res_empty_stuck = detect_stuck_deals(empty_df)
    assert res_empty_stuck["stuck_deals_count"] == 0
    print("[PASS] Handled empty DataFrames gracefully without exceptions.")


if __name__ == "__main__":
    test_pipeline_analysis()
    test_stuck_deals_detection()
    test_empty_dataframe_safety()
    print("\n[SUCCESS] All business logic tests passed cleanly!\n")
