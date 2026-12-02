import { useEffect } from "react";
import { boot } from "./commands";
import { McPanel } from "./McPanel";
import { Plots } from "./Plots";
import { sessionTag, useStore } from "./store";
import { Terminal } from "./Terminal";

let booted = false;

export function App() {
  useEffect(() => {
    if (!booted) {
      booted = true;
      void boot();
    }
  }, []);

  return (
    <div className="app">
      <StatusBar />
      <main className="split">
        <Terminal />
        <div className="right">
          <RunHeader />
          <Plots />
          <McPanel />
        </div>
      </main>
    </div>
  );
}

function StatusBar() {
  const session = useStore((s) => s.session);
  const reference = useStore((s) => s.sessions?.reference ?? null);
  const overlay = useStore((s) => s.overlay);
  const hold = useStore((s) => s.hold);
  const tag = sessionTag(session, reference);
  const nOv = Object.keys(session.overrides).length;
  return (
    <header className="status">
      <span className="brand">GOLEM · 0D discharge model</span>
      <span className="pill">
        {tag === "new" ? "new session · median wall" : `Session ${tag}${Number(tag) === reference ? " (reference)" : ""}`}
      </span>
      <span className="pill">record {session.record_ms} ms</span>
      <span className="pill">bank reach {session.bank_reach ?? 0.96}</span>
      {nOv > 0 && (
        <span className="pill pill-warn" title={Object.entries(session.overrides).map(([k, v]) => `${k}=${v}`).join("\n")}>
          {nOv} override{nOv > 1 ? "s" : ""}
        </span>
      )}
      {overlay && <span className="pill">overlay #{overlay.shot}</span>}
      {hold && <span className="pill">hold on</span>}
      <span className="spacer" />
      <span className="muted small">simulation only, never touches the machine</span>
    </header>
  );
}

function RunHeader() {
  const current = useStore((s) => s.current);
  if (!current) return null;
  const r = current.result;
  const s = r.summary;
  const item = (label: string, v: unknown, unit = "") =>
    v === null || v === undefined ? null : (
      <div className="kv">
        <span className="k">{label}</span>
        <span className="v">
          {String(v)}
          {unit && <span className="u"> {unit}</span>}
        </span>
      </div>
    );
  return (
    <section className="runhead">
      <div className="runtitle">
        <span className="swatch" style={{ background: current.color }} />
        <span className="name">{current.label}</span>
        <span className="muted">{r.session_label}</span>
      </div>
      <div className="kvs">
        {item("duration", r.duration_ms, "ms")}
        {item("end", r.end_reason)}
        {item("Ip max", s.Ip_max_kA, "kA")}
        {item("q min", s.q_min)}
        {item("Te0 max", s.Te0_max_eV, "eV")}
        {item("flux used", s.flux_used_Vs, "V·s")}
      </div>
    </section>
  );
}
