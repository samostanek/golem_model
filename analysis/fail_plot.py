import sys, os, json
sys.path.insert(0, "/Users/samuelstanek/Downloads/temp_golem_KB/golem_model")
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import calibrate as C
from gm.shots import load
SHOTS = [54670, 54778, 54797, 54801, 54802, 54803, 54828, 54829, 54830, 54973, 54974, 54977, 54979, 54982, 54987, 54988,
         54999, 55048, 55081, 55082, 55096, 55100, 55108, 55109, 55116, 55139]
idx = {e["shot"]: e for e in json.load(open("data/conductor_index.json"))}
fig, axs = plt.subplots(6, 5, figsize=(20, 18)); axs = axs.ravel()
for ax, n in zip(axs, SHOTS):
    s = load(n); t0 = s.t_start
    tp, ip = s.signal("Ip"); tu, u = s.signal("U_loop")
    k = (tp > t0 - 3e-3) & (tp < t0 + 14e-3)
    ax.plot((tp[k] - t0) * 1e3, ip[k] / 1e3, "b"); ax.set_ylim(-0.5, 4)
    a2 = ax.twinx(); ku = (tu > t0 - 3e-3) & (tu < t0 + 14e-3); a2.plot((tu[ku] - t0) * 1e3, u[ku], "r", lw=0.7); a2.set_ylim(0, 30)
    if os.path.exists(f"data/ne/{n}.csv"):
        tt = np.linspace(t0 - 2e-3, t0 + 14e-3, 200); ax.plot((tt - t0) * 1e3, C.measured_ne(n, tt) / 1e18, "g")
    e = idx[n]; p = e["parameters"]
    ax.set_title(f"{n} S{e.get('session_number')} p{p['infrastructure.working_gas']['pressure_mpa']} Ucd{e['U_CD_final']:.0f} {'stab' if ('position_stabilization' in json.dumps(p) and 'radial' in json.dumps(p)) else ''}", fontsize=8)
    ax.axvline((s.t_end - t0) * 1e3, color="k", ls=":")
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=60)
