// Student view: practice problems with mastery on the left, the Socratic tutor on the right.

import { useEffect, useMemo, useState } from "react";
import { A2uiMessage, Action, applyMessages, Surface, SurfaceView } from "../a2ui/Renderer";
import { call } from "../api";
import { ChatPanel } from "./ChatPanel";
import { useTutor } from "./useTutor";

type PracticeItem = { problem_id: string; concept: string; mastery: number; a2ui: A2uiMessage[] };

export function TutorPage() {
  const threadId = useMemo(() => crypto.randomUUID().slice(0, 12), []);
  const tutor = useTutor(threadId);
  const [items, setItems] = useState<PracticeItem[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const load = () => call<{ problems: PracticeItem[] }>("student", "/api/tutor/practice").then((d) => setItems(d.problems));
  useEffect(() => { load(); }, []);
  const activeItem = items.find((i) => i.problem_id === active);
  const surface = useMemo(() => {
    if (!activeItem) return null;
    const map = new Map<string, Surface>();
    applyMessages(map, activeItem.a2ui);
    return [...map.values()][0];
  }, [activeItem]);

  const onAction = async (a: Action) => {
    const problem_id = String(a.context.problem_id ?? active ?? "");
    if (a.name === "practice.answer" && a.value) await tutor.send({ message: a.value, problem_id, mode: "answer" });
    if (a.name === "practice.help") await tutor.send({ message: "I'm stuck, can I get a hint?", problem_id });
    load();
  };

  return (
    <div className="split">
      <aside className="panel practice">
        <header className="panel-header"><h2>Practice</h2><span className="context-chip">MIT 6.0001 · lectures 1–6</span></header>
        <div className="practice-list">
          {items.map((i) => (
            <button key={i.problem_id} className={`practice-item ${active === i.problem_id ? "active" : ""}`} onClick={() => setActive(i.problem_id)}>
              <span>{i.concept}</span><span className="mini-bar"><i style={{ width: `${Math.round(i.mastery * 100)}%` }} /></span>
            </button>
          ))}
        </div>
        {surface && <div className="practice-card"><SurfaceView surface={surface} onAction={onAction} /></div>}
      </aside>
      <ChatPanel title="Scaffold Tutor" context={activeItem ? `Working on: ${activeItem.concept}` : "Intro to Python"}
        messages={tutor.messages} busy={tutor.busy}
        onSend={(text) => tutor.send({ message: text, problem_id: active ?? undefined })} onAction={onAction} />
    </div>
  );
}
