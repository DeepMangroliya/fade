// Advisor view: students the early-alert model flags (with reasons), data questions, and outreach drafts to approve.

import { useEffect, useState } from "react";
import { applyMessages, Surface, SurfaceView } from "../a2ui/Renderer";
import { call } from "../api";

type Flagged = { student_id: string; program_id: string; week: number; score: number; reasons: string };
type ModelInfo = { version: string; auc: number; fairness: Record<string, number>; students_scored: number; rows: number };
type Draft = { id: string; student_id: string; message: string; reasons: string[]; status: string };

export function AdvisorPage() {
  const [model, setModel] = useState<ModelInfo | null>(null);
  const [flagged, setFlagged] = useState<Flagged[]>([]);
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [question, setQuestion] = useState("How many students in each program have an average quiz score below 60?");
  const [answer, setAnswer] = useState<{ sql: string; bytes_scanned: number; surface: Surface } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = async () => {
    setFlagged((await call<{ students: Flagged[] }>("advisor", "/api/advisor/flagged")).students);
    setDrafts(await call<Draft[]>("advisor", "/api/advisor/outreach"));
  };
  useEffect(() => { load().catch((e) => setError(String(e))); }, []);
  const act = async (label: string, work: () => Promise<unknown>) => {
    setBusy(label); setError(null);
    try { await work(); await load(); } catch (e) { setError(String(e)); } finally { setBusy(null); }
  };
  const post = <T,>(path: string, body: unknown = {}) => call<T>("advisor", path, { method: "POST", body: JSON.stringify(body) });

  return (
    <div className="studio-grid">
      <section className="panel span2">
        <header className="panel-header"><h2>Early alerts</h2><span className="context-chip">cs-diploma · synthetic data</span>
          <button className="btn btn-secondary push" disabled={!!busy} data-testid="retrain" onClick={() => act("retrain", async () => setModel(await post<ModelInfo>("/api/advisor/model")))}>{busy === "retrain" ? "Training…" : "Retrain model"}</button></header>
        {model && <div className="pad row gap small" data-testid="model-info">
          <span className="chip tone-info">AUC {model.auc}</span>
          <span className="chip">ESL flag rate {model.fairness.flag_rate_esl}</span><span className="chip">non-ESL {model.fairness.flag_rate_non_esl}</span>
          <span className={`chip tone-${model.fairness.parity_ratio >= 0.8 ? "success" : "warning"}`}>parity {model.fairness.parity_ratio}</span>
          <span className="muted">{model.students_scored} students scored from {model.rows} weekly rows</span></div>}
        <div className="pad scroll">
          <table className="a2ui-table"><thead><tr><th>Student</th><th>Week</th><th>Risk</th><th>What we noticed</th><th /></tr></thead>
            <tbody>{flagged.map((f) => (
              <tr key={f.student_id}><td>{f.student_id}</td><td>{f.week}</td><td><span className={`chip tone-${f.score > 0.8 ? "danger" : "warning"}`}>{Math.round(f.score * 100)}%</span></td><td>{f.reasons}</td>
                <td><button className="btn btn-secondary" disabled={!!busy} data-testid="draft-outreach" onClick={() => act(`draft-${f.student_id}`, () => post(`/api/advisor/outreach/${f.student_id}`))}>{busy === `draft-${f.student_id}` ? "Drafting…" : "Draft check-in"}</button></td></tr>
            ))}</tbody></table>
          {flagged.length === 0 && <div className="muted">No scores yet: retrain the model.</div>}
        </div>
      </section>

      <section className="panel span2">
        <header className="panel-header"><h2>Ask the data</h2><span className="context-chip">one SELECT · your programs only · byte cap</span></header>
        <div className="pad col">
          <div className="row gap"><input className="input" value={question} onChange={(e) => setQuestion(e.target.value)} />
            <button className="btn btn-primary" disabled={!!busy} data-testid="ask" onClick={() => act("ask", async () => {
              const r = await post<{ sql: string; bytes_scanned: number; a2ui: unknown }>("/api/advisor/ask", { question });
              const map = new Map<string, Surface>(); applyMessages(map, r.a2ui);
              setAnswer({ sql: r.sql, bytes_scanned: r.bytes_scanned, surface: [...map.values()][0] });
            })}>{busy === "ask" ? "Thinking…" : "Ask"}</button></div>
          {answer && <div className="col" data-testid="answer"><pre className="sql">{answer.sql}</pre><div className="muted small">{answer.bytes_scanned.toLocaleString()} bytes scanned</div><SurfaceView surface={answer.surface} /></div>}
        </div>
      </section>

      <section className="panel span2">
        <header className="panel-header"><h2>Outreach drafts</h2><span className="context-chip">never sent automatically</span></header>
        <div className="pad col scroll">
          {drafts.length === 0 && <div className="muted">No drafts.</div>}
          {drafts.map((d) => (
            <div key={d.id} className="a2ui-card" data-testid={`draft-${d.status}`}>
              <div className="row between"><b>To {d.student_id}</b><span className={`chip tone-${d.status === "approved" ? "success" : d.status === "draft" ? "info" : "default"}`}>{d.status}</span></div>
              <p className="pre">{d.message}</p>
              {d.status === "draft" && <div className="row gap end">
                <button className="btn btn-secondary" disabled={!!busy} onClick={() => act("discard", () => post(`/api/advisor/outreach/drafts/${d.id}`, { approve: false }))}>Discard</button>
                <button className="btn btn-primary" disabled={!!busy} data-testid="approve-outreach" onClick={() => act("approve", () => post(`/api/advisor/outreach/drafts/${d.id}`, { approve: true }))}>Approve</button></div>}
            </div>
          ))}
          {error && <div className="note error">{error}</div>}
        </div>
      </section>
    </div>
  );
}
