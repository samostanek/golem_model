"""Checks of the web API (api/) and the command-line additions it relies on.  python test_api.py"""
from dataclasses import replace

from fastapi.testclient import TestClient

from api import core
from api.main import app
from calibrate import scenario_of
from gm.commandline import parse, parse_verbose, to_line
from gm.params import default_params
from gm.shots import load
from gm.simulate import run

client = TestClient(app)

# The Conductor (legacy Dirigent) CLI line of the flat-top series T3
T3 = ("./Dirigent.sh --discharge --infrastructure.bt_ecd \"U_Bt=775,t_Bt=1000,U_cd=320,t_cd=1200,O_Bt='CW',O_cd='CW'\" "
      "--infrastructure.workinggas \"S_mode='p_wg',S_gas='H',p_H=12,U_v=0\" "
      "--infrastructure.positionstabilization \"main_switch='on',radial_switch='on',radial_waveform='1000,0;4000,0;9000,1;"
      "14000,4;19000,5;24000,9;29000,14;34000,16;39000,16;44000,12;49000,0;55875,0',vertical_switch='on',vertical_waveform="
      "'1000,0;4000,0;9000,0;14000,0;19000,0;24000,1;29000,4;34000,6;39000,6;44000,4;49000,0;55875,0'\" "
      "--infrastructure.currentstabilization \"main_switch='off',FPGA_waveform='0,0;1.2,64;2,332;3,506;3.6,534;5.1,856;"
      "12.8,2628;22,4986;27,5011;32,5025;39,2654;46,745;48,0;56,0',waveform_FF='0,0;3.6,0;4.6,-3000;6,0;8,0;11,-7197;"
      "14,-7200;17,-7187;21,-5127;25,87;29,3383;33,4726;37,7199;41,7200;46,7200;56,0',PID_Kp=0,PID_Ki=0,PID_Kd=0,"
      "FPGA_bitstream_version='1.3.0'\" --comment \"Flat-top series T3\"")
REF = {"kind": "fitted", "session": 4812}


def test_t3_line_reads_comment_and_notes_the_pid():
    sc, notes = parse_verbose(T3)
    assert sc.name == "Flat-top series T3"
    assert sc.pid is not None and sc.pid.window_s == 0.130 and sc.pid.k1_fixed
    assert sc.radial_waveform and sc.vertical_waveform and not sc.cs_waveform
    assert any("bitstream 1.3.0" in n and "main_switch off" in n for n in notes), notes


def test_parse_errors_name_the_group_and_key():
    for bad, words in (('--infrastructure.bt_ecd "U_cd=abc"', ("bt_ecd", "U_cd")),
                       ('--infrastructure.bt_ecd "U_cd=300', ("closing quotation",)),
                       ('--infrastructure.currentstabilization "FPGA_waveform=\'0,0;5\'"', ("FPGA_waveform",))):
        try:
            parse_verbose(bad)
        except ValueError as e:
            assert all(w in str(e) for w in words), str(e)
        else:
            raise AssertionError(f"no error for {bad}")


def test_to_line_round_trips():
    sc = parse(T3)
    assert parse(to_line(sc)) == sc
    s = replace(scenario_of(load(55105)), record_ms=100.0, bank_reach=0.96, name="")
    assert parse(to_line(s)) == s


def test_reference_session_params_equal_default_params():
    P, R = core.session_params(4812), default_params("reference")
    assert abs(P.plasma.wall_inventory - R.plasma.wall_inventory) < 1e-9
    assert abs(P.plasma.C_tau - R.plasma.C_tau) < 1e-12


def test_health_and_sessions():
    assert client.get("/api/health").json()["ok"]
    s = client.get("/api/sessions").json()
    rows = {r["session"]: r for r in s["sessions"]}
    assert s["reference"] == 4812 and rows[4812]["reference"] and rows[4812]["cached_shots"] > 0
    shots = client.get("/api/sessions/4812/shots").json()["shots"]
    assert any(r["shot"] == 55105 for r in shots)
    names = {p["name"] for p in client.get("/api/params").json()["params"]}
    assert {"amp_gain_A_per_V", "C_tau", "wall_inventory"} <= names


def test_simulate_matches_the_core():
    r = client.post("/api/simulate", json={"command": T3, "session": REF})
    assert r.status_code == 200, r.text
    j = r.json()
    ref = run(parse(T3), core.session_params(4812))
    assert j["summary"]["duration_ms"] == ref.summary["duration_ms"]
    assert j["end_reason"] == ref.end_reason
    assert len(j["t_ms"]) == len(j["traces"]["Ip"]) == len(j["traces"]["Bt"])
    assert j["scenario"]["name"] == "Flat-top series T3"


def test_overrides_and_record_length():
    j = client.post("/api/simulate", json={"command": T3, "session": {**REF, "record_ms": 60,
                                                                     "overrides": {"amp_gain_A_per_V": "-10"}}}).json()
    assert max(j["t_ms"]) < 60
    ref = run(replace(parse(T3), record_ms=60), core.session_params(4812).updated(amp_gain_A_per_V=-10.0))
    assert j["summary"]["duration_ms"] == ref.summary["duration_ms"]


def test_bad_requests_are_422():
    assert client.post("/api/simulate", json={"command": '--infrastructure.bt_ecd "U_Bt=x"'}).status_code == 422
    r = client.post("/api/simulate", json={"command": T3, "session": {"overrides": {"nope": 1}}})
    assert r.status_code == 422 and "nope" in r.json()["detail"]
    assert client.post("/api/simulate", json={"command": T3, "session": {"session": 1}}).status_code == 422
    assert client.get("/api/shots/1").status_code == 422


def test_montecarlo_band():
    j = client.post("/api/montecarlo", json={"command": T3, "n": 5, "session": {"kind": "new"}}).json()
    assert j["stats"]["n"] == 5 and len(j["copies"]) == 5 and not j["session_known"]
    b = j["band"]["Ip"]
    assert len(b["p10"]) == len(b["p90"]) == len(j["t_ms"])
    assert all(lo is None or hi is None or lo <= hi + 1e-9 for lo, hi in zip(b["p10"], b["p90"]))


def test_measured_and_replay():
    m = client.get("/api/shots/55105").json()
    assert m["session"] == 4812 and len(m["signals"]["Ip"]["v"]) > 100
    j = client.post("/api/shots/55105/replay", json={}).json()
    assert j["session"] == 4812 and j["session_fitted"] and j["measured"]["signals"]["Ip"]
    assert parse(j["line"]).U_cd == 320.0          # the request, not the readback
    assert abs(j["duration_ms"] - m["meta"]["duration_ms"]) < 15


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
