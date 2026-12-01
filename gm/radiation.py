"""Non-coronal line radiation of carbon and oxygen: Lz(Te, n_e tau) and <Z> (round 5).

Values: docs/research/atomic-radiation-data.md, Table 2 (steady-state residence-time model, ADAS '96 PLT+PRB,
n_e = 1e18 m^-3, computed with the note's ADF11 code) for 3-200 eV and n_e tau = 1e14, 1e15, 1e16 m^-3 s; the
coronal Table 1 below 3 eV, where the columns agree. They agree with Carolan & Piotrowicz 1983 (ensemble ages) within
about 30 % above 10 eV (docs/research/verified-coupling-radiation.md sec. 5.2, read from page images).

GOLEM is non-coronal throughout (n_e tau ~ 1e13-1e16): above the coronal peak Lz stays at 0.2-1.6e-31 W m^3 up to
200 eV instead of falling 100-fold, so impurities still radiate in a 30-100 eV core. <Z> stays 1-4 (not 6).

Interpolation: linear in log10 Lz over log10 Te and log10(n_e tau). n_e tau is clipped to [1e14, 1e16] (the table's
range; above 1e16 this overestimates Lz above ~30 eV), Te to [1, 200] eV. <Z> of oxygen is not tabulated: carbon's
is used for both (an underestimate for O, assumed).
"""
import numpy as np

TE = np.array([1.0, 2.0, 3.0, 5.0, 10.0, 15.0, 20.0, 30.0, 50.0, 100.0, 200.0])
NT_LOG = np.array([14.0, 15.0, 16.0])
#                   n_e tau = 1e14   1e15     1e16
LZ_C = np.array([[3.7e-35, 3.7e-35, 3.7e-35],          # 1 eV  (coronal, Table 1)
                 [1.6e-33, 1.6e-33, 1.6e-33],          # 2 eV  (coronal)
                 [8.5e-33, 7.7e-33, 7.0e-33],          # 3
                 [2.7e-32, 2.6e-32, 2.6e-32],          # 5
                 [7.5e-32, 7.2e-32, 7.1e-32],          # 10
                 [1.1e-31, 9.9e-32, 7.6e-32],          # 15
                 [1.3e-31, 1.1e-31, 5.8e-32],          # 20
                 [1.5e-31, 1.1e-31, 3.3e-32],          # 30
                 [1.6e-31, 9.0e-32, 1.8e-32],          # 50
                 [1.6e-31, 6.7e-32, 1.2e-32],          # 100
                 [1.4e-31, 5.4e-32, 1.2e-32]])         # 200
LZ_O = np.array([[7.8e-37, 7.8e-37, 7.8e-37],
                 [6.3e-35, 6.3e-35, 6.3e-35],
                 [1.3e-33, 1.2e-33, 7.8e-34],
                 [6.8e-33, 5.3e-33, 4.6e-33],
                 [2.9e-32, 2.7e-32, 2.9e-32],
                 [4.8e-32, 4.7e-32, 4.8e-32],
                 [6.1e-32, 6.2e-32, 6.3e-32],
                 [7.7e-32, 8.3e-32, 7.7e-32],
                 [9.4e-32, 1.0e-31, 6.6e-32],
                 [1.1e-31, 1.1e-31, 3.6e-32],
                 [1.1e-31, 9.2e-32, 2.4e-32]])
Z_C = np.array([[0.5, 0.5, 0.5],
                [1.1, 1.1, 1.1],
                [0.1, 0.6, 1.0],
                [0.4, 1.0, 1.7],
                [0.8, 1.7, 2.4],
                [1.1, 2.1, 3.0],
                [1.2, 2.3, 3.3],
                [1.5, 2.7, 3.6],
                [1.7, 3.0, 3.8],
                [1.9, 3.3, 3.9],
                [2.0, 3.4, 4.3]])
Z_C[:2] = np.minimum(Z_C[:2], Z_C[2])               # below 3 eV: no higher than at 3 eV (coronal 0.5-1.1 is for long ages)
_LTE = np.log10(TE)
_LC, _LO = np.log10(LZ_C), np.log10(LZ_O)


def _weights(ne_tau):
    x = np.clip(np.log10(max(ne_tau, 1.0)), NT_LOG[0], NT_LOG[-1])
    k = min(int(x - NT_LOG[0]), len(NT_LOG) - 2)
    w = x - NT_LOG[k]
    return k, w


def lz_mix(Te, ne_tau, share_O):
    """Lz [W m^3] of a C/O mix (share_O of the impurity atoms are O) and <Z>, at Te [eV] (scalar or array)."""
    k, w = _weights(ne_tau)
    lt = np.log10(np.clip(Te, TE[0], TE[-1]))
    lc = (1 - w) * np.interp(lt, _LTE, _LC[:, k]) + w * np.interp(lt, _LTE, _LC[:, k + 1])
    lo = (1 - w) * np.interp(lt, _LTE, _LO[:, k]) + w * np.interp(lt, _LTE, _LO[:, k + 1])
    z = (1 - w) * np.interp(lt, _LTE, Z_C[:, k]) + w * np.interp(lt, _LTE, Z_C[:, k + 1])
    lz = (1 - share_O) * 10.0 ** lc + share_O * 10.0 ** lo
    return lz, np.maximum(z, 0.1)
