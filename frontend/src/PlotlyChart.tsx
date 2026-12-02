import { useEffect, useRef } from "react";
import Plotly from "plotly.js-dist-min";

interface Props {
  data: Plotly.Data[];
  layout: Partial<Plotly.Layout>;
  className?: string;
}

const CONFIG: Partial<Plotly.Config> = {
  displaylogo: false,
  responsive: true,
  modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d"],
  toImageButtonOptions: { format: "png", scale: 2 },
};

/** Thin wrapper: Plotly.react on every change, resize with the container, purge on unmount. */
export function PlotlyChart({ data, layout, className }: Props) {
  const el = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (el.current) void Plotly.react(el.current, data, layout, CONFIG);
  }, [data, layout]);

  useEffect(() => {
    const node = el.current;
    if (!node) return;
    const ro = new ResizeObserver(() => {
      if (node.offsetParent !== null) void Plotly.Plots.resize(node);
    });
    ro.observe(node);
    return () => {
      ro.disconnect();
      Plotly.purge(node);
    };
  }, []);

  return <div ref={el} className={className} />;
}
