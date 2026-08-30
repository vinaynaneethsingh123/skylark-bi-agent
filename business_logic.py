"""
business_logic.py
=================
Core Business Intelligence and Analytical Calculation Engine.

Implements:
1. Pipeline Analysis:
   - Sector and Time Range filtering
   - Total pipeline value, win rate, and average contract size
   - Comprehensive stage distribution breakdown (% of value, % of count)

2. Stuck Deals Detection:
   - Identifies deals not updated for an extended period (inactivity threshold)
   - Flags overdue target close dates and missing pipeline valuations
   - Computes total revenue at risk

3. Cross-Board Fulfillment Bottlenecks & Revenue Forecasting:
   - Cross-analyzes Deals against Work Orders for delivery lag and margin erosion
   - Computes stage-weighted pipeline forecasts
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple


# =====================================================================
# 1. Date & Time Range Helper
# =====================================================================

def parse_time_range_bounds(time_range: str, ref_date: datetime) -> Tuple[Optional[str], Optional[str]]:
    """
    Translates temporal expressions into (start_date, end_date) date bounds.
    """
    tr = time_range.lower().strip()
    year = ref_date.year
    month = ref_date.month

    if "this month" in tr:
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year + 1, 1, 1) - timedelta(days=1)
        else:
            end = datetime(year, month + 1, 1) - timedelta(days=1)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    elif "last month" in tr:
        if month == 1:
            start = datetime(year - 1, 12, 1)
            end = datetime(year, 1, 1) - timedelta(days=1)
        else:
            start = datetime(year, month - 1, 1)
            end = datetime(year, month, 1) - timedelta(days=1)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    elif "this quarter" in tr or "q3" in tr:  # July - September
        start = datetime(year, 7, 1)
        end = datetime(year, 9, 30)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    elif "last quarter" in tr or "q2" in tr:  # April - June
        start = datetime(year, 4, 1)
        end = datetime(year, 6, 30)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    elif "last 30 days" in tr:
        start = ref_date - timedelta(days=30)
        end = ref_date
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    elif "this year" in tr or "ytd" in tr:
        start = datetime(year, 1, 1)
        end = ref_date
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    return None, None


# =====================================================================
# 2. Pipeline Analysis Function
# =====================================================================

def analyze_pipeline(
    deals_df: pd.DataFrame,
    sector: Optional[str] = None,
    time_range: Optional[str] = None,
    owner: Optional[str] = None,
    min_value: Optional[float] = None,
    as_of_date: str = "2026-08-30"
) -> Dict[str, Any]:
    """
    Performs multidimensional pipeline analysis:
    - Filters by sector, time range, owner, and min deal value
    - Calculates total pipeline value, won value, win rate, avg deal size
    - Computes complete stage distribution with value and volume percentages
    """
    if deals_df.empty:
        return {
            "applied_filters": {"sector": sector, "time_range": time_range},
            "summary_metrics": {
                "total_deals": 0,
                "total_pipeline_value": 0.0,
                "won_deals_count": 0,
                "won_value": 0.0,
                "win_rate_percent": 0.0,
                "average_deal_size": 0.0
            },
            "stage_distribution": []
        }

    df = deals_df.copy()
    ref_dt = datetime.strptime(as_of_date, "%Y-%m-%d")

    # 1. Filter by Sector
    if sector and "sector" in df.columns:
        df = df[df["sector"].str.contains(sector, case=False, na=False)]

    # 2. Filter by Owner
    if owner and "owner" in df.columns:
        df = df[df["owner"].str.contains(owner, case=False, na=False)]

    # 3. Filter by Minimum Value
    if min_value is not None and "deal_value" in df.columns:
        df = df[df["deal_value"] >= min_value]

    # 4. Filter by Time Range (using close_date)
    if time_range and "close_date" in df.columns:
        start_bound, end_bound = parse_time_range_bounds(time_range, ref_dt)
        if start_bound and end_bound:
            df = df[(df["close_date"] >= start_bound) & (df["close_date"] <= end_bound)]

    # Compute Core Metrics
    total_deals = len(df)
    total_pipeline_val = float(df["deal_value"].sum()) if not df.empty and "deal_value" in df.columns else 0.0

    won_mask = df["stage"].str.lower().str.contains("won", na=False) if "stage" in df.columns else pd.Series([False]*total_deals)
    won_deals = df[won_mask]
    won_count = len(won_deals)
    won_value = float(won_deals["deal_value"].sum()) if not won_deals.empty else 0.0

    win_rate = round((won_count / total_deals * 100), 1) if total_deals > 0 else 0.0
    avg_deal_size = round(total_pipeline_val / total_deals, 2) if total_deals > 0 else 0.0

    # Stage Distribution Breakdown
    stage_distribution = []
    if "stage" in df.columns and not df.empty:
        stage_groups = df.groupby("stage").agg(
            deal_count=("deal_id", "count"),
            total_value=("deal_value", "sum")
        ).reset_index()

        for _, row in stage_groups.iterrows():
            stg_count = int(row["deal_count"])
            stg_val = float(row["total_value"])
            val_pct = round((stg_val / total_pipeline_val * 100), 1) if total_pipeline_val > 0 else 0.0
            count_pct = round((stg_count / total_deals * 100), 1) if total_deals > 0 else 0.0

            stage_distribution.append({
                "stage": str(row["stage"]),
                "deal_count": stg_count,
                "total_value": stg_val,
                "percentage_of_value": val_pct,
                "percentage_of_deals": count_pct
            })

    return {
        "applied_filters": {
            "sector": sector,
            "time_range": time_range,
            "owner": owner,
            "min_value": min_value
        },
        "summary_metrics": {
            "total_deals": total_deals,
            "total_pipeline_value": total_pipeline_val,
            "won_deals_count": won_count,
            "won_value": won_value,
            "win_rate_percent": win_rate,
            "average_deal_size": avg_deal_size
        },
        "stage_distribution": stage_distribution
    }


# Helper alias for backwards-compatibility
def calculate_pipeline_metrics(deals_df: pd.DataFrame, filters: Dict[str, Any] = None) -> Dict[str, Any]:
    f = filters or {}
    result = analyze_pipeline(
        deals_df,
        sector=f.get("sector"),
        time_range=f.get("time_range"),
        owner=f.get("owner"),
        min_value=f.get("min_value")
    )
    flat = {**result["summary_metrics"], "stage_breakdown": result["stage_distribution"]}
    return flat


# =====================================================================
# 3. Stuck Deals Detection Function
# =====================================================================

def detect_stuck_deals(
    deals_df: pd.DataFrame,
    inactivity_threshold_days: int = 30,
    as_of_date: str = "2026-08-30"
) -> Dict[str, Any]:
    """
    Identifies stalled, aging, or at-risk deals in the pipeline:
    - Deal not updated for >= inactivity_threshold_days
    - Open deal with a target close_date that is past due
    - Deal missing estimated contract value or critical dates
    """
    if deals_df.empty:
        return {
            "stuck_deals_count": 0,
            "total_at_risk_value": 0.0,
            "percentage_pipeline_at_risk": 0.0,
            "stuck_deals": []
        }

    df = deals_df.copy()
    ref_dt = datetime.strptime(as_of_date, "%Y-%m-%d")

    # Filter out closed deals (Won or Lost)
    open_deals = df[~df["stage"].astype(str).str.lower().str.contains("won|lost", na=False)].copy()

    total_pipeline_val = float(df["deal_value"].sum()) if "deal_value" in df.columns else 0.0
    stuck_records = []
    total_at_risk_value = 0.0

    for _, row in open_deals.iterrows():
        is_stuck = False
        reasons = []
        days_inactive = 0
        days_overdue = 0

        # Check 1: Inactivity (updated_at)
        updated_str = row.get("updated_at")
        if updated_str:
            try:
                up_dt = datetime.strptime(str(updated_str)[:10], "%Y-%m-%d")
                days_inactive = (ref_dt - up_dt).days
                if days_inactive >= inactivity_threshold_days:
                    is_stuck = True
                    reasons.append(f"Inactive for {days_inactive} days (Threshold: {inactivity_threshold_days}d)")
            except Exception:
                pass

        # Check 2: Overdue Close Date
        close_str = row.get("close_date")
        if close_str:
            try:
                close_dt = datetime.strptime(str(close_str)[:10], "%Y-%m-%d")
                if close_dt < ref_dt:
                    days_overdue = (ref_dt - close_dt).days
                    is_stuck = True
                    reasons.append(f"Target close date overdue by {days_overdue} days ({close_str})")
            except Exception:
                pass
        else:
            is_stuck = True
            reasons.append("Missing target close date")

        # Check 3: Missing Value
        val = float(row.get("deal_value", 0.0))
        if val == 0.0:
            is_stuck = True
            reasons.append("Missing deal valuation ($0.00)")

        if is_stuck:
            total_at_risk_value += val
            stuck_records.append({
                "deal_id": str(row.get("deal_id", "Unknown")),
                "deal_name": str(row.get("deal_name", "Untitled Deal")),
                "stage": str(row.get("stage", "Unknown")),
                "sector": str(row.get("sector", "Unknown")),
                "owner": str(row.get("owner", "Unassigned")),
                "deal_value": val,
                "days_inactive": days_inactive,
                "days_overdue": days_overdue,
                "reasons": reasons
            })

    at_risk_pct = round((total_at_risk_value / total_pipeline_val * 100), 1) if total_pipeline_val > 0 else 0.0

    return {
        "stuck_deals_count": len(stuck_records),
        "total_at_risk_value": total_at_risk_value,
        "percentage_pipeline_at_risk": at_risk_pct,
        "stuck_deals": stuck_records
    }


# =====================================================================
# 4. Cross-Board Fulfillment & Revenue Forecast
# =====================================================================

def analyze_fulfillment_bottlenecks(deals_df: pd.DataFrame, wo_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Cross-board analytics: Matches Deals with Work Orders to detect:
    - Delayed/Blocked delivery statuses
    - Cost overruns (actual_cost > cost_budget)
    - Net margin retention (deal_value - actual_cost)
    """
    if wo_df.empty or deals_df.empty:
        return {
            "delayed_work_orders_count": 0,
            "total_cost_overrun": 0.0,
            "bottlenecks": []
        }

    merged = pd.merge(wo_df, deals_df, on="deal_id", how="left", suffixes=("_wo", "_deal"))
    
    bottlenecks = []
    total_cost_overrun = 0.0

    for _, row in merged.iterrows():
        status = str(row.get("status", ""))
        cost_budget = float(row.get("cost_budget", 0.0))
        actual_cost = float(row.get("actual_cost", 0.0))
        deal_val = float(row.get("deal_value", 0.0))
        
        overrun = max(0.0, actual_cost - cost_budget)
        total_cost_overrun += overrun
        
        is_bottleneck = ("block" in status.lower()) or ("delay" in status.lower()) or (overrun > 0)

        if is_bottleneck:
            margin = deal_val - actual_cost
            bottlenecks.append({
                "wo_id": str(row.get("wo_id")),
                "wo_name": str(row.get("wo_name")),
                "associated_deal": str(row.get("deal_name", "Unlinked Deal")),
                "status": status,
                "assigned_team": str(row.get("team", "Unassigned")),
                "budget": cost_budget,
                "actual_cost": actual_cost,
                "cost_overrun": overrun,
                "retained_margin": margin,
                "delivery_date": str(row.get("delivery_date", "None"))
            })

    return {
        "delayed_work_orders_count": len(bottlenecks),
        "total_cost_overrun": total_cost_overrun,
        "bottlenecks": bottlenecks
    }


def calculate_revenue_forecast(deals_df: pd.DataFrame) -> Dict[str, Any]:
    """Calculates weighted revenue forecast by stage probability."""
    stage_weights = {
        "Closed-Won": 1.0,
        "Negotiation": 0.75,
        "Proposal Sent": 0.40,
        "Discovery": 0.15,
        "Closed-Lost": 0.0
    }

    if deals_df.empty:
        return {
            "closed_won_revenue": 0.0,
            "total_unweighted_pipeline": 0.0,
            "weighted_projected_revenue": 0.0,
            "forecast_confidence_ratio": 0.0
        }

    df = deals_df.copy()
    df["probability"] = df["stage"].map(lambda s: stage_weights.get(s, 0.20))
    df["weighted_value"] = df["deal_value"] * df["probability"]

    won_rev = float(df[df["stage"] == "Closed-Won"]["deal_value"].sum())
    pipeline_val = float(df["deal_value"].sum())
    weighted_forecast = float(df["weighted_value"].sum())

    return {
        "closed_won_revenue": won_rev,
        "total_unweighted_pipeline": pipeline_val,
        "weighted_projected_revenue": round(weighted_forecast, 2),
        "forecast_confidence_ratio": round((weighted_forecast / pipeline_val * 100), 1) if pipeline_val > 0 else 0.0
    }


def get_top_performing_deals(deals_df: pd.DataFrame, limit: int = 5) -> List[Dict[str, Any]]:
    """Returns top N deals sorted by deal value."""
    if deals_df.empty:
        return []
    top = deals_df.sort_values(by="deal_value", ascending=False).head(limit)
    return [
        {
            "deal_id": str(r["deal_id"]),
            "deal_name": str(r["deal_name"]),
            "deal_value": float(r["deal_value"]),
            "stage": str(r["stage"]),
            "sector": str(r.get("sector", "Unknown")),
            "owner": str(r["owner"])
        }
        for _, r in top.iterrows()
    ]
