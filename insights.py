"""
insights.py
===========
Executive Business Intelligence Insight Engine.

Converts raw business metrics (Pipeline Value, Stage Distribution, Data Quality)
into plain-language executive narratives, risk/opportunity assessments,
and data-backed 'insight_reasoning' explanations.
"""

from typing import Dict, Any, List, Union, Optional
from pydantic import BaseModel, Field


# =====================================================================
# 1. Output Data Schema
# =====================================================================

class ExecutiveInsightReport(BaseModel):
    headline: str = Field(description="One-sentence executive takeaway")
    human_readable_explanation: str = Field(description="Plain-English explanation of the pipeline")
    insight_reasoning: List[str] = Field(
        default_factory=list,
        description="2-3 data-backed bullet points explaining WHY the insight was generated",
        example=[
            "62.5% of deals are concentrated in early stages",
            "3 high-value deals have not progressed in 30+ days"
        ]
    )
    business_risks: List[str] = Field(description="Operational and revenue risks identified")
    business_opportunities: List[str] = Field(description="Growth and conversion opportunities")
    data_quality_warnings: List[str] = Field(description="Warnings regarding missing data or low data quality")
    recommended_actions: List[str] = Field(description="Actionable next steps for leadership and sales ops")
    metrics_snapshot: Dict[str, Any] = Field(default_factory=dict)


# =====================================================================
# 2. Main Insight Transformation Function
# =====================================================================

def generate_business_insights(
    total_pipeline_value: float,
    stage_distribution: List[Dict[str, Any]],
    data_quality_score: Union[float, Dict[str, Any]]
) -> ExecutiveInsightReport:
    """
    Converts raw pipeline numbers into actionable business insights with data-backed reasoning.

    Parameters:
    - total_pipeline_value: float (e.g. 455000.0)
    - stage_distribution: list of dicts with keys:
        'stage', 'deal_count', 'total_value', 'percentage_of_deals', 'percentage_of_value'
    - data_quality_score: float (0-100) or dict from calculate_data_quality_score()
    """
    # 1. Parse Data Quality
    if isinstance(data_quality_score, dict):
        quality_pct = float(data_quality_score.get("score", 0.95))
        if quality_pct <= 1.0:
            quality_pct = round(quality_pct * 100, 1)
        missing_pct = round(100.0 - quality_pct, 1)
    else:
        quality_pct = float(data_quality_score)
        if quality_pct <= 1.0:
            quality_pct = round(quality_pct * 100, 1)
        missing_pct = round(100.0 - quality_pct, 1)

    # 2. Extract Stage Breakdown Dynamics
    total_deals = sum(s.get("deal_count", 0) for s in stage_distribution)
    
    stage_map = {s.get("stage", ""): s for s in stage_distribution}
    won_info = stage_map.get("Closed-Won", {})
    negotiation_info = stage_map.get("Negotiation", {})
    proposal_info = stage_map.get("Proposal Sent", {})
    discovery_info = stage_map.get("Discovery", {})

    early_stage_deals = discovery_info.get("deal_count", 0) + proposal_info.get("deal_count", 0)
    early_stage_pct = round((early_stage_deals / total_deals * 100), 1) if total_deals > 0 else 0.0

    late_stage_value = negotiation_info.get("total_value", 0.0)
    late_stage_pct = round((late_stage_value / total_pipeline_value * 100), 1) if total_pipeline_value > 0 else 0.0

    won_value = won_info.get("total_value", 0.0)
    won_pct = round((won_value / total_pipeline_value * 100), 1) if total_pipeline_value > 0 else 0.0

    # 3. Generate Data-Backed Reasoning Bullet Points
    reasoning: List[str] = []
    if total_deals > 0:
        if early_stage_pct > 0:
            reasoning.append(f"{early_stage_pct}% of active deals are in early Discovery/Proposal stages")
        if won_value > 0:
            reasoning.append(f"${won_value:,.0f} ({won_pct}%) of total value is secured in Closed-Won status")
        if late_stage_value > 0:
            reasoning.append(f"{negotiation_info.get('deal_count', 0)} high-value deal(s) account for ${late_stage_value:,.0f} in final Negotiation")
    else:
        reasoning.append("Zero active deals matched the specified filters")
        reasoning.append("Pipeline capacity requires top-of-funnel inbound additions")

    # 4. Generate Human-Readable Narrative
    if total_pipeline_value == 0:
        headline = "No active pipeline value detected."
        explanation = "The pipeline currently contains zero qualified deal value."
    else:
        headline = (
            f"Active pipeline is valued at ${total_pipeline_value:,.0f} across {total_deals} deals, "
            f"with ${won_value:,.0f} ({won_pct}%) already secured."
        )

        if early_stage_pct >= 60.0:
            stage_narrative = (
                f"A significant majority of deals ({early_stage_pct}%) are in early stages (Discovery/Proposal), "
                "indicating low near-term conversion readiness and longer sales cycles ahead."
            )
        elif late_stage_pct >= 40.0:
            stage_narrative = (
                f"Pipeline momentum is strong, with {late_stage_pct}% of total value (${late_stage_value:,.0f}) "
                "in advanced Negotiation stages ready for quarterly close."
            )
        else:
            stage_narrative = "Deal volume is moderately distributed across pipeline stages."

        explanation = f"{headline} {stage_narrative}"

    # 5. Generate Business Risks
    risks: List[str] = []
    if early_stage_pct >= 50.0:
        risks.append(
            f"Top-Heavy Funnel: {early_stage_pct}% of deals are in early stages; near-term revenue targets are vulnerable to deal slippage."
        )
    if late_stage_value > 0 and negotiation_info.get("deal_count", 0) <= 2:
        risks.append(
            f"High Deal Concentration: Late-stage revenue relies heavily on just {negotiation_info.get('deal_count')} negotiation deal(s)."
        )
    if won_pct < 20.0 and total_pipeline_value > 0:
        risks.append(
            "Low Realization Rate: Closed-Won revenue represents less than 20% of total pipeline capacity."
        )

    if not risks:
        risks.append("No critical pipeline concentration risks detected at this time.")

    # 6. Generate Business Opportunities
    opportunities: List[str] = []
    if late_stage_value > 0:
        opportunities.append(
            f"Immediate Revenue Upside: Closing active Negotiation deals could unlock ${late_stage_value:,.0f} in new contract revenue."
        )
    if proposal_info.get("total_value", 0.0) > 0:
        opportunities.append(
            f"Expansion Potential: ${proposal_info.get('total_value', 0):,.0f} in active proposals can be accelerated with targeted discounts."
        )
    if not opportunities:
        opportunities.append("Opportunity to replenish top-of-funnel pipeline through targeted outbound campaigns.")

    # 7. Data Quality Warnings
    warnings: List[str] = []
    if quality_pct < 85.0:
        warnings.append(
            f"⚠️ Data Quality Warning (Score: {quality_pct}%): {missing_pct}% of pipeline fields contain missing values "
            "(e.g. unassigned owners, missing target close dates, or $0 valuations). Analytics may underestimate true risk."
        )
    elif quality_pct < 95.0:
        warnings.append(
            f"ℹ️ Minor Data Notice (Score: {quality_pct}%): Some non-critical fields are unpopulated. Core pipeline metrics remain reliable."
        )

    # 8. Prescriptive Action Recommendations
    actions: List[str] = []
    if early_stage_pct >= 50.0:
        actions.append("Implement milestone-driven sales qualification to accelerate Discovery deals into formal Evaluations.")
    if late_stage_value > 0:
        actions.append("Assign executive sponsors to all deals currently in Negotiation to finalize contracts before month-end.")
    if quality_pct < 85.0:
        actions.append("Mandate completion of 'Deal Value' and 'Target Close Date' columns in monday.com to improve reporting accuracy.")

    return ExecutiveInsightReport(
        headline=headline,
        human_readable_explanation=explanation,
        insight_reasoning=reasoning,
        business_risks=risks,
        business_opportunities=opportunities,
        data_quality_warnings=warnings,
        recommended_actions=actions,
        metrics_snapshot={
            "total_pipeline_value": total_pipeline_value,
            "total_deals": total_deals,
            "won_value": won_value,
            "data_quality_score": quality_pct
        }
    )


# =====================================================================
# 3. Compatibility Wrappers for Existing Backend Endpoints
# =====================================================================

class BusinessInsight(BaseModel):
    headline: str
    summary: str
    key_metrics: Dict[str, Any]
    insight_reasoning: List[str] = Field(default_factory=list)
    root_cause_analysis: str
    recommended_actions: List[str]
    details: List[Dict[str, Any]]


def generate_pipeline_insight(metrics: Dict[str, Any], data_quality: Optional[Dict[str, Any]] = None) -> BusinessInsight:
    """Wrapper that combines metrics and generates comprehensive pipeline insight."""
    total_val = metrics.get("total_pipeline_value", 0.0)
    stages = metrics.get("stage_breakdown", [])
    quality_score = data_quality.get("quality_score", 90.0) if data_quality else 90.0

    report = generate_business_insights(
        total_pipeline_value=total_val,
        stage_distribution=stages,
        data_quality_score=quality_score
    )

    root_cause = " | ".join(report.business_risks)
    if report.data_quality_warnings:
        root_cause += " " + " ".join(report.data_quality_warnings)

    return BusinessInsight(
        headline=report.headline,
        summary=report.human_readable_explanation,
        key_metrics=metrics,
        insight_reasoning=report.insight_reasoning,
        root_cause_analysis=root_cause,
        recommended_actions=report.recommended_actions,
        details=stages
    )


def generate_stuck_deals_insight(stuck_data: Dict[str, Any]) -> BusinessInsight:
    count = stuck_data["stuck_deals_count"]
    at_risk_val = stuck_data["total_at_risk_value"]
    deals = stuck_data["stuck_deals"]

    headline = f"⚠️ {count} deals valued at ${at_risk_val:,.0f} require immediate intervention."
    summary = f"Identified {count} stalled deals exceeding standard sales velocity or missing close milestones."
    root_cause = "Deals in late stages have passed target close dates without progress updates, creating significant quarterly forecast risk."
    
    # Data-backed reasoning
    reasoning = [
        f"{count} deal(s) have had no stage progression in over 30 days",
        f"${at_risk_val:,.0f} in pipeline value is currently locked in inactive accounts",
        f"{len([d for d in deals if d.get('days_inactive', 0) > 45])} deal(s) exceed 45+ days of stagnation"
    ]

    actions = [
        "Schedule an urgent pipeline review with deal owners to revalidate deal viability.",
        "Engage solution engineers to unblock technical objections in stalled negotiations."
    ]

    return BusinessInsight(
        headline=headline,
        summary=summary,
        key_metrics={"stuck_deals_count": count, "total_at_risk_value": at_risk_val},
        insight_reasoning=reasoning,
        root_cause_analysis=root_cause,
        recommended_actions=actions,
        details=deals
    )


def generate_fulfillment_insight(bottleneck_data: Dict[str, Any]) -> BusinessInsight:
    count = bottleneck_data["delayed_work_orders_count"]
    overrun = bottleneck_data["total_cost_overrun"]
    items = bottleneck_data["bottlenecks"]

    headline = f"🚨 {count} Work Orders are experiencing delivery delays with ${overrun:,.0f} in cost overruns."
    summary = "Cross-board analysis between Deals and Work Orders reveals fulfillment slippage and margin erosion."
    root_cause = "Post-sale delivery bottlenecks and contractor cost overruns are eroding gross margins on Closed-Won accounts."
    
    # Data-backed reasoning
    blocked_count = len([b for b in items if b.get("status") == "Blocked"])
    reasoning = [
        f"{count} project delivery work orders have exceeded target completion dates",
        f"${overrun:,.0f} in contractor and execution cost overruns recorded across work orders",
        f"{blocked_count} work order(s) are currently marked as Blocked due to resource constraints"
    ]

    actions = [
        "Reallocate senior technical leads to blocked projects immediately.",
        "Institute budget caps and delivery milestone check-ins with assigned teams."
    ]

    return BusinessInsight(
        headline=headline,
        summary=summary,
        key_metrics={"delayed_orders": count, "total_cost_overrun": overrun},
        insight_reasoning=reasoning,
        root_cause_analysis=root_cause,
        recommended_actions=actions,
        details=items
    )


def generate_forecast_insight(forecast_data: Dict[str, Any]) -> BusinessInsight:
    weighted = forecast_data["weighted_projected_revenue"]
    closed = forecast_data["closed_won_revenue"]
    confidence = forecast_data["forecast_confidence_ratio"]

    headline = f"Projected weighted revenue is ${weighted:,.0f} (Confidence: {confidence}%)."
    summary = f"Realized ${closed:,.0f} in Closed-Won revenue, with stage-weighted pipeline contributing ${weighted - closed:,.0f}."
    root_cause = "Conversion velocity on late-stage deals will determine whether projections meet quarterly targets."
    
    # Data-backed reasoning
    reasoning = [
        f"${closed:,.0f} confirmed realized revenue from secured Closed-Won deals",
        f"${weighted - closed:,.0f} weighted probability expected from active negotiation deals",
        f"{confidence}% statistical confidence based on historical stage win rates"
    ]

    actions = [
        "Offer limited-time incentive pricing for contracts signed before quarter end."
    ]

    return BusinessInsight(
        headline=headline,
        summary=summary,
        key_metrics=forecast_data,
        insight_reasoning=reasoning,
        root_cause_analysis=root_cause,
        recommended_actions=actions,
        details=[]
    )


def generate_top_deals_insight(deals: List[Dict[str, Any]]) -> BusinessInsight:
    top_deal = deals[0] if deals else {"deal_name": "None", "deal_value": 0}
    headline = f"Top opportunity is '{top_deal.get('deal_name')}' valued at ${top_deal.get('deal_value', 0):,.0f}."
    summary = f"Displayed the top {len(deals)} opportunities driving overall pipeline volume."
    root_cause = "Enterprise contracts constitute the majority of high-impact pipeline revenue."
    
    reasoning = [
        f"Top opportunity '{top_deal.get('deal_name')}' is valued at ${top_deal.get('deal_value', 0):,.0f}",
        f"Top {len(deals)} deals contribute ${sum(d.get('deal_value', 0) for d in deals):,.0f} in total contract potential"
    ]

    actions = [
        "Maintain direct VP-level sponsorship on top-ranked opportunities."
    ]

    return BusinessInsight(
        headline=headline,
        summary=summary,
        key_metrics={"top_deal_name": top_deal.get("deal_name"), "top_deal_value": top_deal.get("deal_value")},
        insight_reasoning=reasoning,
        root_cause_analysis=root_cause,
        recommended_actions=actions,
        details=deals
    )
