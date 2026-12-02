import type {
  Measured,
  McResult,
  ParamRow,
  ReplayResult,
  Scenario,
  SessionCfg,
  SessionsResponse,
  ShotRow,
  SimResult,
} from "./types";

export class ApiError extends Error {}

function detail(body: unknown, status: number): string {
  const d = (body as { detail?: unknown } | null)?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d))
    return d
      .map((e) => {
        const loc = Array.isArray(e?.loc) ? e.loc.slice(1).join(".") : "";
        return `${loc ? loc + ": " : ""}${e?.msg ?? JSON.stringify(e)}`;
      })
      .join("; ");
  return `HTTP ${status}`;
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      method: body === undefined ? "GET" : "POST",
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("cannot reach the API server (is `uvicorn api.main:app` running?)");
  }
  const text = await res.text();
  let json: unknown = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    throw new ApiError(`HTTP ${res.status}: ${text.slice(0, 200)}`);
  }
  if (!res.ok) throw new ApiError(detail(json, res.status));
  return json as T;
}

export const api = {
  health: () => request<{ ok: boolean; fitted_updated: string | null; reference_session: number | null; cached_shots: number; mc_max: number }>("/api/health"),
  sessions: () => request<SessionsResponse>("/api/sessions"),
  sessionShots: (n: number) => request<{ session: number; shots: ShotRow[] }>(`/api/sessions/${n}/shots`),
  params: () => request<{ params: ParamRow[] }>("/api/params"),
  parse: (command: string, session: SessionCfg) =>
    request<{ scenario: Scenario; notes: string[]; line: string }>("/api/parse", { command, session }),
  simulate: (command: string, session: SessionCfg) => request<SimResult>("/api/simulate", { command, session }),
  montecarlo: (command: string, session: SessionCfg, n: number, seed: number) =>
    request<McResult>("/api/montecarlo", { command, session, n, seed }),
  shot: (n: number) => request<Measured>(`/api/shots/${n}`),
  replay: (n: number, session: SessionCfg) => request<ReplayResult>(`/api/shots/${n}/replay`, { session }),
};
