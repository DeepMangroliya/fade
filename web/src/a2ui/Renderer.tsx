// Renders A2UI 1.0 surfaces with the Scaffold catalog. Anything malformed is shown as a notice, never executed.

import { useState } from "react";

type Component = { id: string; component: string; [prop: string]: unknown };
export type A2uiMessage = { version: string; [kind: string]: unknown };
export type Surface = { id: string; root: string; components: Map<string, Component> };
export type Action = { name: string; context: Record<string, unknown>; value?: string };

const KNOWN = new Set(["Column", "Row", "Card", "Text", "Badge", "Progress", "Steps", "Citation", "TextField", "Button", "Table"]);

/** Apply messages to the surfaces map; returns problems found so the caller can show them. */
export function applyMessages(surfaces: Map<string, Surface>, messages: unknown): string[] {
  if (!Array.isArray(messages)) return ["A2UI payload is not a list of messages"];
  const problems: string[] = [];
  for (const raw of messages) {
    const m = raw as A2uiMessage;
    if (!m || m.version !== "1.0") { problems.push("message without version 1.0 ignored"); continue; }
    if (m.createSurface) {
      const s = m.createSurface as { surfaceId: string };
      surfaces.set(s.surfaceId, { id: s.surfaceId, root: "", components: new Map() });
    } else if (m.updateComponents) {
      const u = m.updateComponents as { surfaceId: string; root: string; components: Component[] };
      const surface = surfaces.get(u.surfaceId);
      if (!surface || !Array.isArray(u.components)) { problems.push(`update for unknown surface ${u.surfaceId}`); continue; }
      surface.root = u.root;
      for (const c of u.components) {
        if (c && typeof c.id === "string" && KNOWN.has(c.component)) surface.components.set(c.id, c);
        else problems.push(`unknown component ${String(c?.component)} dropped`);
      }
    } else if (m.deleteSurface) {
      surfaces.delete((m.deleteSurface as { surfaceId: string }).surfaceId);
    } else problems.push("unsupported A2UI message ignored");
  }
  return problems;
}

export function SurfaceView({ surface, onAction }: { surface: Surface; onAction?: (a: Action) => void }) {
  return <div className="a2ui">{render(surface, surface.root, onAction, new Set())}</div>;
}

function render(s: Surface, id: string, onAction: ((a: Action) => void) | undefined, seen: Set<string>): React.ReactNode {
  const c = s.components.get(id);
  // A missing or cyclic reference renders nothing rather than looping or crashing the chat.
  if (!c || seen.has(id)) return null;
  const next = new Set(seen).add(id);
  const kids = (ids: unknown) => (Array.isArray(ids) ? ids : []).map((k) => <span key={String(k)} className="a2ui-slot">{render(s, String(k), onAction, next)}</span>);
  switch (c.component) {
    case "Column": return <div className={`a2ui-col gap-${c.gap ?? "md"}`}>{kids(c.children)}</div>;
    case "Row": return <div className={`a2ui-row align-${c.align ?? "start"}`}>{kids(c.children)}</div>;
    case "Card": return <div className={`a2ui-card tone-${c.tone ?? "default"}`}>{render(s, String(c.child), onAction, next)}</div>;
    case "Text": return <div className={`a2ui-text v-${c.variant ?? "body"}`}>{String(c.text)}</div>;
    case "Badge": return <span className={`chip tone-${c.tone ?? "default"}`}>{String(c.text)}</span>;
    case "Progress": return <Progress value={Number(c.value)} label={String(c.label ?? "")} />;
    case "Steps": return <Steps total={Number(c.total)} current={Number(c.current)} labels={(c.labels as string[]) ?? []} />;
    case "Citation": return <CitationCard c={c} />;
    case "TextField": return <Field c={c} onAction={onAction} />;
    case "Button": {
      const a = (c.action as { event: { name: string; context?: Record<string, unknown> } }).event;
      return <button className={`btn btn-${c.variant ?? "primary"}`} onClick={() => onAction?.({ name: a.name, context: a.context ?? {} })}>{String(c.label)}</button>;
    }
    case "Table": {
      const cols = (c.columns as string[]) ?? [];
      const rows = (c.rows as unknown[][]) ?? [];
      return <table className="a2ui-table"><thead><tr>{cols.map((h) => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j}>{String(v)}</td>)}</tr>)}</tbody></table>;
    }
  }
  return null;
}

function Progress({ value, label }: { value: number; label: string }) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  return <div className="progress" title={`${label}: ${pct}%`}><div className="progress-bar"><div style={{ width: `${pct}%` }} /></div><span>{label} {pct}%</span></div>;
}

function Steps({ total, current, labels }: { total: number; current: number; labels: string[] }) {
  return <div className="steps">{Array.from({ length: total }, (_, i) => (
    <div key={i} className={`step ${i < current ? "done" : ""} ${i === current ? "now" : ""}`}><i />{labels[i] ?? i}</div>
  ))}</div>;
}

function CitationCard({ c }: { c: Component }) {
  return <a className={`citation ${c.supported === false ? "weak" : ""}`} href={String(c.url ?? "#")} target="_blank" rel="noreferrer">
    <b>S{String(c.index)}</b><div><div className="citation-title">{String(c.title)} · slide {String(c.page)}</div>
    <div className="citation-snippet">{String(c.snippet ?? "")}</div>
    {c.supported === false && <div className="citation-warn">This citation only loosely matches its slide.</div>}</div></a>;
}

function Field({ c, onAction }: { c: Component; onAction?: (a: Action) => void }) {
  const [value, setValue] = useState("");
  const a = (c.action as { event: { name: string; context?: Record<string, unknown> } }).event;
  const submit = () => { if (value.trim()) { onAction?.({ name: a.name, context: a.context ?? {}, value }); setValue(""); } };
  return <div className="field"><input aria-label={String(c.label)} placeholder={String(c.placeholder ?? "")} value={value}
    onChange={(e) => setValue(e.target.value)} onKeyDown={(e) => e.key === "Enter" && submit()} />
    <button className="btn btn-primary" onClick={submit}>Check</button></div>;
}
