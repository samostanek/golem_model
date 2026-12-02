import { api, ApiError } from "./api";
import { sessionTag, store } from "./store";
import { RUN_COLORS } from "./theme";
import type { McResult, SessionCfg, SimResult } from "./types";

type Handler = (args: string[], raw: string) => Promise<void> | void;

interface Command {
  usage: string;
  help: string;
  run: Handler;
}

const out = (t: string) => store.print("out", t);
const info = (t: string) => store.print("info", t);
const ok = (t: string) => store.print("ok", t);
const warn = (t: string) => store.print("warn", t);
const err = (t: string) => store.print("err", t);
const muted = (t: string) => store.print("muted", t);

function table(rows: (string | number | null | undefined)[][], header?: string[]): string {
  const all = header ? [header, ...rows] : rows;
  const cells = all.map((r) => r.map((c) => (c === null || c === undefined ? "–" : String(c))));
  const w = cells[0].map((_, i) => Math.max(...cells.map((r) => (r[i] ?? "").length)));
  const fmt = (r: string[]) => r.map((c, i) => (i === r.length - 1 ? c : c.padEnd(w[i]))).join("  ");
  const lines = cells.map(fmt);
  if (header) lines.splice(1, 0, w.map((n) => "─".repeat(n)).join("  "));
  return lines.join("\n");
}

function fmt(v: unknown, digits = 3): string {
  if (v === null || v === undefined) return "–";
  if (typeof v !== "number") return String(v);
  if (v !== 0 && (Math.abs(v) >= 1e6 || Math.abs(v) < 1e-3)) return v.toExponential(digits - 1).replace("e+", "e");
  return String(Number(v.toPrecision(digits)));
}

export function isDischargeLine(line: string) {
  return /Dirigent\.sh/.test(line) || /^--/.test(line.trim());
}

function normalize(line: string) {
  return line.replace(/\\\r?\n/g, " ").replace(/\r?\n/g, " ").trim();
}

async function ensureSessions() {
  if (!store.get().sessions) store.set({ sessions: await api.sessions() });
  return store.get().sessions!;
}

async function ensureParams() {
  if (!store.get().params) store.set({ params: (await api.params()).params });
  return store.get().params!;
}

function effectiveSession(): number | null {
  const s = store.get();
  return s.session.kind === "fitted" ? s.session.session ?? s.sessions?.reference ?? null : null;
}

function printSummary(r: SimResult, label: string) {
  const s = r.summary;
  const startOk = s.t_start_ms !== null && s.t_start_ms !== undefined;
  store.print(startOk ? "ok" : "warn", `${label}  ${fmt(r.duration_ms, 4)} ms · ${r.end_reason}`);
  if (startOk) {
    out(
      table([
        ["start", `${fmt(s.t_start_ms)} ms`, "end", `${fmt(s.t_end_ms)} ms`, "Ip max", `${fmt(s.Ip_max_kA)} kA`],
        ["q_min", fmt(s.q_min), "Te0 max", `${fmt(s.Te0_max_eV)} eV`, "n_e mean", `${fmt(s.ne_mean)} m⁻³`],
        ["flux used", `${fmt(s.flux_used_Vs)} V·s`, "φ end", `${fmt(s.phi_end_Vs)} V·s`, "U_loop mean", `${fmt(s.U_loop_mean_V)} V`],
        ["Bt max", `${fmt(s.Bt_max_T)} T`, "AE Techron max", `${fmt(s.Ia_max_A)} A`, "DAC saturated", `${fmt(s.dac_saturated_ms)} ms`],
      ]),
    );
  }
}

function printNotes(notes: string[]) {
  notes.forEach((n) => muted(`  note: ${n}`));
}

function pushRun(result: SimResult, label: string) {
  const s = store.get();
  const held = s.hold && s.current ? [...s.held, s.current].slice(-(RUN_COLORS.length - 1)) : s.hold ? s.held : [];
  const used = new Set(held.map((r) => r.color));
  const color = RUN_COLORS.find((c) => !used.has(c)) ?? RUN_COLORS[0];
  const ov = Object.entries(s.session.overrides).map(([k, v]) => `${k}=${v}`);
  let full = ov.length ? `${label} [${ov.join(", ")}]` : label;
  const taken = new Set(held.map((r) => r.label));
  for (let i = 2; taken.has(full); i++) full = `${ov.length ? `${label} [${ov.join(", ")}]` : label} (${i})`;
  store.set({ current: { id: store.newId(), label: full, color, result }, held });
}

async function simulate(command: string) {
  const s = store.get();
  await ensureSessions();
  const r = await api.simulate(command, s.session);
  const label = r.scenario.name || `${r.scenario.U_bt}/${r.scenario.U_cd} V, ${r.scenario.pressure_mpa} mPa`;
  store.set({ lastCommand: command, mc: null });
  pushRun(r, label);
  printNotes(r.notes);
  printSummary(r, `[${r.session_label}] ${label}`);
}

function printMc(m: McResult) {
  const st = m.stats;
  ok(`Monte Carlo · ${m.n} copies · seed ${m.seed} · ${m.session_label}${m.session_known ? "" : " (+ spread between Sessions)"}`);
  out(
    table([
      ["duration median", `${st.duration_median_ms} ms`, "10–90 %", `${st.duration_p10_ms}–${st.duration_p90_ms} ms`],
      ["max", `${st.duration_max_ms} ms`, "short (<10 ms)", `${Math.round(st.short_fraction * 100)} %`],
      ["Ip max median", `${st.Ip_max_median_kA} kA`, "", ""],
    ]),
  );
  out(table(Object.entries(st.end_reasons).map(([k, v]) => [String(v).padStart(4), k]), ["n", "end reason"]));
}

function requireLast(): string {
  const c = store.get().lastCommand;
  if (!c) throw new ApiError("no discharge command yet: paste a ./Dirigent.sh --discharge ... line first");
  return c;
}

function setSession(patch: Partial<SessionCfg>) {
  store.set({ session: { ...store.get().session, ...patch } });
}

function rerunHint() {
  if (store.get().lastCommand) muted("  `rerun` runs the last command with this setting");
}

const commands: Record<string, Command> = {
  help: {
    usage: "help [command]",
    help: "list commands, or explain one",
    run: (args) => {
      if (args[0] && commands[args[0]]) {
        const c = commands[args[0]];
        out(`${c.usage}\n  ${c.help}`);
        return;
      }
      store.print("head", "Discharge");
      out(
        "  ./Dirigent.sh --discharge --infrastructure.bt_ecd \"U_Bt=775,t_Bt=1000,U_cd=320,t_cd=1200\" ...\n" +
          "      run one nominal discharge (Conductor legacy CLI; `./Dirigent.sh` and `--discharge` optional,\n" +
          "      multi-line pastes with \\ continuations are joined)",
      );
      store.print("head", "Commands");
      out(table(Object.values(commands).map((c) => [`  ${c.usage}`, c.help])));
      muted("  ↑/↓ history · Tab completes · Ctrl+L clears · Shift+Enter new line");
    },
  },
  session: {
    usage: "session [list | <N> | new]",
    help: "show the session; list fitted Sessions; use Session N's fitted wall; or a new session (median wall)",
    run: async (args) => {
      const ss = await ensureSessions();
      const a = args[0];
      if (!a) {
        const s = store.get().session;
        const k = effectiveSession();
        const row = ss.sessions.find((r) => r.session === k);
        if (s.kind === "new")
          info(`new session: median wall (${fmt(ss.median_wall_inventory_1e18)}e18 m⁻³), Monte Carlo adds the spread between Sessions, no measured shots`);
        else if (row)
          info(
            `Session ${k}${row.reference ? " (reference)" : ""}: wall inventory ${fmt(row.wall_inventory_1e18)}e18 m⁻³, ` +
              `C_tau ×${row.C_tau_factor}, f_imp ×${row.f_imp_factor}, start-up hazard ×${row.hazard_factor}; ${row.cached_shots} cached shots`,
          );
        out(
          `record ${s.record_ms} ms · bank reach ${s.bank_reach ?? "0.96 (default)"} · overrides: ` +
            (Object.keys(s.overrides).length ? Object.entries(s.overrides).map(([k2, v]) => `${k2}=${v}`).join(", ") : "none") +
            ` · Monte Carlo up to ${store.get().mcMax} copies`,
        );
        return;
      }
      if (a === "list") {
        out(
          table(
            ss.sessions.map((r) => [
              `${r.session}${r.reference ? "*" : ""}`,
              r.started_at ? r.started_at.slice(0, 10) : null,
              fmt(r.wall_inventory_1e18),
              r.C_tau_factor,
              r.f_imp_factor,
              r.hazard_factor,
              r.cached_shots,
              r.first_shot && r.last_shot ? `#${r.first_shot}–${r.last_shot}` : null,
            ]),
            ["Session", "date", "wall 1e18", "C_tau×", "f_imp×", "hazard×", "shots", "range"],
          ),
        );
        muted("  * reference Session (the repeat set the scatter is fitted on)");
        return;
      }
      if (a === "new") {
        setSession({ kind: "new", session: null });
        store.set({ overlay: null });
        ok("new session: median wall; Monte Carlo includes the spread between Sessions; no measured overlay");
        rerunHint();
        return;
      }
      const n = Number(a);
      if (!Number.isInteger(n)) throw new ApiError("usage: session [list | <N> | new]");
      const row = ss.sessions.find((r) => r.session === n);
      if (!row) throw new ApiError(`Session ${n} has no fitted wall state (see \`session list\`)`);
      setSession({ kind: "fitted", session: n });
      const ov = store.get().overlay;
      if (ov && ov.session !== n) store.set({ overlay: null });
      ok(`Session ${n}: wall inventory ${fmt(row.wall_inventory_1e18)}e18 m⁻³, C_tau ×${row.C_tau_factor}; ${row.cached_shots} cached shots (\`shots\`)`);
      rerunHint();
    },
  },
  shots: {
    usage: "shots [N]",
    help: "cached measured shots of the current (or given) Session",
    run: async (args) => {
      await ensureSessions();
      const k = args[0] ? Number(args[0]) : effectiveSession();
      if (k === null || !Number.isInteger(k)) throw new ApiError("a new session has no measured shots: `shots <Session>`");
      const r = await api.sessionShots(k);
      if (!r.shots.length) return info(`no cached shots in Session ${k}`);
      out(
        table(
          r.shots.map((s) => [
            `#${s.shot}`,
            `${fmt(s.U_Bt)}/${fmt(s.U_cd)} V`,
            `${fmt(s.pressure_mpa)} mPa`,
            `${fmt(s.duration_ms)} ms`,
            s.stabilized ? "stab" : "",
            (s.comment ?? "").slice(0, 60),
          ]),
          ["shot", "U_Bt/U_cd", "p", "duration", "", "comment"],
        ),
      );
      muted("  `compare <shot>` overlays one · `replay <shot>` runs its own request");
    },
  },
  compare: {
    usage: "compare <shot> | off",
    help: "overlay a measured shot (Ip, U_loop, Bt, I_ch, n_e) on the plots; fitted Sessions only",
    run: async (args) => {
      if (args[0] === "off") {
        store.set({ overlay: null });
        return info("overlay off");
      }
      const n = Number(args[0]);
      if (!Number.isInteger(n)) throw new ApiError("usage: compare <shot> | off");
      if (store.get().session.kind === "new")
        throw new ApiError("a new session has no measured shots to compare with: `session <N>` first");
      await ensureSessions();
      const m = await api.shot(n);
      store.set({ overlay: m });
      const k = effectiveSession();
      ok(`overlay #${n}: ${fmt(m.meta.U_Bt)}/${fmt(m.meta.U_cd)} V, ${fmt(m.meta.pressure_mpa)} mPa, measured ${fmt(m.meta.duration_ms)} ms`);
      if (m.meta.comment) muted(`  "${m.meta.comment}"`);
      if (m.session !== k) warn(`  #${n} is from Session ${m.session ?? "?"}, the model runs in Session ${k}`);
    },
  },
  replay: {
    usage: "replay <shot>",
    help: "run a cached shot's own request in its Session, overlay what was measured, print its command line",
    run: async (args) => {
      const n = Number(args[0]);
      if (!Number.isInteger(n)) throw new ApiError("usage: replay <shot>");
      const ss = await ensureSessions();
      const r = await api.replay(n, store.get().session);
      if (r.session_fitted && r.session !== null && effectiveSession() !== r.session) {
        setSession({ kind: "fitted", session: r.session });
        info(`switched to Session ${r.session} (the Session of #${n})`);
      } else if (!r.session_fitted) warn(`Session ${r.session ?? "?"} of #${n} has no fitted wall: median wall`);
      void ss;
      store.set({ lastCommand: r.line, overlay: r.measured, mc: null });
      pushRun(r, `#${n} model`);
      out(r.line);
      printNotes(r.notes);
      printSummary(r, `#${n}`);
      info(`measured: ${fmt(r.measured.meta.duration_ms)} ms (start ${fmt(r.measured.meta.t_start_ms)} ms)`);
    },
  },
  mc: {
    usage: "mc [n] [seed]",
    help: "Monte Carlo of the last command (default 60 copies; `session` shows the limit): Ip/U_loop/flux 10–90 % bands, duration statistics",
    run: async (args) => {
      const command = requireLast();
      const n = args[0] ? Number(args[0]) : 60;
      const seed = args[1] ? Number(args[1]) : 0;
      const max = store.get().mcMax;
      if (!Number.isInteger(n) || n < 1 || n > max) throw new ApiError(`n must be an integer within 1–${max}`);
      if (!Number.isInteger(seed)) throw new ApiError("seed must be an integer");
      store.set({ busy: `Monte Carlo, ${n} copies…` });
      const m = await api.montecarlo(command, store.get().session, n, seed);
      store.set({ mc: m });
      printMc(m);
    },
  },
  rerun: {
    usage: "rerun",
    help: "run the last discharge command again with the current session settings",
    run: async () => simulate(requireLast()),
  },
  show: {
    usage: "show",
    help: "what the model read from the last command, and that command line",
    run: async () => {
      const r = await api.parse(requireLast(), store.get().session);
      const sc = r.scenario;
      out(
        table([
          ["U_Bt / t_Bt", `${sc.U_bt} V @ ${sc.t_bt_us} µs`],
          ["U_cd / t_cd", `${sc.U_cd} V @ ${sc.t_cd_us} µs`],
          ["bank reach", `${sc.bank_reach} (reached = requested × reach)`],
          ["pressure", `${sc.pressure_mpa} mPa H₂`],
          ["radial", sc.radial_waveform || "off"],
          ["vertical", sc.vertical_waveform || "off"],
          ["current stab. (Rigol)", sc.cs_waveform || "off"],
          [
            "real_time_pid",
            sc.pid
              ? `Kp=${sc.pid.Kp} Ki=${sc.pid.Ki} Kd=${sc.pid.Kd}, window ${sc.pid.window_s * 1000} ms, setpoint '${sc.pid.setpoint}', FF '${sc.pid.feed_forward}'`
              : "off",
          ],
          ["record", `${sc.record_ms} ms`],
          ["comment", sc.name || "–"],
        ]),
      );
      printNotes(r.notes);
      muted(r.line);
    },
  },
  set: {
    usage: "set <param> <value>",
    help: "override a model constant for this session (see `params`)",
    run: async (args) => {
      if (args.length !== 2) throw new ApiError("usage: set <param> <value>");
      const ps = await ensureParams();
      const p = ps.find((x) => x.name === args[0]);
      if (!p) throw new ApiError(`unknown parameter ${args[0]} (\`params ${args[0].slice(0, 4)}\` lists similar ones)`);
      let v: number | boolean;
      if (p.type === "bool") {
        if (!["true", "false", "1", "0", "on", "off"].includes(args[1])) throw new ApiError(`${p.name} takes true/false`);
        v = ["true", "1", "on"].includes(args[1]);
      } else {
        v = Number(args[1]);
        if (!Number.isFinite(v)) throw new ApiError(`${p.name} takes a number`);
        if (p.type === "int" && !Number.isInteger(v)) throw new ApiError(`${p.name} is an integer`);
      }
      setSession({ overrides: { ...store.get().session.overrides, [p.name]: v } });
      ok(`${p.name} = ${v}  (default ${p.value}${p.fitted ? ", fitted" : ""})`);
      rerunHint();
    },
  },
  unset: {
    usage: "unset <param> | all",
    help: "drop one override, or all of them",
    run: (args) => {
      const o = { ...store.get().session.overrides };
      if (args[0] === "all") {
        setSession({ overrides: {} });
        return ok("all overrides dropped");
      }
      if (!args[0] || !(args[0] in o)) throw new ApiError(`no override named ${args[0] ?? "?"}`);
      delete o[args[0]];
      setSession({ overrides: o });
      ok(`${args[0]} back to its default`);
      rerunHint();
    },
  },
  params: {
    usage: "params [filter]",
    help: "list the model constants (name contains filter); * = fitted, = shows an override",
    run: async (args) => {
      const ps = await ensureParams();
      const f = (args[0] ?? "").toLowerCase();
      const ov = store.get().session.overrides;
      const rows = ps.filter((p) => p.name.toLowerCase().includes(f));
      if (!rows.length) return info("no parameter matches");
      out(
        table(
          rows.map((p) => [
            p.name + (p.fitted ? "*" : ""),
            p.group,
            fmt(p.value, 4),
            p.name in ov ? `= ${ov[p.name]}` : "",
          ]),
          ["name", "group", "default", "override"],
        ),
      );
    },
  },
  record: {
    usage: "record <ms>",
    help: "length of the simulated record (default 100 ms)",
    run: (args) => {
      const v = Number(args[0]);
      if (!(v >= 1 && v <= 500)) throw new ApiError("record must be within 1–500 ms");
      setSession({ record_ms: v });
      ok(`record ${v} ms`);
      rerunHint();
    },
  },
  reach: {
    usage: "reach <x> | default",
    help: "bank voltage reached / requested (default 0.96, the 2026 shots)",
    run: (args) => {
      if (args[0] === "default") {
        setSession({ bank_reach: null });
        return ok("bank reach 0.96 (default)");
      }
      const v = Number(args[0]);
      if (!(v >= 0.5 && v <= 1.2)) throw new ApiError("reach must be within 0.5–1.2");
      setSession({ bank_reach: v });
      ok(`bank reach ${v}`);
      rerunHint();
    },
  },
  hold: {
    usage: "hold on | off",
    help: "keep earlier runs on the plots (up to 6) for comparison, each in its own colour",
    run: (args) => {
      if (args[0] === "on") {
        store.set({ hold: true });
        return ok("hold on: the next runs keep the earlier ones on the plots");
      }
      if (args[0] === "off") {
        store.set({ hold: false, held: [] });
        return ok("hold off");
      }
      throw new ApiError("usage: hold on | off");
    },
  },
  clear: {
    usage: "clear",
    help: "clear the terminal (plots stay)",
    run: () => store.set({ lines: [] }),
  },
};

export const COMMAND_NAMES = Object.keys(commands);

export function complete(input: string): string[] {
  const parts = input.split(/\s+/);
  if (parts.length <= 1) return COMMAND_NAMES.filter((c) => c.startsWith(parts[0] ?? ""));
  const [cmd, ...rest] = parts;
  const last = rest[rest.length - 1] ?? "";
  if ((cmd === "set" || cmd === "params") && rest.length === 1)
    return (store.get().params ?? []).map((p) => p.name).filter((n) => n.startsWith(last));
  if (cmd === "unset" && rest.length === 1)
    return ["all", ...Object.keys(store.get().session.overrides)].filter((n) => n.startsWith(last));
  if (cmd === "session" && rest.length === 1)
    return ["list", "new", ...(store.get().sessions?.sessions ?? []).map((s) => String(s.session))].filter((n) =>
      n.startsWith(last),
    );
  if (cmd === "hold" && rest.length === 1) return ["on", "off"].filter((n) => n.startsWith(last));
  if (cmd === "help" && rest.length === 1) return COMMAND_NAMES.filter((n) => n.startsWith(last));
  return [];
}

export async function execute(rawInput: string) {
  const line = normalize(rawInput);
  if (!line) return;
  const s = store.get();
  store.print("input", `[${sessionTag(s.session, s.sessions?.reference ?? null)}]$ ${rawInput.includes("\n") ? line : rawInput}`);
  const history = [...s.history.filter((h) => h !== line), line];
  store.set({ history });
  const [name, ...args] = line.split(/\s+/);
  store.set({ busy: "running…" });
  try {
    if (isDischargeLine(line)) await simulate(line);
    else if (commands[name]) await commands[name].run(args, line);
    else err(`unknown command: ${name} (type \`help\`)`);
  } catch (e) {
    err(e instanceof Error ? e.message : String(e));
  } finally {
    store.set({ busy: null });
  }
}

export async function boot() {
  store.print("head", "GOLEM discharge console · 0D model");
  muted("Paste a Conductor CLI line (./Dirigent.sh --discharge ...) to simulate it; `help` lists the commands.");
  try {
    const h = await api.health();
    store.set({ mcMax: h.mc_max });
    const ss = await ensureSessions();
    void ensureParams();
    const s = store.get().session;
    muted(`model constants of ${h.fitted_updated ?? "?"} · ${h.cached_shots} cached shots · ${ss.sessions.length} fitted Sessions`);
    if (s.kind === "fitted" && s.session !== null && !ss.sessions.some((r) => r.session === s.session)) {
      store.set({ session: { ...s, session: null } });
    }
    const tag = sessionTag(store.get().session, ss.reference);
    info(tag === "new" ? "session: new (median wall)" : `session: ${tag}${Number(tag) === ss.reference ? " (reference)" : ""}`);
  } catch (e) {
    err(e instanceof Error ? e.message : String(e));
  }
}
