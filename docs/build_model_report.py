"""Build docs/model_report.html from gm/fitted.json, results/validation.json and docs/fig/ (run make_report_figures.py
first). Every number in the report is read here, so the page can be rebuilt after a recalibration:

    python docs/make_report_figures.py && python docs/build_model_report.py
"""
import base64
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import calibrate as C                                   # noqa: E402

import io
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"mathtext.fontset": "cm", "svg.fonttype": "path", "text.color": "#000000"})
_TEX = {}


def tex(latex, size=14.5):
    """One display equation typeset by matplotlib mathtext, as inline SVG drawn in the text colour."""
    if latex not in _TEX:
        fig = plt.figure(figsize=(0.01, 0.01))
        fig.text(0, 0, f"${latex}$", fontsize=size)
        buf = io.StringIO()
        fig.savefig(buf, format="svg", bbox_inches="tight", pad_inches=0.03, transparent=True)
        plt.close(fig)
        svg = buf.getvalue()
        svg = svg[svg.index("<svg"):]
        svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
        svg = svg.replace("#000000", "currentColor")
        svg = svg.replace("<svg ", f'<svg role="img" aria-label="{html.escape(latex)}" fill="currentColor" '
                          'stroke="currentColor" stroke-width="0" ', 1)
        _TEX[latex] = svg
    return _TEX[latex]


def eqs(*latex):
    return '<div class="eq">' + "".join(f'<span class="eqi">{tex(x)}</span>' for x in latex) + "</div>"


_SUB = re.compile(r"[A-Za-z0-9α-ωΑ-Ω∞,]+")
_SUP = re.compile(r"[A-Za-z0-9α-ω.−/\-]+")


def _sub_sup(t):
    """Inline notation in prose: X_abc -> X<sub>abc</sub>; X^abc and X^(...) -> X<sup>...</sup>."""
    out, i, n = [], 0, len(t)
    while i < n:
        c = t[i]
        prev = t[i - 1] if i else " "
        if c in "_^" and (prev.isalnum() or prev in ")⟩∞*'₀₁²"):
            tag = "sub" if c == "_" else "sup"
            if c == "^" and i + 1 < n and t[i + 1] == "(":
                depth, j = 0, i + 1
                while j < n:
                    depth += {"(": 1, ")": -1}.get(t[j], 0)
                    if depth == 0:
                        break
                    j += 1
                out.append(f"<sup>{_sub_sup(t[i + 2:j])}</sup>")
                i = j + 1
                continue
            m = (_SUB if c == "_" else _SUP).match(t, i + 1)
            if m:
                run = m.group(0).rstrip(",.")
                if run:
                    out.append(f"<{tag}>{run}</{tag}>")
                    i += 1 + len(run)
                    continue
        out.append(c)
        i += 1
    return "".join(out)


def typeset_inline(doc):
    """Apply _sub_sup to text outside tags, code, style, svg, title and script."""
    out, skip = [], 0
    for part in re.split(r"(<[^>]+>)", doc):
        if part.startswith("<"):
            m = re.match(r"</?([a-zA-Z0-9]+)", part)
            name = m.group(1).lower() if m else ""
            if name in ("code", "style", "svg", "title", "script"):
                if part.startswith("</"):
                    skip = max(skip - 1, 0)
                elif not part.endswith("/>"):
                    skip += 1
            out.append(part)
        else:
            out.append(part if skip else _sub_sup(part))
    return "".join(out)

FIG = ROOT / "docs" / "fig"
OUT = ROOT / "docs" / "model_report.html"

data = json.loads(C.FITTED.read_text())
rep = data["report"]
P = C.params()
m, p = P.machine, P.plasma
nums = json.loads((FIG / "numbers.json").read_text())
val = nums["validation"]
cov_p = rep["plasma"]["covariance"]
sig_p = dict(zip(cov_p["names"], cov_p["sigma"]))
cov_d = rep["density"]["covariance"]
sig_d = dict(zip(cov_d["names"], cov_d["sigma"]))
joint = rep.get("joint", {})
after = joint.get("after", {})
meas_j = joint.get("measured", {})
wall = rep["wall"]
ref = rep.get("reference_session")
inv = rep["density"]["session_wall_inventory_1e18"]
conf = rep["plasma"]["log_C_tau_by_session"]
imp = joint.get("session_log_f_imp", {})


def img(name, alt, width="100%"):
    b = base64.b64encode((FIG / name).read_bytes()).decode()
    return f'<img src="data:image/png;base64,{b}" alt="{html.escape(alt)}" style="width:{width}">'


def f(x, d=2):
    return f"{x:.{d}f}"


def g(x, d=3):
    return f"{x:.{d}g}"


SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def sci(x, d=2):
    """1.2·10¹⁸ style."""
    m_, e_ = f"{x:.{d}e}".split("e")
    m_ = m_.rstrip("0").rstrip(".")
    return f"{m_}·10{str(int(e_)).translate(SUP)}"


def pm(v, s, d=2):
    return f"{v:.{d}f} ± {s:.{d}f}"


H, VO = val["held_out"], val["all"]
VU = json.loads((ROOT / "results" / "validation_session_unknown.json").read_text())["groups"]
HU = VU["held_out"]
LP_UNK = VU["U_cd"].get("300-340", {}).get("ip_bias_kA_median")
ex = {r["shot"]: r for r in nums["examples"]}

DIAGRAM = """
<svg viewBox="0 0 790 430" role="img" aria-label="Structure of the model" class="diagram">
 <defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
  <path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs>
 <g font-size="12" fill="currentColor">
  <text x="10" y="18" class="lab">INPUT (the discharge request)</text>
  <rect x="10" y="28" width="170" height="122" rx="6" class="box in"/>
  <text x="20" y="48">U_Bt, t_Bt (TF bank)</text><text x="20" y="66">U_cd, t_cd (Ecd bank)</text>
  <text x="20" y="84">H₂ fill pressure</text><text x="20" y="102">radial / vertical waveforms</text>
  <text x="20" y="120">current waveform or PID</text><text x="20" y="138">Session (wall state)</text>

  <text x="215" y="18" class="lab">CIRCUITS</text>
  <rect x="215" y="28" width="150" height="46" rx="6" class="box"/>
  <text x="225" y="48">TF bank: RLC + crowbar</text><text x="225" y="66">→ B_t(t)</text>
  <rect x="215" y="88" width="150" height="62" rx="6" class="box"/>
  <text x="225" y="108">Ecd bank → primary</text><text x="225" y="126">(N₁, R₁, L_σ, thyristor,</text><text x="225" y="142">crowbar)</text>
  <rect x="215" y="164" width="150" height="62" rx="6" class="box"/>
  <text x="225" y="184">AE Techron amplifier</text><text x="225" y="202">→ aux winding (N_aux)</text><text x="225" y="218">open loop or FPGA PID</text>

  <rect x="400" y="88" width="150" height="138" rx="6" class="box core"/>
  <text x="410" y="108" class="lab">IRON CORE</text>
  <text x="410" y="128">one flux φ per turn</text><text x="410" y="146">dφ/dF = Λ(φ), saturating</text>
  <text x="410" y="164">F = N₁I₁ + N_aux I_a</text><text x="410" y="180">      − I_p − I_ch</text>
  <text x="410" y="200">U_loop = dφ/dt</text><text x="410" y="216">chamber: R_ch, L_ch</text>

  <text x="590" y="18" class="lab">PLASMA (0D)</text>
  <rect x="590" y="28" width="192" height="56" rx="6" class="box pl"/>
  <text x="600" y="48">breakdown: Townsend</text><text x="600" y="66">avalanche → n_bd</text>
  <rect x="590" y="98" width="192" height="128" rx="6" class="box pl"/>
  <text x="600" y="118">loop: d(L_p I_p)/dt + R_p I_p</text><text x="600" y="134">        = U_loop</text>
  <text x="600" y="154">energy: W, T_e (P_Ω, P_rad,</text><text x="600" y="170">ionization, τ_E(n, q))</text>
  <text x="600" y="190">particles: n_e, n₀, wall Q</text><text x="600" y="208">R_p = Spitzer(T_e, Z_eff)</text>
  <rect x="590" y="240" width="192" height="70" rx="6" class="box pl"/>
  <text x="600" y="260">equilibrium: B_v needed</text><text x="600" y="276">vs core share + coils</text>
  <text x="600" y="292">→ column shift (shell lag)</text>
  <rect x="590" y="324" width="192" height="96" rx="6" class="box end"/>
  <text x="600" y="344" class="lab">TERMINATION</text>
  <text x="600" y="362">flux quench (φ ≥ φ*)</text><text x="600" y="378">q(a) &lt; 2 · column on limiter</text>
  <text x="600" y="394">radiative collapse · I_p decays</text><text x="600" y="410">random MHD hazard</text>

  <text x="215" y="262" class="lab">STOCHASTIC LAYER (Monte Carlo)</text>
  <rect x="215" y="272" width="335" height="88" rx="6" class="box mc"/>
  <text x="225" y="292">within a Session: f_imp, C_tau lognormal; bank ±2 %;</text>
  <text x="225" y="310">quench flux φ* (Gumbel); MHD hazard</text>
  <text x="225" y="330">between Sessions: wall inventory, C_tau, f_imp factors</text>
  <text x="225" y="348">(fitted per known Session, drawn for a new one)</text>
 </g>
 <g stroke="currentColor" stroke-width="1.3" fill="none" marker-end="url(#ar)">
  <path d="M180 60 H213"/><path d="M180 112 H213"/><path d="M180 132 Q198 132 198 190 H213"/>
  <path d="M365 119 H398"/><path d="M365 195 H398"/>
  <path d="M550 150 H588"/><path d="M588 170 H552"/>
  <path d="M365 51 H580 Q586 51 586 70 V96"/>
  <path d="M686 226 V238"/><path d="M686 310 V322"/>
  <path d="M686 84 V96"/>
  <path d="M180 140 Q200 140 200 316 H213"/>
  <path d="M550 316 H570 Q586 316 586 220 V200"/>
 </g>
</svg>"""


def ptable(rows):
    out = ['<table class="params"><thead><tr><th>symbol</th><th>meaning</th><th>value</th><th>kind</th><th>source</th>'
           '</tr></thead><tbody>']
    for r in rows:
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


MACHINE_ROWS = [
    ("R₀, a", "major radius, limiter radius", f"{m.R0} m, {m.a} m", "nominal", "device parameters"),
    ("C_Bt", "TF bank capacitance", f"{m.C_bt * 1e3:.0f} mF", "measured", "bank measurement 2026-10-24"),
    ("L_Bt, R_Bt, k_Bt", "TF circuit inductance, resistance, field per current",
     f"{m.L_bt * 1e3:.2f} mH, {m.R_bt * 1e3:.1f} mΩ, {m.k_bt:.4f} T/kA", "fitted", f"B_t of 8 shots, {rep['tf_rms_T'] * 1e3:.1f} mT rms"),
    ("C_cd", "current-drive bank", f"{m.C_cd * 1e3:.0f} mF", "measured", "bank measurement 2026-10-24"),
    ("N₁, R₁, L_σ", "effective primary turns, resistance, leakage inductance",
     f"{m.N1:.1f}, {m.R1:.3f} Ω, {m.L_sigma * 1e3:.1f} mH", "fitted", "U_loop of 20 shots with measured I_p imposed"),
    ("Λ₀, φ_s, k", "core permeance, saturation flux, steepness",
     f"{m.Lam0 * 1e6:.1f} µWb/A·t, {m.phi_s:.3f} V·s, {m.phi_k:.2f}", "φ_s, Λ₀ held from an earlier circuit fit (φ_s as measured in 2018: 0.126 V·s); k fitted", "same"),
    ("R_ch, L_ch", "chamber as a one-turn secondary", f"{m.R_ch * 1e3:.1f} mΩ, {m.L_ch * 1e6:.1f} µH", "nominal", "KB"),
    ("N_aux", "effective coupling of the AE Techron winding", f"{m.N_aux:.1f} turns", "fitted", "U_loop of the PID shots 54969–54984"),
    ("g_A", "AE Techron gain", f"{m.amp_gain_A_per_V:.0f} A/V of DAC A", "measured", "amplifier scope, 14 shots"),
]

PLASMA_ROWS = [
    ("A, B", "Townsend coefficients of H₂", f"{p.townsend_A:.0f} /(m·Torr), {sci(p.townsend_B)} V/(m·Torr)", "nominal", "literature"),
    ("L_c, v_d", "connection length, drift speed at E/p = 3·10⁴", f"{p.L_c:.1f} m, {p.v_drift / 1e5:.2f}·10⁵ m/s",
     "fitted (only the combination is determined)", "plasma start of the calibration shots"),
    ("n_bd, T_e,bd", "end of the avalanche", f"{sci(p.n_bd)} m⁻³, {p.Te_bd:.0f} eV", "assumed", ""),
    ("f_fuel", "ionizable share of the fill atoms", pm(p.fuel_fraction, sig_d["fuel_fraction"], 3), "fitted", "interferometry, 154 shots"),
    ("τ_p", "particle confinement time", f"{p.tau_p * 1e3:.2f} ± {sig_d['tau_p'] * 1e3:.2f} ms", "fitted", "same"),
    ("R", "recycling coefficient", pm(p.recycling, sig_d["recycling"]), "fitted", "same"),
    ("k_w, α_w", "wall release rate at 10 kW, power exponent", f"{p.k_wall:.2f} ± {sig_d['k_wall']:.2f} s⁻¹, "
     f"{p.k_wall_exp:.2f} ± {sig_d['k_wall_exp']:.2f}", "fitted", "same"),
    ("Q₀", "wall inventory at the plasma start", f"{min(inv.values()):.1f}–{max(inv.values()):.1f} ·10¹⁸ m⁻³ by Session "
     f"(median {p.wall_inventory:.1f}, spread {p.wall_inventory_sigma:.2f} in ln)", "fitted per Session", "same"),
    ("C_τ", "τ_E at n_ref, q_ref, in units of 0.07 n₂₀ a R²", pm(p.C_tau, sig_p["C_tau"]), "fitted", "I_p, U_loop of 47 shots, 18 Sessions"),
    ("n_exp, q_exp", "density and q exponents of τ_E", f"{pm(p.n_exp, sig_p['n_exp'])}, {pm(p.q_exp, sig_p['q_exp'])}", "fitted", "same"),
    ("n_ref, q_ref", "reference density and edge q", f"{sci(p.n_ref)} m⁻³, {p.q_ref:.0f}", "fixed (typical values)", ""),
    ("T_i/T_e, ⟨T⟩/T₀", "ion temperature ratio, profile factor", f"{p.ti_ratio}, {p.profile}", "assumed", ""),
    ("E_ion", "energy cost per ionization", f"{p.E_ion:.0f} eV", "nominal", ""),
    ("Z_imp, f_imp", "impurity charge, n_Z/n_e (reference Session)", f"{p.Z_imp:.0f}, {pm(p.f_imp, sig_p['f_imp'], 3)}", "Z assumed, f fitted", "I_p, U_loop"),
    ("L_z peak, T_z, width", "effective line radiation", f"{sci(p.Lz_peak)} W m³, {p.Lz_Te:.0f} eV, {p.Lz_width} in ln T", "peak fitted, shape assumed", "repeat-set failures"),
    ("c_Sp", "Spitzer coefficient: R_p = c_Sp (Z_eff/3) T_e0^−3/2", f"{p.spitzer_coef} Ω eV^3/2", "derived", "KB T_e0 formula"),
    ("l_i0, τ_li, l_i∞", "internal inductance at start, relaxation time, final", f"{pm(p.li0, sig_p['li0'], 1)}, "
     f"{p.tau_li * 1e3:.0f} ± {sig_p['tau_li'] * 1e3:.0f} ms, {p.li}", "fitted (l_i∞ assumed)", "U_loop in the ramp-up"),
    ("κ, κ_sat", "core's share of the needed B_v; share kept when saturated", f"{p.kappa_iron}, {p.kappa_sat:.2f}", "fitted", "end times"),
    ("c_shift, τ_shell", "shift per relative B_v error (in a), shell time", f"{p.c_shift:.2f}, {p.shell_tau * 1e3:.0f} ms", "fitted, assumed", "end times"),
    ("g_r, g_z, b_stray", "coil gains (mT/V), stray B_r share", f"{p.g_radial_mT}, {p.g_vertical_mT:.3f}, {p.br_stray_rel:.3f}",
     "held, fitted, fitted", "end times; fast-camera z of 40 shots"),
    ("φ_q, w_q", "median quench flux, width of its hazard", f"{p.phi_quench:.3f} V·s, {p.phi_quench_w * 1e3:.1f} mV·s", "fitted", "repeat set"),
    ("λ_MHD", "random disruption rate", f"{p.hazard_base:.1f} s⁻¹", "fitted", "repeat set"),
    ("q_hard, shift_max, T_dead", "end criteria", f"{p.q_hard}, {p.shift_limit} a, {p.Te_dead} eV", "assumed", ""),
    ("σ_C (within / between)", "spread of ln C_τ", f"{p.C_tau_sigma:.2f} / {p.C_tau_sigma_session:.2f}", "fitted", "per-shot factors of 154 shots"),
    ("σ_f (within / between)", "spread of ln f_imp", f"{p.f_imp_sigma:.2f} / {p.f_imp_sigma_session:.2f}", "fitted",
     "repeat set; failure counts of 13 Sessions"),
]


def section_numbers():
    rows = after.get("fail_by_session") or []
    return rows


CSS = """
:root{--bg:#fbfbf8;--fg:#1d1d1b;--muted:#5d5d57;--rule:#d9d8d0;--accent:#1f6fb4;--box:#ffffff;--code:#f0efe8}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#17181a;--fg:#e8e6df;--muted:#a3a19a;--rule:#3a3b3e;
 --accent:#7fb3e6;--box:#202124;--code:#26272a}}
:root[data-theme="dark"]{--bg:#17181a;--fg:#e8e6df;--muted:#a3a19a;--rule:#3a3b3e;--accent:#7fb3e6;--box:#202124;--code:#26272a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15.5px/1.6 "Iowan Old Style","Palatino Linotype",Georgia,serif}
main{max-width:860px;margin:0 auto;padding:40px 16px 80px}
h1{font-size:2rem;line-height:1.2;margin:0 0 .3em} h2{font-size:1.35rem;margin:2.2em 0 .5em;border-bottom:1px solid var(--rule);padding-bottom:.2em}
h3{font-size:1.08rem;margin:1.6em 0 .4em}
p,li{max-width:72ch} .lede{color:var(--muted);font-size:1.05rem}
.eq{background:var(--code);padding:.7em 1em;border-radius:6px;margin:.7em 0;display:flex;flex-wrap:wrap;
 align-items:center;gap:.6em 2.4em;overflow-x:auto}
.eq svg{display:block;max-width:100%;height:auto} sub,sup{font-size:.72em;line-height:0}
code{background:var(--code);padding:0 .25em;border-radius:3px;font-size:.88em}
table{border-collapse:collapse;width:100%;font:13px/1.4 system-ui,-apple-system,"Segoe UI",sans-serif;margin:.8em 0}
th,td{border-bottom:1px solid var(--rule);padding:.35em .5em;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:600} td:first-child{white-space:nowrap}
.wrap{overflow-x:auto}
figure{margin:1.2em 0} figure img{background:#fff;border-radius:4px} figcaption{color:var(--muted);font-size:.9rem;margin-top:.3em}
.diagram{width:100%;height:auto;color:var(--fg)} .diagram .box{fill:var(--box);stroke:var(--rule);stroke-width:1.2}
.diagram .core{stroke:var(--accent)} .diagram .lab{font-weight:700;font-size:11px;fill:var(--muted)}
.diagram .end{stroke:#d9822b} .diagram .mc{stroke-dasharray:4 3}
.note{border-left:3px solid var(--accent);padding:.2em .9em;color:var(--muted)}
nav ol{columns:2;font-size:.95rem} nav a{color:var(--accent);text-decoration:none}
"""


def sci_tex(x, d=2):
    """1.2 \\times 10^{18} for mathtext."""
    m_, e_ = f"{x:.{d}e}".split("e")
    m_ = m_.rstrip("0").rstrip(".")
    return m_ + r" \times 10^{" + str(int(e_)) + "}"


EQ1 = eqs(r'B_t(t) = k_{\mathrm{Bt}}\, I_{\mathrm{Bt}}(t)', r'I_{\mathrm{Bt}} = \dfrac{U_{\mathrm{Bt}}}{\omega L}\, e^{-\alpha t} \sin\omega t \quad (t < t_{\mathrm{cb}})', r'I_{\mathrm{Bt}}(t) = I_{\mathrm{Bt}}(t_{\mathrm{cb}})\, e^{-(t - t_{\mathrm{cb}})R/L} \quad (t \geq t_{\mathrm{cb}})')
EQ2 = eqs(r'F = N_1 I_1 + N_{\mathrm{aux}} I_a - I_p - I_{\mathrm{ch}}', r'\dfrac{d\phi}{dF} = \Lambda(\phi) = \dfrac{\Lambda_0}{1 + (|\phi|/\phi_s)^k}', r'U_{\mathrm{loop}} = \dfrac{d\phi}{dt}')
EQ3 = eqs(r'U_{\mathrm{cd}} - \dfrac{1}{C_{\mathrm{cd}}}\int I_1\,dt = R_1 I_1 + L_\sigma \dfrac{dI_1}{dt} + N_1 \dfrac{d\phi}{dt}', r'R_{\mathrm{ch}} I_{\mathrm{ch}} + L_{\mathrm{ch}} \dfrac{dI_{\mathrm{ch}}}{dt} = \dfrac{d\phi}{dt}', r'R_p I_p + \dfrac{d(L_p I_p)}{dt} = \dfrac{d\phi}{dt}')
EQ4 = eqs(r'\dfrac{d \ln n_e}{dt} = v_d \left(\alpha - \dfrac{1}{L_c}\right)', r'\alpha = A\, p\, e^{-Bp/E}', r'v_d = v_{d0} \sqrt{\dfrac{E/p}{3 \times 10^4\ \mathrm{V\,m^{-1}\,Torr^{-1}}}}', r'E = \dfrac{U_{\mathrm{loop}}}{2\pi R_0}')
EQ5 = eqs(r'\dfrac{dW}{dt} = P_\Omega - P_{\mathrm{rad}} - E_{\mathrm{ion}} S_{\mathrm{ion}} V - \dfrac{W}{\tau_E}', r'W = \dfrac{3}{2}\left(1 + \dfrac{T_i}{T_e}\right) n_e\, e\, \langle T_e \rangle\, V', r'P_\Omega = R_p\,(I_p - I_{\mathrm{re}})^2')
EQ6 = eqs(r'R_p = c_{\mathrm{Sp}}\, \dfrac{Z_{\mathrm{eff}}}{3}\, T_{e0}^{-3/2}', r'Z_{\mathrm{eff}} = \dfrac{1 + f_{\mathrm{imp}} Z^2}{1 + f_{\mathrm{imp}} Z}', r'P_{\mathrm{rad}} = f_{\mathrm{imp}}\, n_e^2\, L_z(T_e)\, V', r'L_z = L_{z,\mathrm{peak}}\, \exp\left[-\dfrac{1}{2}\left(\dfrac{\ln(T_e/T_z)}{w}\right)^2\right]')
EQ7 = eqs(r"\tau_E = C_\tau \cdot 0.07 \times 10^{-20}\, a R_0^2\, n_{\mathrm{ref}} \left(\dfrac{n_e}{n_{\mathrm{ref}}}\right)^{" + f"{p.n_exp:.2f}" + r"} \left(\dfrac{q_a}{q_{\mathrm{ref}}}\right)^{" + f"{p.q_exp:.2f}" + r"}", r"n_{\mathrm{ref}} = " + sci_tex(p.n_ref) + r"\ \mathrm{m^{-3}}, \quad q_{\mathrm{ref}} = " + f"{p.q_ref:.0f}")
EQ8 = eqs(r'\dfrac{dn_e}{dt} = S(T_e)\, n_e n_0 - \dfrac{n_e}{\tau_p}', r'\dfrac{dn_0}{dt} = -S\, n_e n_0 + R\, \dfrac{n_e}{\tau_p} + r_w Q', r'\dfrac{dQ}{dt} = -r_w Q, \quad r_w = k_w \left(\dfrac{P_\Omega}{10\ \mathrm{kW}}\right)^{\alpha_w}')
EQ9 = eqs(r'B_{v,\mathrm{core}} = \kappa \left(\kappa_{\mathrm{sat}} + (1 - \kappa_{\mathrm{sat}}) \dfrac{\Lambda(\phi)}{\Lambda_0}\right) B_{v,\mathrm{req}}', r'\epsilon_r = \dfrac{B_{v,\mathrm{req}} - B_{v,\mathrm{core}} - g_r V_{\mathrm{rad}}}{B_{v,\mathrm{req}}}', r'\tau_{\mathrm{shell}} \dfrac{d\Delta_r}{dt} = c_{\mathrm{shift}}\, \epsilon_r - \Delta_r')
EQ_LP = eqs(r"L_p = \mu_0 R_0 \left(\ln\dfrac{8R_0}{a} - 2 + \dfrac{l_i}{2}\right)", r"l_i(t) = l_{i\infty} + (l_{i0} - l_{i\infty})\, e^{-(t - t_0)/\tau_{li}}")
EQ_BV = eqs(r"B_{v,\mathrm{req}} = \dfrac{\mu_0 I_p}{4\pi R_0} \left(\ln\dfrac{8R_0}{a} + \beta_p + \dfrac{l_i}{2} - \dfrac{3}{2}\right)")
EQ_Q = eqs(r"\phi^{\ast} = \phi_q + w_q\, \ln\dfrac{E}{\ln 2}, \quad E \sim \mathrm{Exp}(1)")

h = []
h.append(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GOLEM Discharge Model</title><style>{CSS}</style></head><body><main>
<h1>GOLEM discharge model</h1>
<p class="lede">A 0D, circuit-coupled model of a GOLEM tokamak discharge (R₀ = {m.R0} m, a = {m.a} m) in the Conductor era
(November 2026, FPGA bitstream 1.3.0), calibrated on the shot database: what it assumes, which physics it contains, which
quantities are measured or fitted, and how its predictions compare with measured discharges.</p>
<nav><ol>
<li><a href="#scope">Purpose and scope</a></li><li><a href="#structure">Structure</a></li><li><a href="#assumptions">Assumptions</a></li>
<li><a href="#circuits">Field and current-drive circuits</a></li><li><a href="#breakdown">Breakdown</a></li>
<li><a href="#plasma">Plasma: energy, particles, resistance</a></li><li><a href="#equilibrium">Equilibrium and position</a></li>
<li><a href="#termination">Termination</a></li><li><a href="#stochastic">Shot-to-shot and Session-to-Session variation</a></li>
<li><a href="#control">Actuators and control</a></li><li><a href="#quantities">Quantities</a></li><li><a href="#calibration">Calibration data</a></li>
<li><a href="#results">Comparison with measurement</a></li><li><a href="#limits">Limits</a></li></ol></nav>

<h2 id="scope">1. Purpose and scope</h2>
<p>The model answers: for a given discharge request (bank voltages and trigger times, fill pressure, stabilization
waveforms, PID settings), what plasma current, loop voltage, density and duration can be expected, and how much do
they scatter from shot to shot. It is used to design and check requests before they are put to the operator; it does
not drive the machine.</p>
<p>Scope: hydrogen discharges with the primary connected, U_cd ≈ 250–550 V, U_Bt ≈ 750–1200 V, 8–15 mPa, I_p up to
≈ 15 kA and durations up to the core's flux limit (≈ 60 ms). It is calibrated on 205 cached Conductor-era shots
(#54649–#55176) and the request/outcome record of all 517 shots of that period.</p>

<h2 id="structure">2. Structure</h2>
<p>Two lumped circuits (toroidal field; current drive through a single saturating iron core) are coupled to a
volume-averaged plasma with energy and particle balances, a breakdown model, a crude equilibrium/position model and a
set of termination criteria. A stochastic layer turns the deterministic run into a distribution over shots.</p>
<figure>{DIAGRAM}<figcaption>Figure 1. Model structure. Arrows show the information flow within one time step: the core
flux sets U_loop, which drives the plasma loop and the avalanche; the plasma current, the primary, the chamber and the
auxiliary winding together magnetize the core.</figcaption></figure>
<p>State variables: bank voltages; primary, chamber, plasma and auxiliary currents; core flux φ; plasma thermal energy
W, electron density n_e, neutral density n₀, wall inventory Q; column shift (r, z); internal inductance l_i(t); the
FPGA's integrator state. Outputs include B_t, I_p, U_loop, T_e, n_e, q(a), P_Ω, P_rad and the end time and reason.</p>

<h2 id="assumptions">3. Assumptions</h2>
<ul>
<li><b>One core flux.</b> All windings (primary, auxiliary, chamber, plasma) link a single flux per turn φ; leakage of
the primary is a series inductance. Spatial structure of the core, hysteresis and eddy currents are neglected.</li>
<li><b>0D plasma.</b> One volume (V = 2π²R₀a²), central T_e with a fixed profile factor, T_i = {p.ti_ratio} T_e, a
nominal minor radius for the current channel; the shift of the column enters only q at the limiter and the end
criteria.</li>
<li><b>Hydrogen only</b>, one effective impurity (Z = {p.Z_imp:.0f}) with a single line-radiation peak at low T_e.</li>
<li><b>Empirical confinement.</b> τ_E is a fitted power law in n_e and q(a); there is no transport model.</li>
<li><b>The wall is a reservoir.</b> Its state (releasable gas, impurity level, effective confinement) is constant
within a Session and differs between Sessions; within a Session the shots scatter around it.</li>
<li><b>Equilibrium is quasi-static</b>, with the copper shell as a single first-order lag. There is no usable radial
position measurement in this period, so the position model is calibrated on end times only.</li>
<li><b>Runaway electrons</b> are implemented but switched off (see Limits).</li>
<li><b>What ran is what was requested</b>, except where a discharge comment records a hardware change (e.g.
amplifiers switched off), which the calibration applies.</li>
</ul>

<h2 id="circuits">4. Field and current-drive circuits</h2>
<h3>4.1 Toroidal field</h3>
<p>The TF bank (C_Bt = {m.C_bt * 1e3:.0f} mF) discharges into the coils as a series RLC fired at t_Bt; a crowbar diode
clamps the capacitor at zero voltage, after which the current decays with L/R = {m.L_bt / m.R_bt * 1e3:.1f} ms:</p>
{EQ1}
<p>Fit: {rep['tf_rms_T'] * 1e3:.1f} mT rms on 8 shots (peak ≈ 0.4–0.6 T at ≈ 31 ms after t_Bt).</p>
<h3>4.2 Current drive and the iron core</h3>
<p>The Ecd bank (C_cd = {m.C_cd * 1e3:.0f} mF) feeds an effective N₁ = {m.N1:.1f}-turn primary (R₁ = {m.R1:.2f} Ω,
leakage L_σ = {m.L_sigma * 1e3:.1f} mH) through a thyristor (no current reversal) and a crowbar (bank voltage ≥ 0).
All windings magnetize one core:</p>
{EQ2}
{EQ3}
<p>The saturation (φ_s = {m.phi_s:.3f} V·s, k = {m.phi_k:.1f}) is what limits long discharges: beyond ≈ 0.15 V·s the
magnetizing current needed per volt-second rises steeply, U_loop falls, and the discharge ends at ≈ 0.18 V·s
(Fig. 2). With a plasma, U_loop is only about a third of U_cd/N₁. The plasma inductance follows the internal
inductance, which relaxes from l_i0 = {p.li0:.1f} at breakdown to l_i∞ = {p.li} with τ_li = {p.tau_li * 1e3:.0f} ms
(a narrow early current channel):</p>{EQ_LP}<p> The chamber is a one-turn secondary
(R_ch = {m.R_ch * 1e3:.1f} mΩ).</p>
<figure>{img('core.png', 'core magnetization curve')}<figcaption>Figure 2. Fitted core magnetization: flux vs net
ampere-turns (left) and differential permeance (right). The dashed line is the median flux at which discharges
quench (§8).</figcaption></figure>

<h2 id="breakdown">5. Breakdown</h2>
<p>Once U_loop and B_t are present, ln n_e grows from a seed (10⁸ m⁻³) at the Townsend rate against end losses along
the field lines:</p>
{EQ4}
<p>The plasma phase starts at n_e = {sci(p.n_bd)} m⁻³ with T_e = {p.Te_bd:.0f} eV. Only the combination of
L_c = {p.L_c:.0f} m and v_d0 is constrained (by the measured start times, ±0.3 ms). After the plasma ends the same
avalanche is integrated again to check for a re-breakdown.</p>

<h2 id="plasma">6. Plasma: energy, particles, resistance</h2>
<h3>6.1 Energy balance</h3>
{EQ5}
{EQ6}
<p>The radiation peak sits at T_z = {p.Lz_Te:.0f} eV: it forms the burn-through barrier, so it decides whether a
discharge burns through or collapses, while at flat-top temperatures (150–250 eV) it is negligible. The resistance at
flat top is therefore set by the confinement, not by f_imp.</p>
<h3>6.2 Confinement</h3>
{EQ7}
<p>C_τ = {pm(p.C_tau, sig_p['C_tau'])} times neo-Alcator at the reference point (reference Session). The density
exponent ({pm(p.n_exp, sig_p['n_exp'])}) is weaker than neo-Alcator's 1 and the q dependence is weak
({pm(p.q_exp, sig_p['q_exp'])}). Both exponents became identifiable only once the model's density followed the
interferometer: with density taken from the fill pressure the same data had demanded τ_E ∝ q^2.1 and Session-level
correction factors spreading by a factor e^0.66 ≈ 1.9 (Fig. 5).</p>
<h3>6.3 Particle balance and the wall</h3>
{EQ8}
<p>At breakdown n₀ = f_fuel·n_fill (f_fuel = {p.fuel_fraction:.2f}: a fifth of the H atoms of the fill is ionized in
the plasma volume) and Q = Q₀, the Session's releasable wall inventory. Ions are lost on τ_p = {p.tau_p * 1e3:.1f} ms
and R = {p.recycling:.2f} of them return as neutrals; the rest is pumped by the wall. The wall releases its
inventory at a rate that grows as P_Ω^{p.k_wall_exp:.1f}, so the release sets in once the ohmic power has risen. S is
the electron-impact ionization rate of H (Voronov form). New particles must be heated, so a wall release cools the
plasma at fixed W. The measured pattern this reproduces (Fig. 4): ≈ 1.2·10¹⁸ m⁻³ shortly after breakdown, a dip at
4–10 ms, then a rise with I_p that is strong after a poor conditioning (to 5–12·10¹⁸ m⁻³) and weak after a bake
and glow discharge (≈ 1.3·10¹⁸ m⁻³), sometimes falling again as the reservoir empties.</p>

<h2 id="equilibrium">7. Equilibrium and position</h2>
<p>The vertical field needed to hold the column,</p>{EQ_BV}<p>is compared with what the iron core supplies and
what the radial-field coils add:</p>
{EQ9}
<p>As the core saturates (Λ/Λ₀ → 0) it loses most of its support of the column (κ = {p.kappa_iron}, keeping
κ_sat = {p.kappa_sat:.2f} of it), and the column drifts unless the radial coils (g_r = {p.g_radial_mT} mT/V) take over.
The vertical channel is analogous with a stray radial field b_stray(1 − Λ/Λ₀)B_v,req and coil gain g_z; both fitted to
the fast-camera vertical centroid and consistent with zero. The shift reduces the effective radius in q(a) and ends
the discharge when the column touches the limiter.</p>

<h2 id="termination">8. Termination</h2>
<p>A discharge ends at the first of:</p>
<ul>
<li><b>Flux quench:</b> the core flux passes a shot-specific threshold{EQ_Q}a hazard growing as e^(φ/w_q), φ_q = {p.phi_quench:.3f} V·s, w_q = {p.phi_quench_w * 1e3:.1f} mV·s. The measured repeats
end in a 0.1–0.2 ms quench at 0.17–0.18 V·s with several kA still flowing; this is the usual end of a long discharge.</li>
<li><b>q(a) &lt; {p.q_hard:.0f}</b> at the shifted radius; <b>column on the limiter</b> (shift &gt; {p.shift_limit} a).</li>
<li><b>Radiative collapse:</b> T_e &lt; {p.Te_dead} eV (failed burn-through or a dense, cold plasma).</li>
<li><b>Current decay</b> below {p.Ip_end:.0f} A (flux or voltage exhausted); a Greenwald density limit.</li>
<li><b>Random MHD disruption</b> at λ = {p.hazard_base:.1f} s⁻¹ (Monte Carlo only).</li>
</ul>

<h2 id="stochastic">9. Shot-to-shot and Session-to-Session variation</h2>
<p>Identical requests give very different discharges: fourteen repeats on 2026-11-26 lasted 4.5–58.8 ms. The model
treats this as two levels of variation.</p>
<ul>
<li><b>Within a Session</b> each copy draws f_imp ~ lognormal(σ = {p.f_imp_sigma:.2f}),
C_τ ~ lognormal(σ = {p.C_tau_sigma:.2f}), the reached bank voltage ±2 %, its quench flux φ* and the random-disruption
times. The f_imp spread decides which copies fail to burn through.</li>
<li><b>Between Sessions</b> the wall differs: its releasable inventory Q₀, a confinement factor on C_τ and an impurity
factor on f_imp. For a Session with data, the first comes from its interferometry, the second from its I_p and
U_loop, the third from its count of failed discharges. For a future Session they are drawn with spreads
{p.wall_inventory_sigma:.2f}, {p.C_tau_sigma_session:.2f} and {p.f_imp_sigma_session:.2f} (in ln).</li>
</ul>
<p>Nominal results (the deterministic run) use the reference Session {ref}, the Session of the repeat set, on which the
within-Session spreads are fitted. Fig. 8 shows the fitted Session values.</p>

<h2 id="control">10. Actuators and control</h2>
<p>Position stabilization: radial and vertical waveforms (V) multiply coil gains into B_v and B_r. Current
stabilization: an open-loop waveform or the FPGA PID (bitstream behaviour incl. 14-bit error wrap, output integrator,
feed-forward, 130 ms window) drives the AE Techron amplifier ({m.amp_gain_A_per_V:.0f} A/V, current source) into an
auxiliary winding whose effective coupling to the core is N_aux = {m.N_aux:.1f} turns (a positive current lowers
U_loop). The PID sees I_p plus the chamber current. The FPGA model matches the 1.3.0 RTL within 0.5 % of full scale;
its numerical details are outside this report.</p>

<h2 id="quantities">11. Quantities</h2>
<p>Kinds: <i>nominal</i> (design value), <i>measured</i>, <i>derived</i>, <i>fitted</i> (with 1σ from (JᵀJ)⁻¹s² where
a least-squares fit gives one) and <i>assumed</i> (not pinned down by the data). Plasma values are those of the
reference Session {ref}.</p>
<h3>Machine and circuits</h3><div class="wrap">{ptable(MACHINE_ROWS)}</div>
<h3>Plasma</h3><div class="wrap">{ptable(PLASMA_ROWS)}</div>
<h3>Measured inputs</h3>
<p>Per shot: the request (U_Bt, U_cd, trigger times, pressure, waveforms, PID settings) and readbacks (reached bank
voltages); B_t, I_p, U_loop, chamber current; plasma start and end (plasma detection); line-averaged density
(microwave interferometer, 142 shots); the fast-camera vertical centroid (40 shots); the AE Techron current and DAC
output (PID shots 54969–54984); Session number, time and the operator's comment.</p>

<h2 id="calibration">12. Calibration data</h2>
<div class="wrap"><table><thead><tr><th>part</th><th>fitted to</th></tr></thead><tbody>
<tr><td>TF circuit</td><td>B_t of 8 shots</td></tr>
<tr><td>primary, core, chamber, aux coupling</td><td>U_loop of 20 shots, with the measured I_p and AE Techron current imposed</td></tr>
<tr><td>particle balance, wall inventory per Session</td><td>n_e,lav of 154 shots (18 Sessions)</td></tr>
<tr><td>confinement, impurity level, l_i(t), avalanche</td><td>I_p, U_loop and start time of 47 shots (18 Sessions), one confinement factor per Session</td></tr>
<tr><td>spreads of C_τ (within/between)</td><td>one confinement factor per shot, 154 shots</td></tr>
<tr><td>position constants, line radiation, f_imp spread, disruption rate, quench flux, Session impurity factors</td>
<td>jointly: end times of 11 unstabilized shots and #55094, #54785, #55039; durations, failures, I_p(t) band and end
times of the 14 repeats #55105–#55118 (Monte Carlo with common random numbers); failure counts of 262 shots in 13
Sessions</td></tr>
<tr><td>vertical constants</td><td>fast-camera z of 40 shots</td></tr>
</tbody></table></div>

<h2 id="results">13. Comparison with measurement</h2>
<h3>13.1 Example discharges</h3>
<figure>{img('examples.png', 'example discharges')}<figcaption>Figure 3. Measured (black) and modelled (blue) plasma
current, loop voltage and line-averaged density of four discharges with different requests and wall states, each with
its Session's wall. Dotted lines: measured and modelled ends. Modelled ends:
{', '.join(f"#{n} {ex[n]['model_end_ms']} ms ({html.escape(ex[n]['end_reason'])})" for n in ex)}; measured
{', '.join(f"#{n} {ex[n]['meas_end_ms']} ms" for n in ex)}.</figcaption></figure>
<h3>13.2 Density</h3>
<figure>{img('density.png', 'density comparison')}<figcaption>Figure 4. Line-averaged density from the interferometer
and the model's n_e for two Sessions before and two after the late-November bake. Misfit over 154 shots: 0.81 in
units of (0.3·10¹⁸ m⁻³ + 20 %), against 1.11 when the density is set by the fill.</figcaption></figure>
<h3>13.3 Confinement</h3>
<figure>{img('confinement.png', 'confinement factors')}<figcaption>Figure 5. Confinement factor each shot needs
(fitted alone on its I_p and U_loop) against its measured flat-top density. Left: with the density from the fill and
τ_E ∝ n q^2.07 the factors trend with density and split by conditioning. Right: the current model; sd
{nums['confinement']['sd_now']:.2f} (was {nums['confinement']['sd_legacy']:.2f}), split
{wall['sd_between_sessions']:.2f} between Sessions and {wall['sd_within_session']:.2f} within.</figcaption></figure>
<h3>13.4 The repeat set</h3>
<figure>{img('repeats.png', 'repeat set')}<figcaption>Figure 6. The 14 identical requests #55105–#55118 against 240
Monte Carlo copies of the same request: I_p band (left) and duration distribution (right). Median duration: model
{nums['repeats']['model_median_ms']:.1f} ms, measured {nums['repeats']['meas_median_ms']:.1f} ms; failures (&lt; 10 ms):
model {nums['repeats']['model_fail10']:.0%}, measured {nums['repeats']['meas_fail10']:.0%}.</figcaption></figure>
<h3>13.5 Held-out discharges</h3>
<p>Every cached shot is simulated from its own request with its Session's wall state; {H['n']} shots were used by no
calibration step. Probe-head shots (a probe inside the limiter, which the model does not have) are excluded.</p>
<div class="wrap"><table><thead><tr><th></th><th>held out, Session known</th><th>held out, Session unknown</th>
<th>calibration shots</th></tr></thead><tbody>
<tr><td>shots</td><td>{H['n']}</td><td>{HU['n']}</td><td>{val['calibration']['n']}</td></tr>
<tr><td>I_p misfit, median rms</td><td>{H['ip_rms_kA_median']:.2f} kA</td><td>{HU['ip_rms_kA_median']:.2f} kA</td><td>{val['calibration']['ip_rms_kA_median']:.2f} kA</td></tr>
<tr><td>I_p bias, median</td><td>{H['ip_bias_kA_median']:+.2f} kA</td><td>{HU['ip_bias_kA_median']:+.2f} kA</td><td>{val['calibration']['ip_bias_kA_median']:+.2f} kA</td></tr>
<tr><td>U_loop misfit, median rms</td><td>{H['u_rms_V_median']:.2f} V</td><td>{HU['u_rms_V_median']:.2f} V</td><td>{val['calibration']['u_rms_V_median']:.2f} V</td></tr>
<tr><td>start time, model − measured</td><td>{H['dt_start_ms_median']:+.2f} ms</td><td>{HU['dt_start_ms_median']:+.2f} ms</td><td>{val['calibration']['dt_start_ms_median']:+.2f} ms</td></tr>
<tr><td>end time, model − measured (median)</td><td>{H['dt_end_ms_median']:+.1f} ms</td><td>{HU['dt_end_ms_median']:+.1f} ms</td><td>{val['calibration']['dt_end_ms_median']:+.1f} ms</td></tr>
<tr><td>PIT mean (0.5 = calibrated spread)</td><td>{H['pit_mean']:.2f}</td><td>{HU['pit_mean']:.2f}</td><td>{val['calibration']['pit_mean']:.2f}</td></tr>
<tr><td>failures &lt; 5 ms: measured / model</td><td>{H['fail_measured']:.0%} / {H['fail_model']:.0%}</td>
<td>{HU['fail_measured']:.0%} / {HU['fail_model']:.0%}</td>
<td>{val['calibration']['fail_measured']:.0%} / {val['calibration']['fail_model']:.0%}</td></tr>
</tbody></table></div>
<p>"Session known" uses the Session's fitted wall state; other shots of the same Session entered those fits, so this
column is held out at shot level, not at Session level. "Session unknown" uses the median wall and draws the
between-Session spread, as for a future Session. The calibration group is dominated by the long discharges of the
repeat set and the PID test shots, whose late phase carries most of their misfit. The model fails too often on the
cached shots (mostly stabilized discharges) while matching the failure rates of whole Sessions (Fig. 8a): within a
Session, failures fall more on some requests than on others, which the model does not resolve.</p>
<figure>{img('validation.png', 'validation')}<figcaption>Figure 7. Held-out and calibration shots: peak current
(left) and duration (middle), model against measurement; right, where each held-out shot's measured end falls among
its 24 Monte Carlo copies (uniform if the modelled scatter is right; the dashed line is the uniform expectation).
</figcaption></figure>
<h3>13.6 Failures and Session wall state</h3>
<figure>{img('failures.png', 'failures')}<figcaption>Figure 8a. Left: fraction of failed discharges (no plasma or
&lt; 10 ms) by Session, measured and modelled with the Session's impurity factor. Right: failures (&lt; 5 ms) by reached
U_cd over 497 Conductor-era shots: below 300 V the measured failures are breakdown failures that the model does not
reproduce.</figcaption></figure>
<figure>{img('sessions.png', 'session wall state')}<figcaption>Figure 8b. Wall state by Session: releasable wall
inventory (from interferometry), confinement factor (from I_p, U_loop) and impurity factor (from failure counts),
relative to the reference Session {ref}.</figcaption></figure>

<h2 id="limits">14. Limits</h2>
<ul>
<li><b>A new Session's wall is not known in advance.</b> Without the Session's own data the model's I_p for the cached
long-pulse discharges (300–340 V) is off by {LP_UNK:+.1f} kA (median), because the median wall is that of the
poorly conditioned early-November Sessions; the first discharges of a Session (their I_p, U_loop and density) pin
its wall down.</li>
<li><b>f_imp is set by two data sets that disagree.</b> I_p/U_loop constrain it only through Z_eff, the failure
counts through burn-through radiation; refitting the confinement constants with the Session impurity factors applied
drives f_imp from 0.15 to 0.04 and the modelled failures to a few per cent, so the confinement constants are those
fitted without Session impurity factors.</li>
<li><b>Breakdown failures</b> at low U_cd (&lt; 300 V) and low pressure (&lt; 9 mPa) are far more frequent than modelled
(74 % and 53 % measured); the avalanche model with one connection length does not capture the breakdown threshold.</li>
<li><b>End times</b> are still late on held-out shots (median {H['dt_end_ms_median']:+.1f} ms); the quench flux is a single
distribution fitted on one Session.</li>
<li><b>Position</b> rests on end times only; no radial position measurement of the Conductor period is usable (the
fast camera's radial centroid does not follow the magnetic position).</li>
<li><b>Runaway electrons</b> are implemented (Dreicer and avalanche generation, a beam that survives the thermal
quench) but off: constrained only by post-quench tails, the beam starves burn-through in this 0D model.</li>
<li><b>The early density dip</b> and the onset of wall release are reproduced only roughly; impurities have one
species and one radiation peak.</li>
<li><b>Assumed constants:</b> the AE Techron's compliance and current limit, T_i/T_e, the profile factor, the shell
time and the radiation shape.</li>
</ul>
<p class="note">Generated by <code>docs/build_model_report.py</code> from <code>gm/fitted.json</code> (updated
{html.escape(data.get('updated', ''))}) and <code>results/validation.json</code>.</p>
</main></body></html>""")

OUT.write_text(typeset_inline("".join(h)))
print("wrote", OUT, f"{OUT.stat().st_size / 1e6:.2f} MB")
