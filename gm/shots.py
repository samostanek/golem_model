"""Cached reference shots (written by fetch_shots.py)."""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass
class Shot:
    number: int
    meta: dict
    signals: dict           # name -> (t [s], value [SI: V, A, T])

    @property
    def params(self):
        return self.meta.get("parameters") or {}

    @property
    def U_bt(self):
        return self.meta["U_Bt_final"]

    @property
    def U_cd(self):
        return self.meta["U_CD_final"]

    @property
    def t_bt(self):
        return self.params["infrastructure.triggering"]["bt_delay_us"] * 1e-6

    @property
    def t_cd(self):
        return self.params["infrastructure.triggering"]["ecd_delay_us"] * 1e-6

    @property
    def pressure_mpa(self):
        return (self.params.get("infrastructure.working_gas") or {}).get("pressure_mpa") or 0.0

    @property
    def duration_ms(self):
        d = self.meta.get("t_plasma_duration")
        return d if d and d > 0 else 0.0

    @property
    def t_end(self):
        e = self.meta.get("t_plasma_end")
        return e * 1e-3 if e and e > 0 else None

    @property
    def t_start(self):
        e = self.meta.get("t_plasma_start")
        return e * 1e-3 if e and e > 0 else None

    def waveform(self, module, key):
        mod = self.params.get(module) or {}
        if mod.get("main_switch", "on") != "on":
            return None
        return mod.get(key)

    def signal(self, name):
        return self.signals.get(name)


SCALE = {"U_loop": 1.0, "Ip": 1e3, "Bt": 1.0, "Ich": 1e3}


def load(number):
    meta = json.loads((DATA / f"{number}.json").read_text())
    raw = np.load(DATA / f"{number}.npz")
    signals = {k: (raw[k][:, 0].astype(float) * 1e-3, raw[k][:, 1].astype(float) * SCALE[k]) for k in raw.files}
    return Shot(number, meta, signals)
