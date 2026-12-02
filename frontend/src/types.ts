export type Overrides = Record<string, number | boolean>;

export interface SessionCfg {
  kind: "fitted" | "new";
  session: number | null; // fitted Session number (null: the reference Session)
  overrides: Overrides;
  record_ms: number;
  bank_reach: number | null; // null: the Scenario default (0.96)
}

export type Series = (number | null)[];

export interface Scenario {
  U_bt: number;
  U_cd: number;
  t_bt_us: number;
  t_cd_us: number;
  pressure_mpa: number;
  radial_waveform: string;
  vertical_waveform: string;
  cs_waveform: string;
  pid: null | {
    setpoint: string;
    feed_forward: string;
    Kp: number;
    Ki: number;
    Kd: number;
    window_s: number;
    output_integrator: boolean;
    k1_fixed: boolean;
  };
  record_ms: number;
  bank_reach: number;
  name: string;
}

export type Summary = Record<string, number | string | boolean | null>;

export interface SimResult {
  scenario: Scenario;
  notes: string[];
  session_label?: string;
  summary: Summary;
  duration_ms: number;
  end_reason: string;
  t_ms: Series;
  traces: Record<string, Series>;
}

export interface Band {
  p10: Series;
  p50: Series;
  p90: Series;
}

export interface McResult {
  scenario: Scenario;
  notes: string[];
  session_label: string;
  session_known: boolean;
  n: number;
  seed: number;
  stats: {
    n: number;
    duration_median_ms: number;
    duration_p10_ms: number;
    duration_p90_ms: number;
    duration_max_ms: number;
    short_fraction: number;
    Ip_max_median_kA: number;
    end_reasons: Record<string, number>;
  };
  copies: { duration_ms: number; Ip_max_kA: number; end_reason: string; t_start_ms: number | null }[];
  t_ms: Series;
  band: Record<string, Band>;
}

export interface Measured {
  shot: number;
  session: number | null;
  signals: Record<string, { t_ms: Series; v: Series }>;
  meta: {
    comment: string | null;
    outcome: string | null;
    duration_ms: number;
    t_start_ms: number | null;
    t_end_ms: number | null;
    U_Bt: number | null;
    U_cd: number | null;
    pressure_mpa: number | null;
  };
}

export interface ReplayResult extends SimResult {
  shot: number;
  session: number | null;
  session_fitted: boolean;
  line: string;
  measured: Measured;
}

export interface SessionRow {
  session: number;
  reference: boolean;
  wall_inventory_1e18: number;
  C_tau_factor: number;
  f_imp_factor: number;
  hazard_factor: number;
  cached_shots: number;
  first_shot: number | null;
  last_shot: number | null;
  started_at: string | null;
}

export interface SessionsResponse {
  reference: number | null;
  median_wall_inventory_1e18: number;
  sessions: SessionRow[];
}

export interface ShotRow {
  shot: number;
  outcome: string | null;
  comment: string | null;
  U_Bt: number | null;
  U_cd: number | null;
  pressure_mpa: number | null;
  duration_ms: number;
  stabilized: boolean;
}

export interface ParamRow {
  name: string;
  group: "machine" | "plasma";
  value: number | boolean;
  type: "bool" | "int" | "float";
  fitted: boolean;
}

export interface Run {
  id: number;
  label: string;
  color: string;
  result: SimResult;
}

export type LineKind = "input" | "out" | "info" | "ok" | "warn" | "err" | "muted" | "head";

export interface Line {
  id: number;
  kind: LineKind;
  text: string;
}
