// Instructor view: where students get stuck, explanation cards waiting for approval, and reply rankings.

import { useEffect, useState } from "react";
import { call } from "../api";

type Card = { id: string; concept_id: string; status: string; body: string; draft_body: string; misconception: string; version: number; shown: number; solved_after: number; suggest_retire: boolean };
type Comparison = { id: string; prompt: string; hint_level: number; reply_a: string; reply_b: string };
type Overview = { concepts: { id: string; name: string }[]; stuck: { concept_id: string; students: number; high_hint_turns: number }[]; cards: Card[]; comparisons: Comparison[] };
type Training = { version: string; weights: Record<string, number>; promoted: boolean; real_pairs: number; synthetic_pairs: number; candidate_accuracy: number; baseline_accuracy: number; held_out: number; passed: boolean; reason: string };

export function StudioPage() {
  const [data, setData] = useState<Overview | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [prompt, setPrompt] = useState("Why does my while loop never stop?");
  const [training, setTraining] = useState<Training | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => call<Overview>("instructor", "/api/studio/overview").then(setData).catch((e) => setError(String(e)));
  useEffect(() => { load(); }, []);
  const act = async (label: string, work: () => Promise<unknown>) => {
    setBusy(label); setError(null);
    try { await work(); await load(); } catch (e) { setError(String(e)); } finally { setBusy(null); }
  };
  const name = (id: string) => data?.concepts.find((c) => c.id === id)?.name ?? id;
  const post = (path: string, body: unknown = {}) => call("instructor", path, { method: "POST", body: JSON.stringify(body) });

  return (
    <div className="studio-grid">
      <section className="panel">
        <header className="panel-header"><h2>Where students get stuck</h2><span className="context-chip">hint level 2+ turns</span></header>
        <div className="pad col">
          {data?.stuck.length === 0 && <div className="muted">No high-level hint turns yet. Use the tutor to generate some.</div>}
          {data?.stuck.map((s) => (
            <div key={s.concept_id} className="row between card-row">
              <div><b>{name(s.concept_id)}</b><div className="muted small">{s.students} student(s) · {s.high_hint_turns} turns</div></div>
              <button className="btn btn-secondary" disabled={!!busy} onClick={() => act(`draft-${s.concept_id}`, () => post("/api/studio/cards", { concept_id: s.concept_id }))}>
                {busy === `draft-${s.concept_id}` ? "Drafting…" : "Draft a card"}</button>
            </div>
          ))}
          <div className="row gap"><select id="concept" className="select">{data?.concepts.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
            <button className="btn btn-secondary" disabled={!!busy} data-testid="draft-any"
              onClick={() => act("draft-any", () => post("/api/studio/cards", { concept_id: (document.getElementById("concept") as HTMLSelectElement).value }))}>
              {busy === "draft-any" ? "Drafting…" : "Draft for concept"}</button></div>
        </div>
      </section>

      <section className="panel span2">
        <header className="panel-header"><h2>Explanation cards</h2><span className="context-chip">nothing reaches students without approval</span></header>
        <div className="pad col scroll">
          {data?.cards.length === 0 && <div className="muted">No cards yet.</div>}
          {data?.cards.map((c) => (
            <div key={c.id} className="a2ui-card" data-testid={`card-${c.status}`}>
              <div className="row between"><b>{name(c.concept_id)}</b><span className={`chip tone-${c.status === "approved" ? "success" : c.status === "candidate" ? "info" : "default"}`}>{c.status} · v{c.version}</span></div>
              {c.status === "candidate"
                ? <textarea className="editor" value={edits[c.id] ?? c.body} onChange={(e) => setEdits({ ...edits, [c.id]: e.target.value })} />
                : <p>{c.body}</p>}
              {c.misconception && <div className="muted small">Common mistake: {c.misconception}</div>}
              {c.status === "approved" && <div className="muted small">Shown {c.shown} · solved after {c.solved_after}{c.suggest_retire && " · suggested for retirement"}</div>}
              <div className="row gap end">
                {c.status === "candidate" && <>
                  <button className="btn btn-secondary" disabled={!!busy} onClick={() => act("reject", () => post(`/api/studio/cards/${c.id}`, { status: "rejected", reason: "not accurate enough" }))}>Reject</button>
                  <button className="btn btn-primary" disabled={!!busy} data-testid="approve" onClick={() => act("approve", () => post(`/api/studio/cards/${c.id}`, { status: "approved", body: edits[c.id] ?? c.body, reason: "reviewed" }))}>Approve{edits[c.id] && edits[c.id] !== c.body ? " with edits" : ""}</button>
                </>}
                {c.status === "approved" && <button className="btn btn-secondary" disabled={!!busy} onClick={() => act("retire", () => post(`/api/studio/cards/${c.id}`, { status: "retired", reason: "replaced" }))}>Retire</button>}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="panel span2">
        <header className="panel-header"><h2>Rank tutor replies</h2><span className="context-chip">each ranking is a preference pair</span></header>
        <div className="pad col scroll">
          <div className="row gap"><input className="input" value={prompt} onChange={(e) => setPrompt(e.target.value)} />
            <button className="btn btn-secondary" disabled={!!busy} data-testid="new-comparison" onClick={() => act("compare", () => post("/api/studio/comparisons", { prompt, hint_level: 1 }))}>
              {busy === "compare" ? "Generating two replies…" : "Generate pair"}</button></div>
          {data?.comparisons.map((c) => (
            <div key={c.id} className="compare">
              <div className="muted small">Student: {c.prompt}</div>
              <div className="compare-grid">
                {(["a", "b"] as const).map((w) => (
                  <div key={w} className="a2ui-card"><p className="pre">{w === "a" ? c.reply_a : c.reply_b}</p>
                    <button className="btn btn-primary" disabled={!!busy} data-testid={`prefer-${w}`} onClick={() => act("rank", () => post(`/api/studio/comparisons/${c.id}`, { winner: w }))}>This one teaches better</button></div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="panel">
        <header className="panel-header"><h2>Reward model</h2><span className="context-chip">gated</span></header>
        <div className="pad col">
          <div className="muted small">Bradley–Terry model over teaching features. Synthetic bootstrap pairs train it but never count toward the gate. The tutor's model weights never change: this is preference learning, not RLHF.</div>
          <button className="btn btn-primary" disabled={!!busy} data-testid="train" onClick={() => act("train", async () => setTraining(await post("/api/studio/reward-model") as Training))}>{busy === "train" ? "Training…" : "Train and evaluate"}</button>
          {training && <div className="col small" data-testid="training-result">
            <div><b>{training.passed ? "Gate passed" : "Gate not passed"}</b> · {training.reason}</div>
            <div>held-out real pairs {training.held_out} · accuracy {training.candidate_accuracy.toFixed(2)} vs {training.baseline_accuracy.toFixed(2)}</div>
            <div>{training.real_pairs} real + {training.synthetic_pairs} synthetic pairs · {training.promoted ? "promoted" : "kept current model"}</div>
            <table className="a2ui-table"><tbody>{Object.entries(training.weights).map(([k, v]) => <tr key={k}><td>{k}</td><td>{v}</td></tr>)}</tbody></table>
          </div>}
          {error && <div className="note error">{error}</div>}
        </div>
      </section>
    </div>
  );
}
