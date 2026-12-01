"""Canned cases through the 1.3.0 RTL (Verilator harness pidchain.sv + main.cpp) and gm/fpga.Fpga.

Build (needs the dirigent branch pid-v1.3.0 checked out or exported somewhere, and Verilator):
    R=<dirigent>/Devices/ITs/SignalLab-a/CurrentStabilization/GOLEM_SignalLab250-12_current_stab/rtl/current_stab
    cd tools/rtl_1.3.0 && verilator --cc --exe --build -O3 -Wno-fatal -Wno-WIDTH --top-module pidchain pidchain.sv \
        $R/shot_window.sv $R/pid_block.sv $R/pid_controller.sv $R/output_integrator.sv $R/dac_output.sv \
        $R/dac_saturate.sv main.cpp -o pidchain
    python tools/rtl_1.3.0/rtlcmp.py        # writes data/rtl/rtl_traces_1.3.0.npz and prints the comparison
The harness runs the RTL modules unchanged from the reconstructed Ip (counts) to DAC A; it bypasses only the
Rogowski integrator and the bus registers (gains and PWL outputs are driven from C++, the PWL as a per-cycle
linear interpolation kept to its integer part). test_model.py replays the stored traces without Verilator."""
import json, subprocess, sys, os
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from gm.fpga import Fpga, PidConfig, parse_pwl
from gm.shots import load
S = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(S))
EXE = os.path.join(S, 'obj_dir/pidchain')
H = 25e-6; N = 5400; SPS = 4          # 135 ms in 25 us steps; store every 100 us
SP = "0,0;3.6,0;24,6250;46,6250;62,0;64,0"
FF = "0,0;3.6,0;4.6,-3000;6,0;8,6784;11,7200;15,7062;19,4434;23,100;28,1951;33,4772;38,5015;43,550;48,-5846;54,-7200;64,0"   # T2's feed-forward on 2026-11-30

def waves():
    t = np.arange(N) * H
    step = np.where((t >= 0.010) & (t < 0.060), 5000, 0)
    ramp = np.interp(t * 1e3, [0, 4, 24, 46, 62, 135], [0, 0, 6500, 6500, 0, 0])
    s = load(55094); tp, ip = s.signal("Ip")
    rec = np.interp(t, tp, ip, left=0, right=0) / 1.2
    return {"step": np.floor(step).astype(int), "ramp": np.floor(ramp).astype(int), "rec55094": np.floor(rec).astype(int)}

def cases():
    return [dict(wave=w, Kp=kp, Ki=ki, ff=ff) for w in ("step", "ramp", "rec55094") for kp in (-1024, -4096)
            for ki in (0, -1, -2) for ff in (False, True)]

def rtl(c, ip):
    tag = f"{c['wave']}_{c['Kp']}_{c['Ki']}_{int(c['ff'])}"
    fin, fout = os.path.join(S, f'in_{tag}.txt'), os.path.join(S, f'out_{tag}.txt')
    sp = parse_pwl(SP); ff = parse_pwl(FF) if c['ff'] else []
    with open(fin, 'w') as f:
        f.write(f"{c['Kp']} {c['Ki']} 0 {N} {SPS}\n")
        f.write(f"{len(sp)} " + " ".join(f"{t*1e3:.6f} {v:g}" for t, v in sp) + "\n")
        f.write(f"{len(ff)} " + " ".join(f"{t*1e3:.6f} {v:g}" for t, v in ff) + "\n")
        f.write("\n".join(str(int(x)) for x in ip) + "\n")
    subprocess.run([EXE, fin, fout], check=True)
    out = np.loadtxt(fout).astype(int); os.remove(fin); os.remove(fout)
    return out

def model(c, ip):
    f = Fpga(PidConfig(setpoint=SP, feed_forward=FF if c['ff'] else "", Kp=c['Kp'], Ki=c['Ki'], window_s=0.130,
                       k1_fixed=True, amps_per_count=1.0))
    out = []
    for i in range(N):
        f.step(i * H, H, float(ip[i]))
        out.append(f.dac_code_value if i * H < 0.130 else 0)
    return np.array(out)[SPS - 1::SPS]

def job(c):
    ip = waves()[c['wave']]
    return c, rtl(c, ip), model(c, ip)

if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(job, cases())
    store = {}
    for c, r, m in res:
        key = f"{c['wave']}|Kp{c['Kp']}|Ki{c['Ki']}|ff{int(c['ff'])}"
        store[key] = r.astype(np.int16)
        tt = (np.arange(len(r)) + 1) * SPS * H
        edge = np.abs(tt - 0.130) < 1.5 * SPS * H          # the sample that straddles the window end
        d = np.where(edge, 0.0, np.abs(r - m) / 8192 * 100)
        print(f"{key:28s} max {d.max():6.2f} %FS  rms {np.sqrt(np.mean(d**2)):5.2f}  worst at {np.argmax(d)*SPS*H*1e3:6.1f} ms  rtl/model {r[np.argmax(d)]}/{m[np.argmax(d)]}")
    np.savez_compressed(os.path.join(ROOT, 'data', 'rtl', 'rtl_traces_1.3.0.npz'), SP=SP, FF=FF, **store)
