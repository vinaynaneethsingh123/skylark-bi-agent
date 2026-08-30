"""
test_insights.py
================
Verification test for executive insight transformation engine.
"""

from insights import generate_business_insights


def test_early_stage_pipeline_insight():
    print("Testing early stage pipeline insight generation...")
    total_val = 500000.0
    stages = [
        {"stage": "Discovery", "deal_count": 6, "total_value": 300000.0, "percentage_of_deals": 75.0, "percentage_of_value": 60.0},
        {"stage": "Closed-Won", "deal_count": 2, "total_value": 200000.0, "percentage_of_deals": 25.0, "percentage_of_value": 40.0}
    ]
    quality = {"quality_score": 72.0, "missing_percentage": 28.0}

    report = generate_business_insights(total_val, stages, quality)

    assert "early stages" in report.human_readable_explanation
    assert any("Top-Heavy Funnel" in risk for risk in report.business_risks)
    assert len(report.data_quality_warnings) > 0
    assert "⚠️ Data Quality Warning" in report.data_quality_warnings[0]
    print("[PASS] Early stage detection and data quality warning verified.")


def test_healthy_pipeline_insight():
    print("\nTesting healthy late-stage pipeline insight generation...")
    total_val = 1000000.0
    stages = [
        {"stage": "Negotiation", "deal_count": 4, "total_value": 600000.0, "percentage_of_deals": 40.0, "percentage_of_value": 60.0},
        {"stage": "Closed-Won", "deal_count": 6, "total_value": 400000.0, "percentage_of_deals": 60.0, "percentage_of_value": 40.0}
    ]
    quality = {"quality_score": 98.0, "missing_percentage": 2.0}

    report = generate_business_insights(total_val, stages, quality)

    assert "strong" in report.human_readable_explanation.lower() or "advanced" in report.human_readable_explanation.lower()
    assert len(report.business_opportunities) > 0
    assert len(report.data_quality_warnings) == 0  # No warning for 98% quality score
    print("[PASS] Healthy pipeline with high data quality verified.")


if __name__ == "__main__":
    test_early_stage_pipeline_insight()
    test_healthy_pipeline_insight()
    print("\n[SUCCESS] All insight generation tests passed cleanly!\n")
