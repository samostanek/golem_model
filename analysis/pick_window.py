import sys; sys.path.insert(0, "/Users/samuelstanek/Downloads/temp_golem_KB/golem_model")
import numpy as np
from multiprocessing import Pool
import calibrate as C
from gm.shots import load
def one(n):
    P = C.params(); s = load(n)
    Pa = P.updated(amp_v_max=1e6, amp_i_max=1e4, amp_tau=1e-6)
    tu, u = s.signal("U_loop")
    ts, out = C.replay(Pa, s, s.t_end - 0.7e-3, C.aux_current_of(P, s))
    corr = C.pickup_correction(P, s, ts); um = np.interp(ts, tu, u)
    ip = s.signal("Ip"); I = np.interp(ts, ip[0], ip[1])
    res = []
    # ramp window, and the fastest-falling-Ip window (largest negative dIp/dt)
    k1 = (ts > s.t_start + 0.5e-3) & (ts < s.t_start + 8e-3)
    i = np.argmin(corr); k2 = (ts > ts[i] - 0.3e-3) & (ts < ts[i] + 0.3e-3)
    for k in (k1, k2):
        res += [np.sqrt(np.mean((out[k] - um[k]) ** 2)), np.sqrt(np.mean((out[k] - corr[k] - um[k]) ** 2))]
    return n, np.round(res, 2), round(float(corr[i]), 1), round(float(um[i]), 1), round(float(out[i]), 1)
if __name__ == "__main__":
    with Pool(8) as p:
        print("shot  ramp rms: no-corr corr | fastest Ip fall rms: no-corr corr | corr, U_meas, dphi/dt there")
        for r in p.map(one, C.CIRCUIT_SHOTS + C.CIRCUIT_SCOPE_SHOTS):
            print(r)
