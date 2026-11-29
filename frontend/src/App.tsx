import { useEffect, useState } from "react";

const API = (import.meta.env.VITE_API_URL as string | undefined) ?? "";
type Inputs = { logs: string; trace: string; config: string; notes: string };
type Step = { step: string; verified: boolean };
type Packet = {
  title: string; severity: string; bucket: string; confidence: number; rationale: string; run_id?: string | null;
  timestamps: string[]; service?: string | null; error_codes: string[]; environment?: string | null;
  affected_scope: string; field_impact: string; evidence: string[]; repro_steps: Step[];
  workaround?: string | null; next_steps: string[];
};
type Match = { id: number; title: string; bucket: string; status: string; score: number; vector_score: number; text_score: number; workaround?: string | null };
type Result = { packet: Packet; matches: Match[]; redactions: number; markdown: string };
type Preset = Inputs & { id: string; name: string };
type Saved = { id: number; title: string; severity: string; bucket: string; created_at: string };

const EMPTY: Inputs = { logs: "", trace: "", config: "", notes: "" };
const TABS = ["Input", "Triage Packet", "Known Workarounds", "Incident History"] as const;
const SEV: Record<string, string> = { P0: "bg-red-600", P1: "bg-orange-600", P2: "bg-yellow-600", P3: "bg-slate-600" };
const STATUS: Record<string, string> = { "Verified Workaround": "text-emerald-400", "Open Product Bug": "text-red-400", "Resolved in Release": "text-sky-400" };

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(API + path, { headers: { "Content-Type": "application/json" }, ...init });
  if (!r.ok) {
    const body = await r.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${r.status})`);
  }
  return r.json();
}

export default function App() {
  const [tab, setTab] = useState<(typeof TABS)[number]>("Input");
  const [inp, setInp] = useState<Inputs>(EMPTY);
  const [redact, setRedact] = useState(true);
  const [presets, setPresets] = useState<Preset[]>([]);
  const [res, setRes] = useState<Result | null>(null);
  const [hist, setHist] = useState<Saved[]>([]);
  const [wa, setWa] = useState("");
  const [status, setStatus] = useState("Verified Workaround");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  const loadHist = () => api<Saved[]>("/api/incidents").then(setHist).catch(() => {});
  useEffect(() => { api<Preset[]>("/api/presets").then(setPresets).catch((e) => setErr(e.message)); loadHist(); }, []);

  async function run() {
    setBusy(true); setErr(""); setMsg("");
    try {
      const r = await api<Result>("/api/triage", { method: "POST", body: JSON.stringify({ ...inp, redact }) });
      setRes(r); setTab("Triage Packet");
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  }
  async function save() {
    if (!res) return;
    try {
      const r = await api<{ knowledge_id: number | null }>("/api/incidents", {
        method: "POST", body: JSON.stringify({ packet: res.packet, workaround: wa, status }) });
      setMsg(r.knowledge_id ? "Saved incident and added workaround to knowledge base." : "Saved incident.");
      setWa(""); loadHist();
    } catch (e) { setErr((e as Error).message); }
  }
  const copy = (t: string) => navigator.clipboard.writeText(t).then(() => setMsg("Copied to clipboard."));
  const download = () => {
    if (!res) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([res.markdown], { type: "text/markdown" }));
    a.download = "escalation-packet.md"; a.click();
  };

  const box = "w-full h-32 bg-slate-900 border border-slate-700 rounded p-2 font-mono text-xs focus:outline-none focus:border-sky-500";
  const btn = "px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 border border-slate-700";

  return (
    <div className="max-w-6xl mx-auto p-4">
      <header className="flex items-baseline gap-3 mb-3">
        <h1 className="text-lg font-semibold text-sky-400">Bug Analysis & Escalation Assistant</h1>
        <span className="text-slate-500">Field-to-product escalation &amp; bug triage</span>
      </header>
      <nav className="flex gap-1 border-b border-slate-800 mb-4">
        {TABS.map((t) => (
          <button key={t} onClick={() => setTab(t)}
            className={`px-3 py-2 -mb-px border-b-2 ${tab === t ? "border-sky-500 text-sky-300" : "border-transparent text-slate-400 hover:text-slate-200"}`}>{t}</button>
        ))}
      </nav>
      {err && <div className="mb-3 p-2 rounded bg-red-950 border border-red-800 text-red-200">{err}</div>}
      {msg && <div className="mb-3 p-2 rounded bg-emerald-950 border border-emerald-800 text-emerald-200">{msg}</div>}

      {tab === "Input" && (
        <section>
          <div className="flex flex-wrap items-center gap-2 mb-3">
            <span className="text-slate-500">Presets:</span>
            {presets.map((p) => <button key={p.id} className={btn} onClick={() => setInp({ logs: p.logs, trace: p.trace, config: p.config, notes: p.notes })}>{p.name}</button>)}
            <button className={btn} onClick={() => setInp(EMPTY)}>Clear</button>
          </div>
          <div className="grid md:grid-cols-2 gap-3">
            {(["logs", "trace", "config", "notes"] as const).map((k) => (
              <label key={k} className="block">
                <span className="text-xs uppercase tracking-wide text-slate-500">{{ logs: "Deployment logs", trace: "Stack trace", config: "Config (YAML/JSON/ENV)", notes: "Field / customer notes" }[k]}</span>
                <textarea className={box} value={inp[k]} onChange={(e) => setInp({ ...inp, [k]: e.target.value })} />
              </label>
            ))}
          </div>
          <div className="flex items-center gap-4 mt-3">
            <label className="flex items-center gap-2"><input type="checkbox" checked={redact} onChange={(e) => setRedact(e.target.checked)} />Redact secrets before processing</label>
            <button disabled={busy || !Object.values(inp).some((v) => v.trim())} onClick={run}
              className="px-4 py-1.5 rounded bg-sky-600 hover:bg-sky-500 disabled:opacity-40 font-medium">{busy ? "Triaging…" : "Synthesize packet"}</button>
          </div>
        </section>
      )}

      {tab === "Triage Packet" && (res ? (
        <section className="space-y-4">
          <div className="flex items-center gap-3">
            <span className={`px-2 py-0.5 rounded font-bold ${SEV[res.packet.severity]}`}>{res.packet.severity}</span>
            <h2 className="text-base font-semibold flex-1">{res.packet.title}</h2>
            <button className={btn} onClick={() => copy(res.markdown)}>Copy Markdown</button>
            <button className={btn} onClick={download}>Download .md</button>
          </div>
          <div className="p-3 rounded bg-slate-900 border border-slate-800">
            <div><b>{res.packet.bucket}</b> · confidence {(res.packet.confidence * 100).toFixed(0)}%
              {res.redactions > 0 && <span className="ml-3 text-amber-400">{res.redactions} secret(s) redacted</span>}</div>
            <p className="text-slate-400 mt-1">{res.packet.rationale}</p>
          </div>
          <dl className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
            {([["Run ID", res.packet.run_id], ["Service", res.packet.service], ["Environment", res.packet.environment],
              ["Timestamps", res.packet.timestamps.join(", ")], ["Error codes", res.packet.error_codes.join(", ")], ["Scope", res.packet.affected_scope]] as [string, string | null | undefined][])
              .map(([k, v]) => <div key={k} className="p-2 rounded bg-slate-900 border border-slate-800"><dt className="text-slate-500">{k}</dt><dd className="break-words">{v || "n/a"}</dd></div>)}
          </dl>
          <Sec title="Field impact"><p>{res.packet.field_impact}</p></Sec>
          <Sec title="Evidence">{res.packet.evidence.map((e, i) => <pre key={i} className="p-2 mb-1 rounded bg-slate-900 border border-slate-800 text-xs overflow-x-auto">{e}</pre>)}</Sec>
          <Sec title="Reproduction steps"><ol className="list-decimal ml-5 space-y-1">
            {res.packet.repro_steps.map((s, i) => <li key={i}><span className={s.verified ? "text-emerald-400" : "text-amber-400"}>[{s.verified ? "verified" : "inferred"}]</span> {s.step}</li>)}</ol></Sec>
          <Sec title="Immediate field workaround"><p>{res.packet.workaround || "None identified."}</p></Sec>
          <Sec title="Proposed next steps"><ul className="list-disc ml-5">{res.packet.next_steps.map((n, i) => <li key={i}>{n}</li>)}</ul></Sec>
          <div className="p-3 rounded bg-slate-900 border border-slate-800 space-y-2">
            <h3 className="font-semibold">Save to history / knowledge base</h3>
            <textarea className={box + " h-20"} placeholder="Optional: verified workaround to add to the knowledge base" value={wa} onChange={(e) => setWa(e.target.value)} />
            <div className="flex gap-2">
              <select className={btn} value={status} onChange={(e) => setStatus(e.target.value)}>
                {["Verified Workaround", "Open Product Bug", "Resolved in Release"].map((s) => <option key={s}>{s}</option>)}</select>
              <button className="px-3 py-1.5 rounded bg-emerald-700 hover:bg-emerald-600" onClick={save}>Save</button>
            </div>
          </div>
        </section>
      ) : <Empty />)}

      {tab === "Known Workarounds" && (res ? (res.matches.length ? (
        <section className="space-y-3">
          {res.matches.map((m) => (
            <div key={m.id} className="p-3 rounded bg-slate-900 border border-slate-800">
              <div className="flex justify-between gap-3"><b>#{m.id} {m.title}</b><span className="text-sky-300">{(m.score * 100).toFixed(0)}% match</span></div>
              <div className="text-xs text-slate-500">{m.bucket} · <span className={STATUS[m.status]}>{m.status}</span> · vector {m.vector_score.toFixed(2)} · text {m.text_score.toFixed(2)}</div>
              {m.workaround && <p className="mt-2 p-2 rounded bg-slate-950 border border-slate-800"><b>Workaround:</b> {m.workaround}</p>}
            </div>))}
        </section>) : <p className="text-slate-500">No similar past issues found.</p>) : <Empty />)}

      {tab === "Incident History" && (
        <section>
          <button className={btn + " mb-3"} onClick={loadHist}>Refresh</button>
          {hist.length === 0 ? <p className="text-slate-500">No saved incidents yet.</p> : (
            <table className="w-full text-left"><thead className="text-slate-500 text-xs"><tr><th className="p-2">ID</th><th>Sev</th><th>Title</th><th>Bucket</th><th>Saved</th></tr></thead>
              <tbody>{hist.map((h) => <tr key={h.id} className="border-t border-slate-800"><td className="p-2">#{h.id}</td>
                <td><span className={`px-1.5 rounded ${SEV[h.severity]}`}>{h.severity}</span></td><td>{h.title}</td><td>{h.bucket}</td><td className="text-slate-500">{h.created_at.slice(0, 16)}</td></tr>)}</tbody></table>)}
        </section>
      )}
    </div>
  );
}

const Sec = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <div><h3 className="text-xs uppercase tracking-wide text-slate-500 mb-1">{title}</h3>{children}</div>);
const Empty = () => <p className="text-slate-500">Run a triage from the Input tab first.</p>;
