"""
query_parser.py
===============
Extensible Natural Language Query Parser for Business Intelligence.

Capabilities:
1. Intent Detection:
   - 'pipeline'      : Pipeline volume, deal stages, win rates, conversion.
   - 'revenue'       : Revenue forecasts, closed-won values, ARR/ACV targets.
   - 'delays'        : Stuck deals, delayed work orders, fulfillment bottlenecks, cost overruns.
   - 'general_query' : General or ambiguous operational questions.

2. Entity Extraction:
   - Sector / Industry (e.g. 'energy', 'finance', 'healthcare', 'technology', 'retail', 'manufacturing')
   - Time Range (e.g. 'this quarter', 'last month', 'next quarter', 'ytd', 'last 30 days', 'q3')
   - Thresholds & Values (e.g. '$100k', 'over 50,000')
   - Owners & Stages (e.g. 'Alice', 'Closed-Won')

3. Fallback Mechanism:
   - Fast deterministic keyword/regex engine.
   - Optional mockable LLM-style parsing fallback for complex or low-confidence queries.

4. Output:
   - Typed Pydantic object with complete JSON serialization support.
"""

import re
import json
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field


# =====================================================================
# 1. Output Data Model
# =====================================================================

class EntityBundle(BaseModel):
    sector: Optional[str] = Field(default=None, description="Industry sector (e.g. energy, finance)")
    time_range: Optional[str] = Field(default=None, description="Time range (e.g. this quarter, last month)")
    min_value: Optional[float] = Field(default=None, description="Minimum numeric monetary threshold")
    owner: Optional[str] = Field(default=None, description="Sales rep or owner name")
    stage: Optional[str] = Field(default=None, description="Normalized deal stage")
    custom_entities: Dict[str, Any] = Field(default_factory=dict, description="Any additional extracted entities")


class ParsedQuery(BaseModel):
    raw_query: str
    intent: str = Field(description="Detected intent: 'pipeline', 'revenue', 'delays', 'general_query'")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")
    entities: EntityBundle
    parsed_by: str = Field(description="Engine used: 'keyword_rule_engine' or 'llm_fallback'")
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def to_json(self, indent: int = 2) -> str:
        """Returns pretty structured JSON representation."""
        return self.model_dump_json(indent=indent)

    def to_dict(self) -> Dict[str, Any]:
        """Returns standard Python dictionary."""
        return self.model_dump()


# =====================================================================
# 2. Sector & Time Range Knowledge Dictionaries
# =====================================================================

SECTOR_KEYWORDS: Dict[str, List[str]] = {
    "energy": [
        "energy", "oil", "gas", "solar", "renewable", "renewables",
        "power", "utility", "utilities", "grid", "clean energy", "petroleum"
    ],
    "finance": [
        "finance", "financial", "banking", "bank", "fintech", "insurance",
        "wealth", "investment", "capital", "crypto", "trading"
    ],
    "healthcare": [
        "health", "healthcare", "pharma", "pharmaceutical", "biotech",
        "hospital", "medical", "clinical", "medtech", "therapeutics"
    ],
    "technology": [
        "tech", "technology", "software", "saas", "cloud", "it",
        "cyber", "cybersecurity", "ai", "hardware", "telecom"
    ],
    "retail": [
        "retail", "ecommerce", "e-commerce", "consumer", "fmcg",
        "goods", "store", "marketplace", "apparel"
    ],
    "manufacturing": [
        "manufacturing", "logistics", "supply chain", "industrial",
        "automotive", "auto", "transportation", "warehouse", "freight"
    ]
}

TIME_RANGE_PATTERNS: List[tuple[str, str]] = [
    # (regex_pattern, standardized_time_label)
    (r"\bthis\s+quarter\b|\bq[1-4]\s+current\b", "this quarter"),
    (r"\blast\s+quarter\b|\bprevious\s+quarter\b", "last quarter"),
    (r"\bnext\s+quarter\b|\bupcoming\s+quarter\b", "next quarter"),
    (r"\bthis\s+month\b|\bcurrent\s+month\b", "this month"),
    (r"\blast\s+month\b|\bprevious\s+month\b", "last month"),
    (r"\bnext\s+month\b", "next month"),
    (r"\bytd\b|\byear\s+to\s+date\b", "year to date"),
    (r"\bthis\s+year\b|\bcurrent\s+year\b", "this year"),
    (r"\blast\s+year\b|\bprevious\s+year\b", "last year"),
    (r"\blast\s+30\s+days\b|\bpast\s+30\s+days\b", "last 30 days"),
    (r"\blast\s+90\s+days\b|\bpast\s+90\s+days\b", "last 90 days"),
    (r"\bq1\b", "Q1"),
    (r"\bq2\b", "Q2"),
    (r"\bq3\b", "Q3"),
    (r"\bq4\b", "Q4"),
]

INTENT_KEYWORDS = {
    "delays": [
        "delay", "delayed", "delays", "stuck", "overdue", "bottleneck", "bottlenecks",
        "lag", "blocked", "late", "slipping", "aging", "impediment", "cost overrun",
        "cost overruns", "behind schedule", "work order", "work orders", "delivery", "fulfillment"
    ],
    "revenue": [
        "revenue", "forecast", "projected", "expected revenue", "closed won value",
        "won value", "earnings", "contract value", "arr", "acv", "sales total",
        "how much did we make", "margin", "profit"
    ],
    "pipeline": [
        "pipeline", "deals", "deal", "summary", "win rate", "conversion",
        "stage", "opportunities", "funnel", "active deals", "proposals",
        "negotiations", "top deals", "largest deals", "leader"
    ]
}


# =====================================================================
# 3. Entity Extractor Helpers
# =====================================================================

def extract_sector(text: str) -> Optional[str]:
    """Matches text against known industry sectors."""
    for sector, aliases in SECTOR_KEYWORDS.items():
        for alias in aliases:
            # Word boundary regex match to prevent substring false positives
            if re.search(r"\b" + re.escape(alias) + r"\b", text, re.IGNORECASE):
                return sector
    return None


def extract_time_range(text: str) -> Optional[str]:
    """Matches text against standardized temporal expressions."""
    for pattern, label in TIME_RANGE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return label
    return None


def extract_monetary_value(text: str) -> Optional[float]:
    """Extracts numeric thresholds like $150k, 2.5M, or 50,000."""
    match = re.search(r"\$?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(k|m|million|thousand|b|billion)?\b", text, re.IGNORECASE)
    if not match:
        return None

    raw_num = match.group(1).replace(",", "")
    unit = (match.group(2) or "").lower()

    multiplier = 1.0
    if unit in ("k", "thousand"):
        multiplier = 1_000.0
    elif unit in ("m", "million"):
        multiplier = 1_000_000.0
    elif unit in ("b", "billion"):
        multiplier = 1_000_000_000.0

    try:
        return float(raw_num) * multiplier
    except ValueError:
        return None


def extract_owner_and_stage(text: str) -> tuple[Optional[str], Optional[str]]:
    """Extracts sales rep name and stage keywords."""
    owner = None
    stage = None
    
    for rep in ["alice", "bob", "charlie", "david", "sarah"]:
        if re.search(r"\b" + rep + r"\b", text, re.IGNORECASE):
            owner = rep.capitalize()
            break

    if re.search(r"\b(won|closed won)\b", text, re.IGNORECASE):
        stage = "Closed-Won"
    elif re.search(r"\b(lost|closed lost)\b", text, re.IGNORECASE):
        stage = "Closed-Lost"
    elif re.search(r"\b(negotiat\w*)\b", text, re.IGNORECASE):
        stage = "Negotiation"
    elif re.search(r"\b(proposal\w*)\b", text, re.IGNORECASE):
        stage = "Proposal Sent"
    elif re.search(r"\b(discovery|qualif\w*)\b", text, re.IGNORECASE):
        stage = "Discovery"

    return owner, stage


# =====================================================================
# 4. Mockable LLM Fallback Parser
# =====================================================================

def llm_fallback_parser(query: str) -> ParsedQuery:
    """
    Simulated LLM-based structured parser.
    Used when keyword confidence is low or for complex semantic nuance.
    Can easily be replaced with an actual API call (e.g. Gemini / OpenAI / Anthropic).
    """
    q_lower = query.lower()

    # Determine intent semantically
    if any(w in q_lower for w in ["delay", "problem", "stuck", "bottleneck", "issue", "delivery", "cost overrun", "work order"]):
        intent = "delays"
        confidence = 0.85
    elif any(w in q_lower for w in ["money", "revenue", "forecast", "value", "profit", "sales"]):
        intent = "revenue"
        confidence = 0.85
    elif any(w in q_lower for w in ["deal", "pipeline", "stage", "win rate", "conversion"]):
        intent = "pipeline"
        confidence = 0.82
    else:
        intent = "general_query"
        confidence = 0.70

    entities = EntityBundle(
        sector=extract_sector(query),
        time_range=extract_time_range(query),
        min_value=extract_monetary_value(query),
        owner=extract_owner_and_stage(query)[0],
        stage=extract_owner_and_stage(query)[1],
    )

    return ParsedQuery(
        raw_query=query,
        intent=intent,
        confidence=confidence,
        entities=entities,
        parsed_by="llm_fallback",
        metadata={"llm_engine": "mock_gpt_parser_v1", "reasoning": "Semantic parsing fallback triggered."}
    )


# =====================================================================
# 5. Main Parsing Function
# =====================================================================

def parse_user_query(query: str, enable_llm_fallback: bool = True) -> ParsedQuery:
    """
    Main entry point to parse a natural language query.
    1. Runs fast deterministic keyword/regex entity & intent recognition.
    2. If intent is unclear (confidence < 0.65) and fallback is enabled, routes to LLM fallback.
    3. Returns a structured ParsedQuery object.
    """
    raw = query.strip()
    if not raw:
        return ParsedQuery(
            raw_query="",
            intent="general_query",
            confidence=1.0,
            entities=EntityBundle(),
            parsed_by="keyword_rule_engine",
            metadata={"empty_query": True}
        )

    q = raw.lower()

    # Step 1: Extract Entities
    sector = extract_sector(q)
    time_range = extract_time_range(q)
    min_val = extract_monetary_value(q)
    owner, stage = extract_owner_and_stage(q)

    # Step 2: Score Intents by Keyword Matches
    scores: Dict[str, float] = {"delays": 0.0, "revenue": 0.0, "pipeline": 0.0}

    for intent, kw_list in INTENT_KEYWORDS.items():
        for kw in kw_list:
            if re.search(r"\b" + re.escape(kw) + r"\b", q):
                scores[intent] += 1.0

    # Step 3: Determine Top Intent
    top_intent = "general_query"
    max_score = 0.0
    for intent, score in scores.items():
        if score > max_score:
            max_score = score
            top_intent = intent

    # Calculate confidence based on keyword strength
    if max_score >= 2.0:
        confidence = 0.95
    elif max_score == 1.0:
        confidence = 0.85
    else:
        confidence = 0.50

    # Step 4: Fallback to LLM if ambiguous
    if confidence < 0.65 and enable_llm_fallback:
        return llm_fallback_parser(raw)

    entities_bundle = EntityBundle(
        sector=sector,
        time_range=time_range,
        min_value=min_val,
        owner=owner,
        stage=stage,
        custom_entities={}
    )

    return ParsedQuery(
        raw_query=raw,
        intent=top_intent,
        confidence=confidence,
        entities=entities_bundle,
        parsed_by="keyword_rule_engine",
        metadata={
            "has_sector": sector is not None,
            "has_time_range": time_range is not None,
            "has_threshold": min_val is not None,
        }
    )


# =====================================================================
# CLI Self-Test / Demo
# =====================================================================

if __name__ == "__main__":
    test_queries = [
        "Show me all delayed work orders in the energy sector for this quarter",
        "What is our projected revenue forecast for Q3 across fintech accounts?",
        "Give me a summary of our deal pipeline over $100k for healthcare",
        "Which projects are stuck behind schedule with cost overruns?",
        "Are there any delivery bottlenecks or cost overruns in our work orders?"
    ]

    print("=" * 70)
    print("BI AGENT QUERY PARSER DEMO")
    print("=" * 70)

    for query in test_queries:
        parsed = parse_user_query(query)
        print(f"\n[Query]: \"{query}\"")
        print(parsed.to_json())
