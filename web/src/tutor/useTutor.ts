// One tutor conversation: sends turns and folds the AG-UI events into messages, views and metrics.

import { useCallback, useRef, useState } from "react";
import { applyMessages, Surface } from "../a2ui/Renderer";
import { AguiEvent, stream } from "../api";

export type Metrics = { timings_ms: Record<string, number>; input_tokens: number; output_tokens: number };
export type Grounding = { unsupported_sentences: number; fabricated_markers: number; leak_blocks: number; insufficient_evidence: boolean };
export type Message = {
  id: string;
  role: "user" | "assistant";
  text: string;
  surfaces: Surface[];
  metrics?: Metrics;
  grounding?: Grounding;
  problems: string[];
  error?: string;
  pending?: boolean;
};
export type TurnInput = { message: string; problem_id?: string; mode?: "ask" | "answer" };

export function useTutor(threadId: string) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);

  const send = useCallback(async (input: TurnInput, onEvent?: (e: AguiEvent) => void): Promise<Message> => {
    if (busyRef.current) throw new Error("a turn is already running");
    busyRef.current = true;
    setBusy(true);
    const id = crypto.randomUUID();
    const reply: Message = { id, role: "assistant", text: "", surfaces: [], problems: [], pending: true };
    const surfaces = new Map<string, Surface>();
    const show = () => setMessages((all) => all.map((m) => (m.id === id ? { ...reply, surfaces: [...surfaces.values()] } : m)));
    setMessages((all) => [...all, { id: crypto.randomUUID(), role: "user", text: input.message, surfaces: [], problems: [] }, reply]);
    try {
      await stream("student", "/api/tutor/turn", { thread_id: threadId, mode: "ask", ...input }, (e) => {
        onEvent?.(e);
        if (e.type === "TEXT_MESSAGE_CONTENT") reply.text += String(e.delta);
        else if (e.type === "CUSTOM" && e.name === "a2ui.operations") reply.problems.push(...applyMessages(surfaces, e.value));
        else if (e.type === "CUSTOM" && e.name === "scaffold.metrics") reply.metrics = e.value as Metrics;
        else if (e.type === "CUSTOM" && e.name === "scaffold.grounding") reply.grounding = e.value as Grounding;
        else if (e.type === "RUN_ERROR") reply.error = String(e.message);
        else if (e.type === "CLIENT_PARSE_ERROR") reply.problems.push("a malformed event was skipped");
        show();
      });
    } catch (err) {
      reply.error = String(err);
    } finally {
      reply.pending = false;
      show();
      busyRef.current = false;
      setBusy(false);
    }
    return { ...reply, surfaces: [...surfaces.values()] };
  }, [threadId]);

  return { messages, busy, send, reset: () => setMessages([]) };
}
