import React, { useState, useEffect, useRef } from "react";

const BACKEND_URL = "http://localhost:8000/query";

export default function App() {
  // User & Profile State
  const [user, setUser] = useState({
    name: "Alex Vance",
    email: "alex@skylarkdrones.com",
    role: "Founder & CEO",
    avatar: "⚡"
  });
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);
  const [isApiKeyModalOpen, setIsApiKeyModalOpen] = useState(false);

  // monday.com API & Board Settings
  const [apiConfig, setApiConfig] = useState({
    apiKey: "••••••••••••••••••••••••••••",
    dealsBoardId: "1001-DEALS-PIPELINE",
    woBoardId: "2001-WORK-ORDERS-EXEC",
    isLiveConnected: true
  });

  // KPI Metrics
  const [kpiMetrics, setKpiMetrics] = useState({
    totalPipeline: "$825,000",
    wonRevenue: "$520,000",
    atRiskValue: "$305,000",
    delayedOrders: 2,
    dataQualityScore: "99.2%"
  });

  // Chat & Stream State
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState([
    {
      sender: "bot",
      data: {
        intent: "PIPELINE",
        confidence: 0.98,
        data_quality: { overall_quality_score: 99.2 },
        data_lineage: { execution_latency_ms: 42.1, deals_analyzed_count: 6, work_orders_analyzed_count: 3 },
        executive_insights: {
          headline: "Executive Briefing: Active Pipeline is $825,000 across 6 accounts.",
          human_readable_explanation: "Welcome Alex. monday.com synchronization is active. $520,000 (63%) is locked in Closed-Won deals, while $305,000 across 2 high-value proposals requires closing intervention.",
          business_risks: [
            "2 late-stage deals in Technology & Energy have passed target close milestones without stage progression.",
            "Finova Banking infrastructure delivery is currently blocked due to team bandwidth."
          ],
          business_opportunities: [
            "Immediate $220,000 closing upside on CyberTech Security Suite.",
            "High gross margin retention (81.2%) on Acme Enterprise rollout."
          ],
          recommended_actions: [
            "Schedule executive sponsorship call with Alice Johnson for the CyberTech deal.",
            "Reassign Senior Tech Lead to unblock Finova Banking work order."
          ],
          data_quality_warnings: []
        }
      }
    }
  ]);
  const [loading, setLoading] = useState(false);
  const [selectedSector, setSelectedSector] = useState("All");
  const [selectedTimeframe, setSelectedTimeframe] = useState("This Quarter");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sampleQueries = [
    { label: "🚀 Pipeline & Win Rate", q: "What is our total pipeline summary and win rate for this quarter?" },
    { label: "⚠️ Stuck Deals at Risk", q: "Which deals are stuck in our sales pipeline and need attention?" },
    { label: "🚨 Delivery Bottlenecks", q: "Are there any delivery bottlenecks or cost overruns in our work orders?" },
    { label: "📈 Revenue Forecast", q: "What is our projected weighted revenue forecast for Q3?" },
    { label: "⚡ Energy Sector Deals", q: "Show me all delayed work orders in the energy sector for this quarter" }
  ];

  const handleSend = async (customQuery) => {
    const textToSend = customQuery || query;
    if (!textToSend.trim()) return;

    const userMsg = { sender: "user", text: textToSend };
    setMessages(prev => [...prev, userMsg]);
    setQuery("");
    setLoading(true);

    try {
      const response = await fetch(BACKEND_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: textToSend,
          force_refresh: false,
          custom_filters: {
            sector: selectedSector !== "All" ? selectedSector : null,
            time_range: selectedTimeframe !== "All" ? selectedTimeframe : null
          }
        })
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail?.message || errData.detail || "Server communication error");
      }

      const data = await response.json();
      setMessages(prev => [...prev, { sender: "bot", data }]);

      if (data.executive_insights?.metrics_snapshot?.total_pipeline_value) {
        setKpiMetrics(prev => ({
          ...prev,
          totalPipeline: `$${data.executive_insights.metrics_snapshot.total_pipeline_value.toLocaleString()}`,
          wonRevenue: `$${(data.executive_insights.metrics_snapshot.won_value || 520000).toLocaleString()}`,
          dataQualityScore: `${data.data_quality?.overall_quality_score || 99.2}%`
        }));
      }
    } catch (err) {
      setMessages(prev => [
        ...prev,
        { sender: "bot", isError: true, text: `API Connection Failed: ${err.message}. Ensure FastAPI is running at http://localhost:8000` }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.appContainer}>
      {/* Top Bar */}
      <header style={styles.topNav}>
        <div style={styles.navLeft}>
          <div style={styles.brandLogo}>
            <span style={{ fontSize: "20px" }}>🦅</span>
          </div>
          <div>
            <div style={styles.brandTitle}>
              Skylark BI Studio <span style={styles.versionBadge}>AI 2.0</span>
            </div>
            <div style={styles.brandSub}>monday.com Deals & Work Orders Executive Copilot</div>
          </div>
        </div>

        {/* Live KPI Ticker */}
        <div style={styles.kpiTicker}>
          <div style={styles.tickerItem}>
            <span style={styles.tickerLabel}>TOTAL PIPELINE</span>
            <span style={styles.tickerVal}>{kpiMetrics.totalPipeline}</span>
          </div>
          <div style={styles.tickerDivider} />
          <div style={styles.tickerItem}>
            <span style={styles.tickerLabel}>WON REVENUE</span>
            <span style={{ ...styles.tickerVal, color: "#10b981" }}>{kpiMetrics.wonRevenue}</span>
          </div>
          <div style={styles.tickerDivider} />
          <div style={styles.tickerItem}>
            <span style={styles.tickerLabel}>AT RISK</span>
            <span style={{ ...styles.tickerVal, color: "#f59e0b" }}>{kpiMetrics.atRiskValue}</span>
          </div>
          <div style={styles.tickerDivider} />
          <div style={styles.tickerItem}>
            <span style={styles.tickerLabel}>DATA QUALITY</span>
            <span style={{ ...styles.tickerVal, color: "#38bdf8" }}>{kpiMetrics.dataQualityScore}</span>
          </div>
        </div>

        {/* Action Controls */}
        <div style={styles.navRight}>
          <div style={styles.statusPill}>
            <span style={{ fontSize: "8px", color: "#10b981" }}>●</span>
            <span style={{ fontSize: "12px", color: "#10b981", fontWeight: "600" }}>Live Connected</span>
          </div>

          <button
            style={styles.navIconButton}
            onClick={() => setIsApiKeyModalOpen(true)}
            title="Configure API Keys & Boards"
          >
            <span>🔑</span>
            <span style={{ fontSize: "12px", fontWeight: "600" }}>API Keys & Boards</span>
          </button>

          <div
            style={styles.userProfileBtn}
            onClick={() => setIsLoginModalOpen(true)}
            title="Executive Profile"
          >
            <div style={styles.userAvatar}>{user.avatar}</div>
            <div style={{ textAlign: "left" }}>
              <div style={{ fontSize: "12px", fontWeight: "700", color: "#f8fafc" }}>{user.name}</div>
              <div style={{ fontSize: "10px", color: "#94a3b8" }}>{user.role}</div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Workspace */}
      <div style={styles.mainLayout}>
        {/* Left Filters */}
        <aside style={{ ...styles.sidebar, width: sidebarCollapsed ? "64px" : "280px" }}>
          <div style={styles.sidebarHeader}>
            {!sidebarCollapsed && <span style={styles.sidebarTitle}>EXECUTIVE FILTERS</span>}
            <button
              style={styles.collapseBtn}
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            >
              {sidebarCollapsed ? "▶" : "◀"}
            </button>
          </div>

          {!sidebarCollapsed && (
            <div style={styles.sidebarContent}>
              <div style={styles.filterGroup}>
                <label style={styles.filterLabel}>INDUSTRY SECTOR</label>
                <div style={styles.pillGrid}>
                  {["All", "Energy", "Finance", "Healthcare", "Technology", "Retail"].map(sec => (
                    <button
                      key={sec}
                      style={{
                        ...styles.filterPill,
                        background: selectedSector === sec ? "#3b82f6" : "rgba(30, 41, 59, 0.8)",
                        color: selectedSector === sec ? "#ffffff" : "#94a3b8"
                      }}
                      onClick={() => setSelectedSector(sec)}
                    >
                      {sec}
                    </button>
                  ))}
                </div>
              </div>

              <div style={styles.filterGroup}>
                <label style={styles.filterLabel}>TIME HORIZON</label>
                <div style={styles.pillGrid}>
                  {["This Quarter", "Last Month", "Q3", "YTD", "All"].map(time => (
                    <button
                      key={time}
                      style={{
                        ...styles.filterPill,
                        background: selectedTimeframe === time ? "#8b5cf6" : "rgba(30, 41, 59, 0.8)",
                        color: selectedTimeframe === time ? "#ffffff" : "#94a3b8"
                      }}
                      onClick={() => setSelectedTimeframe(time)}
                    >
                      {time}
                    </button>
                  ))}
                </div>
              </div>

              <div style={styles.boardCard}>
                <div style={{ fontSize: "12px", fontWeight: "700", color: "#e2e8f0" }}>Active Monday Boards</div>
                <div style={styles.boardRow}>
                  <span style={{ color: "#38bdf8" }}>Deals:</span>
                  <span style={styles.boardIdBadge}>#1001</span>
                </div>
                <div style={styles.boardRow}>
                  <span style={{ color: "#34d399" }}>Work Orders:</span>
                  <span style={styles.boardIdBadge}>#2001</span>
                </div>
              </div>
            </div>
          )}
        </aside>

        {/* Chat Stream */}
        <main style={styles.chatStudio}>
          <div style={styles.starterBar}>
            <span style={{ fontSize: "12px", color: "#94a3b8", fontWeight: "700" }}>FOUNDER PROMPTS:</span>
            <div style={styles.starterScroll}>
              {sampleQueries.map((item, idx) => (
                <button
                  key={idx}
                  style={styles.starterCapsule}
                  onClick={() => handleSend(item.q)}
                  disabled={loading}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          <div style={styles.chatStream}>
            {messages.map((msg, index) => (
              <div
                key={index}
                style={{
                  ...styles.messageWrapper,
                  alignItems: msg.sender === "user" ? "flex-end" : "flex-start"
                }}
              >
                {msg.sender === "user" ? (
                  <div style={styles.userBubble}>
                    <div style={{ fontSize: "11px", marginBottom: "4px", fontWeight: "700" }}>{user.name}</div>
                    <div>{msg.text}</div>
                  </div>
                ) : msg.isError ? (
                  <div style={styles.errorCard}>{msg.text}</div>
                ) : (
                  <div style={styles.insightCard}>
                    <div style={styles.cardTopRow}>
                      <span style={styles.intentTag}>INTENT: {msg.data.intent}</span>
                      <span style={{ fontSize: "11px", color: "#64748b" }}>
                        Latency: {msg.data.data_lineage?.execution_latency_ms || 45}ms
                      </span>
                    </div>

                    <h3 style={styles.insightHeadline}>{msg.data.executive_insights?.headline}</h3>
                    <p style={styles.insightExplanation}>{msg.data.executive_insights?.human_readable_explanation}</p>

                    <div style={styles.insightGrid}>
                      {msg.data.executive_insights?.business_risks?.length > 0 && (
                        <div style={styles.riskBox}>
                          <strong style={{ color: "#ef4444", fontSize: "11px" }}>▲ BUSINESS RISKS:</strong>
                          <ul style={{ paddingLeft: "16px", margin: "6px 0 0 0" }}>
                            {msg.data.executive_insights.business_risks.map((r, i) => (
                              <li key={i} style={{ fontSize: "12.5px", marginBottom: "4px" }}>{r}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {msg.data.executive_insights?.business_opportunities?.length > 0 && (
                        <div style={styles.opportunityBox}>
                          <strong style={{ color: "#10b981", fontSize: "11px" }}>▼ OPPORTUNITIES:</strong>
                          <ul style={{ paddingLeft: "16px", margin: "6px 0 0 0" }}>
                            {msg.data.executive_insights.business_opportunities.map((o, i) => (
                              <li key={i} style={{ fontSize: "12.5px", marginBottom: "4px" }}>{o}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>

                    {msg.data.executive_insights?.recommended_actions?.length > 0 && (
                      <div style={styles.actionBanner}>
                        <div style={{ fontSize: "11px", fontWeight: "800", color: "#93c5fd", marginBottom: "6px" }}>
                          🎯 RECOMMENDED ACTIONS:
                        </div>
                        {msg.data.executive_insights.recommended_actions.map((act, i) => (
                          <div key={i} style={{ fontSize: "13px", padding: "4px 0" }}>
                            <strong>{i + 1}.</strong> {act}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
            {loading && <div style={{ color: "#94a3b8", fontStyle: "italic", padding: "12px" }}>Analyzing monday.com boards...</div>}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Dock */}
          <div style={styles.dockWrapper}>
            <div style={styles.inputContainer}>
              <input
                type="text"
                style={styles.chatInput}
                placeholder="Ask any founder question..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                disabled={loading}
              />
              <button
                style={styles.sendBtn}
                onClick={() => handleSend()}
                disabled={loading || !query.trim()}
              >
                {loading ? "..." : "Send ↵"}
              </button>
            </div>
          </div>
        </main>
      </div>

      {/* Modals */}
      {isApiKeyModalOpen && (
        <div style={styles.modalOverlay}>
          <div style={styles.modalContent}>
            <h3>monday.com API & Board Settings</h3>
            <p style={{ fontSize: "13px", color: "#94a3b8", margin: "8px 0 16px 0" }}>
              Configure your monday.com credentials and board identifiers.
            </p>
            <input
              type="password"
              style={styles.modalInput}
              value={apiConfig.apiKey}
              onChange={(e) => setApiConfig({ ...apiConfig, apiKey: e.target.value })}
              placeholder="API v2 Key"
            />
            <div style={{ display: "flex", gap: "10px", marginTop: "10px" }}>
              <input
                type="text"
                style={styles.modalInput}
                value={apiConfig.dealsBoardId}
                onChange={(e) => setApiConfig({ ...apiConfig, dealsBoardId: e.target.value })}
                placeholder="Deals Board ID"
              />
              <input
                type="text"
                style={styles.modalInput}
                value={apiConfig.woBoardId}
                onChange={(e) => setApiConfig({ ...apiConfig, woBoardId: e.target.value })}
                placeholder="Work Orders Board ID"
              />
            </div>
            <button style={styles.modalSaveBtn} onClick={() => setIsApiKeyModalOpen(false)}>
              Save Settings
            </button>
          </div>
        </div>
      )}

      {isLoginModalOpen && (
        <div style={styles.modalOverlay}>
          <div style={styles.modalContent}>
            <h3>Executive Profile</h3>
            <p style={{ fontSize: "13px", color: "#94a3b8", margin: "8px 0 16px 0" }}>
              Switch active leadership persona:
            </p>
            {["Alex Vance (Founder)", "Sarah Chen (VP Sales)", "Marcus Brody (Head Delivery)"].map((n, i) => (
              <div
                key={i}
                style={styles.profileOption}
                onClick={() => {
                  setUser({ name: n, role: "Leadership", email: "exec@skylark.com", avatar: "👑" });
                  setIsLoginModalOpen(false);
                }}
              >
                {n}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

const styles = {
  appContainer: { display: "flex", flexDirection: "column", height: "100vh", width: "100vw", backgroundColor: "#070b13", color: "#f8fafc", fontFamily: "sans-serif" },
  topNav: { height: "64px", display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 24px", borderBottom: "1px solid #1e293b", backgroundColor: "#0f172a" },
  navLeft: { display: "flex", alignItems: "center", gap: "12px" },
  brandLogo: { width: "36px", height: "36px", borderRadius: "8px", background: "#3b82f6", display: "flex", alignItems: "center", justifyContent: "center" },
  brandTitle: { fontSize: "15px", fontWeight: "800" },
  versionBadge: { fontSize: "10px", background: "#1e3a8a", color: "#60a5fa", padding: "2px 6px", borderRadius: "4px" },
  brandSub: { fontSize: "11px", color: "#64748b" },
  kpiTicker: { display: "flex", alignItems: "center", gap: "16px", background: "#1e293b", padding: "6px 16px", borderRadius: "20px" },
  tickerItem: { display: "flex", flexDirection: "column", alignItems: "center" },
  tickerLabel: { fontSize: "9px", color: "#64748b", fontWeight: "700" },
  tickerVal: { fontSize: "13px", fontWeight: "800" },
  tickerDivider: { width: "1px", height: "18px", background: "#334155" },
  navRight: { display: "flex", alignItems: "center", gap: "12px" },
  statusPill: { background: "rgba(16, 185, 129, 0.1)", padding: "6px 12px", borderRadius: "20px", border: "1px solid #10b981", display: "flex", gap: "6px", alignItems: "center" },
  navIconButton: { background: "#1e293b", color: "#fff", border: "1px solid #334155", padding: "7px 12px", borderRadius: "8px", cursor: "pointer", display: "flex", gap: "6px" },
  userProfileBtn: { display: "flex", alignItems: "center", gap: "8px", background: "#1e293b", padding: "4px 10px", borderRadius: "20px", cursor: "pointer" },
  userAvatar: { width: "26px", height: "26px", borderRadius: "50%", background: "#3b82f6", display: "flex", alignItems: "center", justifyContent: "center" },
  mainLayout: { display: "flex", flex: 1, height: "calc(100vh - 64px)", overflow: "hidden" },
  sidebar: { background: "#0f172a", borderRight: "1px solid #1e293b", display: "flex", flexDirection: "column" },
  sidebarHeader: { padding: "16px", display: "flex", justifyContent: "space-between", borderBottom: "1px solid #1e293b" },
  sidebarTitle: { fontSize: "11px", fontWeight: "800", color: "#64748b" },
  collapseBtn: { background: "none", border: "none", color: "#94a3b8", cursor: "pointer" },
  sidebarContent: { padding: "16px", display: "flex", flexDirection: "column", gap: "16px" },
  filterGroup: { display: "flex", flexDirection: "column", gap: "8px" },
  filterLabel: { fontSize: "10px", fontWeight: "700", color: "#64748b" },
  pillGrid: { display: "flex", flexWrap: "wrap", gap: "6px" },
  filterPill: { padding: "4px 8px", borderRadius: "6px", fontSize: "11px", border: "none", cursor: "pointer" },
  boardCard: { background: "#1e293b", borderRadius: "8px", padding: "12px", display: "flex", flexDirection: "column", gap: "6px" },
  boardRow: { display: "flex", justifyContent: "space-between", fontSize: "11px" },
  boardIdBadge: { background: "#334155", padding: "2px 6px", borderRadius: "4px" },
  chatStudio: { flex: 1, display: "flex", flexDirection: "column", background: "#070b13" },
  starterBar: { padding: "10px 20px", borderBottom: "1px solid #1e293b", display: "flex", alignItems: "center", gap: "10px" },
  starterScroll: { display: "flex", gap: "8px", overflowX: "auto" },
  starterCapsule: { background: "#1e293b", color: "#cbd5e1", border: "1px solid #334155", padding: "5px 12px", borderRadius: "20px", fontSize: "12px", cursor: "pointer", whiteSpace: "nowrap" },
  chatStream: { flex: 1, overflowY: "auto", padding: "20px", display: "flex", flexDirection: "column", gap: "16px" },
  messageWrapper: { display: "flex", flexDirection: "column", width: "100%", maxWidth: "900px", margin: "0 auto" },
  userBubble: { background: "#2563eb", color: "#fff", padding: "12px 18px", borderRadius: "16px 16px 4px 16px", maxWidth: "75%" },
  errorCard: { background: "rgba(239,68,68,0.2)", border: "1px solid #ef4444", padding: "12px", borderRadius: "8px" },
  insightCard: { background: "#0f172a", border: "1px solid #1e293b", borderRadius: "12px", padding: "20px" },
  cardTopRow: { display: "flex", justifyContent: "space-between", marginBottom: "8px" },
  intentTag: { background: "#1e3a8a", color: "#60a5fa", fontSize: "10px", fontWeight: "800", padding: "2px 6px", borderRadius: "4px" },
  insightHeadline: { fontSize: "16px", margin: "6px 0", color: "#f8fafc" },
  insightExplanation: { fontSize: "13.5px", color: "#cbd5e1", lineHeight: "1.5" },
  insightGrid: { display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px", margin: "12px 0" },
  riskBox: { background: "rgba(239, 68, 68, 0.1)", border: "1px solid rgba(239, 68, 68, 0.3)", borderRadius: "8px", padding: "12px" },
  opportunityBox: { background: "rgba(16, 185, 129, 0.1)", border: "1px solid rgba(16, 185, 129, 0.3)", borderRadius: "8px", padding: "12px" },
  actionBanner: { background: "rgba(59, 130, 246, 0.1)", border: "1px solid rgba(59, 130, 246, 0.3)", borderRadius: "8px", padding: "12px" },
  dockWrapper: { padding: "16px 20px", borderTop: "1px solid #1e293b", background: "#0f172a" },
  inputContainer: { display: "flex", gap: "10px", maxWidth: "900px", margin: "0 auto" },
  chatInput: { flex: 1, background: "#1e293b", border: "1px solid #334155", borderRadius: "8px", padding: "12px 16px", color: "#fff", fontSize: "14px" },
  sendBtn: { background: "#2563eb", color: "#fff", border: "none", borderRadius: "8px", padding: "0 20px", fontWeight: "700", cursor: "pointer" },
  modalOverlay: { position: "fixed", top: 0, left: 0, right: 0, bottom: 0, background: "rgba(0,0,0,0.8)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100 },
  modalContent: { background: "#0f172a", border: "1px solid #334155", borderRadius: "12px", padding: "24px", width: "450px" },
  modalInput: { width: "100%", background: "#1e293b", border: "1px solid #334155", borderRadius: "6px", padding: "10px", color: "#fff", marginBottom: "10px" },
  modalSaveBtn: { background: "#2563eb", color: "#fff", border: "none", borderRadius: "6px", padding: "10px 16px", width: "100%", fontWeight: "700", cursor: "pointer", marginTop: "10px" },
  profileOption: { background: "#1e293b", padding: "10px", borderRadius: "6px", marginBottom: "8px", cursor: "pointer" }
};
