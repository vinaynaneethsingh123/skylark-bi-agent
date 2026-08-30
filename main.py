"""
main.py
=======
FastAPI Application Entry Point for the AI Business Intelligence Agent.

Refactored 7-Step Conversational Pipeline:
==========================================
Step 1: Query Ingestion & Validation
Step 2: Query Understanding (Intent classification & Entity extraction)
Step 3: Dynamic Data Ingestion (monday.com GraphQL API v2 with TTL Cache)
Step 4: Data Sanitization & Quality Assessment (Missingness & Completeness)
Step 5: Business Intelligence Logic (Pipeline, Stuck Deals, Fulfillment, Forecast)
Step 6: Executive Insight Generation with Data-Backed Reasoning
Step 7: Final Structured JSON Response Assembly
"""

import time
import logging
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List

# =====================================================================
# Modular Imports
# =====================================================================
from query_parser import parse_user_query, ParsedQuery
from monday_api import fetch_deals_and_work_orders
from data_cleaning import prepare_bi_dataset
from business_logic import (
    analyze_pipeline,
    detect_stuck_deals,
    analyze_fulfillment_bottlenecks,
    calculate_revenue_forecast,
    get_top_performing_deals,
)
from insights import (
    ExecutiveInsightReport,
    generate_business_insights,
    generate_stuck_deals_insight,
    generate_fulfillment_insight,
    generate_forecast_insight,
    generate_top_deals_insight,
)

# =====================================================================
# Logging Configuration
# =====================================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | [%(filename)s:%(lineno)d] - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("bi_agent")

# =====================================================================
# FastAPI App Initialization
# =====================================================================
app = FastAPI(
    title="AI Business Intelligence Agent API",
    description="Conversational BI Backend for monday.com (Deals + Work Orders)",
    version="2.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for web frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================================
# Request & Structured Response Schemas
# =====================================================================

class QueryRequest(BaseModel):
    query: str = Field(
        ...,
        description="Natural language question from the user",
        example="Show me all delayed work orders in the energy sector for this quarter"
    )
    force_refresh: bool = Field(
        default=False,
        description="Bypass cache and force a fresh fetch from monday.com"
    )
    custom_filters: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional explicit filter overrides (sector, owner, min_value, etc.)"
    )


class QueryInterpretedAs(BaseModel):
    intent: str = Field(description="Interpreted intent: pipeline, revenue, delays, general_query")
    sector: Optional[str] = Field(default=None, description="Extracted industry sector (if present)")
    time_range: Optional[str] = Field(default=None, description="Extracted time range (if present)")


class QueryUnderstanding(BaseModel):
    original_query: str = Field(description="Raw user query input")
    interpreted_as: QueryInterpretedAs = Field(description="Structured query understanding interpretation")


class DataQualityReport(BaseModel):
    score: float = Field(description="Dataset completeness ratio (e.g. 0.92)", example=0.92)
    missing_fields: List[str] = Field(description="List of fields with missing or null values", example=["sector", "date"])
    warning: Optional[str] = Field(description="Data quality warning message", example="Some records had missing values which may affect insights")
    overall_quality_score: Optional[float] = Field(default=None, description="Completeness percentage (0-100%)")


class BusinessResults(BaseModel):
    intent: str = Field(description="Analytical intent category")
    headline: str = Field(description="One-sentence executive takeaway")
    explanation: str = Field(description="Plain-English synthesis of the data")
    business_risks: List[str] = Field(description="Identified operational and revenue risks")
    business_opportunities: List[str] = Field(description="Growth and expansion opportunities")
    recommended_actions: List[str] = Field(description="Prescriptive next steps for leadership")
    computed_analytics: Dict[str, Any] = Field(description="Underlying deterministic mathematical metrics")
    metrics_snapshot: Dict[str, Any] = Field(default_factory=dict, description="Summary KPI counters")


class QueryResponse(BaseModel):
    # Core Response Elements
    service: str = Field(default="AI Business Intelligence Agent", description="Service identifier")
    status: str = Field(default="success", description="Execution status")
    query_understanding: QueryUnderstanding = Field(description="Structured query parsing breakdown")
    data_sources: List[str] = Field(
        default=["monday.com Deals Board", "monday.com Work Orders Board"],
        description="Data sources queried dynamically"
    )
    data_quality: DataQualityReport = Field(description="Data completeness score and missing field audit")
    business_results: BusinessResults = Field(description="Synthesized executive analytics and business metrics")
    insight_reasoning: List[str] = Field(
        description="2-3 data-backed bullet points explaining WHY the insight was generated"
    )
    confidence: float = Field(
        description="Explainable confidence score based on data quality (data_quality_score * 0.9)",
        example=0.87
    )

    # Context & Backwards-Compatibility Fields
    query: str = Field(description="Original user query")
    intent: str = Field(description="Primary intent string")
    last_sync_time: Optional[str] = Field(default=None, description="Timestamp of recent board synchronization")
    caching_note: Optional[str] = Field(default=None, description="Caching and synchronization performance note")
    executive_insights: Optional[ExecutiveInsightReport] = Field(default=None, description="Detailed insight model")
    computed_analytics: Optional[Dict[str, Any]] = Field(default=None, description="Direct analytics payload")
    data_lineage: Optional[Dict[str, Any]] = Field(default=None, description="Audit trail and latency metadata")


# =====================================================================
# System Metadata & Health Endpoints
# =====================================================================

@app.get("/", tags=["System"])
def root():
    """Service metadata, pipeline architecture, and sample queries."""
    return {
        "service": "AI Business Intelligence Agent",
        "status": "operational",
        "data_sources": [
            "monday.com Deals Board",
            "monday.com Work Orders Board"
        ],
        "supported_intents": ["pipeline", "revenue", "delays", "general_query"],
        "pipeline_stages": [
            "1. Query Ingestion & Validation",
            "2. Query Understanding (Intent & Entity Extraction)",
            "3. Dynamic monday.com GraphQL Ingestion",
            "4. Data Sanitization & Quality Assessment",
            "5. Deterministic Business Logic Execution",
            "6. Executive Insight & Reasoning Generation",
            "7. Structured JSON Response Assembly"
        ],
        "sample_queries": [
            "What is our total pipeline summary and win rate for Q3 in energy?",
            "Which deals or work orders are delayed or stuck?",
            "What is our projected revenue forecast for this quarter in tech?",
            "Show me top deals over $100k for Alice"
        ]
    }


@app.get("/health", tags=["System"])
def health_check():
    """Health check for service monitoring."""
    return {
        "service": "AI Business Intelligence Agent",
        "status": "healthy",
        "timestamp": time.time()
    }


# =====================================================================
# Main Refactored 7-Step /query Endpoint
# =====================================================================

@app.post("/query", response_model=QueryResponse, tags=["Business Intelligence"])
def handle_bi_query(request: QueryRequest):
    """
    Main 7-Step Conversational Business Intelligence Pipeline.
    """
    start_time = time.time()
    user_query = request.query.strip()

    # -------------------------------------------------------------
    # Step 1: Validate Query Ingestion
    # -------------------------------------------------------------
    if not user_query:
        logger.warning("Step 1/7 | Empty query received.")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query cannot be empty. Please provide a natural language business question."
        )

    logger.info(f"Step 1/7 | Received query: '{user_query}'")

    try:
        # -------------------------------------------------------------
        # Step 2: Query Understanding (Intent + Entities)
        # -------------------------------------------------------------
        parsed: ParsedQuery = parse_user_query(user_query)
        intent = parsed.intent
        entities = parsed.entities.model_dump()

        # Apply any explicit user overrides from request payload
        if request.custom_filters:
            entities.update(request.custom_filters)

        query_understanding = QueryUnderstanding(
            original_query=user_query,
            interpreted_as=QueryInterpretedAs(
                intent=intent,
                sector=entities.get("sector"),
                time_range=entities.get("time_range")
            )
        )

        logger.info(
            f"Step 2/7 | Parsed Intent: '{intent}' (Confidence: {parsed.confidence:.2f}) "
            f"| Entities: sector={entities.get('sector')}, time_range={entities.get('time_range')}"
        )

        # -------------------------------------------------------------
        # Step 3: Fetch Data dynamically from monday.com GraphQL API
        # -------------------------------------------------------------
        raw_payload = fetch_deals_and_work_orders(force_refresh=request.force_refresh)
        data_source = raw_payload.get("source", "unknown")
        logger.info(f"Step 3/7 | Ingested data dynamically from source: '{data_source}'")

        # -------------------------------------------------------------
        # Step 4: Clean & Normalize Data + Calculate Data Quality Report
        # -------------------------------------------------------------
        cleaned_bundle = prepare_bi_dataset(raw_payload)
        deals_df = cleaned_bundle["deals_df"]
        wo_df = cleaned_bundle["work_orders_df"]
        raw_quality = cleaned_bundle.get("data_quality", {})

        data_quality_report = DataQualityReport(
            score=raw_quality.get("score", 0.95),
            missing_fields=raw_quality.get("missing_fields", []),
            warning=raw_quality.get("warning", "Some records had missing values which may affect insights"),
            overall_quality_score=raw_quality.get("overall_quality_score", 95.0)
        )

        # Calculate explainable confidence based on data quality (Formula: score * 0.9)
        calculated_confidence = round(float(data_quality_report.score) * 0.9, 2)

        logger.info(
            f"Step 4/7 | Data cleaned: {len(deals_df)} deals, {len(wo_df)} work orders "
            f"| Data Quality Score: {data_quality_report.score} | Confidence: {calculated_confidence}"
        )

        # -------------------------------------------------------------
        # Step 5 & 6: Execute Business Logic & Generate Insights + Reasoning
        # -------------------------------------------------------------
        computed_analytics: Dict[str, Any] = {}
        insights_report: ExecutiveInsightReport

        q_low = user_query.lower()

        if intent == "delays":
            if any(w in q_low for w in ["work order", "delivery", "cost overrun", "fulfillment", "execution"]):
                # Cross-Board Fulfillment Bottlenecks
                bottlenecks = analyze_fulfillment_bottlenecks(deals_df, wo_df)
                computed_analytics = bottlenecks
                legacy_insight = generate_fulfillment_insight(bottlenecks)
                insights_report = ExecutiveInsightReport(
                    headline=legacy_insight.headline,
                    human_readable_explanation=legacy_insight.summary,
                    insight_reasoning=legacy_insight.insight_reasoning,
                    business_risks=[legacy_insight.root_cause_analysis],
                    business_opportunities=["Implement stricter budget controls and delivery checkpoints."],
                    data_quality_warnings=[data_quality_report.warning] if data_quality_report.missing_fields else [],
                    recommended_actions=legacy_insight.recommended_actions,
                    metrics_snapshot=legacy_insight.key_metrics
                )
            else:
                # Sales Pipeline Stuck Deals
                stuck_data = detect_stuck_deals(deals_df, inactivity_threshold_days=30)
                computed_analytics = stuck_data
                legacy_insight = generate_stuck_deals_insight(stuck_data)
                insights_report = ExecutiveInsightReport(
                    headline=legacy_insight.headline,
                    human_readable_explanation=legacy_insight.summary,
                    insight_reasoning=legacy_insight.insight_reasoning,
                    business_risks=[legacy_insight.root_cause_analysis],
                    business_opportunities=["Re-engage overdue prospects with revised commercial terms."],
                    data_quality_warnings=[data_quality_report.warning] if data_quality_report.missing_fields else [],
                    recommended_actions=legacy_insight.recommended_actions,
                    metrics_snapshot=legacy_insight.key_metrics
                )

        elif intent == "revenue":
            # Weighted Revenue Forecast
            forecast_data = calculate_revenue_forecast(deals_df)
            computed_analytics = forecast_data
            legacy_insight = generate_forecast_insight(forecast_data)
            insights_report = ExecutiveInsightReport(
                headline=legacy_insight.headline,
                human_readable_explanation=legacy_insight.summary,
                insight_reasoning=legacy_insight.insight_reasoning,
                business_risks=[legacy_insight.root_cause_analysis],
                business_opportunities=[
                    f"Weighted upside of ${forecast_data['weighted_projected_revenue'] - forecast_data['closed_won_revenue']:,.0f} from open negotiations."
                ],
                data_quality_warnings=[data_quality_report.warning] if data_quality_report.missing_fields else [],
                recommended_actions=legacy_insight.recommended_actions,
                metrics_snapshot=forecast_data
            )

        elif intent == "pipeline" and any(w in q_low for w in ["top deal", "largest", "biggest", "leader"]):
            # Top Performing Opportunities
            top_deals = get_top_performing_deals(deals_df, limit=5)
            computed_analytics = {"top_deals": top_deals}
            legacy_insight = generate_top_deals_insight(top_deals)
            insights_report = ExecutiveInsightReport(
                headline=legacy_insight.headline,
                human_readable_explanation=legacy_insight.summary,
                insight_reasoning=legacy_insight.insight_reasoning,
                business_risks=[legacy_insight.root_cause_analysis],
                business_opportunities=["Executive sponsorship on top 3 deals to accelerate signoff."],
                data_quality_warnings=[data_quality_report.warning] if data_quality_report.missing_fields else [],
                recommended_actions=legacy_insight.recommended_actions,
                metrics_snapshot=legacy_insight.key_metrics
            )

        else:
            # Default: Pipeline Summary & Health
            pipeline_res = analyze_pipeline(
                deals_df,
                sector=entities.get("sector"),
                time_range=entities.get("time_range"),
                owner=entities.get("owner"),
                min_value=entities.get("min_value")
            )
            computed_analytics = pipeline_res
            insights_report = generate_business_insights(
                total_pipeline_value=pipeline_res["summary_metrics"]["total_pipeline_value"],
                stage_distribution=pipeline_res["stage_distribution"],
                data_quality_score=raw_quality
            )

        logger.info(f"Step 5/7 & 6/7 | Executed analytics & generated insights: '{insights_report.headline}'")

        # -------------------------------------------------------------
        # Step 7: Assemble Final Structured JSON Response
        # -------------------------------------------------------------
        latency_ms = round((time.time() - start_time) * 1000, 2)
        lineage = {
            "deals_analyzed_count": len(deals_df),
            "work_orders_analyzed_count": len(wo_df),
            "data_source": data_source,
            "cache_bypassed": request.force_refresh,
            "execution_latency_ms": latency_ms,
            "parser_metadata": parsed.metadata
        }

        data_sources_list = [
            "monday.com Deals Board",
            "monday.com Work Orders Board"
        ]
        last_sync = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        caching_note_msg = (
            "In-memory TTL cache active (300s). Data fetched dynamically via monday.com GraphQL API v2."
            if not request.force_refresh
            else "Cache bypassed: Fresh GraphQL fetch completed from monday.com."
        )

        business_results = BusinessResults(
            intent=intent,
            headline=insights_report.headline,
            explanation=insights_report.human_readable_explanation,
            business_risks=insights_report.business_risks,
            business_opportunities=insights_report.business_opportunities,
            recommended_actions=insights_report.recommended_actions,
            computed_analytics=computed_analytics,
            metrics_snapshot=insights_report.metrics_snapshot
        )

        logger.info(f"Step 7/7 | Final response generated in {latency_ms}ms.")

        return QueryResponse(
            service="AI Business Intelligence Agent",
            status="success",
            query_understanding=query_understanding,
            data_sources=data_sources_list,
            data_quality=data_quality_report,
            business_results=business_results,
            insight_reasoning=insights_report.insight_reasoning,
            confidence=calculated_confidence,
            # Backwards-compatibility aliases:
            query=user_query,
            intent=intent,
            last_sync_time=last_sync,
            caching_note=caching_note_msg,
            executive_insights=insights_report,
            computed_analytics=computed_analytics,
            data_lineage=lineage
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Pipeline failure during query processing: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal BI Processing Error",
                "message": str(e),
                "query": user_query
            }
        )
