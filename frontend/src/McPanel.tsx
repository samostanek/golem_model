import { useMemo } from "react";
import type Plotly from "plotly.js-dist-min";
import { PlotlyChart } from "./PlotlyChart";
import { store, useStore } from "./store";
import { AXIS, GRID, RUN_COLORS, TEXT, TEXT_2 } from "./theme";

const base: Partial<Plotly.Layout> = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  font: { family: "Inter, system-ui, sans-serif", size: 11, color: TEXT_2 },
  hoverlabel: { bgcolor: "#1d2025", bordercolor: AXIS, font: { color: TEXT, size: 11 } },
  showlegend: false,
  bargap: 0.06,
};

export function McPanel() {
  const mc = useStore((s) => s.mc);

  const charts = useMemo(() => {
    if (!mc) return null;
    const d = mc.copies.map((c) => c.duration_ms);
    const hist: Plotly.Data[] = [
      {
        x: d,
        type: "histogram",
        xbins: { start: 0, end: Math.max(...d, 1) + 2, size: 2 },
        marker: { color: RUN_COLORS[0], line: { color: "#15171a", width: 1 } },
        hovertemplate: "%{x} ms: %{y} copies<extra></extra>",
      },
    ];
    const histLayout: Partial<Plotly.Layout> = {
      ...base,
      height: 220,
      margin: { l: 44, r: 12, t: 8, b: 40 },
      xaxis: { title: { text: "duration [ms]" }, gridcolor: GRID, linecolor: AXIS, zerolinecolor: AXIS },
      yaxis: { title: { text: "copies" }, gridcolor: GRID, linecolor: AXIS, zerolinecolor: AXIS },
    };
    const reasons = Object.entries(mc.stats.end_reasons).sort((a, b) => a[1] - b[1]);
    const bars: Plotly.Data[] = [
      {
        y: reasons.map(([r]) => (r.length > 46 ? r.slice(0, 45) + "…" : r)),
        x: reasons.map(([, n]) => n),
        type: "bar",
        orientation: "h",
        marker: { color: RUN_COLORS[0] },
        text: reasons.map(([, n]) => String(n)),
        textposition: "outside",
        textfont: { color: TEXT },
        cliponaxis: false,
        customdata: reasons.map(([r]) => r),
        hovertemplate: "%{customdata}: %{x}<extra></extra>",
      },
    ];
    const barLayout: Partial<Plotly.Layout> = {
      ...base,
      height: Math.max(120, 30 * reasons.length + 50),
      margin: { l: 260, r: 36, t: 8, b: 36 },
      xaxis: { title: { text: "copies" }, gridcolor: GRID, linecolor: AXIS, zerolinecolor: AXIS },
      yaxis: { automargin: true, tickfont: { color: TEXT } },
    };
    return { hist, histLayout, bars, barLayout };
  }, [mc]);

  if (!mc || !charts) return null;
  const st = mc.stats;
  return (
    <section className="mc">
      <header>
        <h2>
          Monte Carlo · {mc.n} copies · {mc.session_label}
          {mc.session_known ? "" : " + spread between Sessions"}
        </h2>
        <button className="chip" onClick={() => store.set({ mc: null })}>
          hide
        </button>
      </header>
      <div className="tiles">
        <Tile label="duration median" value={`${st.duration_median_ms} ms`} />
        <Tile label="10–90 %" value={`${st.duration_p10_ms}–${st.duration_p90_ms} ms`} />
        <Tile label="longest" value={`${st.duration_max_ms} ms`} />
        <Tile label="short (< 10 ms)" value={`${Math.round(st.short_fraction * 100)} %`} />
        <Tile label="Ip max median" value={`${st.Ip_max_median_kA} kA`} />
      </div>
      <div className="mc-grid">
        <figure>
          <figcaption>Discharge duration</figcaption>
          <PlotlyChart data={charts.hist} layout={charts.histLayout} />
        </figure>
        <figure>
          <figcaption>How the copies ended</figcaption>
          <PlotlyChart data={charts.bars} layout={charts.barLayout} />
        </figure>
      </div>
    </section>
  );
}

function Tile({ label, value }: { label: string; value: string }) {
  return (
    <div className="tile">
      <div className="tile-v">{value}</div>
      <div className="tile-l">{label}</div>
    </div>
  );
}
