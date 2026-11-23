"use client";

import { FormEvent, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowUpRight,
  Bot,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  ExternalLink,
  Filter,
  Instagram,
  MessageCircle,
  MessageSquare,
  Play,
  Plus,
  RefreshCw,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
  Users,
  Zap,
} from "lucide-react";

type Stats = {
  total_leads: number;
  messages_sent: number;
  comments_replied: number;
  active_automations: number;
  conversion_rate: number;
  recent_activity: ActivityItem[];
};

type Automation = {
  id: string;
  name: string;
  trigger_type: string;
  post_id?: string | null;
  keyword: string;
  match_type: string;
  dm_template: string;
  message_variations: string[];
  auto_reply_comment?: string | null;
  action_button_url?: string | null;
  action_button_title?: string | null;
  tag?: string | null;
  is_active: boolean;
  messages_sent: number;
  comments_replied: number;
  cooldown_hours: number;
};

type Lead = {
  id: string;
  instagram_username: string;
  comment: string;
  keyword: string;
  status: string;
  tags: string;
  notes: string;
  dms_sent_count: number;
  last_dm_sent_at?: string;
  created_at: string;
};

type ActivityItem = {
  id: string;
  event_type: string;
  username: string;
  automation_name?: string | null;
  details: string;
  status: string;
  created_at: string;
};

type InstagramStatus = {
  is_connected: boolean;
  username: string | null;
  account_id: string | null;
  webhook_url: string;
  verify_token: string;
  simulation_mode: boolean;
};

type SimulationResult = {
  matched: boolean;
  automation_id?: string | null;
  automation_name?: string | null;
  keyword_matched?: string | null;
  dm_sent_preview?: string | null;
  comment_reply_preview?: string | null;
  cooldown_active: boolean;
  action_button?: { title: string; url: string } | null;
  status_message: string;
};

const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export default function DashboardPage() {
  const [activeTab, setActiveTab] = useState<"overview" | "automations" | "leads" | "simulator">("overview");
  const [stats, setStats] = useState<Stats | null>(null);
  const [automations, setAutomations] = useState<Automation[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [igStatus, setIgStatus] = useState<InstagramStatus | null>(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [showMetaModal, setShowMetaModal] = useState(false);

  // Automation Builder Form State
  const [dmMessage, setDmMessage] = useState("Hey {{first_name}}! Thanks for commenting. Here is your free guide link: https://example.com/guide");
  const [replyMessage, setReplyMessage] = useState("Sent you a DM! Check your inbox / requests 🚀");
  const [includePublicReply, setIncludePublicReply] = useState(true);
  const [variations, setVariations] = useState<string[]>([]);
  const [triggerType, setTriggerType] = useState("comment");
  const [matchType, setMatchType] = useState("contains");

  // Lead search & filtering
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");

  // Simulator State
  const [simUsername, setSimUsername] = useState("fitness_enthusiast");
  const [simComment, setSimComment] = useState("I want the guide please!");
  const [simRunning, setSimRunning] = useState(false);
  const [simResult, setSimResult] = useState<SimulationResult | null>(null);

  const loadData = async () => {
    try {
      setError("");
      const [statsRes, automationsRes, leadsRes, statusRes] = await Promise.all([
        fetch(`${api}/dashboard`),
        fetch(`${api}/automations`),
        fetch(`${api}/leads`),
        fetch(`${api}/instagram/status`),
      ]);

      if (statsRes.ok) setStats(await statsRes.json());
      if (automationsRes.ok) setAutomations(await automationsRes.json());
      if (leadsRes.ok) setLeads(await leadsRes.json());
      if (statusRes.ok) setIgStatus(await statusRes.json());
    } catch {
      setError("Cannot reach API at localhost:8000. Start backend container or server to load live data.");
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  const handleCopy = (text: string, key: string) => {
    void navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const createAutomation = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setSaving(true);
    const form = new FormData(e.currentTarget);

    const payload = {
      name: form.get("name"),
      keyword: form.get("keyword"),
      trigger_type: triggerType,
      match_type: matchType,
      post_id: form.get("post_id") || null,
      dm_template: dmMessage,
      message_variations: variations.filter((v) => v.trim().length > 0),
      auto_reply_comment: includePublicReply ? replyMessage : null,
      action_button_title: form.get("btn_title") || null,
      action_button_url: form.get("btn_url") || null,
      tag: form.get("tag") || null,
      cooldown_hours: Number(form.get("cooldown_hours") || 24),
    };

    try {
      const res = await fetch(`${api}/automations`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error();
      e.currentTarget.reset();
      setVariations([]);
      await loadData();
      alert("Automation rule created successfully!");
    } catch {
      setError("Failed to create automation. Please check backend status.");
    } finally {
      setSaving(false);
    }
  };

  const toggleAutomation = async (item: Automation) => {
    try {
      await fetch(`${api}/automations/${item.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: !item.is_active }),
      });
      await loadData();
    } catch {
      setError("Failed to toggle automation status.");
    }
  };

  const deleteAutomation = async (id: string) => {
    if (!confirm("Are you sure you want to delete this automation?")) return;
    try {
      await fetch(`${api}/automations/${id}`, { method: "DELETE" });
      await loadData();
    } catch {
      setError("Failed to delete automation.");
    }
  };

  const updateLeadStatus = async (leadId: string, newStatus: string) => {
    try {
      await fetch(`${api}/leads/${leadId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus }),
      });
      await loadData();
    } catch {
      setError("Failed to update lead status.");
    }
  };

  const deleteLead = async (leadId: string) => {
    if (!confirm("Delete this lead?")) return;
    try {
      await fetch(`${api}/leads/${leadId}`, { method: "DELETE" });
      await loadData();
    } catch {
      setError("Failed to delete lead.");
    }
  };

  const exportCsv = () => {
    window.open(`${api}/leads/export/csv`, "_blank");
  };

  const runSimulation = async () => {
    setSimRunning(true);
    try {
      const res = await fetch(`${api}/simulate/trigger`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: simUsername,
          comment: simComment,
          trigger_type: "comment",
        }),
      });
      if (res.ok) {
        setSimResult(await res.json());
      }
    } catch {
      setError("Could not complete simulation test.");
    } finally {
      setSimRunning(false);
    }
  };

  const requestAiSuggestions = async () => {
    try {
      const res = await fetch(`${api}/ai/templates`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          niche: "Creator & Online Business",
          lead_magnet_topic: "Instagram DM Playbook",
          keyword: "GROWTH",
        }),
      });
      if (res.ok) {
        const data = await res.json();
        if (data.dm_templates?.length) {
          setDmMessage(data.dm_templates[0]);
          setVariations(data.dm_templates.slice(1));
        }
        if (data.comment_replies?.length) {
          setReplyMessage(data.comment_replies[0]);
        }
      }
    } catch {
      alert("AI suggestion service is offline.");
    }
  };

  const filteredLeads = leads.filter((l) => {
    const matchesSearch =
      l.instagram_username.toLowerCase().includes(searchQuery.toLowerCase()) ||
      l.comment.toLowerCase().includes(searchQuery.toLowerCase()) ||
      l.tags.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === "all" || l.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <main className="app-shell">
      {/* Side Navigation */}
      <aside className="app-side">
        <a className="brand" href="/">
          <span>d</span>DMyou
        </a>
        <nav>
          <button
            className={activeTab === "overview" ? "selected" : ""}
            onClick={() => setActiveTab("overview")}
          >
            <Zap size={16} /> Overview
          </button>
          <button
            className={activeTab === "automations" ? "selected" : ""}
            onClick={() => setActiveTab("automations")}
          >
            <Bot size={16} /> Automations
          </button>
          <button
            className={activeTab === "leads" ? "selected" : ""}
            onClick={() => setActiveTab("leads")}
          >
            <Users size={16} /> Lead CRM
          </button>
          <button
            className={activeTab === "simulator" ? "selected" : ""}
            onClick={() => setActiveTab("simulator")}
          >
            <Play size={16} /> Test Simulator
          </button>
        </nav>

        <div className="spacer" />

        <div className="connection">
          <small>INSTAGRAM STATUS</small>
          <b>
            <CheckCircle2 size={14} />
            {igStatus?.simulation_mode ? "Sandbox Simulator" : "Live Meta Connected"}
          </b>
          <p>
            {igStatus?.simulation_mode
              ? "Running in zero-friction simulation mode. Ready for Meta production tokens."
              : `@${igStatus?.username ?? "connected"}`}
          </p>
        </div>
      </aside>

      {/* Main Content Area */}
      <section className="app-content">
        {/* Header */}
        <header className="app-header">
          <div>
            <small>INSTAGRAM DM AUTOMATION</small>
            <h1>
              Creator Workspace <span>✦</span>
            </h1>
          </div>
          <div className="header-actions">
            <button className="outline" onClick={() => setShowMetaModal(true)}>
              <ShieldCheck size={14} /> Meta Webhook Setup
            </button>
            <button className="outline" onClick={() => void loadData()}>
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </header>

        {error && (
          <div className="api-notice">
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        {/* Global Stats Grid */}
        <section className="stat-grid">
          <Stat
            icon={<Users size={18} />}
            value={stats?.total_leads ?? leads.length}
            label="Total Leads"
          />
          <Stat
            icon={<Send size={18} />}
            value={stats?.messages_sent ?? 0}
            label="Automated DMs Sent"
          />
          <Stat
            icon={<MessageSquare size={18} />}
            value={stats?.comments_replied ?? 0}
            label="Public Replies"
          />
          <Stat
            icon={<CheckCircle2 size={18} />}
            value={stats ? `${stats.conversion_rate}%` : "0%"}
            label="Conversion Rate"
          />
        </section>

        {/* TAB 1: OVERVIEW */}
        {activeTab === "overview" && (
          <div>
            {/* Live Interactive Simulator Banner */}
            <div className="simulator-card">
              <div className="sim-header">
                <div>
                  <small>INTERACTIVE TEST RUNNER</small>
                  <h3 style={{ margin: "4px 0", fontSize: "16px" }}>
                    Test Your Automation In Real Time
                  </h3>
                  <p style={{ margin: 0, color: "#a1a1aa", fontSize: "12px" }}>
                    Enter any Instagram handle and comment to simulate the complete DM trigger pipeline.
                  </p>
                </div>
                <button
                  className="button small"
                  disabled={simRunning}
                  onClick={() => void runSimulation()}
                >
                  <Play size={14} /> {simRunning ? "Simulating..." : "Run Simulation"}
                </button>
              </div>

              <div className="sim-input-grid">
                <div>
                  <label style={{ fontSize: "11px", color: "#a1a1aa" }}>Test Instagram Handle</label>
                  <input
                    value={simUsername}
                    onChange={(e) => setSimUsername(e.target.value)}
                    placeholder="creator_handle"
                    style={{
                      width: "100%",
                      padding: "8px 10px",
                      background: "#0c0a12",
                      border: "1px solid #33264c",
                      borderRadius: "6px",
                      color: "#fff",
                      fontSize: "12px",
                      marginTop: "4px",
                    }}
                  />
                </div>
                <div>
                  <label style={{ fontSize: "11px", color: "#a1a1aa" }}>Test Comment</label>
                  <input
                    value={simComment}
                    onChange={(e) => setSimComment(e.target.value)}
                    placeholder="e.g. Can you send me the workout guide?"
                    style={{
                      width: "100%",
                      padding: "8px 10px",
                      background: "#0c0a12",
                      border: "1px solid #33264c",
                      borderRadius: "6px",
                      color: "#fff",
                      fontSize: "12px",
                      marginTop: "4px",
                    }}
                  />
                </div>
                <button
                  className="button"
                  style={{ height: "36px", padding: "0 16px" }}
                  disabled={simRunning}
                  onClick={() => void runSimulation()}
                >
                  Test Trigger
                </button>
              </div>

              {simResult && (
                <div className="sim-pipeline">
                  <div className="pipeline-step">
                    <span className="step-num">1</span>
                    <div>
                      <b style={{ fontSize: "12px" }}>Trigger Evaluation:</b>
                      <p style={{ margin: "2px 0", color: "#c4b5fd", fontSize: "12px" }}>
                        {simResult.status_message}
                      </p>
                    </div>
                  </div>

                  {simResult.matched && (
                    <>
                      <div className="pipeline-step">
                        <span className="step-num">2</span>
                        <div style={{ width: "100%" }}>
                          <b style={{ fontSize: "12px" }}>Instagram Direct Message Delivered:</b>
                          <div className="chat-preview-bubble">
                            <span style={{ fontSize: "10px", color: "#a78bfa", display: "block" }}>
                              Instagram DM to @{simUsername}
                            </span>
                            {simResult.dm_sent_preview}
                            {simResult.action_button && (
                              <div style={{ marginTop: "8px" }}>
                                <span className="preview-button">
                                  {simResult.action_button.title} ↗
                                </span>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>

                      {simResult.comment_reply_preview && (
                        <div className="pipeline-step">
                          <span className="step-num">3</span>
                          <div style={{ width: "100%" }}>
                            <b style={{ fontSize: "12px" }}>Public Comment Auto-Reply:</b>
                            <div className="comment-preview-bubble">
                              <span style={{ fontSize: "10px", color: "#9ca3af", display: "block" }}>
                                Public reply under @{simUsername}&apos;s comment
                              </span>
                              {simResult.comment_reply_preview}
                            </div>
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>

            {/* Quick Automations & Recent Activity */}
            <div className="workspace-grid">
              <div className="panel">
                <div className="panel-title">
                  <div>
                    <small>ACTIVE RULES</small>
                    <h2>Live Automations</h2>
                  </div>
                  <button className="outline small" onClick={() => setActiveTab("automations")}>
                    + New Rule
                  </button>
                </div>

                <div className="automation-list">
                  {automations.length ? (
                    automations.map((item) => (
                      <article key={item.id}>
                        <div>
                          <b>{item.name}</b>
                          <p>
                            IF comment contains <strong>“{item.keyword}”</strong>
                          </p>
                          <div className="automation-meta">
                            <span className="badge trigger">{item.trigger_type}</span>
                            <span className="badge keyword">kw: {item.keyword}</span>
                            <small style={{ color: "#71717a", fontSize: "11px" }}>
                              {item.messages_sent} DMs sent
                            </small>
                          </div>
                        </div>
                        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                          <button
                            className={item.is_active ? "switch on" : "switch"}
                            onClick={() => void toggleAutomation(item)}
                            title="Toggle automation"
                          >
                            <i />
                          </button>
                          <button
                            className="btn-icon-danger"
                            onClick={() => void deleteAutomation(item.id)}
                            title="Delete rule"
                          >
                            <Trash2 size={15} />
                          </button>
                        </div>
                      </article>
                    ))
                  ) : (
                    <Empty text="No automations created yet. Click '+ New Rule' to start!" />
                  )}
                </div>
              </div>

              {/* Activity Audit Stream */}
              <div className="panel">
                <div className="panel-title">
                  <div>
                    <small>ACTIVITY LOG</small>
                    <h2>Live Audit Stream</h2>
                  </div>
                  <span style={{ fontSize: "11px", color: "#71717a" }}>Real-time</span>
                </div>

                <div className="log-list">
                  {stats?.recent_activity?.length ? (
                    stats.recent_activity.map((log) => (
                      <div key={log.id} className={`log-item ${log.status}`}>
                        <div>
                          <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
                            <b style={{ color: "#fff" }}>@{log.username}</b>
                            <span
                              style={{
                                fontSize: "10px",
                                padding: "1px 5px",
                                borderRadius: "3px",
                                background: "#26262b",
                              }}
                            >
                              {log.event_type}
                            </span>
                          </div>
                          <p style={{ margin: "3px 0 0", color: "#a1a1aa", fontSize: "11px" }}>
                            {log.details}
                          </p>
                        </div>
                        <span style={{ fontSize: "10px", color: "#71717a" }}>
                          {new Date(log.created_at).toLocaleTimeString([], {
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </span>
                      </div>
                    ))
                  ) : (
                    <Empty text="Activity will appear here as users interact with your Instagram." />
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: AUTOMATION BUILDER */}
        {activeTab === "automations" && (
          <div className="workspace-grid">
            <div className="panel">
              <div className="panel-title">
                <div>
                  <small>FLOW BUILDER</small>
                  <h2>Create New Automation</h2>
                </div>
                <button
                  type="button"
                  className="outline small"
                  style={{ color: "#c4b5fd" }}
                  onClick={() => void requestAiSuggestions()}
                >
                  <Sparkles size={13} /> AI Suggestions
                </button>
              </div>

              <form onSubmit={createAutomation} className="automation-form">
                <label>
                  Automation Rule Name
                  <input
                    name="name"
                    required
                    placeholder="e.g. Free Ebook Lead Magnet Reply"
                    defaultValue="Guide Reply"
                  />
                </label>

                <div className="form-row">
                  <label>
                    Trigger Type
                    <select
                      value={triggerType}
                      onChange={(e) => setTriggerType(e.target.value)}
                    >
                      <option value="comment">Comments on any post</option>
                      <option value="post_comment">Comments on specific Reel / Post</option>
                      <option value="story_reply">Story Replies</option>
                      <option value="dm">Direct Message keyword</option>
                    </select>
                  </label>
                  <label>
                    Keyword Match Type
                    <select
                      value={matchType}
                      onChange={(e) => setMatchType(e.target.value)}
                    >
                      <option value="contains">Contains Keyword (Default)</option>
                      <option value="exact">Exact Match Only</option>
                      <option value="starts_with">Starts with Keyword</option>
                    </select>
                  </label>
                </div>

                {triggerType === "post_comment" && (
                  <label>
                    Specific Post / Reel ID
                    <input name="post_id" placeholder="e.g. 179234829103" />
                  </label>
                )}

                <label>
                  Trigger Keyword
                  <input name="keyword" required placeholder="e.g. GUIDE, CHECKLIST, WORKOUT" />
                </label>

                <label>
                  Direct Message Template
                  <textarea
                    value={dmMessage}
                    onChange={(e) => setDmMessage(e.target.value)}
                    required
                    placeholder="Hey {{first_name}}, here is your link..."
                  />
                  <div className="variable-chips">
                    <span style={{ fontSize: "10px", color: "#81818a" }}>Insert tag:</span>
                    <button
                      type="button"
                      className="variable-chip"
                      onClick={() => setDmMessage((prev) => prev + " {{username}}")}
                    >
                      {"{{username}}"}
                    </button>
                    <button
                      type="button"
                      className="variable-chip"
                      onClick={() => setDmMessage((prev) => prev + " {{first_name}}")}
                    >
                      {"{{first_name}}"}
                    </button>
                    <button
                      type="button"
                      className="variable-chip"
                      onClick={() => setDmMessage((prev) => prev + " {{keyword}}")}
                    >
                      {"{{keyword}}"}
                    </button>
                  </div>
                </label>

                {/* Anti-spam variations */}
                <div>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      marginBottom: "6px",
                    }}
                  >
                    <span style={{ fontSize: "11px", fontWeight: "600", color: "#bbbcc2" }}>
                      Anti-Spam Message Variations ({variations.length})
                    </span>
                    <button
                      type="button"
                      className="outline small"
                      onClick={() => setVariations([...variations, ""])}
                    >
                      + Add Alternate Variation
                    </button>
                  </div>
                  {variations.map((v, i) => (
                    <div key={i} className="variation-box">
                      <div style={{ display: "flex", justifyContent: "space-between" }}>
                        <small style={{ color: "#a1a1aa" }}>Variation #{i + 1}</small>
                        <button
                          type="button"
                          className="btn-icon-danger"
                          onClick={() => setVariations(variations.filter((_, idx) => idx !== i))}
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                      <textarea
                        value={v}
                        onChange={(e) => {
                          const updated = [...variations];
                          updated[i] = e.target.value;
                          setVariations(updated);
                        }}
                        placeholder="Alternative message version..."
                        style={{ minHeight: "50px" }}
                      />
                    </div>
                  ))}
                </div>

                {/* Public comment reply */}
                <div>
                  <label
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: "8px",
                      cursor: "pointer",
                      marginBottom: "6px",
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={includePublicReply}
                      onChange={(e) => setIncludePublicReply(e.target.checked)}
                      style={{ width: "auto" }}
                    />
                    <span>Post Public Comment Reply (Boosts engagement & algorithmic reach)</span>
                  </label>
                  {includePublicReply && (
                    <input
                      value={replyMessage}
                      onChange={(e) => setReplyMessage(e.target.value)}
                      placeholder="Sent you a DM! Check your requests 🚀"
                    />
                  )}
                </div>

                <div className="form-row">
                  <label>
                    Action Button Title (Optional)
                    <input name="btn_title" placeholder="e.g. Download Free PDF" />
                  </label>
                  <label>
                    Action Button URL
                    <input name="btn_url" placeholder="https://yourlink.com/download" />
                  </label>
                </div>

                <div className="form-row">
                  <label>
                    Lead Tag
                    <input name="tag" placeholder="e.g. free-guide-download" />
                  </label>
                  <label>
                    Cooldown Hours (Anti-Spam)
                    <input
                      type="number"
                      name="cooldown_hours"
                      defaultValue={24}
                      min={0}
                      max={168}
                    />
                  </label>
                </div>

                <button className="button" disabled={saving}>
                  {saving ? "Saving Automation..." : "Publish Automation Flow"} <Plus size={16} />
                </button>
              </form>
            </div>

            {/* Existing Automations List */}
            <div className="panel">
              <div className="panel-title">
                <div>
                  <small>ACTIVE CATALOG</small>
                  <h2>Your Automations ({automations.length})</h2>
                </div>
              </div>
              <div className="automation-list">
                {automations.map((item) => (
                  <article key={item.id}>
                    <div>
                      <b>{item.name}</b>
                      <p>
                        Trigger: <strong>“{item.keyword}”</strong> ({item.match_type})
                      </p>
                      <div className="automation-meta">
                        <span className="badge trigger">{item.trigger_type}</span>
                        {item.tag && <span className="badge tag">tag: {item.tag}</span>}
                        <small style={{ color: "#71717a", fontSize: "11px" }}>
                          {item.messages_sent} DMs | {item.comments_replied} replies
                        </small>
                      </div>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                      <button
                        className={item.is_active ? "switch on" : "switch"}
                        onClick={() => void toggleAutomation(item)}
                      >
                        <i />
                      </button>
                      <button
                        className="btn-icon-danger"
                        onClick={() => void deleteAutomation(item.id)}
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: LEADS CRM */}
        {activeTab === "leads" && (
          <div className="panel">
            <div className="lead-controls">
              <div className="search-box">
                <Search size={14} />
                <input
                  placeholder="Search by username, comment, or tag..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>

              <div className="filter-tabs">
                {["all", "contacted", "converted", "new", "archived"].map((st) => (
                  <button
                    key={st}
                    className={statusFilter === st ? "active" : ""}
                    onClick={() => setStatusFilter(st)}
                  >
                    {st.toUpperCase()}
                  </button>
                ))}
              </div>

              <button className="button small secondary" onClick={exportCsv}>
                <Download size={14} /> Export CSV
              </button>
            </div>

            {filteredLeads.length ? (
              <div className="lead-table-container">
                <table className="lead-table">
                  <thead>
                    <tr>
                      <th>Instagram User</th>
                      <th>Keyword</th>
                      <th>Comment</th>
                      <th>Status</th>
                      <th>Tags</th>
                      <th>DMs Sent</th>
                      <th>Date</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredLeads.map((lead) => (
                      <tr key={lead.id}>
                        <td>
                          <b>@{lead.instagram_username}</b>
                        </td>
                        <td>
                          <span className="badge keyword">{lead.keyword}</span>
                        </td>
                        <td style={{ maxWidth: "250px" }}>{lead.comment}</td>
                        <td>
                          <select
                            className="status-select"
                            value={lead.status}
                            onChange={(e) => void updateLeadStatus(lead.id, e.target.value)}
                          >
                            <option value="new">New</option>
                            <option value="contacted">Contacted</option>
                            <option value="converted">Converted</option>
                            <option value="archived">Archived</option>
                          </select>
                        </td>
                        <td>
                          <span className="badge tag">{lead.tags || "—"}</span>
                        </td>
                        <td>{lead.dms_sent_count}</td>
                        <td>{new Date(lead.created_at).toLocaleDateString()}</td>
                        <td>
                          <button
                            className="btn-icon-danger"
                            onClick={() => void deleteLead(lead.id)}
                            title="Delete lead"
                          >
                            <Trash2 size={14} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <Empty text="No leads matching your search criteria." />
            )}
          </div>
        )}

        {/* TAB 4: TEST SIMULATOR */}
        {activeTab === "simulator" && (
          <div className="panel">
            <div className="panel-title">
              <div>
                <small>TEST ENVIRONMENT</small>
                <h2>Instagram Event Simulator</h2>
              </div>
            </div>
            <p style={{ color: "#a1a1aa", fontSize: "13px", margin: "0 0 20px" }}>
              Verify how your automations parse incoming comments, interpolate user tags, select message variations, and trigger private DMs without needing live Instagram test posts.
            </p>

            <div className="sim-input-grid" style={{ marginBottom: "20px" }}>
              <div>
                <label style={{ fontSize: "11px", color: "#a1a1aa" }}>Instagram Username</label>
                <input
                  value={simUsername}
                  onChange={(e) => setSimUsername(e.target.value)}
                  style={{
                    width: "100%",
                    padding: "10px",
                    background: "#101013",
                    border: "1px solid #34343a",
                    borderRadius: "6px",
                    color: "#fff",
                    marginTop: "5px",
                  }}
                />
              </div>
              <div>
                <label style={{ fontSize: "11px", color: "#a1a1aa" }}>Comment Text</label>
                <input
                  value={simComment}
                  onChange={(e) => setSimComment(e.target.value)}
                  style={{
                    width: "100%",
                    padding: "10px",
                    background: "#101013",
                    border: "1px solid #34343a",
                    borderRadius: "6px",
                    color: "#fff",
                    marginTop: "5px",
                  }}
                />
              </div>
              <button
                className="button"
                disabled={simRunning}
                onClick={() => void runSimulation()}
              >
                <Play size={15} /> Run Simulation
              </button>
            </div>

            {simResult && (
              <div className="sim-pipeline">
                <div className="pipeline-step">
                  <span className="step-num">1</span>
                  <div>
                    <b>Keyword Matching & Rule Lookup:</b>
                    <p style={{ color: "#c4b5fd", margin: "4px 0" }}>{simResult.status_message}</p>
                  </div>
                </div>

                {simResult.matched && (
                  <>
                    <div className="pipeline-step">
                      <span className="step-num">2</span>
                      <div style={{ width: "100%" }}>
                        <b>Direct Message Delivery:</b>
                        <div className="chat-preview-bubble">
                          <span style={{ fontSize: "10px", color: "#a78bfa", display: "block" }}>
                            Outgoing DM to @{simUsername}
                          </span>
                          {simResult.dm_sent_preview}
                          {simResult.action_button && (
                            <div>
                              <span className="preview-button">
                                {simResult.action_button.title} ↗
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>

                    {simResult.comment_reply_preview && (
                      <div className="pipeline-step">
                        <span className="step-num">3</span>
                        <div style={{ width: "100%" }}>
                          <b>Public Comment Reply:</b>
                          <div className="comment-preview-bubble">
                            {simResult.comment_reply_preview}
                          </div>
                        </div>
                      </div>
                    )}
                  </>
                )}
              </div>
            )}
          </div>
        )}
      </section>

      {/* Meta Webhook Setup Modal */}
      {showMetaModal && (
        <div className="modal-overlay" onClick={() => setShowMetaModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Meta Developers Webhook Setup</h3>
              <button className="outline small" onClick={() => setShowMetaModal(false)}>
                ✕
              </button>
            </div>

            <p style={{ color: "#a1a1aa", fontSize: "13px" }}>
              To connect your real Instagram Business or Creator account, configure these details in the Meta App Dashboard under <b>Instagram &gt; Webhooks</b>:
            </p>

            <div style={{ marginTop: "16px" }}>
              <label style={{ fontSize: "11px", color: "#c4b5fd", fontWeight: "bold" }}>
                Callback URL (use ngrok or public domain for local dev):
              </label>
              <div className="copy-box">
                <span>{igStatus?.webhook_url || "http://localhost:8000/api/v1/webhooks/instagram"}</span>
                <button
                  className="outline small"
                  onClick={() =>
                    handleCopy(
                      igStatus?.webhook_url || "http://localhost:8000/api/v1/webhooks/instagram",
                      "url"
                    )
                  }
                >
                  {copiedKey === "url" ? <Check size={12} /> : <Copy size={12} />}
                </button>
              </div>

              <label style={{ fontSize: "11px", color: "#c4b5fd", fontWeight: "bold" }}>
                Verify Token:
              </label>
              <div className="copy-box">
                <span>{igStatus?.verify_token || "dmyou_verify_token"}</span>
                <button
                  className="outline small"
                  onClick={() => handleCopy(igStatus?.verify_token || "dmyou_verify_token", "token")}
                >
                  {copiedKey === "token" ? <Check size={12} /> : <Copy size={12} />}
                </button>
              </div>

              <label style={{ fontSize: "11px", color: "#c4b5fd", fontWeight: "bold" }}>
                Webhook Fields to Subscribe:
              </label>
              <div style={{ margin: "8px 0 16px", display: "flex", gap: "6px", flexWrap: "wrap" }}>
                <span className="badge trigger">comments</span>
                <span className="badge trigger">messages</span>
                <span className="badge trigger">messaging_postbacks</span>
                <span className="badge trigger">story_insights</span>
              </div>
            </div>

            <button
              className="button"
              style={{ width: "100%", justifyContent: "center" }}
              onClick={() => setShowMetaModal(false)}
            >
              Done
            </button>
          </div>
        </div>
      )}
    </main>
  );
}

function Stat({
  icon,
  value,
  label,
}: {
  icon: React.ReactNode;
  value: string | number;
  label: string;
}) {
  return (
    <article className="app-stat">
      <span>{icon}</span>
      <small>{label}</small>
      <strong>{value}</strong>
      <em>Real-time</em>
    </article>
  );
}

function Empty({ text }: { text: string }) {
  return (
    <div className="empty">
      <Zap size={20} />
      <p>{text}</p>
    </div>
  );
}
