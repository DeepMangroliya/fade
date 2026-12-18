// The browser's only door to the backend: demo sign-in, JSON calls, and the AG-UI event stream.

export type Role = "student" | "instructor" | "advisor";
export type AguiEvent = { type: string; [key: string]: unknown };

const tokens = new Map<Role, string>();

export async function signIn(role: Role): Promise<{ name: string }> {
  const response = await fetch("/api/dev/token", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ role }),
  });
  if (!response.ok) throw new Error(`sign-in failed: ${response.status}`);
  const body = await response.json();
  tokens.set(role, body.token);
  return { name: body.name };
}

async function authHeaders(role: Role): Promise<Record<string, string>> {
  if (!tokens.has(role)) await signIn(role);
  return { authorization: `Bearer ${tokens.get(role)}`, "content-type": "application/json" };
}

export async function call<T>(role: Role, path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(path, { ...init, headers: { ...(await authHeaders(role)), ...init.headers } });
  if (!response.ok) throw new Error(`${path}: ${response.status} ${await response.text()}`);
  return response.json() as Promise<T>;
}

/** POST and read the AG-UI server-sent events, calling onEvent for each one as it arrives. */
export async function stream(role: Role, path: string, body: unknown, onEvent: (e: AguiEvent) => void): Promise<void> {
  const response = await fetch(path, { method: "POST", headers: await authHeaders(role), body: JSON.stringify(body) });
  if (!response.ok || !response.body) throw new Error(`${path}: ${response.status}`);
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    let end: number;
    while ((end = buffer.indexOf("\n\n")) !== -1) {
      const frame = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      const data = frame.split("\n").filter((l) => l.startsWith("data:")).map((l) => l.slice(5).trim()).join("");
      if (!data) continue;
      try {
        onEvent(JSON.parse(data));
      } catch {
        onEvent({ type: "CLIENT_PARSE_ERROR", raw: data.slice(0, 200) });
      }
    }
  }
}
