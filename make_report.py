"""results/proposal*.json -> results/proposal*.md (one table per run)."""
import json
import sys
from pathlib import Path

OUT = Path(__file__).with_name("results")


def table(path):
    d = json.loads(path.read_text())
    lines = [f"# Simulated proposal shots ({path.name})", "",
             f"Kp* used for Phases 3-5: {d['kp_star']} (the stabilizing sign under the fitted AE Techron sign). "
             f"AE Techron gain scale: x{d['gain_scale']:g}.", "",
             "| line | what | nominal length [ms] | nominal end | Ip max [kA] | q min | flux at end [V s] | DAC sat. [ms] "
             "| MC median [ms] | MC p90 [ms] | MC max [ms] | short (<10 ms) | most common end (MC) |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in d["rows"]:
        n, mc = r["nominal"], r["mc"]
        top = next(iter(mc.get("end_reasons", {"-": 0})), "-")
        lines.append(f"| {r['name']} | {r['what']} | {n['duration_ms']:.1f} | {n['end_reason']} | {n.get('Ip_max_kA', '-')} "
                     f"| {n.get('q_min', '-')} | {n.get('phi_end_Vs', '-')} | {n.get('dac_saturated_ms', '-')} "
                     f"| {mc.get('duration_median_ms', '-')} | {mc.get('duration_p90_ms', '-')} | {mc.get('duration_max_ms', '-')} "
                     f"| {mc.get('short_fraction', '-')} | {top} |")
    path.with_suffix(".md").write_text("\n".join(lines) + "\n")
    return path.with_suffix(".md")


if __name__ == "__main__":
    for p in [Path(a) for a in sys.argv[1:]] or sorted(OUT.glob("proposal*.json")):
        print(table(p))
