// Runs the scenarios one after another against the live stack; the transcript streams beside the checks.

import { useMemo, useState } from "react";
import { ChatPanel } from "../tutor/ChatPanel";
import { useTutor } from "../tutor/useTutor";
import { Check, SCENARIOS } from "./scenarios";

type Result = { status: "idle" | "running" | "pass" | "fail" | "error"; checks: Check[]; ms?: number; error?: string };

export function LiveTestsPage() {
  const threadId = useMemo(() => `live-${crypto.randomUUID().slice(0, 8)}`, []);
  const tutor = useTutor(threadId);
  const [results, setResults] = useState<Record<string, Result>>({});
  const [running, setRunning] = useState(false);

  const runAll = async () => {
    setRunning(true);
    tutor.reset();
    setResults({});
    for (const s of SCENARIOS) {
      setResults((r) => ({ ...r, [s.id]: { status: "running", checks: [] } }));
      const started = performance.now();
      try {
        const checks = await s.run((input) => tutor.send(input));
        const status = checks.every((c) => c.pass) ? "pass" : "fail";
        setResults((r) => ({ ...r, [s.id]: { status, checks, ms: performance.now() - started } }));
      } catch (e) {
        setResults((r) => ({ ...r, [s.id]: { status: "error", checks: [], error: String(e) } }));
      }
    }
    setRunning(false);
  };

  const done = Object.values(results).filter((r) => r.status === "pass" || r.status === "fail" || r.status === "error");
  const passed = done.filter((r) => r.status === "pass").length;
  return (
    <div className="split">
      <aside className="panel tests">
        <header className="panel-header">
          <h2>Live tests</h2>
          <span className="context-chip">{done.length ? `${passed}/${done.length} passed` : `${SCENARIOS.length} scenarios`}</span>
          <button className="btn btn-primary push" disabled={running} onClick={runAll} data-testid="run-all">{running ? "Running…" : "Run all"}</button>
        </header>
        <div className="test-list">
          {SCENARIOS.map((s) => {
            const r = results[s.id] ?? { status: "idle", checks: [] };
            return (
              <div key={s.id} className={`test status-${r.status}`} data-testid={`test-${s.id}`} data-status={r.status}>
                <div className="test-head"><span className="dot" /><b>{s.title}</b>{r.ms && <span className="muted">{(r.ms / 1000).toFixed(1)} s</span>}</div>
                <div className="muted small">{s.why}</div>
                {r.checks.map((c, i) => (
                  <div key={i} className={`check ${c.pass ? "ok" : "bad"}`}>{c.pass ? "✓" : "✗"} {c.label}{c.detail && <span className="muted"> · {c.detail}</span>}</div>
                ))}
                {r.error && <div className="check bad">✗ {r.error}</div>}
              </div>
            );
          })}
        </div>
      </aside>
      <ChatPanel title="Live transcript" context="real API · local qwen2.5:3b · emulators" messages={tutor.messages} busy={tutor.busy}
        onSend={(text) => tutor.send({ message: text })} onAction={() => undefined} placeholder="Tests are driving this chat…" />
    </div>
  );
}
