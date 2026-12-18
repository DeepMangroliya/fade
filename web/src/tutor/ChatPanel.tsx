// The tutor chat panel: header, messages with their views and citations, metrics, and the composer.

import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { Action, SurfaceView } from "../a2ui/Renderer";
import { Message } from "./useTutor";

export function ChatPanel(props: {
  title: string; context?: string; messages: Message[]; busy: boolean;
  onSend: (text: string) => void; onAction: (a: Action) => void; placeholder?: string;
}) {
  const [draft, setDraft] = useState("");
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [props.messages]);
  const submit = () => { if (draft.trim() && !props.busy) { props.onSend(draft.trim()); setDraft(""); } };
  return (
    <section className="panel chat">
      <header className="panel-header">
        <h2>{props.title}</h2>
        {props.context && <span className="context-chip">{props.context}</span>}
      </header>
      <div className="messages">
        {props.messages.length === 0 && <div className="empty">Ask about anything in the lectures, or pick a practice problem.</div>}
        {props.messages.map((m) => <Bubble key={m.id} m={m} onAction={props.onAction} />)}
        <div ref={end} />
      </div>
      <footer className="composer">
        <textarea rows={1} value={draft} placeholder={props.placeholder ?? "Ask the tutor…"} onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); } }} />
        <button className="send" disabled={props.busy || !draft.trim()} onClick={submit} aria-label="Send">➤</button>
      </footer>
    </section>
  );
}

function Bubble({ m, onAction }: { m: Message; onAction: (a: Action) => void }) {
  if (m.role === "user") return <div className="bubble user">{m.text}</div>;
  const help = m.surfaces.filter((s) => s.id !== "citations");
  const cites = m.surfaces.find((s) => s.id === "citations");
  return (
    <div className="bubble assistant">
      {help.map((s) => <SurfaceView key={s.id} surface={s} onAction={onAction} />)}
      {m.text ? <div className="md"><Markdown>{m.text}</Markdown></div> : m.pending && <div className="thinking"><i /><i /><i /> Finding the right slides…</div>}
      {cites && <details className="sources" open><summary>Sources</summary><SurfaceView surface={cites} /></details>}
      {m.grounding?.insufficient_evidence && <div className="note">Not covered by the course material, so no answer was invented.</div>}
      {!!m.grounding?.leak_blocks && <div className="note">The answer check held back {m.grounding.leak_blocks} sentence(s).</div>}
      {m.error && <div className="note error">{m.error}</div>}
      {m.problems.length > 0 && <div className="note">Skipped {m.problems.length} malformed view item(s).</div>}
      {m.metrics && <MetricsStrip metrics={m.metrics} />}
    </div>
  );
}

export function MetricsStrip({ metrics }: { metrics: NonNullable<Message["metrics"]> }) {
  const t = metrics.timings_ms;
  const fmt = (v?: number) => (v === undefined ? "–" : v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${Math.round(v)} ms`);
  return (
    <div className="metrics">
      <span title="Time from request to the first visible text">first text {fmt(t.ttft)}</span>
      <span title="Vector + keyword search in parallel">retrieval {fmt(t["retrieval.candidates"])}</span>
      <span title="Local model, request to last token">model {fmt(t["model.total"])}</span>
      <span>total {fmt(t.total)}</span>
      {metrics.output_tokens > 0 && <span>{metrics.input_tokens}→{metrics.output_tokens} tokens</span>}
    </div>
  );
}
