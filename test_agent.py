"""
test_agent.py
=============
Comprehensive End-to-End Test Suite verifying the full 7-step FastAPI pipeline:
1. Ingestion -> 2. Parsing -> 3. monday.com API -> 4. Cleaning & Quality
5. Business Logic -> 6. Executive Insights -> 7. Refactored Response

Validates all core required fields:
- service
- status
- query_understanding
- data_sources
- data_quality
- business_results
- insight_reasoning
- confidence
"""

from main import app, handle_bi_query, QueryRequest, health_check

try:
    from fastapi.testclient import TestClient
    client = TestClient(app)
    HAS_TESTCLIENT = True
except Exception:
    HAS_TESTCLIENT = False


def test_health_endpoint():
    print("Testing: GET /health...")
    if HAS_TESTCLIENT:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "healthy"
    else:
        res = health_check()
        assert res["status"] == "healthy"
    print("[PASS] GET /health verified.")


def test_complete_refactored_response_schema():
    print("\nTesting: Complete Refactored QueryResponse Schema...")
    query_str = "Show me all delayed work orders in the energy sector for this quarter"

    if HAS_TESTCLIENT:
        res = client.post("/query", json={"query": query_str})
        assert res.status_code == 200
        data = res.json()
    else:
        response_model = handle_bi_query(QueryRequest(query=query_str))
        data = response_model.model_dump()

    # 1. Core Top-Level Fields
    assert data["service"] == "AI Business Intelligence Agent"
    assert data["status"] == "success"

    # 2. Query Understanding
    assert "query_understanding" in data
    assert data["query_understanding"]["original_query"] == query_str
    assert data["query_understanding"]["interpreted_as"]["intent"] == "delays"
    assert data["query_understanding"]["interpreted_as"]["sector"] == "energy"
    assert data["query_understanding"]["interpreted_as"]["time_range"] == "this quarter"

    # 3. Data Sources
    assert "data_sources" in data
    assert "monday.com Deals Board" in data["data_sources"]
    assert "monday.com Work Orders Board" in data["data_sources"]

    # 4. Data Quality
    assert "data_quality" in data
    assert "score" in data["data_quality"]
    assert "missing_fields" in data["data_quality"]
    assert "warning" in data["data_quality"]

    # 5. Business Results
    assert "business_results" in data
    br = data["business_results"]
    assert br["intent"] == "delays"
    assert "headline" in br
    assert "explanation" in br
    assert isinstance(br["business_risks"], list)
    assert isinstance(br["business_opportunities"], list)
    assert isinstance(br["recommended_actions"], list)
    assert "computed_analytics" in br

    # 6. Insight Reasoning
    assert "insight_reasoning" in data
    assert isinstance(data["insight_reasoning"], list)
    assert len(data["insight_reasoning"]) >= 2

    # 7. Confidence Score
    assert "confidence" in data
    assert isinstance(data["confidence"], (float, int))
    assert data["confidence"] == round(data["data_quality"]["score"] * 0.9, 2)

    print("[PASS] All required fields (service, status, query_understanding, data_sources, data_quality, business_results, insight_reasoning, confidence) verified successfully.")


def test_pipeline_query_with_sector_and_time():
    print("\nTesting: Pipeline Query with Sector & Time Range...")
    query_str = "Give me our deal pipeline summary for the energy sector this quarter"

    if HAS_TESTCLIENT:
        res = client.post("/query", json={"query": query_str, "force_refresh": False})
        assert res.status_code == 200
        data = res.json()
    else:
        response_model = handle_bi_query(QueryRequest(query=query_str, force_refresh=False))
        data = response_model.model_dump()

    assert data["status"] == "success"
    assert data["business_results"]["intent"] == "pipeline"
    assert data["confidence"] > 0
    assert len(data["insight_reasoning"]) >= 2

    print("[PASS] 7-Step Pipeline Query verified successfully.")


def test_stuck_deals_query():
    print("\nTesting: Stuck Deals Query...")
    query_str = "Which deals are stuck or delayed in our sales pipeline?"

    if HAS_TESTCLIENT:
        res = client.post("/query", json={"query": query_str})
        assert res.status_code == 200
        data = res.json()
    else:
        response_model = handle_bi_query(QueryRequest(query=query_str))
        data = response_model.model_dump()

    assert data["business_results"]["intent"] == "delays"
    assert len(data["insight_reasoning"]) >= 2
    assert "stuck_deals_count" in data["business_results"]["computed_analytics"]

    print("[PASS] Stuck Deals Query verified successfully.")


def test_fulfillment_bottlenecks_query():
    print("\nTesting: Work Orders Delivery Bottlenecks Query...")
    query_str = "Are there any delivery bottlenecks or cost overruns in our work orders?"

    if HAS_TESTCLIENT:
        res = client.post("/query", json={"query": query_str})
        assert res.status_code == 200
        data = res.json()
    else:
        response_model = handle_bi_query(QueryRequest(query=query_str))
        data = response_model.model_dump()

    assert data["business_results"]["intent"] == "delays"
    assert "delayed_work_orders_count" in data["business_results"]["computed_analytics"]

    print("[PASS] Work Orders Fulfillment Bottlenecks Query verified successfully.")


def test_revenue_forecast_query():
    print("\nTesting: Revenue Forecast Query...")
    query_str = "What is our projected weighted revenue forecast?"

    if HAS_TESTCLIENT:
        res = client.post("/query", json={"query": query_str})
        assert res.status_code == 200
        data = res.json()
    else:
        response_model = handle_bi_query(QueryRequest(query=query_str))
        data = response_model.model_dump()

    assert data["business_results"]["intent"] == "revenue"
    assert "weighted_projected_revenue" in data["business_results"]["computed_analytics"]

    print("[PASS] Revenue Forecast Query verified successfully.")


def test_error_handling_empty_query():
    print("\nTesting: Error Handling (Empty Query)...")
    if HAS_TESTCLIENT:
        res = client.post("/query", json={"query": "   "})
        assert res.status_code == 400
        assert "Query cannot be empty" in str(res.json()["detail"])
    else:
        try:
            handle_bi_query(QueryRequest(query="   "))
            assert False, "Should have raised HTTPException"
        except Exception as e:
            assert "Query cannot be empty" in str(e)
    print("[PASS] HTTP 400 Bad Request error handling verified.")


if __name__ == "__main__":
    print("=" * 70)
    print("RUNNING COMPLETE BI AGENT INTEGRATION TEST SUITE")
    print("=" * 70)
    test_health_endpoint()
    test_complete_refactored_response_schema()
    test_pipeline_query_with_sector_and_time()
    test_stuck_deals_query()
    test_fulfillment_bottlenecks_query()
    test_revenue_forecast_query()
    test_error_handling_empty_query()
    print("\n[SUCCESS] All 7 integration test suites passed cleanly!\n")
