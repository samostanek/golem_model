import sys; sys.path.insert(0, "/Users/samuelstanek/Downloads/temp_golem_KB/golem_model")
import numpy as np
import calibrate as C
from gm.shots import load
P = C.params()
for n in (55074, 55039, 55094, 55108):
    s = load(n); ts = np.arange(0, s.t_end - 0.7e-3, C.H)
    c = C.pickup_correction(P, s, ts); k = ts > s.t_cd + 0.2e-3
    ip = s.signal("Ip")
    print(n, "rms %.3f max %.3f min %.3f" % (np.sqrt(np.mean(c[k]**2)), c[k].max(), c[k].min()),
          "Ip dt %.1f us" % ((ip[0][1]-ip[0][0])*1e6), "t at max %.2f ms" % (ts[k][np.argmax(np.abs(c[k]))]*1e3),
          "t_cd %.2f t_start %.2f" % (s.t_cd*1e3, s.t_start*1e3))
    # coarse profile
    for tm in (s.t_start + np.array([0, 1, 2, 5, 10, 20]) * 1e-3):
        i = np.searchsorted(ts, tm)
        if i < len(c): print("   t-ts %.0f ms corr %.3f V  Ip %.2f kA" % ((tm - s.t_start)*1e3, c[i], np.interp(tm, *ip)/1e3))
