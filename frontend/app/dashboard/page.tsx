"use client";

import { FormEvent, useEffect, useState } from "react";
import { CheckCircle2, ExternalLink, Plus, RefreshCw, Users, Zap } from "lucide-react";

type Stats = { total_leads: number; messages_sent: number; active_automations: number; conversion_rate: number };
type Automation = { id: string; name: string; keyword: string; dm_template: string; tag?: string; is_active: boolean; messages_sent: number };
type Lead = { id: string; instagram_username: string; comment: string; keyword: string; status: string; tags: string; created_at: string };
const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export default function DashboardPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [automations, setAutomations] = useState<Automation[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const load = async () => {
    try {
      setError("");
      const [statsResponse, automationResponse, leadResponse] = await Promise.all([fetch(`${api}/dashboard`), fetch(`${api}/automations`), fetch(`${api}/leads`)]);
      if (![statsResponse, automationResponse, leadResponse].every((response) => response.ok)) throw new Error("API unavailable");
      setStats(await statsResponse.json()); setAutomations(await automationResponse.json()); setLeads(await leadResponse.json());
    } catch { setError("Connect the API at localhost:8000 to load live DMyou data."); }
  };
  useEffect(() => { void load(); }, []);

  const createAutomation = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault(); const data = new FormData(event.currentTarget); setSaving(true);
    try { const response = await fetch(`${api}/automations`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: data.get("name"), keyword: data.get("keyword"), dm_template: data.get("message"), tag: data.get("tag") }) }); if (!response.ok) throw new Error(); event.currentTarget.reset(); await load(); } catch { setError("Could not create the automation. Make sure the API is running."); } finally { setSaving(false); }
  };
  const toggle = async (automation: Automation) => { await fetch(`${api}/automations/${automation.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ is_active: !automation.is_active }) }); await load(); };

  return <main className="app-shell"><aside className="app-side"><a className="brand" href="/"><span>d</span>DMyou</a><nav><a className="selected" href="#overview">Overview</a><a href="#automations">Automations</a><a href="#leads">Leads</a></nav><div className="connection"><small>INSTAGRAM</small><b><CheckCircle2 size={14} /> Connection ready</b><p>Connect Meta OAuth in production.</p></div></aside><section className="app-content"><header className="app-header"><div><small>CREATOR WORKSPACE</small><h1>Good morning, Anika <span>✦</span></h1></div><button className="outline" onClick={() => void load()}><RefreshCw size={15} /> Refresh</button></header>{error && <p className="api-notice">{error}</p>}
    <section id="overview" className="stat-grid"><Stat icon={<Users size={18}/>} value={stats?.total_leads ?? "—"} label="Total leads"/><Stat icon={<Zap size={18}/>} value={stats?.messages_sent ?? "—"} label="DMs sent"/><Stat icon={<CheckCircle2 size={18}/>} value={stats ? `${stats.conversion_rate}%` : "—"} label="Conversion rate"/><Stat icon={<Plus size={18}/>} value={stats?.active_automations ?? "—"} label="Active automations"/></section>
    <section id="automations" className="workspace-grid"><div className="panel"><div className="panel-title"><div><small>AUTOMATION BUILDER</small><h2>Create a reply flow</h2></div></div><form onSubmit={createAutomation} className="automation-form"><label>Automation name<input name="name" required placeholder="Send guide to commenters"/></label><label>Keyword<input name="keyword" required placeholder="Guide"/></label><label>DM message<textarea name="message" required placeholder="Hey {{username}}, here’s the guide you asked for!"/></label><label>Lead tag <input name="tag" placeholder="guide-interest"/></label><button className="button" disabled={saving}>{saving ? "Creating..." : "Create automation"} <Plus size={16}/></button></form></div><div className="panel"><div className="panel-title"><div><small>LIVE RULES</small><h2>Your automations</h2></div><span>{automations.length} total</span></div><div className="automation-list">{automations.length ? automations.map(item => <article key={item.id}><div><b>{item.name}</b><p>IF comment contains <strong>“{item.keyword}”</strong></p><small>{item.messages_sent} messages sent</small></div><button className={item.is_active ? "switch on" : "switch"} aria-label="Toggle automation" onClick={() => void toggle(item)}><i/></button></article>) : <Empty text="Create your first keyword automation."/>}</div></div></section>
    <section id="leads" className="panel lead-panel"><div className="panel-title"><div><small>CONTACTS</small><h2>Recent leads</h2></div><a href="#leads">View all <ExternalLink size={14}/></a></div>{leads.length ? <div className="lead-table"><div className="thead"><span>CONTACT</span><span>KEYWORD</span><span>STATUS</span><span>COMMENT</span></div>{leads.slice(0,8).map(lead => <div className="trow" key={lead.id}><b>@{lead.instagram_username}</b><span className="keyword">{lead.keyword}</span><span className="status">{lead.status}</span><span>{lead.comment}</span></div>)}</div> : <Empty text="New keyword matches will appear here as leads."/>}</section>
  </section></main>;
}

function Stat({ icon, value, label }: { icon: React.ReactNode; value: string | number; label: string }) { return <article className="app-stat"><span>{icon}</span><small>{label}</small><strong>{value}</strong><em>Live data</em></article>; }
function Empty({ text }: { text: string }) { return <div className="empty"><Zap size={19}/><p>{text}</p></div>; }
