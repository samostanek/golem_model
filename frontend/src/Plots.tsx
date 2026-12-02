import { useMemo } from "react";
import type Plotly from "plotly.js-dist-min";
import { PlotlyChart } from "./PlotlyChart";
import { PANELS, type PanelKey, store, useStore } from "./store";
import { alpha, AXIS, GRID, MEASURED, RUN_COLORS, TEXT, TEXT_2 } from "./theme";
import type { Run, Series } from "./types";

interface SimSeries {
  key: string; // trace name in the API response
  scale: number;
  label?: string; // when a panel holds more than one model quantity
  dash?: "dot" | "dash";
}

interface PanelDef {
  title: string;
  sim: SimSeries[];
  measured?: { key: string; scale: number };
  band?: { key: string; scale: number };
  range?: [number, number];
}

const DEFS: Record<PanelKey, PanelDef> = {
  Ip: { title: "Ip [kA]", sim: [{ key: "Ip", scale: 1e-3 }], measured: { key: "Ip", scale: 1e-3 }, band: { key: "Ip", scale: 1e-3 } },
  U_loop: { title: "U_loop [V]", sim: [{ key: "U_loop", scale: 1 }], measured: { key: "U_loop", scale: 1 }, band: { key: "U_loop", scale: 1 } },
  Bt: { title: "Bt [T]", sim: [{ key: "Bt", scale: 1 }], measured: { key: "Bt", scale: 1 } },
  phi: { title: "core flux [V·s]", sim: [{ key: "phi", scale: 1 }], band: { key: "phi", scale: 1 } },
  q: { title: "q(a)", sim: [{ key: "q", scale: 1 }], range: [0, 12] },
  Te: { title: "Te [eV]", sim: [{ key: "Te", scale: 1, label: "Te0" }, { key: "Te_avg", scale: 1, label: "⟨Te⟩", dash: "dot" }] },
  ne: { title: "n_e [10¹⁸ m⁻³]", sim: [{ key: "ne", scale: 1e-18 }], measured: { key: "ne", scale: 1e-18 } },
  Ich: { title: "I_chamber [kA]", sim: [{ key: "Ich", scale: 1e-3 }], measured: { key: "Ich", scale: 1e-3 } },
  Ia: { title: "AE Techron [A]", sim: [{ key: "Ia", scale: 1 }] },
  dac: { title: "DAC A [V]", sim: [{ key: "dac", scale: 1 }] },
  power: { title: "P [kW]", sim: [{ key: "Pohm", scale: 1e-3, label: "P_ohm" }, { key: "Prad", scale: 1e-3, label: "P_rad", dash: "dot" }] },
  position: { title: "shift [mm]", sim: [{ key: "r_mm", scale: 1, label: "r" }, { key: "z_mm", scale: 1, label: "z", dash: "dot" }] },
};

const PANEL_H = 150;
const GAP = 28;
const TOP = 64;
const BOTTOM = 44;

const scaled = (s: Series | undefined, k: number) => (s ?? []).map((v) => (v === null ? null : v * k));

export function Plots() {
  const current = useStore((s) => s.current);
  const held = useStore((s) => s.held);
  const mc = useStore((s) => s.mc);
  const overlay = useStore((s) => s.overlay);
  const panels = useStore((s) => s.panels);
  const recordMs = useStore((s) => s.session.record_ms);

  const visible = PANELS.filter((p) => panels[p.key]).map((p) => p.key);
  const runs: Run[] = useMemo(() => [...held, ...(current ? [current] : [])], [held, current]);

  const { data, layout } = useMemo(() => {
    const n = visible.length;
    const height = TOP + BOTTOM + n * PANEL_H + Math.max(0, n - 1) * GAP;
    const plotH = height - TOP - BOTTOM;
    const data: Plotly.Data[] = [];
    const layout: Partial<Plotly.Layout> = {
      height,
      margin: { l: 64, r: 16, t: TOP, b: BOTTOM },
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: { family: "Inter, system-ui, sans-serif", size: 11, color: TEXT_2 },
      hovermode: "x unified",
      hoverlabel: { bgcolor: "#1d2025", bordercolor: AXIS, font: { color: TEXT, size: 11 } },
      showlegend: true,
      legend: { orientation: "h", x: 0, y: 1, xanchor: "left", yanchor: "top", yref: "container", font: { color: TEXT, size: 11 } } as Partial<Plotly.Legend>,
      annotations: [],
    };
    const shown = new Set<string>();
    const legendOnce = (group: string) => {
      const first = !shown.has(group);
      shown.add(group);
      return first;
    };
    const bandColor = current?.color ?? RUN_COLORS[0];
    const xMax = Math.max(recordMs, ...runs.map((r) => r.result.scenario.record_ms));

    visible.forEach((key, i) => {
      const def = DEFS[key];
      const ax = i === 0 ? "y" : `y${i + 1}`;
      const top = 1 - (i * (PANEL_H + GAP)) / plotH;
      const bottom = top - PANEL_H / plotH;
      (layout as Record<string, unknown>)[i === 0 ? "yaxis" : `yaxis${i + 1}`] = {
        domain: [Math.max(0, bottom), Math.min(1, top)],
        gridcolor: GRID,
        zerolinecolor: AXIS,
        linecolor: AXIS,
        tickfont: { size: 10 },
        range: def.range,
        autorange: def.range ? false : true,
        fixedrange: false,
      };
      layout.annotations!.push({
        text: def.title,
        xref: "paper",
        yref: "paper",
        x: 0,
        y: Math.min(1, top),
        xanchor: "left",
        yanchor: "bottom",
        showarrow: false,
        font: { size: 11, color: TEXT },
      });

      if (mc && def.band && mc.band[def.band.key]) {
        const b = mc.band[def.band.key];
        const k = def.band.scale;
        data.push(
          { x: mc.t_ms, y: scaled(b.p10, k), yaxis: ax, type: "scatter", mode: "lines", line: { width: 0 }, hoverinfo: "skip", showlegend: false, legendgroup: "mc" },
          {
            x: mc.t_ms,
            y: scaled(b.p90, k),
            yaxis: ax,
            type: "scatter",
            mode: "lines",
            fill: "tonexty",
            fillcolor: alpha(bandColor, 0.2),
            line: { width: 0 },
            name: `MC 10–90 % (${mc.n})`,
            legendgroup: "mc",
            showlegend: legendOnce("mc"),
            hoverinfo: "skip",
          },
          {
            x: mc.t_ms,
            y: scaled(b.p50, k),
            yaxis: ax,
            type: "scatter",
            mode: "lines",
            line: { width: 1.5, dash: "dash", color: alpha(bandColor, 0.9) },
            name: "MC median",
            legendgroup: "mc-med",
            showlegend: legendOnce("mc-med"),
            hovertemplate: "%{y:.3g}",
          },
        );
      }

      if (overlay && def.measured && overlay.signals[def.measured.key]) {
        const sig = overlay.signals[def.measured.key];
        data.push({
          x: sig.t_ms,
          y: scaled(sig.v, def.measured.scale),
          yaxis: ax,
          type: "scatter",
          mode: "lines",
          line: { width: 1.5, color: MEASURED },
          name: `#${overlay.shot} measured`,
          legendgroup: "measured",
          showlegend: legendOnce("measured"),
          hovertemplate: "%{y:.3g}",
        });
      }

      runs.forEach((run) => {
        const isCurrent = run === current;
        def.sim.forEach((s) => {
          const y = run.result.traces[s.key];
          if (!y) return;
          const label = def.sim.length > 1 && s.label ? ` ${s.label}` : "";
          data.push({
            x: run.result.t_ms,
            y: scaled(y, s.scale),
            yaxis: ax,
            type: "scatter",
            mode: "lines",
            line: { width: isCurrent ? 2 : 1.5, color: run.color, dash: s.dash },
            opacity: isCurrent ? 1 : 0.85,
            name: `${run.label}${label}`,
            legendgroup: `run-${run.id}`,
            showlegend: !label && legendOnce(`run-${run.id}`),
            hovertemplate: "%{y:.3g}",
          });
        });
      });
    });

    layout.xaxis = {
      anchor: visible.length > 1 ? (`y${visible.length}` as Plotly.AxisName) : "y",
      title: { text: "t [ms]", font: { size: 11 } },
      gridcolor: GRID,
      linecolor: AXIS,
      zerolinecolor: AXIS,
      range: [0, xMax],
      showspikes: true,
      spikemode: "across",
      spikecolor: TEXT_2,
      spikethickness: 1,
      spikedash: "solid",
    };
    return { data, layout };
  }, [visible.join(","), runs, mc, overlay, recordMs, current]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <section className="plots">
      <div className="chips" role="group" aria-label="panels">
        {PANELS.map((p) => (
          <button
            key={p.key}
            className={`chip ${panels[p.key] ? "on" : ""}`}
            aria-pressed={panels[p.key]}
            onClick={() => store.set({ panels: { ...panels, [p.key]: !panels[p.key] } })}
          >
            {p.label}
          </button>
        ))}
      </div>
      {runs.length === 0 && !overlay ? (
        <div className="empty">
          <p>No run yet.</p>
          <p className="muted">
            Paste a Conductor CLI line into the terminal, or try <code>replay 55105</code>.
          </p>
        </div>
      ) : visible.length === 0 ? (
        <div className="empty muted">All panels are hidden.</div>
      ) : (
        <PlotlyChart className="chart" data={data} layout={layout} />
      )}
    </section>
  );
}
