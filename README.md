# AI Business Intelligence Agent for monday.com

An end-to-end conversational Business Intelligence (BI) agent that turns natural language questions into deterministic pipeline analytics, cross-board fulfillment bottleneck tracking, and executive-ready business insights using **monday.com** data (**Deals + Work Orders**).

---

## 📌 Overview

Traditional BI dashboards show historical charts, but they don't explain *why* metrics are slipping or *what* operators should do next. This agent solves that by:
1. Translating natural language questions into structured analytical queries.
2. Ingesting and normalizing live data across disconnected sales (Deals) and execution (Work Orders) boards.
3. Automatically flagging data quality issues, identifying stalled revenue, and detecting margin erosion.
4. Delivering actionable executive takeaways with root-cause analysis and recommended next steps.

---

## 🏛️ System Architecture

The application is structured as a **7-step deterministic pipeline** that avoids LLM hallucinations on raw math:

```
[ User Query ]
      │
      ▼
┌─────────────────────────┐
│ 1. Query Parser         │ ➔ Detects intent (pipeline, revenue, delays)
│ (query_parser.py)       │ ➔ Extracts entities (sector, time range, thresholds, owners)
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 2. Data Ingestion       │ ➔ Fetches Deals & Work Orders via GraphQL API (v2)
│ (monday_api.py)         │ ➔ In-memory TTL cache (prevents rate limit throttling)
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 3. Data Sanitizer       │ ➔ Coerces messy currencies, dates, & status synonyms
│ (data_cleaning.py)      │ ➔ Computes dataset Completeness / Quality Score
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 4. BI Analytical Logic  │ ➔ Pipeline math, win rates, & weighted forecast
│ (business_logic.py)     │ ➔ Cross-board fulfillment delay & cost overrun detection
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 5. Executive Insights   │ ➔ Translates numbers into human-readable narratives
│ (insights.py)           │ ➔ Highlights business risks, opportunities, & warnings
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 6. FastAPI & React UI   │ ➔ Clean REST API response + minimal conversational UI
│ (main.py / frontend/)   │
└─────────────────────────┘
```

---

## ✨ Features Implemented

- **Conversational Query Parsing**: Recognizes business intents (`pipeline`, `revenue`, `delays`, `general_query`) and extracts filters like sector (*Energy*, *Finance*, *Tech*), time range (*this quarter*, *last month*, *Q3*, *YTD*), deal thresholds (*over $100k*), and sales reps.
- **Cross-Board Correlation (Deals $\leftrightarrow$ Work Orders)**: Matches Closed-Won deals to their delivery work orders to identify post-sale delivery lag, blocked teams, and gross margin erosion from cost overruns.
- **Inactivity & Stuck Deal Detection**: Flags opportunities exceeding sales velocity thresholds ($\ge 30$ days inactive) or overdue target close dates, calculating the exact **Total Revenue at Risk**.
- **Defensive Data Cleaning & Quality Scoring**: Gracefully cleans malformed date strings, irregular text variations, and currency formatting (`$150k`, `85000 USD`), outputting an audited Data Quality Score ($0\% - 100\%$).
- **Actionable Insight Generator**: Instead of raw numbers, returns plain-English executive explanations with root causes, business risks, opportunities, and prescriptive recommendations.
- **Fast, Minimal React Frontend**: Self-contained web interface with zero CSS dependencies, quick prompts, chat history, and error states.

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | **FastAPI** (Python 3.11+) | Async REST API, Pydantic validation, interactive Swagger docs |
| **Data Ingestion** | **monday.com API v2 (GraphQL)** | Dynamic item & column value retrieval with pagination |
| **Data Processing** | **Pandas & NumPy** | In-memory data manipulation, entity joins, and statistical aggregations |
| **Parsing Engine** | **Regex / Keyword Rules + Mock LLM** | Deterministic sub-millisecond intent and entity extraction |
| **Frontend** | **React 18** | Clean conversational UI using standard `fetch` API |
| **Testing** | **Starlette TestClient / Pytest** | Automated unit and integration test suites |

---

## ⚖️ Key Engineering Trade-offs

| Decision | Chosen Approach | Alternative Considered | Why This Choice? |
| :--- | :--- | :--- | :--- |
| **Computation Engine** | **Deterministic Pandas Logic** | Free-form LLM Prompts | LLMs frequently hallucinate arithmetic on structured financial data. Deterministic aggregations guarantee mathematical fidelity. |
| **Query Routing** | **Rule Engine + LLM Fallback** | 100% Cloud LLM Routing | Keyword/regex matching runs in **<1ms** with zero API cost; LLM fallback is reserved strictly for low-confidence/ambiguous prompts. |
| **Caching Layer** | **In-Memory TTL Cache** | Redis / Database Cache | An in-memory TTL dictionary eliminates external infrastructure dependencies while protecting against monday.com rate limits during repeated dashboard refreshes. |
| **Frontend Stack** | **Lightweight React + CDN** | Next.js / Webpack setup | Allows immediate execution without downloading 200MB of `node_modules` or dealing with complex build configurations. |

---

## 📂 Project Structure

```
fullstac/
├── main.py                  # FastAPI entry point (POST /query 7-step pipeline)
├── query_parser.py          # Intent classification & entity extraction
├── monday_api.py            # monday.com GraphQL API client & TTL caching
├── data_cleaning.py         # Text normalization, date parsing, quality score
├── business_logic.py        # Pipeline metrics, stuck deals, bottleneck analysis
├── insights.py              # Executive narrative & recommendation generator
├── requirements.txt         # Backend Python dependencies
├── .env.example             # Template for API credentials
├── frontend/
│   ├── App.jsx              # React component
│   └── index.html           # Standalone single-file frontend
└── test_agent.py            # Automated end-to-end test suite
```

---

## 🚀 Setup & Installation

### 1. Clone & Set Up Virtual Environment
```bash
# Navigate to project folder
cd fullstac

# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Credentials (Optional)
Create a `.env` file in the root directory:
```env
MONDAY_API_KEY="your_monday_api_v2_token_here"
DEALS_BOARD_ID="1234567890"
WORK_ORDERS_BOARD_ID="0987654321"
```
> **Note**: If credentials are not provided, the agent automatically falls back to a realistic messy synthetic dataset so you can test all features immediately.

### 3. Run the Backend
```bash
uvicorn main:app --reload --port 8000
```
- Interactive Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health Check: [http://localhost:8000/health](http://localhost:8000/health)

### 4. Run the Frontend
Double-click [`frontend/index.html`](frontend/index.html) in your file explorer to open it in any browser, or serve it locally:
```bash
python -m http.server 3000 --directory frontend
```
Visit [http://localhost:3000](http://localhost:3000).

---

## 🧪 Running the Test Suite

Run the automated test suite verifying all 7 steps:
```bash
python test_agent.py
```

Expected output:
```
--- Running Query Parser Unit Tests ---
[PASS] Entity extraction (energy + this quarter + delays) succeeded.
[PASS] Entity extraction (finance + Q3 + revenue) succeeded.
[PASS] Entity extraction (min_value $100k + owner Alice + pipeline) succeeded.

--- Running FastAPI End-to-End API Tests ---
[PASS] GET /health succeeded.
[PASS] POST /query (delays + energy) succeeded.
[PASS] POST /query (revenue + this quarter) succeeded.
[PASS] POST /query (pipeline + owner) succeeded.

[SUCCESS] All unit and integration test suites passed cleanly!
```

---

## 💬 Sample Queries

| Query | What It Computes |
| :--- | :--- |
| `"What is our total pipeline summary and win rate?"` | Total value, win rate, stage breakdown, conversion velocity. |
| `"Which deals are stuck in our sales pipeline?"` | Identifies deals inactive $>30$ days or past-due target close dates; quantifies revenue at risk. |
| `"Are there delivery bottlenecks or cost overruns in work orders?"` | Cross-board delivery lag, blocked work orders, and margin erosion. |
| `"What is our projected revenue forecast for Q3?"` | Stage-weighted probability projections and confidence ratios. |
| `"Show me delayed deals in the energy sector for this quarter"` | Multidimensional filtering across sector, date bounds, and status. |

---

## 📊 Sample JSON Output (`POST /query`)

```json
{
  "status": "success",
  "query": "Which deals are stuck or delayed in our sales pipeline?",
  "intent": "delays",
  "confidence": 0.95,
  "parsed_by": "keyword_rule_engine",
  "entities_extracted": {
    "sector": null,
    "time_range": null,
    "min_value": null,
    "owner": null
  },
  "data_quality": {
    "overall_quality_score": 99.2
  },
  "executive_insights": {
    "headline": "⚠️ 3 deals valued at $305,000 require immediate intervention.",
    "human_readable_explanation": "Identified 3 stalled opportunities exceeding standard sales velocity or missing close milestones.",
    "business_risks": [
      "Deals in late stages have passed target close dates without progress updates, creating quarterly forecast risk."
    ],
    "business_opportunities": [
      "Re-engage stalled accounts with customized commercial terms."
    ],
    "recommended_actions": [
      "Schedule an urgent pipeline review with deal owners to revalidate deal viability.",
      "Engage solution engineers to unblock technical objections in stalled negotiations."
    ]
  },
  "data_lineage": {
    "deals_analyzed_count": 6,
    "work_orders_analyzed_count": 3,
    "execution_latency_ms": 61.2
  }
}
```
