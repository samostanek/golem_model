import os, sys
os.environ["GM_PLASMA_MODEL"] = "1"
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))  # legacy/model_1d
import numpy as np
import calibrate as C
from gm.simulate import run
tz = float(sys.argv[1]); Ys = [float(x) for x in sys.argv[2].split(",")]
extra = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in sys.argv[3:]}
for Y in Ys:
    P = C.repeat_params(C.params()).updated(imp_model=1, wall_yield=Y, tau_Z=tz, **{k: (int(v) if k.endswith("model") else v) for k, v in extra.items()})
    r = run(C.repeat_scenario(), P, h=C.H)
    tr, t = r.traces, r.t
    print(f"\nY {Y}: {r.duration_ms:.2f} ms, {r.end_reason}, t_start {r.t_start*1e3:.2f}")
    print("  t-ts  Ip[kA] U    Te0   Tavg  li   fZ    ne      Prad/Pohm  r(T<15eV)/a")
    pr = r.profiles
    for dtm in [0.5, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 30]:
        tt = r.t_start + dtm * 1e-3
        if r.t_end and tt > r.t_end: break
        i = np.searchsorted(t, tt)
        rc = ""
        if pr is not None and len(pr["t"]):
            j = int(np.argmin(np.abs(pr["t"] - tt))); T = pr["T"][j]
            c = np.where(T < 15)[0]; ic = c[0] if len(c) else len(T) - 1; rc = f"{pr['r'][ic] / 0.085:.2f} q {pr['q'][j][ic]:.1f} q0 {pr['q'][j][0]:.2f}"
        print(f"  {dtm:4.1f} {tr['Ip'][i]/1e3:5.2f} {tr['U_loop'][i]:5.1f} {tr['Te'][i]:5.0f} {tr['Te_avg'][i]:5.0f} {tr['li'][i]:4.2f} {tr['f_Z'][i]:.3f} {tr['ne'][i]:.2e} {tr['Prad'][i]/max(tr['Pohm'][i],1):5.2f}  {rc}")
