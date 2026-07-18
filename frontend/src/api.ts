import { DashboardPayload } from "./types";

const BASE = "/api";

export async function fetchLatest(): Promise<DashboardPayload> {
  const res = await fetch(`${BASE}/latest`);
  if (!res.ok) throw new Error((await res.json()).error || "Failed to fetch");
  return res.json();
}

export async function fetchRun(date: string): Promise<DashboardPayload> {
  const res = await fetch(`${BASE}/run/${date}`);
  if (!res.ok) throw new Error((await res.json()).error || "Failed to fetch");
  return res.json();
}

export async function fetchRuns(): Promise<string[]> {
  const res = await fetch(`${BASE}/runs`);
  const data = await res.json();
  return data.runs as string[];
}

export function streamScan(
  onLog: (line: string) => void,
  onDone: (payload?: DashboardPayload) => void,
  onError: (msg: string) => void
): () => void {
  const controller = new AbortController();

  fetch(`${BASE}/run-scan`, { method: "POST", signal: controller.signal })
    .then(async (res) => {
      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop() ?? "";
        for (const part of parts) {
          const line = part.replace(/^data: /, "").trim();
          if (!line) continue;
          try {
            const msg = JSON.parse(line);
            if (msg.log) onLog(msg.log);
            else if (msg.done) onDone(msg.payload);
            else if (msg.error) onError(msg.error);
          } catch {}
        }
      }
    })
    .catch((e) => {
      if (e.name !== "AbortError") onError(String(e));
    });

  return () => controller.abort();
}
