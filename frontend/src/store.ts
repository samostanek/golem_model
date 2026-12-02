import { useSyncExternalStore } from "react";
import type { Line, LineKind, McResult, Measured, ParamRow, Run, SessionCfg, SessionsResponse } from "./types";

export const PANELS = [
  { key: "Ip", label: "Ip" },
  { key: "U_loop", label: "U_loop" },
  { key: "Bt", label: "Bt" },
  { key: "phi", label: "core flux" },
  { key: "q", label: "q(a)" },
  { key: "Te", label: "Te" },
  { key: "ne", label: "n_e" },
  { key: "Ich", label: "I_chamber" },
  { key: "Ia", label: "AE Techron" },
  { key: "dac", label: "DAC A" },
  { key: "power", label: "P_ohm / P_rad" },
  { key: "position", label: "position" },
] as const;
export type PanelKey = (typeof PANELS)[number]["key"];

export interface State {
  session: SessionCfg;
  lines: Line[];
  lastCommand: string | null;
  current: Run | null;
  held: Run[];
  hold: boolean;
  mc: McResult | null;
  overlay: Measured | null;
  busy: string | null;
  sessions: SessionsResponse | null;
  params: ParamRow[] | null;
  panels: Record<PanelKey, boolean>;
  history: string[];
  mcMax: number;
}

const DEFAULT_SESSION: SessionCfg = { kind: "fitted", session: null, overrides: {}, record_ms: 100, bank_reach: null };
const DEFAULT_PANELS = Object.fromEntries(
  PANELS.map((p) => [p.key, ["Ip", "U_loop", "Bt", "phi", "q", "Te", "ne"].includes(p.key)]),
) as Record<PanelKey, boolean>;

function load<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? { ...fallback, ...JSON.parse(raw) } : fallback;
  } catch {
    return fallback;
  }
}

function loadList(key: string): string[] {
  try {
    const raw = localStorage.getItem(key);
    const v = raw ? JSON.parse(raw) : [];
    return Array.isArray(v) ? v.filter((x) => typeof x === "string") : [];
  } catch {
    return [];
  }
}

function save(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage unavailable: the console still works, it just forgets */
  }
}

let state: State = {
  session: load("golem.session", DEFAULT_SESSION),
  lines: [],
  lastCommand: (() => {
    try {
      return localStorage.getItem("golem.lastCommand");
    } catch {
      return null;
    }
  })(),
  current: null,
  held: [],
  hold: false,
  mc: null,
  overlay: null,
  busy: null,
  sessions: null,
  params: null,
  panels: load("golem.panels", DEFAULT_PANELS),
  history: loadList("golem.history"),
  mcMax: 200,
};

const listeners = new Set<() => void>();
let nextId = 1;

export const store = {
  get: () => state,
  set(patch: Partial<State>) {
    state = { ...state, ...patch };
    if (patch.session) save("golem.session", state.session);
    if (patch.panels) save("golem.panels", state.panels);
    if (patch.history) save("golem.history", state.history.slice(-200));
    if (patch.lastCommand !== undefined) {
      try {
        if (state.lastCommand) localStorage.setItem("golem.lastCommand", state.lastCommand);
      } catch {
        /* ignore */
      }
    }
    listeners.forEach((l) => l());
  },
  subscribe(l: () => void) {
    listeners.add(l);
    return () => listeners.delete(l);
  },
  print(kind: LineKind, text: string) {
    const add = text.split("\n").map((t) => ({ id: nextId++, kind, text: t }));
    store.set({ lines: [...state.lines, ...add].slice(-2000) });
  },
  newId: () => nextId++,
};

export function useStore<T>(select: (s: State) => T): T {
  return useSyncExternalStore(store.subscribe, () => select(store.get()));
}

export function sessionTag(s: SessionCfg, reference: number | null): string {
  if (s.kind === "new") return "new";
  return String(s.session ?? reference ?? "ref");
}
