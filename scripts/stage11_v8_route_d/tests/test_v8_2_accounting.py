"""Deterministic corridor, event, ledger and paired replay tests."""
import gzip
import importlib.util
import json
import math
import random
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import v8_2_catchment_observer_and_runner as v8


@pytest.fixture
def network(tmp_path):
    net = ET.Element("net")
    for edge, lengths in {
        "core": [75, 52], "side": [60], "r": [44, 15], "s": [150], "out": [30],
        "u": [400], "u2": [350], "u3": [340], "short": [80], "elsewhere": [80],
        ":J_0": [4], ":J_1": [10], ":J_2": [5], ":J_3": [6], ":other_0": [4],
    }.items():
        e = ET.SubElement(net, "edge", id=edge, to="J" if edge in ("core", "side") else "other")
        for i, length in enumerate(lengths):
            ET.SubElement(e, "lane", id=f"{edge}_{i}", index=str(i), length=str(length), speed="10")
    for a, b, tl, idx, via, i, j in [
        ("core", "r", "T", 0, ":J_0_0", 0, 0), ("core", "r", "T", 1, None, 1, 1),
        ("side", "s", "T", 2, ":J_1_0", 0, 0), (":J_0", "r", "", 0, ":J_2_0", 0, 0),
        ("u", "core", "up", 0, None, 0, 0), ("u2", "u", "", 0, None, 0, 0),
        ("u3", "u2", "", 0, None, 0, 0), ("short", "side", "", 0, None, 0, 0),
        ("r", "out", "next", 0, None, 0, 0), ("s", "elsewhere", "", 0, None, 0, 0),
    ]:
        attrs = {"from": a, "to": b, "fromLane": str(i), "toLane": str(j)}
        if tl:
            attrs.update(tl=tl, linkIndex=str(idx))
        if via:
            attrs["via"] = via
        ET.SubElement(net, "connection", **attrs)
    tl = ET.SubElement(net, "tlLogic", id="T", type="actuated", programID="0")
    ET.SubElement(tl, "param", key="max-gap", value="2.7")
    for state in ("GGr", "rrG"):
        ET.SubElement(tl, "phase", duration="10", minDur="5", maxDur="15", state=state)
    path = tmp_path / "corridor.net.xml"
    ET.ElementTree(net).write(path)
    return path


@pytest.fixture
def mask(network):
    return v8.build_frozen_catchment(network, {"core"})


def test_directed_masks_and_capacities(network, mask):
    assert mask["core_edges"] == {"core"}
    assert mask["core_lanes"] == {"core_0", "core_1"}
    assert mask["controlled_tls_ids"] == {"T"}
    assert mask["cross_street_edges"] == {"side"}
    assert mask["cross_street_lanes"] == {"side_0"}
    assert mask["internal_edges"] == {":J_0", ":J_1", ":J_2", ":J_3"}
    assert mask["core_internal_edges"] == {":J_0", ":J_2"}
    assert mask["downstream_receiving_edges"] == {"r", "s"}
    assert mask["reservoir_exit_lanes"] == {"out_0"}
    assert mask["lane_successors"]["core_0"] == (":J_0_0",)
    assert mask["lane_successors"][":J_0_0"] == (":J_2_0",)
    assert mask["lane_successors"][":J_2_0"] == ("r_0",)
    assert mask["truncated_boundary_2c"]
    for k, up in enumerate(({"u", "short"}, {"u", "u2", "short"}, {"u", "u2", "u3", "short"}), 1):
        assert mask[f"upstream_edges_{k}c"] == up
        assert mask[f"upstream_lanes_{k}c"] == {e + "_0" for e in up}
        assert mask[f"catchment_{k}c_edges"] == up | mask["internal_edges"] | {"core", "side", "r", "s"}
    assert mask["lane_storage_slots"][":J_0_0"] == 1
    for i, caps in enumerate(((10, 5), (6, 2))):
        turn = mask["movement_map"][f"core_{i}", "T", i]
        assert (turn["upstream_cap_veh"], turn["receiving_cap_veh"]) == caps
        assert turn["to_lane"] == f"r_{i}"
    assert mask["tls_programs"]["T"]["0"]["params"]["max-gap"] == "2.7"
    tree = ET.parse(network)
    tree.getroot()[:] = list(reversed(tree.getroot()))
    tree.write(network)
    assert mask["catchment_sha256"] == v8.build_frozen_catchment(network, {"core"})["catchment_sha256"]
    assert mask["catchment_sha256"] != v8.build_frozen_catchment(network, {"side"})["catchment_sha256"]
    for bad in ("core", {"ALL_SIGNALIZED"}, set()):
        with pytest.raises(ValueError):
            v8.build_frozen_catchment(network, bad)


def test_duplicate_internal_lane_indices_resolve_by_position(network):
    tree = ET.parse(network)
    edge = tree.find("edge[@id=':J_0']")
    ET.SubElement(edge, "lane", id=":J_0_1", index="0", length="4", speed="10")
    ET.SubElement(tree.getroot(), "connection", {"from": ":J_0", "to": "r", "fromLane": "1", "toLane": "1"})
    tree.write(network)
    successors = v8.build_frozen_catchment(network, {"core"})["lane_successors"]
    assert successors[":J_0_0"] == (":J_2_0",)
    assert successors[":J_0_1"] == ("r_1",)


def test_all_signalized_includes_external_approaches_only(network):
    net = v8.build_frozen_catchment(network, "ALL_SIGNALIZED")
    assert net["core_edges"] == {"core", "side", "u", "r"}
    assert net["controlled_tls_ids"] == {"T", "up", "next"}
    explicit = v8.build_frozen_catchment(network, net["core_edges"])
    assert net["catchment_sha256"] == explicit["catchment_sha256"]


def test_first_signal_beyond_distance_and_mismatched_arm(network, mask):
    tree = ET.parse(network)
    for a in ("u", "u2"):
        row = tree.find(f"connection[@from='{a}']")
        row.set("tl", "up" if a == "u2" else "")
    tree.write(network)
    assert "u2" in v8.build_frozen_catchment(network, {"core"})["upstream_edges_1c"]
    with pytest.raises(AssertionError, match="masks differ"):
        v8.run_v8_simulation(dict(strategy="test", net_xml=network, controlled_edges=["side"],
                                  baseline_catchment_sha256=mask["catchment_sha256"],
                                  scoring_start_s=0, scoring_end_s=60))


def test_upstream_lane_connectivity_changes_frozen_identity(network):
    tree = ET.parse(network)
    ET.SubElement(tree.find("edge[@id='u']"), "lane", id="u_1", index="1", length="400", speed="10")
    turn = ET.SubElement(tree.getroot(), "connection", {"from": "u", "fromLane": "1", "to": "elsewhere",
                                                        "toLane": "0", "via": ":other_0_0"})
    tree.write(network)
    before = v8.build_frozen_catchment(network, {"core"})
    assert before["split_edges"] == {"u"}
    assert "u_0" in before["catchment_ring_lanes"]
    assert {"u_1", ":other_0_0"} <= before["outside_lanes"]
    turn.set("to", "core")
    tree.write(network)
    after = v8.build_frozen_catchment(network, {"core"})
    for k in (1, 2, 3):
        for key in (f"upstream_lanes_{k}c", f"catchment_{k}c_lanes"):
            assert after[key] - before[key] == {"u_1", ":other_0_0"}
    assert "u" not in after["split_edges"]
    assert before["catchment_sha256"] != after["catchment_sha256"]
    turn.set("toLane", "1")
    tree.write(network)
    rewired = v8.build_frozen_catchment(network, {"core"})
    assert rewired["catchment_3c_lanes"] == after["catchment_3c_lanes"]
    assert rewired["catchment_sha256"] != after["catchment_sha256"]


def test_reservoir_exit_after_short_unsignalized_links(network):
    tree = ET.parse(network)
    downstream = tree.find("connection[@from='r']")
    downstream.set("from", "mid")
    downstream.set("via", ":other_0_0")
    mid = ET.SubElement(tree.getroot(), "edge", id="mid")
    for i in ("0", "1"):
        ET.SubElement(mid, "lane", id=f"mid_{i}", index=i, length="20", speed="10")
    ET.SubElement(tree.getroot(), "connection", {"from": "r", "to": "mid", "fromLane": "0", "toLane": "0"})
    tree.write(network)
    net = v8.build_frozen_catchment(network, {"core"})
    assert net["downstream_receiving_lanes"] == {"r_0", "r_1", "s_0", "mid_0", ":other_0_0"}
    assert net["reservoir_exit_lanes"] == {"out_0"}
    assert net["reservoir_exit_lanes"].isdisjoint(net["downstream_receiving_lanes"])


def assert_schema(result):
    assert "pm25_g" not in json.dumps(result)
    assert "pm10_g" in json.dumps(result)


def test_signed_accounting_and_exact_conservation(mask, tmp_path):
    live = v8.SpatialAccountant(mask)
    xml = ET.Element("meandata")
    interval = ET.SubElement(xml, "interval")
    for edge, rate in [("core", 12.), (":J_2", -4.5), (":J_1", -4.5), ("u2", 12.),
                       ("u3", -4.5), ("elsewhere", -4.5)]:
        live.add(edge + "_0", 1200., 5., 3., 2., rate, dt=.5)
        ET.SubElement(interval, "edge", id=edge, CO2_abs="600", NOx_abs="2.5", PMx_abs="1.5",
                      CO_abs="1", electricity_abs=str(rate * .5))
    path = tmp_path / "edge.xml"
    ET.ElementTree(xml).write(path)
    a, b = live.totals(), v8.read_edge_emissions(path, mask)
    for totals in (a, b):
        assert_schema(totals)
        for field in v8.FIELDS:
            assert totals["core"][field] + totals["catchment_ring"][field] == totals["catchment_total"][field]
            assert totals["catchment_total"][field] + totals["outside"][field] == totals["system_total"][field]
        assert totals["core"] == pytest.approx(dict(co2_kg=.0012, nox_g=.005, pm10_g=.003, co_g=.002,
                                                     net_elec_kwh=.00375, gross_elec_kwh=.006, regen_elec_kwh=.00225))
        assert totals["outside"]["net_elec_kwh"] == pytest.approx(-.0045)
        assert totals["catchment_1c"]["pm10_g"] == pytest.approx(.0045)
        assert totals["catchment_3c"]["pm10_g"] == pytest.approx(.0075)
    errors = v8.reconcile(a, b)
    assert errors["co2_rel_error"] < 1e-6 and errors["net_elec_rel_error"] < 1e-6
    b["system_total"]["net_elec_kwh"] = -.003
    assert v8.reconcile(a, b)["net_elec_rel_error"] == pytest.approx(2.)


def test_mfd_anomalies_and_partial_bin():
    mfd = v8.MFD(10.)
    for _ in range(60):
        mfd.step([10., 0., -1073741824., math.nan], 0, 1)
    assert mfd.mfd_anomalies_count == 120
    assert mfd.rows[0]["P_veh_km_h"] == 36.
    assert mfd.rows[0]["N_running"] == 2.
    mfd.step([5.], 1, 0)
    mfd.flush()
    assert mfd.rows[1]["P_veh_km_h"] == 18.
    assert all(0 <= x < math.inf for row in mfd.rows for x in row.values())


def test_pending_vehicle_time_uses_exact_bin_means_including_partial_bin():
    mfd = v8.MFD(0.)
    waiting = [4] * 15 + [0] * 45 + [3, 1]
    for w in waiting:
        mfd.step([], 0, w)
    mfd.flush()
    assert [r["W_uninserted"] for r in mfd.rows] == [1., 2.]
    assert sum(r["W_uninserted"] * (r["t_s"] - r["begin_s"]) for r in mfd.rows) == sum(waiting) * .5


class Lights:
    state, phase, switch = "GGr", 0, 10.

    def getRedYellowGreenState(self, tid):
        return self.state

    def setRedYellowGreenState(self, tid, state):
        self.state = state

    def getProgram(self, tid):
        return "0"

    def getPhase(self, tid):
        return self.phase

    def getSpentDuration(self, tid):
        return .5

    def getNextSwitch(self, tid):
        return self.switch

    def setPhaseDuration(self, tid, duration):
        self.extension = (tid, duration)


@pytest.mark.parametrize("native", [False, True])
def test_exact_crossings_and_phase_detector(native, mask):
    tls = Lights()
    loops = SimpleNamespace(getIDList=lambda: ["d", "remote"] if native else [],
                            getPosition=lambda d: 52.,
                            getLaneID=lambda d: "core_0" if d == "d" else "elsewhere_0",
                            getTimeSinceDetection=lambda d: tls.phase + .25, getLastStepOccupancy=lambda d: 40.)
    conn = SimpleNamespace(trafficlight=tls, inductionloop=loops, simulation=SimpleNamespace(getTime=lambda: 0.))
    obs = v8.TrueSignalDischargeObserver(conn, mask, .5, True)
    for i in range(16):
        sample = {}
        if i < 4:
            sample["q"] = v8.Vehicle("core_0", 70., .1)
        if i == 4:
            sample = {"q": v8.Vehicle("core_0", 74., 4.), "f": v8.Vehicle("core_1", 50., 8.),
                      "vanish": v8.Vehicle("core_0", 74., 0.), "change": v8.Vehicle("core_1", 47., 1.)}
        if i == 5:
            sample = {"q": v8.Vehicle(":J_0_0", 1., 4.), "f": v8.Vehicle("r_1", 2., 8.),
                      "change": v8.Vehicle("core_0", 47., 1.)}
        if i == 14:
            sample["detected"] = v8.Vehicle("core_0", 56., 5.)
        if i == 15:
            tls.phase, tls.state = 1, "rrG"
        obs.step(i * .5, sample, {"T": tls.state})
    assert [(c["vehicle_id"], c["t_s"], c["previously_queued"]) for c in obs.crossings] == [
        ("q", 2.75, True), ("f", 2.75, False)]
    assert all(c["signal_state_at_crossing"] == "G" for c in obs.crossings)
    phase, = obs.phases
    assert phase["Q_x"] == {"core_0|T|0|r_0": 1, "core_1|T|1|r_1": 1}
    assert (phase["start_s"], phase["end_s"], phase["duration_s"]) == (0., 7.5, 7.5)
    assert phase["termination"] == "INTERMEDIATE_DURATION"
    if native:
        assert phase["detector_source"] == "native_inductloop"
        assert phase["detectors"]["d"]["time_since_detection_s"] == .25
        assert phase["detectors"]["d"]["max_gap_s"] == 2.7
        assert phase["detectors"]["d"]["occupancy_pct"] == 40.
        assert phase["detectors"]["side_0"]["detector_source"] == "tls_virtual_zone"
        assert "remote" not in phase["detectors"]
    else:
        assert phase["detector_source"] == "tls_virtual_zone"
        assert phase["detectors"]["core_0"]["time_since_detection_s"] == 0.
        assert phase["detectors"]["core_0"]["position_m"] == 55.


@pytest.mark.parametrize("kind,duration,expected", [
    ("static", 5., "STATIC_SWITCH"), ("actuated", 5.5, "MIN_OUT"),
    ("actuated", 6., "INTERMEDIATE_DURATION"), ("actuated", 14.5, "MAX_OUT")])
def test_phase_boundaries(kind, duration, expected):
    assert v8.classify_termination(kind, duration, 5, 15) == expected


def test_tls_replay_and_targeted_windows(tmp_path):
    path = tmp_path / "tls.json.gz"
    lights = Lights()
    recorder = v8.SignalTrace(["T"], record=path)
    states = ["GGr", "yyr", "rrG"]
    for i, state in enumerate(states):
        lights.state = state
        recorder.observe(lights, i)
    v8._write_json(path, recorder.rows)
    replay = v8.SignalTrace(["T"], replay=path)
    for i in [2, 0, 1]:
        replay.apply(lights, i)
        assert lights.state == states[i]
    with pytest.raises(ValueError, match="step 3"):
        replay.apply(lights, 3)
    for kind in ("inject_single_cycle", "remove_single_cycle", "restore_detector_call", "restore_discharge_slot"):
        hook = v8.Intervention(dict(type=kind, t0=9, t1=12, tl_id="T", phase_index=0, movement_id="M"))
        for t in (8.5, 9., 11.5, 12.):
            inside = 9 <= t < 12
            assert hook.advisory(t, 5., 15.) == (inside if kind.startswith("inject") else
                                                  not inside if kind.startswith("remove") else True)
            assert hook.restore_call(lights, t) == (inside and kind == "restore_detector_call")
            assert hook.restore_slot(t, "M") == (inside and kind == "restore_discharge_slot")
            assert not hook.restore_slot(t, "other")
        assert not hook.advisory(15., 5., 15.)
    assert lights.extension == ("T", .5)


@pytest.fixture
def scenario(tmp_path):
    if not (shutil.which("netconvert") and
            (importlib.util.find_spec("libsumo") or (shutil.which("sumo") and importlib.util.find_spec("traci")))):
        pytest.skip("Live test requires netconvert and SUMO with Python bindings")
    (tmp_path / "n.xml").write_text(
        '<nodes><node id="W" x="-300" y="0"/><node id="E" x="300" y="0"/>'
        '<node id="S" x="0" y="-300"/><node id="N" x="0" y="300"/>'
        '<node id="J" x="0" y="0" type="traffic_light" tlType="actuated"/></nodes>')
    (tmp_path / "e.xml").write_text(
        '<edges><edge id="in" from="W" to="J"/><edge id="out" from="J" to="E"/>'
        '<edge id="side" from="S" to="J"/><edge id="north" from="J" to="N"/></edges>')
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "-o", "test.net.xml"],
                   cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / "routes.xml").write_text(
        '<routes><vType id="car" emissionClass="HBEFA4/PC_petrol_Euro-6ab"/>'
        '<vType id="bev" emissionClass="HBEFA4/PC_BEV"/>'
        '<vType id="bus" vClass="bus" emissionClass="HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C"/>'
        '<route id="r" edges="in out"/><route id="s" edges="side north"/>'
        '<vehicle id="gas" type="car" depart="0" route="r"/>'
        '<vehicle id="ev" type="bev" depart="1" route="s"/>'
        '<vehicle id="b" type="bus" depart="3" route="r"/></routes>')
    cfg = tmp_path / "case.sumocfg"
    cfg.write_text('<configuration><input><net-file value="test.net.xml"/>'
                   '<route-files value="routes.xml"/></input></configuration>')
    return dict(sumocfg=cfg, net_xml=tmp_path / "test.net.xml", controlled_edges=["in"],
                warmup_s=2., scoring_start_s=2., scoring_end_s=20., clearance_end_s=180., seed=30)


def test_live_midblock_grg_with_duplicate_internal_indices(tmp_path, scenario):
    sim = pytest.importorskip("libsumo")
    import traci.constants as tc

    nodes = ET.parse(tmp_path / "n.xml")
    nodes.find("node[@id='J']").set("tlType", "static")
    nodes.find("node[@id='W']").set("x", "-60")
    ET.SubElement(nodes.getroot(), "node", id="A", x="-300", y="0")
    nodes.write(tmp_path / "n.xml")
    edges = ET.parse(tmp_path / "e.xml")
    for edge in ("in", "out"):
        edges.find(f"edge[@id='{edge}']").set("numLanes", "2")
    ET.SubElement(edges.getroot(), "edge", {"id": "up", "from": "A", "to": "W", "numLanes": "2"})
    edges.write(tmp_path / "e.xml")
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "-o", "test.net.xml"],
                   cwd=tmp_path, check=True, capture_output=True)
    path = scenario["net_xml"]
    tree = ET.parse(path)
    tree.find("edge[@id=':W_0']/lane[@id=':W_0_1']").set("index", "0")
    tree.write(path)
    net = v8.build_frozen_catchment(path, {"in", "up"})
    for i in (0, 1):
        assert net["lane_successors"][f":W_0_{i}"] == (f"in_{i}",)

    sim.start(["sumo", "-n", str(path), "--step-length", ".5", "--no-step-log", "true"])
    try:
        cfg = dict(scenario, strategy="grg_v8", advisory_start_s=0., advisory_end_s=60., step_length=.5)
        ledger = v8.LiveLedger(cfg, net, tc)
        obs = v8.TrueSignalDischargeObserver(sim, net)
        commands = v8.Commands(cfg, net, v8._controller(cfg, None), v8.Intervention(), v8.SignalTrace(["J"]))
        lengths = net["lane_lengths"]
        pos = lengths["up_0"] + lengths[":W_0_0"] + lengths["in_0"] - 100
        sim.route.add("all", ["up", "in", "out"])
        sim.route.add("last", ["in", "out"])
        sim.vehicle.add("standing", "last", departLane="0", departPos=str(lengths["in_0"] - 1))
        sim.vehicle.add("ahead", "all", departLane="0", departPos=str(pos + 30))
        sim.vehicle.add("car", "all", departLane="0", departPos=str(pos), departSpeed="10")
        sim.simulationStep()
        cars = ledger.step(sim, 0., set())
        sim.trafficlight.setPhaseDuration("J", 2.)
        signal, = sim.vehicle.getNextTLS("car")
        assert signal[2] == pytest.approx(100.) and signal[3] == "r"
        assert cars["car"].lane == "up_0"
        assert net["tls_link_movements"][signal[:2]][0]["from_lane"] == "in_0"
        # With 5 s until green, the target falls below 10 m/s only if both
        # queued cars count (100 / 11 with both, 100 / 9 with only one).
        commands.step(sim, .5, cars, {"car"}, obs.readings, 1)
        assert not commands.stats["abstentions_per_guard"]
        assert commands.stats["commanded_red_steps"] == 1
        sim.simulationStep()
        assert sim.vehicle.getSpeed("car") == pytest.approx(9.25)
    finally:
        sim.close()


def test_live_clearance_and_signal_replay(tmp_path, scenario):
    trace, events = tmp_path / "tls.json.gz", tmp_path / "events.json.gz"
    a = v8.run_v8_simulation(dict(scenario, record_tls_trace=trace, export_event_trace=events,
                                  out_json=tmp_path / "baseline.json"))
    assert_schema(a)
    assert a["pm10_note"] == "SUMO HBEFA4 PMx_abs (PM10 exhaust + non-exhaust)"
    assert a["fixed_window"]["service_ledger"]["arrived"] == 0
    assert 30 < a["clearance_actual_end_s"] < 180
    service = a["service_ledger"]
    assert service["arrived"] == service["loaded"] == service["inserted"] == 3
    assert service["running_end"] == service["waiting_end"] == 0
    assert service["completed_demand_ratio"] == 1
    assert service["bus_co2_kg"] > 0 and service["bus_delay_s"] > 0
    assert a["missing_arrival_intervals"] == a["invalid_live_samples"] == 0
    with gzip.open(events, "rt") as f:
        event = json.load(f)
    assert {c["vehicle_id"] for c in event["crossings"]} == {"gas", "ev", "b"}
    assert sum(event["Q_x"].values()) == 3
    assert not a["fixed_window"]["Q_x"]
    assert a["complete_clearance"]["Q_x"] == event["Q_x"]
    assert event["phases"][0]["detector_source"] == "native_inductloop"
    for w in v8.WINDOWS:
        assert a[w]["mfd_anomalies_count"] == 0
        assert a[w]["reconciliation"]["within_0_2_percent"], a[w]["reconciliation"]
        for zone, row in a[w]["emissions_live"].items():
            for key in v8.FIELDS[:5]:
                assert row[key] == pytest.approx(a[w]["emissions_xml"][zone][key], abs=1e-7)
    assert a["complete_clearance"]["emissions_live"]["system_total"]["regen_elec_kwh"] > 0
    calls = []

    def controller(ctx):
        calls.append(ctx.now)
        assert ctx.movement["upstream_cap_veh"] == ctx.topology["lane_storage_slots"][ctx.vehicle.lane]
        return None, "signal"

    b = v8.run_v8_simulation(dict(scenario, strategy="test", replay_tls_trace=trace,
                                  baseline_catchment_sha256=a["catchment_sha256"]), controller)
    assert calls == [i / 2 for i in range(4, 40)]
    assert b["advisory_telemetry"]["abstentions_per_guard"]["signal"] == len(calls)
    assert b["signal_mode"] == "replay"
    assert b["detector_telemetry"]["Q_x"] == event["Q_x"]
    assert b["complete_clearance"]["emissions_live"]["system_total"] == pytest.approx(
        a["complete_clearance"]["emissions_live"]["system_total"])


def test_live_censored_end(scenario):
    a = v8.run_v8_simulation(dict(scenario, warmup_s=0, scoring_start_s=0, clearance_end_s=32.))
    assert a["clearance_actual_end_s"] == 32
    end = a["complete_clearance"]
    assert end["service_ledger"]["unfinished_running_end"] == 3
    assert end["service_ledger"]["total_travel_time_s"] == a["service_ledger"]["total_travel_time_s"]
    assert end["mfd_30s_series"][-1]["t_s"] == 32


def test_live_scored_cohort_includes_outstanding_and_pending(scenario, tmp_path):
    vehicles = ''.join(f'<vehicle id="v{i}" route="r" depart="120"/>' for i in range(8))
    (tmp_path / "routes.xml").write_text(
        '<routes><route id="r" edges="in out"/><vehicle id="early" route="r" depart="0"/>'
        f'<vehicle id="warm" route="r" depart="118"/>{vehicles}</routes>')
    run = v8.run_v8_simulation(dict(scenario, warmup_s=120., scoring_start_s=120., scoring_end_s=122.,
                                    clearance_end_s=124.))
    top = run["service_ledger"]
    assert top["warmup_arrived_before_scoring"] == 1
    assert top["sumo_stats_total_travel_time_s"] != top["total_travel_time_s"]
    assert top["warmup_collisions_total"] == top["warmup_teleports_total"] == 0
    fixed, cleared = (run[name]["service_ledger"] for name in v8.WINDOWS)
    assert cleared.items() <= top.items()
    for row, seconds in ((fixed, 2.), (cleared, 4.), (top, 4.)):
        assert row["cohort_due_count"] == row["running_start"] + 8 == 9
        assert row["uninserted_waiting_end"] > 0 and row["waiting_vehicle_time_s"] > 0
        assert row["arrived"] + row["unfinished_running_end"] + row["uninserted_waiting_end"] == 9
        assert row["cohort_conservation_ok"] and row["cohort_conservation_residual"] == 0
        assert row["total_travel_time_s"] == row["running_vehicle_time_s"] + row["waiting_vehicle_time_s"]
        assert row["total_travel_time_s"] == 9 * seconds
    check = run["tripinfo_conservation"]
    assert check["tracked_vehicles"] == check["unfinished_vehicles"] + 1
    assert check["within_0_2_percent"] and check["missing_tripinfo"] == 0
    assert check["live_lifetime"] == pytest.approx(check["tripinfo_total"], rel=1e-5)
    json.dumps(run, allow_nan=False)


def test_warmup_reservoir_removal_excluded_from_both_scored_cohorts(mask, tmp_path):
    import traci.constants as tc

    ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=.5, scoring_end_s=1.), mask, tc)
    sim = SimpleNamespace(getDepartedIDList=tuple, getArrivedIDList=tuple, getStartingTeleportIDList=tuple,
                          getEndingTeleportIDList=tuple, getPendingVehicles=lambda: ["pending"])
    conn = SimpleNamespace(simulation=sim, vehicle=SimpleNamespace(getAllSubscriptionResults=dict))
    ledger.lifetime["removed"] = [0.] * 5
    ledger.step(conn, 0., {"removed"})
    ledger.step(conn, .5, set())
    snapshot = dict(loaded=2, inserted=1, running_end=0, waiting_end=1, collisions_total=0, teleports_total=0)
    xml = tmp_path / "empty.xml"
    xml.write_text("<meandata/>")
    assert ledger.removed_before == 1 and not ledger.lifetime
    for name in v8.WINDOWS:
        window = ledger.window(name, snapshot, snapshot, 1., xml, 2)
        s = window["service_ledger"]
        assert s["cohort_due_count"] == 1
        assert s["cohort_arrived"] + s["running_end"] + s["waiting_end"] + s["reservoir_removed"] == 1
        assert s["cohort_conservation_ok"] is True and s["cohort_conservation_residual"] == 0
        assert window["reconciliation"]["within_0_2_percent"]


@pytest.mark.parametrize("speed,parked", [(1., False), (2.25, False), (12., False), (12., True)])
def test_normal_stop_or_parking_at_new_lane_end_has_no_emergency_credit(mask, tmp_path, speed, parked):
    import traci.constants as tc

    ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=0., scoring_end_s=1.), mask, tc)
    ledger.previous["v"] = v8.Vehicle("u_0", 399.9, speed)
    ledger.lifetime["v"] = [0.] * 5
    mask["lane_lengths"]["core_0"] = .73
    row = dict.fromkeys(ledger.variables, 0.)
    row.update({tc.VAR_LANE_ID: "core_0", tc.VAR_LANEPOSITION: .73, tc.VAR_STOPSTATE: 2 if parked else 0,
                tc.VAR_CO2EMISSION: 100.})
    sim = SimpleNamespace(getDepartedIDList=tuple, getArrivedIDList=tuple, getStartingTeleportIDList=tuple,
                          getEndingTeleportIDList=tuple, getPendingVehicles=tuple)
    api = SimpleNamespace(getAllSubscriptionResults=lambda: {"v": row}, getNextLinks=lambda _: [],
                          getSpeedWithoutTraCI=lambda _: speed, getAcceleration=lambda _: 0.)
    conn = SimpleNamespace(simulation=sim, vehicle=api)
    ledger.step(conn, 0., set())
    assert ledger.transitions["v"] and bool(ledger.stop_candidates) is not parked
    ledger.step(conn, .5, set())
    assert not ledger.estop_xml_drop["fixed_window"].by_edge and not ledger.estop_audit["fixed_window"]["ticks"]
    if speed == 12.:
        # The wrong vehicle, lane or entry time (even another tick of this stay) cannot authorize it.
        (tmp_path / "warnings.log").write_text("".join(
            f"Warning: Vehicle '{v}' performs emergency stop at the end of lane '{lane}' "
            f"(decel=-10.0, offset=0.5), time={t:.3f}.\n"
            for v, lane, t in [("other", "core_0", 0.), ("v", "core_1", 0.), ("v", "core_0", .5)]))
    ledger._finish_stop_entries(tmp_path)
    for name in v8.WINDOWS:
        assert not ledger.estop_audit[name]["vehicles"]
        assert not ledger.estop_xml_drop[name].by_edge and not ledger.estop_entry_delta[name].by_edge


def _short_signal(scenario, tmp_path, internal, pos, speed):
    pytest.importorskip("libsumo")
    (tmp_path / "n.xml").write_text(
        '<nodes><node id="A" x="0" y="0"/><node id="B" x="100" y="0"/>'
        '<node id="C" x="130" y="0" type="traffic_light"/><node id="D" x="250" y="0"/></nodes>')
    (tmp_path / "e.xml").write_text(
        '<edges><edge id="e0" from="A" to="B" speed="25"/><edge id="e1" from="B" to="C" length="0.73" '
        'speed="25"/><edge id="e2" from="C" to="D" speed="25"/></edges>')
    options = [] if internal else ["--no-internal-links"]
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", *options, "-o", "test.net.xml"],
                   cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / "routes.xml").write_text(
        f'<routes><vehicle id="v" depart="0" departPos="{pos}" departSpeed="{speed}">'
        '<route edges="e0 e1 e2"/></vehicle></routes>')
    cfg = dict(scenario, begin_s=0., scoring_start_s=0., scoring_end_s=3., clearance_end_s=6., step_length=.5)
    net = v8.build_frozen_catchment(cfg["net_xml"], {"e1"})
    net["split_edges"] = {"e0", "e1", *({":B_0"} if internal else set())}
    return cfg, net


@pytest.mark.parametrize("internal,speed", [(False, 12.), (True, 12.), (False, 2.2)])
def test_live_short_red_emergency_stop_preserves_physical_mass(scenario, tmp_path, internal, speed):
    slow = speed / .5 <= 4.5
    cfg, net = _short_signal(scenario, tmp_path, internal, 99.65 if slow else 98., speed)
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        ledger = v8.LiveLedger(cfg, net, tc)
        initial = v8._stats(sim.simulation)
        sim.trafficlight.setRedYellowGreenState("C", "G")
        for step in range(12):
            if step == 1:
                sim.trafficlight.setRedYellowGreenState("C", "r")
                if slow:
                    # Keep red-light clipping, crossing 0.35 + 0.73 m at 2.2 m/s.
                    sim.vehicle.setSpeedMode("v", 16)
                    sim.vehicle.setSpeed("v", speed)
            if step == 2 and slow:
                sim.vehicle.setSpeedMode("v", 31)
                sim.vehicle.setSpeed("v", -1.)
            sim.simulationStep()
            cars = ledger.step(sim, step * .5, set())
            if step == 0:
                assert cars["v"].speed == speed
            if step == 1:
                assert cars["v"].speed == 0.
            if step == 5:
                fixed = v8._stats(sim.simulation)
        assert (cars["v"].lane, cars["v"].pos, cars["v"].speed) == ("e1_0", .73, 0.)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    assert "performs emergency stop at the end of lane 'e1_0'" in (tmp_path / "warnings.log").read_text()
    for name in v8.WINDOWS:
        assert not ledger.estop_audit[name]["ticks"]
        assert not ledger.estop_xml_drop[name].by_edge and not ledger.estop_entry_delta[name].by_edge
    trips = tmp_path / "trips.xml"
    device = float(ET.parse(trips).find(".//emissions").get("CO2_abs"))
    physical = ledger.live["complete_clearance"].totals()["system_total"]
    assert physical["co2_kg"] * 1e6 == pytest.approx(device, rel=1e-12)
    ledger.finish_trips(trips, None)
    assert ledger.tripinfo_conservation["within_0_2_percent"]
    assert ledger.tripinfo_conservation["unfinished_vehicles"] == 1
    assert ledger.live["complete_clearance"].totals()["system_total"] == physical
    for name, snapshot, end in zip(v8.WINDOWS, (fixed, final), (3., 6.)):
        raw = ET.parse(tmp_path / (name + ".lanes.xml"))
        assert sum(float(l.get("CO2_abs")) for l in raw.iter("lane") if l.get("id") == "e1_0") == 0
        window = ledger.window(name, initial, snapshot, end, tmp_path / (name + ".xml"), 1)
        assert window["emissions_xml"]["core"]["co2_kg"] == 0
        assert window["emissions_live"]["core"]["co2_kg"] > 0
        rec = window["reconciliation"]
        assert rec["accounting_version"] == "ACCOUNTING_V2"
        assert rec["within_0_2_percent_v1"] is False
        assert rec["within_0_2_percent_v2"] is rec["within_0_2_percent"] is True
        assert max(rec["split_edge_self_rel_error_v2"].values()) <= .002
        audit = rec["emergency_stop_meandata_audit"]
        assert audit["vehicles"] == audit["lanes"] == audit["entry_ticks"] == 1
        assert audit["ticks"] == end / .5 - 1
        assert set(audit["affected_edges"]) == net["split_edges"] and audit["entry_upstream_edges"] == ["e0"]
        connector = ledger.live[name].by_split_lane[":B_0_0"][0] if internal else 0.
        assert (connector > 0) is internal
        assert audit["dropped"]["co2_kg"] == pytest.approx(window["emissions_live"]["core"]["co2_kg"] + connector * 1e-6)
        tick, = audit["entry_deltas"]
        assert (tick["veh_id"], tick["t_s"], tick["lane_id"]) == ("v", .5, "e0_0")
        if slow:
            assert tick["preclip_speed_mps"] == pytest.approx(2.2)
            assert tick["speed_without_traci_mps"] < 2.2
        assert 0 < tick["duration_s"] < .5
        assert tick["delta"]["CO2_abs"] == pytest.approx(audit["upstream_entry_delta"]["co2_kg"] * 1e6)
        assert audit["upstream_entry_delta"]["co2_kg"] < 0
        upstream = float(raw.find(".//lane[@id='e0_0']").get("CO2_abs"))
        observed = ledger.live[name].by_split_lane["e0_0"][0]
        assert abs(observed - upstream) / upstream > .002
        assert observed == pytest.approx(upstream + audit["upstream_entry_delta"]["co2_kg"] * 1e6, rel=.002)
        assert audit["max_corrected_rel_error"] <= .002
        assert audit["max_uncorrected_sibling_rel_error"] <= .002
        # An additional transfer out of the upstream lane cannot ride on the entry correction.
        ledger.live[name].add("e0_0", -50., 0., 0., 0., 0.)
        ledger.live[name].add("e1_0", 50., 0., 0., 0., 0.)
        bad = ledger.window(name, initial, snapshot, end, tmp_path / (name + ".xml"), 1)
        assert not bad["reconciliation"]["within_0_2_percent_v2"]
        json.dumps(rec, allow_nan=False)


@pytest.mark.parametrize("command,warning,dropped,coasting", [
    (0., False, False, False), (1., True, False, False), (5.2, True, True, False), (6., True, True, True),
])
def test_live_short_lane_hard_braking_and_same_lane_stop(scenario, tmp_path, command, warning, dropped, coasting):
    cfg, net = _short_signal(scenario, tmp_path, coasting, 98., 6.5 if coasting else 5.2)
    if coasting:
        cfg["fleet_profile"] = "berlin_2022_official"
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        initial = v8._stats(sim.simulation)
        ledger = v8.LiveLedger(cfg, net, tc)
        sim.trafficlight.setRedYellowGreenState("C", "G")
        for step in range(12):
            if step == 1:
                sim.vehicle.setSpeedMode("v", 0)
                sim.vehicle.setSpeed("v", 5.2)
            if step == 2:
                sim.trafficlight.setRedYellowGreenState("C", "r")
                sim.vehicle.setSpeedMode("v", 16)
                sim.vehicle.setSpeed("v", command)
            if step == 3:
                sim.vehicle.setSpeedMode("v", 31)
                sim.vehicle.setSpeed("v", -1.)
            sim.simulationStep()
            car = ledger.step(sim, step * .5, set())["v"]
            if step == 1:
                assert car.lane == "e1_0" and (car.pos, car.speed) == pytest.approx((.5 if coasting else .6, 5.2))
            if step == 2:
                assert car.lane == "e1_0" and car.speed == 0.  # 10.4 m/s²
            if step == 5:
                fixed = v8._stats(sim.simulation)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    log = (tmp_path / "warnings.log").read_text()
    assert ("performs emergency stop at the end of lane 'e1_0'" in log) is warning
    if not warning:
        assert "performs emergency braking" in log
    ledger.finish_trips(tmp_path / "trips.xml", None)
    for name, snapshot, end in zip(v8.WINDOWS, (fixed, final), (3., 6.)):
        rec = ledger.window(name, initial, snapshot, end, tmp_path / (name + ".xml"), 1)["reconciliation"]
        assert rec["within_0_2_percent_v1"] is not dropped
        assert rec["within_0_2_percent_v2"] is True
        audit = rec["emergency_stop_meandata_audit"]
        if coasting:
            # The upstream XML contains only the phantom re-entry. Even a
            # six-significant-digit cycle rate leaves excess mass here.
            assert ledger.live[name].by_edge["e0"][0] == 0.
            assert audit["entry_deltas"][0]["delta"]["CO2_abs"] == pytest.approx(-785.503650, abs=1e-7)
        assert audit["vehicles"] == audit["entry_ticks"] == int(dropped)
        assert audit["ticks"] == ((end - 1.) / .5 if dropped else 0)
        assert audit["max_corrected_rel_error"] <= .002 and audit["max_uncorrected_sibling_rel_error"] <= .002


@pytest.mark.parametrize("change_step", [3, 4])
def test_live_short_edge_lateral_stop_recrosses_upstream_lane(scenario, tmp_path, change_step):
    libsumo = pytest.importorskip("libsumo")
    (tmp_path / "n.xml").write_text(
        '<nodes><node id="A" x="0" y="0"/><node id="B" x="100" y="0"/>'
        '<node id="C" x="130" y="0" type="traffic_light"/><node id="D" x="250" y="0"/></nodes>')
    (tmp_path / "e.xml").write_text(
        '<edges><edge id="e0" from="A" to="B" length="12.86"/>'
        '<edge id="e1" from="B" to="C" length="0.73"/><edge id="e2" from="C" to="D"/></edges>')
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "--default.lanenumber", "4",
                    "--default.speed", "25", "-o", "test.net.xml"], cwd=tmp_path, check=True, capture_output=True)
    tree = ET.parse(scenario["net_xml"])
    for via in tree.findall(".//edge[@id=':B_0']/lane"):
        via.set("length", "0.75")
    tree.write(scenario["net_xml"])
    (tmp_path / "routes.xml").write_text(
        '<routes><route id="r" edges="e0 e1 e2"/>'
        '<vehicle id="209055" route="r" depart="28369.5" departPos="0.343" departLane="1" departSpeed="15.696"/>'
        '<vehicle id="113411" route="r" depart="28370" departPos="11.75" departLane="3" departSpeed="12"/></routes>')
    probe = tmp_path / "probe.add.xml"
    probe.write_text('<additional><laneData id="probe" type="emissions" withInternal="true" '
                     'period=".5" file="ticks.xml"/></additional>')
    cfg = dict(scenario, begin_s=28369.5, scoring_start_s=28369.5, scoring_end_s=28371.5, clearance_end_s=28372.5,
               step_length=.5, fleet_profile="berlin_2022_official", extra_additional_files=[probe])
    net = v8.build_frozen_catchment(cfg["net_xml"], {"e1"})
    net["split_edges"] = {"e0", ":B_0", "e1"}
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        assert sim is libsumo
        ledger = v8.LiveLedger(cfg, net, tc)
        initial = v8._stats(sim.simulation)
        sim.trafficlight.setRedYellowGreenState("C", "GGGG")
        trace = {}
        for step in range(6):
            if step == 1:
                sim.vehicle.setSpeed("209055", 15.696)
            if step == 2:
                sim.vehicle.setSpeed("209055", -1)
                sim.trafficlight.setRedYellowGreenState("C", "rrrr")
                for vid in ("209055", "113411"):
                    sim.vehicle.setLaneChangeMode(vid, 0)
            if step == change_step:
                sim.vehicle.changeLane("209055", 0, 1.)
                sim.vehicle.changeLane("113411", 2, 1.)
            t = sim.simulation.getTime()
            sim.simulationStep()
            trace[t + .5] = ledger.step(sim, t, set())
            if step == 3:
                fixed = v8._stats(sim.simulation)
                speed = sim.vehicle.getSpeedWithoutTraCI("209055")
                assert speed == pytest.approx(6.696)
                assert sim.vehicle.getAcceleration("209055") == 0.
                stopped = [.5 * sim.vehicle.getSubscriptionResults("209055")[k] for k in ledger.rates]
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    for t, lane, pos, speed in ((28370.5, "e0_1", 8.191, 15.696), (28371., "e1_1", .179, 11.196),
                                (28371.5, "e1_0" if change_step == 3 else "e1_1", .73, 0.)):
        car = trace[t]["209055"]
        assert car.lane == lane and (car.pos, car.speed) == pytest.approx((pos, speed))
    assert trace[28370.5]["113411"].lane == "e0_3"
    assert trace[28371.]["113411"].lane == "e1_3" and trace[28371.]["113411"].speed == 0.
    assert trace[28372.]["113411"].lane == "e1_2"
    ledger.finish_trips(tmp_path / "trips.xml", None)
    assert ledger.tripinfo_conservation["within_0_2_percent"] is True
    assert ledger.tripinfo_conservation["n_vehicles_checked"] == 2

    # Independent per-tick output. Entry coasts, the stop re-crosses e0_1, then e1_0 starts sampling.
    ticks = {(float(interval.get("end")), row.get("id")):
             [float(row.get(k)) for k in ("sampledSeconds", *v8.XML_FIELDS)]
             for interval in ET.parse(tmp_path / "ticks.xml").iter("interval") for row in interval.iter("lane")}
    for lane, distance in (("e0_1", 4.669), (":B_0_1", .75), ("e1_1", .179), ("e1_0", 0.)):
        assert ticks[28371., lane] == [round(distance / 11.196, 10), 0., 0., 0., 0., 0.]
    for lane in (":B_0_1", "e1_1", "e1_0"):
        assert ticks[28371.5, lane] == [0.] * 6
    upstream = ticks[28371.5, "e0_1"]
    assert upstream == [.5, 741.3854228778, 2.6526790954, .2240521454, .25525, 0.]
    assert stopped == pytest.approx([661., 2.6305, .15975, .25525, 0.])
    if change_step == 4:
        assert ticks[28372., "e1_1"] == ticks[28372., "e1_0"] == [0.] * 6
    assert ticks[28372.5, "e1_0"] == pytest.approx([.5, *stopped])
    for name, snapshot, end in zip(v8.WINDOWS, (fixed, final), (28371.5, 28372.5)):
        rec = ledger.window(name, initial, snapshot, end, tmp_path / (name + ".xml"), 2)["reconciliation"]
        assert rec["within_0_2_percent_v1"] is False
        assert rec["within_0_2_percent_v2"] is True
        assert max(rec["split_edge_self_rel_error_v2"].values()) <= .002
        audit = rec["emergency_stop_meandata_audit"]
        assert audit["max_corrected_rel_error"] <= .002
        assert audit["max_uncorrected_sibling_rel_error"] <= .002
        entries = {d["veh_id"]: d for d in audit["entry_deltas"]}
        assert entries["113411"]["lane_id"] == "e0_3"
        assert entries["113411"]["duration_s"] > 0.
        tick = entries["209055"]
        assert (tick["t_s"], tick["lane_id"], tick["duration_s"]) == (28371., "e0_1", 0.)
        assert [-tick["delta"][k] for k in v8.XML_FIELDS] == pytest.approx(upstream[1:], rel=5e-6)
        count = 2 if change_step == 4 and name == "complete_clearance" else 1
        assert ledger.estop_xml_drop[name].by_split_lane["e1_1"][:5] == pytest.approx([count*x for x in stopped])


@pytest.mark.parametrize("blocked", [False, True])
def test_live_parking_bus_entry_reinsertion_and_arrival(scenario, tmp_path, blocked):
    pytest.importorskip("libsumo")
    # A zero-emission car can block re-entry without contributing to the bus totals.
    blocker = ('<vType id="zero" emissionClass="Zero"/>'
               '<vehicle id="blocker" type="zero" depart="26" departPos="148"><route edges="in out"/>'
               '<stop lane="in_0" endPos="150" duration="20" parking="false"/></vehicle>') if blocked else ""
    (tmp_path / "routes.xml").write_text(
        '<routes><vType id="bus" vClass="bus" emissionClass="HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C"/>'
        '<vehicle id="b" type="bus" depart="0"><route edges="in out"/>'
        f'<stop busStop="bay" duration="20" parking="true"/></vehicle>{blocker}</routes>')
    extra = tmp_path / "bay.add.xml"
    extra.write_text(
        '<additional><busStop id="bay" lane="in_0" startPos="110" endPos="150"/>'
        '<edgeData id="ticks" file="ticks.xml" type="emissions" period="0.5" '
        'excludeEmpty="true" withInternal="true"/></additional>')
    # The fixed window ends during dwell, so the arrival residual cannot hide a missing entry.
    cfg = dict(scenario, begin_s=0., scoring_start_s=0., scoring_end_s=30., step_length=.5,
               extra_additional_files=[extra])
    # The independent parking check sums hundreds of rounded half-second
    # measurements to 1e-7 mg. Retain ten digits on this diagnostic output.
    config = ET.parse(cfg["sumocfg"])
    ET.SubElement(ET.SubElement(config.getroot(), "output"), "emission-output.precision", value="10")
    config.write(cfg["sumocfg"])
    net = v8.build_frozen_catchment(cfg["net_xml"], cfg["controlled_edges"])
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        initial = v8._stats(sim.simulation)
        ledger = v8.LiveLedger(cfg, net, tc)
        parked = {}
        while sim.simulation.getTime() < cfg["clearance_end_s"]:
            t = sim.simulation.getTime()
            sim.simulationStep()
            cars = ledger.step(sim, t, set())
            if "b" in ledger.arriving:
                break
            row = sim.vehicle.getSubscriptionResults("b")
            if row[tc.VAR_STOPSTATE] & 2:
                parked[t] = row[tc.VAR_LANE_ID], tuple(row[k] * ledger.dt for k in ledger.rates)
            if sim.simulation.getTime() == ledger.end:
                fixed = v8._stats(sim.simulation)
            if "b" in cars:
                previous = cars["b"]
                if previous.lane == "out_0" and previous.pos > 240.:
                    # Give the partial last interval an exactly printable speed.
                    sim.vehicle.setSpeed("b", 10.)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()

    assert ledger.arrived == cfg["_cohort_due_count"]
    ticks = {float(row.get("begin")): [sum(float(e.get(key)) for e in row.iter("edge"))
                                      for key in v8.XML_FIELDS]
             for row in ET.parse(tmp_path / "ticks.xml").iter("interval")}
    enter, resume = min(parked), max(parked)
    assert parked[enter] == ("", (0.,) * 5)
    assert all(x > 0 for x in ticks[enter][:4])
    waiting = [s for s, (lane, rates) in parked.items() if not lane and rates[0] > 0]
    assert bool(waiting) == blocked
    assert (len(parked) - len(waiting)) * ledger.dt == 20.
    for s in waiting:
        assert ticks[s] == pytest.approx(parked[s][1])
    assert parked[resume][0] == "in_0" and parked[resume][1][0] > 0
    assert ticks.get(resume, [0.] * 5) == [0.] * 5
    # tripinfo includes entry and a full last tick. edgeData stops at the lane end.
    trips = tmp_path / "trips.xml"
    trip = ET.parse(trips).find("tripinfo[@id='b']")
    assert float(trip.get("arrivalSpeed")) == 10.
    elapsed = (float(trip.get("arrivalPos")) - previous.pos) / float(trip.get("arrivalSpeed"))
    for i, key in enumerate(v8.XML_FIELDS):
        total = sum(row[i] for row in ticks.values())
        full = total + ticks[t][i] * (ledger.dt / elapsed - 1)
        assert float(trip.find("emissions").get(key)) == pytest.approx(full, abs=1e-7)
    ledger.finish_trips(trips, None)
    assert ledger.invalid == ledger.unobserved_arrivals == ledger.unresolved_transitions == 0
    for name, snapshot, end in zip(v8.WINDOWS, (fixed, final), (ledger.end, t + ledger.dt)):
        window = ledger.window(name, initial, snapshot, end, tmp_path / (name + ".xml"), cfg["_cohort_due_count"])
        errors = window["reconciliation"]
        assert errors["within_0_2_percent"], errors
        assert max(errors["lane_grouped_edge_rel_error"].values()) < .0005
        assert max(errors["split_edge_self_rel_error"].values()) <= .002
        assert window["mfd_anomalies_count"] == 0
        assert window["service_ledger"]["bus_co2_kg"] == pytest.approx(window["emissions_xml"]["system_total"]["co2_kg"])


@pytest.mark.parametrize("profile", v8.FLEET_PROFILES)
def test_live_fleet_reconciliation(profile, scenario, tmp_path):
    routes = tmp_path / "routes.xml"
    # Vehicle 105 draws a BEV even at the official 1.65% share. Start it as a petrol car.
    if profile != "default":
        routes.write_text(routes.read_text().replace('id="ev" type="bev"', 'id="105" type="car"'))
    run = v8.run_v8_simulation(dict(scenario, fleet_profile=profile))
    assert run["fleet_profile"] == profile
    assert run["service_ledger"]["arrived"] == 3
    for window in v8.WINDOWS:
        result = run[window]
        errors = result["reconciliation"]
        assert errors["within_0_2_percent"], errors
        assert max(errors["split_edge_self_rel_error"].values()) <= .002
        assert max(errors["net_elec_rel_error"], errors["co2_rel_error"]) <= .002
        for source in ("emissions_live", "emissions_xml"):
            mass = result[source]["system_total"]
            assert mass["co2_kg"] > 0 and mass["net_elec_kwh"] != 0
    totals = run["complete_clearance"]["emissions_live"]["system_total"]
    assert totals["regen_elec_kwh"] > 0
    # Both seeded passenger draws are electric in the 75% and 100% profiles.
    if profile in ("berlin_2040_bev75", "bev_only"):
        assert totals["co2_kg"] == pytest.approx(run["service_ledger"]["bus_co2_kg"])
    else:
        assert totals["co2_kg"] > run["service_ledger"]["bus_co2_kg"]


@pytest.mark.parametrize("penetration,compliance,expected", [
    (1., 1., "01234567"), (.5, 1., "0156"), (1., .5, "012"), (.5, .5, "01"), (0., 1., ""), (1., 0., "")])
def test_seeded_departure_enrollment_and_emission_classes(mask, penetration, compliance, expected):
    import traci.constants as tc
    kinds = {str(i): "passenger" for i in range(8)}
    kinds.update(bus="bus", van="delivery", truck="truck", trailer="trailer")
    assigned = {}
    sim = SimpleNamespace(getDepartedIDList=lambda: list(reversed(kinds)), getArrivedIDList=list,
                          getStartingTeleportIDList=list, getEndingTeleportIDList=list)
    api = SimpleNamespace(getVehicleClass=kinds.get, setEmissionClass=assigned.__setitem__,
                          getTypeID=kinds.get, getParameter=lambda *_: "", getMass=lambda _: 1500.,
                          getWidth=lambda _: 1.8, getHeight=lambda _: 1.5,
                          subscribe=lambda *args: None, getAllSubscriptionResults=dict)
    cfg = dict(step_length=.5, scoring_start_s=1., scoring_end_s=20., seed=30, fleet_profile="berlin_2022_official",
               penetration=penetration, compliance=compliance)
    ledger = v8.LiveLedger(cfg, mask, tc)
    ledger.step(SimpleNamespace(simulation=sim, vehicle=api, vehicletype=api), 0., set())
    assert ledger.passengers == set(expected)
    assert assigned.keys() == kinds.keys()
    assert assigned["bus"] == "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C"
    assert assigned["van"] == "HBEFA4/LCV_diesel_N1-III_Euro-6ab"
    assert assigned["truck"] == assigned["trailer"] == "HBEFA4/RT_gt14-20t_Euro-VI_A-C"


def test_noisy_execution_clips_and_preserves_release(mask):
    issued = []
    vehicle = SimpleNamespace(getNextTLS=lambda vid: [("T", 0, 15., "r")],
                              setSpeed=lambda vid, speed: issued.append(speed))
    conn = SimpleNamespace(vehicle=vehicle, trafficlight=Lights())
    cfg = dict(strategy="test", advisory_start_s=0., advisory_end_s=2., step_length=.5, seed=30, speed_noise_mps=1.)
    speeds = iter([5., 20., 0., 9.])
    dispatch = v8.Commands(cfg, mask, lambda ctx: (next(speeds), None), v8.Intervention(), v8.SignalTrace(["T"]))
    for step in range(5):
        dispatch.step(conn, step / 2, {"v": v8.Vehicle("core_0", 60., 10., 12.)}, {"v"}, {}, step)
    rng = random.Random(807)
    assert issued == [min(12., max(0., s + rng.gauss(0., 1.))) for s in (5., 20., 0., 9.)] + [-1.]


def test_live_config_json_and_all_signalized(scenario, tmp_path):
    cfg, out = tmp_path / "job.json", tmp_path / "new" / "run.json"
    cfg.write_text(json.dumps(dict(scenario, out_json=out, penetration=.5, compliance=.75, speed_noise_mps=.1,
                                   step_length=1., time_to_teleport="-1", rerouting=True), default=str))
    v8.main(["--config-json", str(cfg)])
    result = json.loads(out.read_text())
    assert result["controlled_edges"] == ["in"] and result["step_length"] == 1. and result["rerouting"]
    v8.main(["--config-json", str(cfg), "--all-signalized", "--step-length", ".5", "--no-rerouting"])
    result = json.loads(out.read_text())
    assert result["controlled_edges"] == ["in", "side"]
    assert result["step_length"] == .5 and not result["rerouting"]
    assert result["fleet_profile"] == "default" and result["time_to_teleport"] == "-1"
    assert (result["penetration"], result["compliance"], result["speed_noise_mps"]) == (.5, .75, .1)
    assert result["complete_clearance"]["reconciliation"]["within_0_2_percent"]


def test_explicit_sumo_binary_flags_and_visual_files(scenario, tmp_path, monkeypatch):
    import traci
    commands = []
    monkeypatch.setattr(traci, "start", commands.append)
    cfg = scenario["sumocfg"]
    tree = ET.parse(cfg)
    ET.SubElement(tree.find("input"), "additional-files", value="a.poly.xml,b.poly.xml.gz,stops.xml,tls.xml")
    tree.write(cfg)
    parsed = []
    monkeypatch.setattr(v8, "run_v8_simulation", parsed.append)
    v8.main(["--sumocfg", str(cfg), "--net-xml", str(scenario["net_xml"]), "--controlled-edges", "in",
             "--out-json", str(tmp_path / "out.json"), "--scoring-start-s", "2", "--scoring-end-s", "20",
             "--sumo-bin", "/opt/sumo", "--time-to-teleport", "-1", "--rerouting", "--step-length", ".5",
             "--fleet-profile", "berlin_2030_bev25", "--penetration", ".3", "--compliance", ".2",
             "--speed-noise-mps", ".4"])
    job, = parsed
    assert job["fleet_profile"] == "berlin_2030_bev25"
    assert (job["penetration"], job["compliance"], job["speed_noise_mps"]) == (.3, .2, .4)
    v8._start(dict(scenario, **job, begin_s=0.), tmp_path, set())
    cmd, = commands
    assert cmd[0] == "/opt/sumo"
    assert cmd[cmd.index("--precision") + 1] == "10"
    assert cmd[-6:] == ["--time-to-teleport", "-1", "--device.rerouting.probability", "1.0",
                        "--device.rerouting.period", "120"]
    assert [Path(p).name for p in cmd[cmd.index("--additional-files") + 1].split(",")] == [
        "stops.xml", "tls.xml", "measures.add.xml"]


def test_command_dispatch_movement_restore_and_release(mask):
    issued, removed = [], []
    lights = Lights()
    vehicle = SimpleNamespace(
        getNextTLS=lambda vid: [("T", 0 if vid == "a" else 1, 15., lights.state[0])],
        setSpeed=lambda vid, speed: issued.append((vid, speed)), remove=removed.append,
        isStopped=lambda vid: vid == "service")
    conn = SimpleNamespace(vehicle=vehicle, trafficlight=lights)
    cfg = dict(strategy="test", advisory_start_s=2., advisory_end_s=10., step_length=.5)
    fleet = {"a": v8.Vehicle("core_0", 60., 8., 12.), "b": v8.Vehicle("core_1", 37., 8., 11.)}
    hook = v8.Intervention(dict(type="restore_discharge_slot", movement_id="core_0|T|0|r_0", t0=3., t1=5.))
    dispatch = v8.Commands(cfg, mask, lambda ctx: (6., None) if ctx.signal[3] != "y" else (None, "yellow"),
                           hook, v8.SignalTrace(["T"]))
    for t, color in [(1.5, "r"), (3., "r"), (3.5, "y"), (4., "G"), (5., "r"), (10., "r")]:
        lights.state = color * 3
        assert not dispatch.step(conn, t, fleet, set(fleet), {}, int(2 * t))
    assert [s for vid, s in issued if vid == "a"] == [6., -1., 12., 6., -1.]
    assert [s for vid, s in issued if vid == "b"] == [6., -1., 6., 6., -1.]
    assert dispatch.stats["restored_slot_steps"] == 1
    assert dispatch.stats["commanded_steps"] == 5
    assert not removed


def test_reservoir_only_beyond_receiving_junction(mask):
    calls = []
    api = SimpleNamespace(isStopped=lambda vid: vid == "service",
                          unsubscribe=lambda vid: calls.append(("unsubscribe", vid)),
                          remove=lambda vid: calls.append(("remove", vid)))
    conn = SimpleNamespace(vehicle=api, trafficlight=Lights())
    fleet = {v: v8.Vehicle(l, 1., s) for v, l, s in [
        ("approach", "core_0", 0), ("internal", ":J_0_0", 0), ("receiving", "r_0", 0),
        ("service", "out_0", 0), ("moving", "out_0", 4), ("stalled", "out_0", 0)]}
    for enabled in (False, True):
        cfg = dict(strategy="no_eco", advisory_start_s=2., advisory_end_s=10., step_length=.5,
                   virtual_downstream_reservoir=enabled)
        dispatch = v8.Commands(cfg, mask, None, v8.Intervention(), v8.SignalTrace(["T"]))
        before = {v: v8.Vehicle("r_0", 43., 4.) for v in ("service", "moving", "stalled")}
        assert not dispatch.step(conn, 3.5, before, set(), {}, 7)
        result = dispatch.step(conn, 4., fleet, set(), {}, 8)
        assert result == ({"stalled"} if enabled else set())
        assert dispatch.stats["reservoir_removals"] == int(enabled)
    assert calls == [("unsubscribe", "stalled"), ("remove", "stalled")]


def test_berlin_reservoir_requires_receiving_passage(berlin_mask):
    exit_lane = "4615063#2_0"
    assert exit_lane in berlin_mask["reservoir_exit_lanes"]
    receiving = next(lane for lane in berlin_mask["downstream_receiving_lanes"]
                     if exit_lane in berlin_mask["lane_successors"].get(lane, ()))
    removed = []
    conn = SimpleNamespace(vehicle=SimpleNamespace(isStopped=lambda _: False, unsubscribe=lambda _: None,
                                                   remove=removed.append),
                           trafficlight=Lights())
    cfg = dict(strategy="no_eco", advisory_start_s=0., advisory_end_s=10., step_length=.5,
               virtual_downstream_reservoir=True)
    dispatch = v8.Commands(cfg, berlin_mask, None, v8.Intervention(), v8.SignalTrace([]))
    assert not dispatch.step(conn, 1., {"prior": v8.Vehicle(receiving, 1., .3)}, set(), {}, 2)
    fleet = {vid: v8.Vehicle(exit_lane, .1, 0.) for vid in ("125513", "prior", "same_step")}
    transitions = {"same_step": [(receiving, .25), (exit_lane, .25)]}
    assert dispatch.step(conn, 1.5, fleet, set(), {}, 3, transitions) == {"prior", "same_step"}
    assert set(removed) == {"prior", "same_step"} and not dispatch.received
    assert not dispatch.step(conn, 2., {"125513": fleet["125513"]}, set(), {}, 4)


def test_live_berlin_reservoir_removal(berlin_mask, tmp_path):
    sim = pytest.importorskip("libsumo")
    import traci.constants as tc
    cfg = dict(step_length=.5, scoring_start_s=0., scoring_end_s=20., strategy="no_eco",
               advisory_start_s=0., advisory_end_s=20., virtual_downstream_reservoir=True)
    ledger = v8.LiveLedger(cfg, berlin_mask, tc)
    dispatch = v8.Commands(cfg, berlin_mask, None, v8.Intervention(), v8.SignalTrace([]))
    trips = tmp_path / "trips.xml"
    sim.start(["sumo", "-n", str(BERLIN_NET), "--step-length", ".5", "--no-step-log", "true",
               "--device.emissions.probability", "1", "--tripinfo-output", str(trips),
               "--no-warnings", "true"])
    try:
        sim.route.add("r", ["4615034#2", "4615063#2", "4615063#3"])
        sim.vehicle.add("probe", "r", departLane="0", departPos="115", departSpeed="8")
        for step in range(24):
            sim.simulationStep()
            vehicles = ledger.step(sim, step * .5, set())
            v = vehicles["probe"]
            removed = dispatch.step(sim, (step + 1) * .5, vehicles, ledger.passengers, {}, step + 1,
                                    ledger.transitions)
            if removed:
                break
            if step == 0:
                assert "probe" in dispatch.received
                sim.vehicle.setSpeedMode("probe", 0)
            sim.vehicle.setSpeed("probe", 0. if v.lane == "4615063#2_0" else 8.)
        assert removed == {"probe"} and dispatch.stats["reservoir_removals"] == 1
        assert v.lane == "4615063#2_0" and v.speed == 0
        for _ in range(10):
            now = sim.simulation.getTime()
            sim.simulationStep()
            assert not ledger.step(sim, now, removed)
            removed = set()
        assert not sim.vehicle.getIDList() and not sim.vehicle.getAllSubscriptionResults()
    finally:
        sim.close()
    ledger.finish_trips(trips, None)
    assert ledger.tripinfo_conservation["tracked_vehicles"] == 0
    assert ledger.tripinfo_conservation["within_0_2_percent"]
    for service in ledger.service.values():
        assert service["arrived"] == 0 and service["reservoir_removed"] == 1


def test_event_trace_requires_destination_before_launch(network, monkeypatch):
    monkeypatch.setattr(v8, "_start", lambda *args: pytest.fail("SUMO launched before validation"))
    cfg = dict(net_xml=network, controlled_edges=["core"], scoring_start_s=0., scoring_end_s=10.,
               export_event_trace=True)
    with pytest.raises(ValueError, match="export_event_trace=True requires out_json or an explicit file path"):
        v8.run_v8_simulation(cfg)


def test_live_event_trace_explicit_path_without_out_json(scenario, tmp_path):
    events = tmp_path / "events.json.gz"
    run = v8.run_v8_simulation(dict(scenario, export_event_trace=events))
    with gzip.open(events, "rt") as stream:
        assert json.load(stream)["Q_x"] == run["complete_clearance"]["Q_x"]


def test_live_advisory_trace_records_commands_and_abstentions(scenario, tmp_path):
    out = tmp_path / "arm.json"
    mask = v8.build_frozen_catchment(scenario["net_xml"], ["in"])
    result = v8.run_v8_simulation(dict(scenario, strategy="grg_v8", out_json=out, export_advisory_trace=True,
                                       expected_catchment_sha256=mask["catchment_sha256"], scoring_end_s=50.))
    with gzip.open(str(out) + ".advisory.json.gz", "rt") as stream:
        rows = json.load(stream)
    stats = result["advisory_telemetry"]
    assert len(rows) == stats["eligible_vehicle_steps"] > 0
    assert sum(r["cmd_speed_mps"] is not None for r in rows) == stats["commanded_steps"]
    assert any(r["abstention_reason"] for r in rows)
    assert all(r["veh_id"] == "gas" and not r["latch_state"] for r in rows)
    assert [r["t_s"] for r in rows] == sorted({r["t_s"] for r in rows})
    assert all((r["cmd_speed_mps"] is None) != (r["abstention_reason"] is None) for r in rows)


def test_suite_receives_physical_lane_state_and_empty_steps(mask):
    observations, commands = [], []

    class Suite:
        def __init__(self, strategy, **kwargs):
            self.telemetry = {}

        def step(self, states, step_idx, set_speed):
            observations.append(states)
            for s in states:
                set_speed(s.veh_id, 5.)

    module = SimpleNamespace(ApproachState=SimpleNamespace, V8ControllerSuite=Suite,
                             compute_movement_phase_windows=lambda *args: args)
    cfg = dict(strategy="grg_v8", seed=5, advisory_start_s=2., advisory_end_s=10., step_length=.5)
    api = SimpleNamespace(getNextTLS=lambda vid: [("T", 0, 25., "r")], getLeader=lambda *args: None,
                          setSpeed=lambda v, speed: commands.append((v, speed)))
    conn = SimpleNamespace(vehicle=api, trafficlight=Lights())
    dispatch = v8.Commands(cfg, mask, module, v8.Intervention(), v8.SignalTrace(["T"]))
    vehicles = {"a": v8.Vehicle("core_0", 50., 8., 12.), "q": v8.Vehicle("core_0", 60., 0.),
                "other": v8.Vehicle("core_1", 65., 0.), "out": v8.Vehicle("r_0", 5., 0.)}
    detectors = {"T": {"d": dict(lane_id="core_0", position_m=55., time_since_detection_s=1.)}}
    dispatch.step(conn, 2., vehicles, {"a"}, detectors, 4)
    vehicles["a"].lane = ":J_0_0"
    dispatch.step(conn, 2.5, vehicles, {"a"}, detectors, 5)
    s, = observations[0]
    assert s.queue_veh_ahead_same_lane == 1 and s.upstream_lane_occ_veh == 2
    assert s.receiving_lane_occ_veh == 1
    assert (s.upstream_lane_cap_veh, s.receiving_lane_cap_veh) == (10, 5)
    assert (s.detector_distance_m, s.detector_max_gap_s) == (5., 2.7)
    assert s.phase_remaining_s == 8.
    assert not observations[1] and commands == [("a", 5.), ("a", -1.)]


def test_only_grg_h_forecasts_direct_arrivals_and_free_receiving_exits(mask):
    from collections import defaultdict
    import v8_1_controllers_and_qualification as ctrl

    assert mask["lane_predecessors"]["core_0"] == ("u_0",)
    ego = v8.Vehicle("core_0", 10., 8., 12.)
    approaching = v8.Vehicle("u_0", 300., 6., 10.)
    leaving = v8.Vehicle("r_0", 24., 2.)
    lanes = defaultdict(list, {
        "core_0": [ego, v8.Vehicle("core_0", 50., 0.)],
        "u_0": [approaching, v8.Vehicle("u_0", 299., 8., 10.)],
        "u2_0": [v8.Vehicle("u2_0", 349., 12.)],  # Two hops away.
        "r_0": [leaving, v8.Vehicle("r_0", 10., 3.), v8.Vehicle("r_0", 18., 0.)],
    })
    conn = SimpleNamespace(vehicle=SimpleNamespace(getLeader=lambda *_: None))
    move = mask["movement_map"]["core_0", "T", 0]
    program = dict(type="static", phases=[dict(state="r", duration=10), dict(state="G", duration=8)], params={})

    def observe(strategy, subject):
        ctx = v8.DecisionContext(strategy, conn, 0., .5, "ego", subject, move, ("T", 0, 65., "r"),
                                  lanes, mask, {"T": {}})
        return v8._approach(ctrl, ctx, 0, 0., program, 10., 0., .25, {"ego": (0, None)}, {})

    frozen = observe("grg_v8", ego)
    assert frozen.forecast_upstream_peak_veh is frozen.forecast_receiving_peak_veh is None
    full = observe("grg_h_v8", ego)
    assert (full.forecast_upstream_peak_veh, full.forecast_receiving_peak_veh) == (3, 5)
    assert ctrl.V8ControllerSuite("grg_h_v8").compute_command(full) is None
    leaving.speed = 3.
    midblock = observe("grg_h_v8", approaching)
    assert (midblock.forecast_upstream_peak_veh, midblock.forecast_receiving_peak_veh) == (3, 4)
    lanes["u_0"].clear()
    lanes["r_0"].clear()
    lanes["core_0"] = [ego] + [v8.Vehicle("core_0", 0., 0.)] * 13
    move.update(upstream_cap_veh=15, receiving_cap_veh=30)
    grg, guarded = observe("grg_v8", ego), observe("grg_h_v8", ego)
    assert guarded.forecast_upstream_peak_veh == 15
    assert ctrl.V8ControllerSuite("grg_v8").compute_command(grg) is None
    assert ctrl.V8ControllerSuite("grg_h_v8").compute_command(guarded) is None


def test_live_phase_extension_and_default_clearance(scenario, tmp_path):
    spec = tmp_path / "cycle.json"
    spec.write_text(json.dumps(dict(type="restore_detector_call", tl_id="J", phase_index=0, t0=3., t1=8.)))
    scenario.pop("clearance_end_s")
    identity = v8.build_frozen_catchment(scenario["net_xml"], {"in"})["catchment_sha256"]
    result = v8.run_v8_simulation(dict(scenario, single_cycle_intervention=spec,
                                       expected_catchment_sha256=identity))
    first = result["detector_telemetry"]["phases"][0]
    assert first["termination"] == "INTERVENTION_EXTENDED"
    assert (first["start_s"], first["end_s"], first["duration_s"]) == (0., 8., 8.)
    assert result["advisory_telemetry"]["restored_phase_extensions"] == 1
    assert result["clearance_end_s"] == scenario["scoring_end_s"] + 1800
    assert result["clearance_actual_end_s"] < result["clearance_end_s"]


def _observer(net, lights=None, loops=None):
    conn = SimpleNamespace(trafficlight=lights or Lights(), simulation=SimpleNamespace(getTime=lambda: 0.),
                           inductionloop=loops or SimpleNamespace(getIDList=lambda: []))
    return v8.TrueSignalDischargeObserver(conn, net, .5, True)


def test_berlin_short_link_double_crossing_and_spatial_mass(tmp_path):
    path = tmp_path / "berlin.net.xml"
    path.write_text("""<net>
      <edge id="188283090#0"><lane id="188283090#0_0" length="50.53" speed="13.89"/></edge>
      <edge id=":first"><lane id=":first_0" length="1.98" speed="13.89"/></edge>
      <edge id="188283090#2"><lane id="188283090#2_0" length="0.20" speed="13.89"/></edge>
      <edge id=":second"><lane id=":second_0" length="54.09" speed="13.89"/></edge>
      <edge id="4790838#1"><lane id="4790838#1_0" length="40" speed="13.89"/></edge>
      <connection from="188283090#0" to="188283090#2" via=":first_0" tl="joinedS_325" linkIndex="13"/>
      <connection from="188283090#2" to="4790838#1" via=":second_0" tl="joinedS_325" linkIndex="0"/>
      <tlLogic id="joinedS_325"><phase duration="30" state="GrrrrrrrrrrrrG"/></tlLogic></net>""")
    net = v8.build_frozen_catchment(path, {"188283090#0"})
    prev = v8.Vehicle("188283090#0_0", 49.53, 10.)
    curr = v8.Vehicle(":second_0", 1.82, 10.)
    obs = _observer(net)
    signals = {"joinedS_325": "GrrrrrrrrrrrrG"}
    obs.step(-.5, {"v": prev}, signals)
    obs.step(0., {"v": curr}, signals)
    assert [e["t_s"] for e in obs.crossings] == pytest.approx([.100, .318])
    assert [e["movement_id"] for e in obs.crossings] == [
        "188283090#0_0|joinedS_325|13|188283090#2_0", "188283090#2_0|joinedS_325|0|4790838#1_0"]
    assert sum(obs.discharges["fixed_window"].values()) == 2
    import traci.constants as tc
    ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=0, scoring_end_s=60), net, tc)
    parts = ledger._segments(prev, curr)
    assert [d for _, d in parts] == pytest.approx([.100, .198, .020, .182])
    account = ledger.live["fixed_window"]
    for lane, dt in parts:
        account.add(lane, 1e6, 0, 0, 0, -1e3, dt)
    totals = account.totals()
    assert totals["core"]["co2_kg"] == pytest.approx(.298)
    assert totals["catchment_ring"]["regen_elec_kwh"] == pytest.approx(.202)
    assert totals["system_total"]["co2_kg"] == pytest.approx(.5)


def test_shared_signal_index_keeps_branch_counts_and_restoration_separate(network):
    tree = ET.parse(network)
    ET.SubElement(tree.getroot(), "connection", {"from": "core", "to": "s", "fromLane": "0",
                                                  "toLane": "0", "tl": "T", "linkIndex": "0"})
    tree.write(network)
    net = v8.build_frozen_catchment(network, {"core"})
    obs = _observer(net)
    cars = {k: v8.Vehicle("core_0", 74., 8., 12.) for k in ("a", "b")}
    obs.step(0., cars, {"T": "GGr"})
    obs.step(.5, {"a": v8.Vehicle(":J_0_0", 3., 8.), "b": v8.Vehicle("s_0", 3., 8.)}, {"T": "GGr"})
    assert obs.discharges["fixed_window"] == {"core_0|T|0|r_0": 1, "core_0|T|0|s_0": 1}
    sent = []
    api = SimpleNamespace(getNextTLS=lambda vid: [("T", 0, 1., "g")],
                          getNextLinks=lambda vid: [("s_0" if vid == "b" else "r_0",)],
                          setSpeed=lambda *args: sent.append(args))
    cfg = dict(strategy="no_eco", advisory_start_s=0., advisory_end_s=10., step_length=.5)
    hook = v8.Intervention(dict(type="restore_discharge_slot", movement_id="core_0|T|0|s_0", t0=0., t1=3.))
    dispatch = v8.Commands(cfg, net, None, hook, v8.SignalTrace(["T"]))
    dispatch.step(SimpleNamespace(vehicle=api, trafficlight=Lights()), 1., cars, set(cars), {}, 2)
    assert sent == [("b", 12.)]


def test_midblock_shared_signal_index_and_no_controlled_tls(network):
    tree = ET.parse(network)
    tree.find("connection[@from='u']").attrib.pop("tl")
    tree.find("connection[@from='side']").set("linkIndex", "0")
    ET.SubElement(tree.getroot(), "connection", {"from": "core", "to": "s", "fromLane": "0",
                                                  "toLane": "0", "tl": "T", "linkIndex": "0"})
    tree.write(network)
    net = v8.build_frozen_catchment(network, {"core", "short", "u2"})
    assert len(net["tls_link_movements"]["T", 0]) == 3
    signals = {"a": [("T", 0, 100., "r")], "b": [("T", 0, 100., "r")],
               "done": [], "away": [("other", 0, 50., "r")]}
    routes = {"a": ("core", "short", "side", "s"), "b": ("side", "u2", "u", "core", "s")}
    api = SimpleNamespace(getNextTLS=signals.get, getRouteIndex=lambda vid: 1, getRoute=routes.get)
    calls = []

    def observe(ctx):
        calls.append(ctx.movement["movement_id"])
        return None, "test"

    cfg = dict(strategy="test", advisory_start_s=0., advisory_end_s=10., step_length=.5)
    commands = v8.Commands(cfg, net, observe, v8.Intervention(), v8.SignalTrace(["T"]))
    fleet = {vid: v8.Vehicle("short_0" if vid == "a" else "u2_0", 10., 8.) for vid in signals}
    commands.step(SimpleNamespace(vehicle=api, trafficlight=Lights()), 1., fleet, set(fleet), {}, 2)
    assert calls == ["side_0|T|0|s_0", "core_0|T|0|s_0"]
    assert commands.stats["abstentions_per_guard"] == {"no_controlled_tls": 2, "test": 2}


def test_confirmed_gap_needs_native_active_detector_evidence(mask):
    lights = Lights()
    loops = SimpleNamespace(getIDList=lambda: ["core_0", "core_1"], getLaneID=lambda d: d,
                            getPosition=lambda d: 25., getTimeSinceDetection=lambda d: 2.7,
                            getLastStepOccupancy=lambda d: 0.)
    obs = _observer(mask, lights, loops)
    obs.step(0., {}, {"T": lights.state})
    lights.phase, lights.state = 1, "rrG"
    obs.step(8., {}, {"T": lights.state})
    phase, = obs.phases
    assert phase["termination"] == "GAP_OUT_CONFIRMED"
    assert phase["termination_evidence"]["core_0"] == {"time_since_last_detection": 2.7, "max_gap_s": 2.7}
    assert set(phase["termination_evidence"]) == {"core_0", "core_1"}


def _real_commands(mask, lights, trace=None, **opts):
    cfg = dict(strategy="grg_v8", advisory_start_s=0., advisory_end_s=60., step_length=.5, seed=30)
    cfg.update(opts)
    issued = []
    api = SimpleNamespace(getNextTLS=lambda vid: [("T", 0, 40., lights.state[0])],
                          getLeader=lambda *args: None, setSpeed=lambda *args: issued.append(args))
    dispatch = v8.Commands(cfg, mask, v8._controller(cfg, None), v8.Intervention(),
                           trace or v8.SignalTrace(["T"]))
    return dispatch, SimpleNamespace(trafficlight=lights, vehicle=api), issued


def _sensors():
    return {"T": {"d": dict(lane_id="core_0", position_m=45., time_since_detection_s=1., max_gap_s=3.)}}


def test_grg_h_dispatch_observes_empty_movements_and_records_latch_state(mask):
    from io import StringIO

    lights = Lights()
    dispatch, conn, issued = _real_commands(mask, lights, strategy="grg_h_v8")
    stream = dispatch.advisory_stream = StringIO()
    cars = {"a": v8.Vehicle("core_0", 35., 0., 13.89)}
    for i, signal in enumerate("rGrGrGrr"):
        lights.phase, lights.state = (1, "rrG") if signal == "r" else (0, "GGr")
        if i == 7:
            cars["a"].speed = 12.
        dispatch.step(conn, i * .5, cars if i < 3 or i == 7 else {}, {"a"}, _sensors(), i)
    rows = json.loads("[" + stream.getvalue() + "]")
    assert [r["t_s"] for r in rows] == [0., .5, 1., 3.5]
    assert rows[2]["latch_state"] and rows[2]["abstention_reason"] == "hysteresis_latch"
    assert not rows[-1]["latch_state"] and rows[-1]["cmd_speed_mps"] == 11.25
    assert rows[-1]["upstream_occ"] == 1 and rows[-1]["receiving_occ"] == 0
    assert issued == [("a", 11.25)]
    assert set(dispatch.suite._latches) == {m["movement_id"] for m in mask["movement_map"].values()}


def test_noisy_grg_does_not_accelerate_on_red(mask):
    lights = Lights()
    lights.phase, lights.state = 1, "rrG"
    dispatch, conn, issued = _real_commands(mask, lights, seed=3, speed_noise_mps=5.)
    cars = {"a": v8.Vehicle("core_0", 35., 12., 13.89)}
    assert 11.25 + random.Random(780).gauss(0., 5.) > 12.
    dispatch.step(conn, 1., cars, {"a"}, _sensors(), 2)
    lights.phase, lights.state = 0, "GGr"
    dispatch.step(conn, 1.5, cars, {"a"}, _sensors(), 3)
    assert issued == [("a", 12.), ("a", -1.)]


def test_secondary_detector_glosa_integration(mask):
    lights = Lights()
    lights.phase, lights.state = 1, "rrG"
    cars = {"a": v8.Vehicle("core_0", 35., 12., 13.89)}
    readings = _sensors()
    dispatch, conn, issued = _real_commands(mask, lights, strategy="glosa_di_v8")
    dispatch.step(conn, 1., cars, {"a"}, readings, 2)
    assert issued == [("a", pytest.approx(11.175))]
    readings["T"]["second"] = dict(lane_id="core_0", position_m=54.6, time_since_detection_s=1., max_gap_s=3.)
    dispatch.step(conn, 1.5, cars, {"a"}, readings, 3)
    assert issued[-1] == ("a", -1.)
    assert dispatch.stats["abstentions_per_guard"]["detector"] == 1


@pytest.mark.parametrize("suffix", [".json", ".json.gz"])
def test_four_repeated_signals_replay_with_native_grg(mask, tmp_path, suffix):
    path = tmp_path / ("recording" + suffix)
    lights = Lights()
    lights.state = "rrG"
    program = mask["tls_programs"]["T"]["0"]
    program["phases"] *= 4
    recorder = v8.SignalTrace(["T"], record=path)
    native, conn, original = _real_commands(mask, lights)
    cars = {"a": v8.Vehicle("core_0", 35., 12., 13.89)}
    for i in range(4):
        lights.phase, lights.switch = 2 * i + 1, i + 6.5
        lights.getSpentDuration = lambda tid: 3. + i
        recorder.observe(lights, i)
        native.step(conn, i + .5, cars, {"a"}, _sensors(), i)
    v8._write_json(path, recorder.rows)
    trace = v8.SignalTrace(["T"], replay=path)
    online = Lights()
    replay, conn, sent = _real_commands(mask, online, trace)
    for i in range(4):
        trace.apply(online, i)
        phase, age, logic, remaining = replay._timing(online, "T", i + .5)
        assert logic is program and (phase, age, remaining) == (2 * i + 1, 3. + i, 6.)
        replay.step(conn, i + .5, cars, {"a"}, _sensors(), i)
    assert sent == original == [("a", 11.25)] * 4
    assert replay.stats["eligible_red_steps"] == replay.stats["commanded_steps"] == 4
    assert replay.stats["empirical_advisory_rate"] == 1.
    assert not replay.stats["abstentions_per_guard"]


@pytest.mark.parametrize("braking", [1., 1.5])
def test_real_controller_config_and_reappearing_release(mask, braking):
    lights = Lights()
    lights.phase, lights.state = 1, "rrG"
    dispatch, conn, issued = _real_commands(mask, lights, b_c=braking, cmd_latency_s=.5,
                                             withhold_keep_prob=.62, headway_uncertainty_s=.3)
    assert dispatch.suite.headway_uncertainty_s == .3 and dispatch.suite.withhold_keep_prob == .62
    cars = {"a": v8.Vehicle("core_0", 35., 12., 13.89)}
    dispatch.step(conn, 2., cars, {"a"}, _sensors(), 4)
    assert not issued
    dispatch.step(conn, 2.5, cars, {"a"}, _sensors(), 5)
    assert issued == [("a", 12 - braking * .5)]
    dispatch.step(conn, 3., {}, {"a"}, _sensors(), 6)
    assert dispatch.active == {"a"}
    cars["a"].lane = "elsewhere_0"
    for i in (7, 8):
        dispatch.step(conn, i / 2, cars, {"a"}, _sensors(), i)
    assert issued[1:] == [("a", -1.)] and not dispatch.active


@pytest.mark.parametrize("diagnostic", [
    dict(replay_tls_trace="unused.json"), dict(virtual_downstream_reservoir=True),
    dict(single_cycle_intervention=dict(type="remove_single_cycle", t0=1., t1=2.))])
def test_no_eco_diagnostic_requires_baseline(network, diagnostic):
    cfg = dict(net_xml=network, controlled_edges=["core"], scoring_start_s=0., scoring_end_s=10., **diagnostic)
    with pytest.raises(ValueError, match="expected_catchment_sha256"):
        v8.run_v8_simulation(cfg)
    with pytest.raises(AssertionError, match="masks differ"):
        v8.run_v8_simulation(dict(cfg, expected_catchment_sha256="wrong"))


def test_negative_edge_cli_and_controller_options(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(v8, "run_v8_simulation", calls.append)
    edges = ["196520271", "-10098785#3"]
    params = tmp_path / "edges.json"
    params.write_text(json.dumps(edges))
    lines = tmp_path / "edges.txt"
    lines.write_text("\n".join(edges))
    for flags in (["--controlled-edges", *edges], ["--controlled-edges=" + ",".join(edges)],
                  ["--controlled-edges-csv=" + ",".join(edges)], ["--controlled-edges-file", str(params)],
                  ["--controlled-edges-file", str(lines)]):
        v8.main(["--sumocfg", "case.sumocfg", "--net-xml", "net.xml", "--out-json", "out.json",
                 "--scoring-start-s", "2", "--scoring-end-s", "10", *flags, "--b-c", "1",
                 "--cmd-latency-s", ".5", "--withhold-keep-prob", ".7", "--headway-uncertainty-s", ".3"])
        cfg = calls[-1]
        assert cfg["controlled_edges"] == edges and cfg["freeze_cohort_at_scoring_end"]
        assert (cfg["b_c"], cfg["cmd_latency_s"], cfg["withhold_keep_prob"], cfg["headway_uncertainty_s"]) == (
            1., .5, .7, .3)


def test_lane_suffix_follower_and_shared_v7_pool(mask):
    cars = {str(i): v8.Vehicle(f"core_{i % 2}", pos, speed)
            for i, (pos, speed) in enumerate(((28., 0.), (15., 1.), (15.5, 0.), (33., 3.),
                                                (15., 3.), (29., 0.), (6., 5.), (9., 0.)))}
    lanes, local, pool = v8._traffic_index(cars, mask, True)
    for vid, v in cars.items():
        peers = lanes[v.lane]
        follower = max((p for p in peers if p.pos < v.pos), key=lambda p: p.pos, default=None)
        assert local[vid] == (sum(p.speed < 2 and p.pos > v.pos + 1 for p in peers), follower)
        assert pool[vid] == (6.5 * len(cars) / 150, sum(p.speed < 2 and p.pos > v.pos + 1 for p in cars.values()))


@pytest.mark.parametrize("profile", v8.FLEET_PROFILES)
def test_live_split_lane_xml_and_grouped_edges(scenario, tmp_path, profile):
    nodes = ET.parse(tmp_path / "n.xml")
    ET.SubElement(nodes.getroot(), "node", id="far", x="-600", y="0")
    ET.SubElement(nodes.getroot(), "node", id="other", x="-300", y="-300")
    nodes.write(tmp_path / "n.xml")
    edges = ET.parse(tmp_path / "e.xml")
    ET.SubElement(edges.getroot(), "edge", {"id": "up", "from": "far", "to": "W", "numLanes": "2"})
    ET.SubElement(edges.getroot(), "edge", {"id": "bypass", "from": "W", "to": "other"})
    edges.write(tmp_path / "e.xml")
    (tmp_path / "c.xml").write_text(
        '<connections><connection from="up" to="bypass" fromLane="0" toLane="0"/>'
        '<connection from="up" to="in" fromLane="1" toLane="0"/></connections>')
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "-x", "c.xml", "-o", "test.net.xml"],
                   cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / "routes.xml").write_text(
        '<routes><vehicle id="main" depart="0" departLane="1"><route edges="up in out"/></vehicle>'
        '<vehicle id="other" depart="1" departLane="0"><route edges="up bypass"/></vehicle></routes>')
    result = v8.run_v8_simulation(dict(scenario, fleet_profile=profile))
    assert "up" in result["split_membership_edges"]
    for name in v8.WINDOWS:
        errors = result[name]["reconciliation"]
        assert max(errors["split_edge_self_rel_error"].values()) <= .002
        assert errors["within_0_2_percent"], errors
    fixed = result["fixed_window"]
    assert max(fixed["reconciliation"]["lane_grouped_edge_rel_error"].values()) < .002
    for zone in ("catchment_ring", "outside"):
        mass = fixed["emissions_live"][zone]
        xml = fixed["emissions_xml"][zone]
        if profile == "default":
            assert mass["co2_kg"] > 0
            assert mass == pytest.approx(xml, abs=1e-7)
        else:
            # laneData nets regeneration over the interval, live splits it each tick.
            assert mass["co2_kg"] > 0 or mass["net_elec_kwh"] != 0
            for key in v8.FIELDS[:5]:
                assert mass[key] == pytest.approx(xml[key], abs=1e-7)
    assert result["unresolved_lane_transitions"] == 0


def test_grouped_edge_reconciliation_catches_offsetting_errors(mask):
    account = v8.SpatialAccountant(mask, track_edges=True)
    account.add("u_0", 100, 0, 0, 0, 0)
    overall = account.totals()
    errors = v8.reconcile(overall, overall, account.by_edge, {"elsewhere": [100, 0, 0, 0, 0]})
    assert errors["co2_rel_error"] == 0.
    assert errors["lane_grouped_edge_rel_error"]["co2_kg"] == 2.
    assert not errors["within_0_2_percent"]


def test_quiet_split_edge_wrong_lane_under_2000_units_of_matched_traffic(mask):
    net = dict(mask, split_edges={"r"}, catchment_ring_lanes=mask["catchment_ring_lanes"] - {"r_1"})
    raw, wrong = (v8.SpatialAccountant(net, track_edges=True) for _ in range(2))
    for account, lane in ((raw, "r_0"), (wrong, "r_1")):
        account.add(lane, *([1.] * 5))
        account.add("elsewhere_0", *([2000.] * 5))
    result = v8.reconcile(wrong.totals(), raw.totals(), wrong.by_edge, raw.by_edge,
                          wrong.by_split_lane, raw.by_split_lane)
    assert result["emergency_stop_meandata_audit"]["ticks"] == 0
    assert max(result["split_lane_rel_error_v2"].values()) == pytest.approx(2 / 2001)
    assert result["split_edge_self_rel_error"] == result["split_edge_self_rel_error_v2"] == dict.fromkeys(
        v8.FIELDS[:5], 2.)
    assert not result["within_0_2_percent_v1"] and not result["within_0_2_percent_v2"]
    assert result["worst_split_edges"][0]["edge"] == "r"
    assert result["zone_self_rel_error"]["catchment_total"]["nox_g"] == 1.
    # Even without lane-level inputs, the small catchment must stand on its own.
    zones = v8.reconcile(wrong.totals(), raw.totals())
    assert zones["within_0_2_percent_v1"] and not zones["within_0_2_percent_v2"]
    assert zones["zone_self_rel_error_v2"]["catchment_ring"]["co2_kg"] == 1.
    assert zones["zone_self_rel_error_v2"]["catchment_ring"]["co_g"] == 1.


@pytest.mark.parametrize("flows", [(.001,), (1., -.999)])
def test_wrong_lane_net_electricity_rejected_even_under_regeneration(mask, flows):
    net = dict(mask, split_edges={"r"})
    live, xml = (v8.SpatialAccountant(net, track_edges=True) for _ in range(2))
    for wh in flows:
        live.add("r_1", 0., 0., 0., 0., wh)
    xml.add("r_0", 0., 0., 0., 0., .001)
    for account in (live, xml):
        account.add("u_0", 0., 0., 0., 0., 2.)
    rec = v8.reconcile(live.totals(), xml.totals(), live.by_edge, xml.by_edge,
                       live.by_split_lane, xml.by_split_lane)
    assert rec["emergency_stop_meandata_audit"]["ticks"] == 0
    for suffix in ("", "_v2"):
        assert rec["split_edge_self_rel_error" + suffix]["net_elec_kwh"] == pytest.approx(2.)
    assert rec["within_0_2_percent_v1"] is rec["within_0_2_percent_v2"] is False


def test_stop_lane_overcredit_cannot_hide_behind_a_busy_sibling(mask):
    net = dict(mask, split_edges={"r"})
    live, xml, dropped = (v8.SpatialAccountant(net, track_edges=True) for _ in range(3))
    for account, own, other in ((live, 1., 2000.), (xml, .1, 1999.9), (dropped, 1., 0.)):
        account.add("r_0", own, 0., 0., 0., 0.)
        account.add("r_1", other, 0., 0., 0., 0.)
    rec = v8.reconcile(live.totals(), xml.totals(), live.by_edge, xml.by_edge,
                       live.by_split_lane, xml.by_split_lane, estop_xml_drop=dropped,
                       tripinfo_conservation={"within_0_2_percent": True})
    assert rec["split_edge_self_rel_error_v2"]["co2_kg"] < .002
    assert rec["emergency_stop_meandata_audit"]["max_corrected_rel_error"] == pytest.approx(.1)
    assert rec["within_0_2_percent_v2"] is False


def test_berlin_stop_correction_cannot_dilute_uncorrected_sibling_transfer(berlin_mask):
    start, end, stop = berlin_mask["edge_lanes"]["312651886#2"]
    assert start in berlin_mask["catchment_3c_lanes"] and end not in berlin_mask["catchment_3c_lanes"]
    live, xml, dropped = (v8.SpatialAccountant(berlin_mask, track_edges=True) for _ in range(3))
    xml.add(start, 2., 0., 0., 0., 0.)
    live.add(end, 2., 0., 0., 0., 0.)
    for account in (live, dropped):
        account.add(stop, 3000., 0., 0., 0., 0.)
    trips = dict(n_vehicles_checked=2, max_vehicle_rel_error=0., max_rel_error=0., within_0_2_percent=True)
    rec = v8.reconcile(live.totals(), xml.totals(), live.by_edge, xml.by_edge,
                       live.by_split_lane, xml.by_split_lane, estop_xml_drop=dropped, tripinfo_conservation=trips)
    audit = rec["emergency_stop_meandata_audit"]
    assert rec["split_edge_self_rel_error_v2"]["co2_kg"] == pytest.approx(4 / 3002)
    assert audit["max_corrected_rel_error"] == 0.
    assert rec["within_0_2_percent_v2"] is False
    assert audit["max_uncorrected_sibling_rel_error"] == 2.


def test_split_and_zone_electricity_use_live_throughput_only_in_v2(mask):
    account = v8.SpatialAccountant(dict(mask, split_edges={"r"}), track_edges=True)
    for wh in (100., -99.999):
        account.add("r_0", 0., 0., 0., 0., wh)
    account.add("elsewhere_0", 0., 0., 0., 0., 10.)
    live = account.totals()
    xml = v8.SpatialAccountant(dict(mask, split_edges={"r"}), track_edges=True)
    xml.add("elsewhere_0", 0., 0., 0., 0., 10.)
    xml.add("r_0", 0., 0., 0., 0., .0009)
    result = v8.reconcile(live, xml.totals(), account.by_edge, xml.by_edge, account.by_split_lane, xml.by_split_lane)
    for suffix, denominator in (("", .0009), ("_v2", 199.999)):
        expected = pytest.approx(.0001 / denominator)
        assert result["split_edge_self_rel_error" + suffix]["net_elec_kwh"] == expected
        for zone in ("catchment_ring", "catchment_total"):
            assert result["zone_self_rel_error" + suffix][zone]["net_elec_kwh"] == expected
    assert not result["within_0_2_percent_v1"] and result["within_0_2_percent_v2"]
    assert result["worst_split_edges_v1"][0]["edge"] == "r" and not result["worst_split_edges"]
    failed = v8.reconcile(live, live, tripinfo_conservation={"within_0_2_percent": False})
    assert failed["within_0_2_percent_v1"] and not failed["within_0_2_percent"]


@pytest.mark.parametrize("reference,ok", [(.099, True), (-.1, False)])
def test_corrected_edge_lane_and_untouched_sibling_keep_signed_electric_loss(mask, reference, ok):
    net = dict(mask, split_edges={"r"})
    live, xml, dropped = (v8.SpatialAccountant(net, track_edges=True) for _ in range(3))
    for lane in ("r_0", "r_1"):
        for wh in (20.1, -20.):
            live.add(lane, 0., 0., 0., 0., wh)
        xml.add(lane, 0., 0., 0., 0., reference)
    for account in (live, xml):
        account.add("elsewhere_0", 0., 0., 0., 0., 1000.)
    for account in (live, dropped):
        account.add("r_0", 1., 0., 0., 0., 0.)
    rec = v8.reconcile(live.totals(), xml.totals(), live.by_edge, xml.by_edge,
                       live.by_split_lane, xml.by_split_lane, estop_xml_drop=dropped,
                       tripinfo_conservation={"within_0_2_percent": True})
    expected = pytest.approx(abs(.1 - reference) / 40.1)
    audit = rec["emergency_stop_meandata_audit"]
    assert rec["split_edge_self_rel_error_v2"]["net_elec_kwh"] == expected
    assert audit["max_corrected_rel_error"] == expected
    assert audit["max_uncorrected_sibling_rel_error"] == expected
    assert rec["within_0_2_percent_v2"] is ok


def test_per_vehicle_tripinfo_rejects_offsetting_errors_across_arrived_and_unfinished(mask, tmp_path, monkeypatch):
    import traci.constants as tc

    ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=0., scoring_end_s=10.), mask, tc)
    model = ledger.cycle_models["arrived"] = ("car", 1500., 2.1)
    ledger.arrivals["arrived"] = (1., [100., 0., 0., 0., 0.], v8.Vehicle("core_0", 44., 12.), False, None)
    ledger.lifetime["running"] = [90., 0., 0., 0., 0.]
    ledger.lifetime["zero"] = [0., 0., 0., 0., 1e-7]
    monkeypatch.setattr(ledger, "_model_rates", lambda tmp, by_class: [(by_class[model][0], [20., 0., 0., 0., 0.])])
    trips = tmp_path / "trips.xml"
    trips.write_text("<tripinfos>" + "".join(
        f'<tripinfo id="{vid}" arrivalLane="core_0" arrivalSpeed="12" arrivalPos="50">'
        f'<emissions CO2_abs="{mass}" NOx_abs="0" PMx_abs="0" CO_abs="0" electricity_abs="0"/>'
        '</tripinfo>' for vid, mass in [("arrived", 100), ("running", 100), ("zero", 0), ("removed", 400)]
    ) + "</tripinfos>")
    ledger.finish_trips(trips, None)
    check = ledger.tripinfo_conservation
    assert check["max_rel_error"] <= .002 and check["relative_error"]["co2_kg"] == 0.
    assert check["n_vehicles_checked"] == 3 and check["n_vehicles_failed"] == 2
    assert check["max_vehicle_rel_error"] == pytest.approx(.1)
    assert not check["within_0_2_percent"]


def test_completed_trip_emission_error_is_not_cancelled_by_arrival_residual(mask, tmp_path):
    import traci.constants as tc

    ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=0., scoring_end_s=10.), mask, tc)
    ledger.cycle_models["arrived"] = ("HBEFA4/PC_petrol_Euro-4", 1500., 2.1)
    ledger.arrivals["arrived"] = (1., [0.] * 5, v8.Vehicle("core_0", 44., 12.), False, None)
    trips = tmp_path / "trips.xml"
    trips.write_text('<tripinfos><tripinfo id="arrived" arrivalLane="core_0" arrivalSpeed="12" arrivalPos="50">'
                     '<emissions CO2_abs="0" NOx_abs="0" PMx_abs="0" CO_abs="0" electricity_abs="0"/>'
                     '</tripinfo></tripinfos>')
    ledger.finish_trips(trips, None)
    check = ledger.tripinfo_conservation
    assert check["live_lifetime"]["CO2_abs"] > 0 == check["tripinfo_total"]["CO2_abs"]
    assert check["relative_error"]["co2_kg"] > .002 and not check["within_0_2_percent"]


@pytest.mark.parametrize("dt", [1., .5])
@pytest.mark.parametrize("target,depart,arrival_pos,sampled", [
    ("-1", 7., 99., 9.3),   # From 97 m, the last tick contributes 0.3 s.
    ("-1", 9.5, 99., 9.),   # The front reaches 99.5 m and stays on the lane all tick.
    ("50", 2., 50., 5.),    # The front reaches 52 m.
    ("max", 7., 100., 9.3),
])
def test_live_arrival_position(scenario, tmp_path, dt, target, depart, arrival_pos, sampled):
    libsumo = pytest.importorskip("libsumo")
    # Only up_1 feeds the controlled approach. up_0 is in the outside zone.
    (tmp_path / "e.xml").write_text(
        '<edges><edge id="up" from="W" to="S" numLanes="2" length="100"/>'
        '<edge id="bypass" from="S" to="E"/><edge id="in" from="S" to="J" length="100"/>'
        '<edge id="out" from="J" to="N"/></edges>')
    (tmp_path / "c.xml").write_text(
        '<connections><connection from="up" to="bypass" fromLane="0" toLane="0"/>'
        '<connection from="up" to="in" fromLane="1" toLane="0"/></connections>')
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "-x", "c.xml", "-o", "test.net.xml"],
                   cwd=tmp_path, check=True, capture_output=True)
    net = v8.build_frozen_catchment(scenario["net_xml"], {"in"})
    assert "up" in net["split_edges"] and "up_0" in net["outside_lanes"]
    vehicles = "".join(
        f'<vehicle id="{edge}" type="car" depart="0" departLane="0" departSpeed="10" '
        f'departPos="{depart}" arrivalPos="{target}"><route edges="{edge}"/></vehicle>'
        for edge in ("in", "up"))
    (tmp_path / "routes.xml").write_text(
        '<routes><vType id="car" sigma="0" speedFactor="1" maxSpeed="10" '
        f'emissionClass="HBEFA4/PC_petrol_Euro-6ab"/>{vehicles}</routes>')
    cfg = dict(scenario, begin_s=0., scoring_start_s=0., scoring_end_s=12., clearance_end_s=12., step_length=dt)
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        assert sim is libsumo
        ledger = v8.LiveLedger(cfg, net, tc)
        initial = v8._stats(sim.simulation)
        for i in range(int(12 / dt)):
            sim.simulationStep()
            ledger.step(sim, dt * i, set())
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    trips = tmp_path / "trips.xml"
    assert set(ledger.arrivals) == {"in", "up"}
    for trip in ET.parse(trips).iter("tripinfo"):
        assert float(trip.get("arrivalPos")) == arrival_pos
        assert float(trip.get("arrivalSpeed")) == 10.
    ledger.finish_trips(trips, None)
    check = ledger.tripinfo_conservation
    assert check["n_vehicles_checked"] == 2 and check["n_vehicles_failed"] == 0
    assert max(check["max_rel_error"], check["max_vehicle_rel_error"]) < 1e-6
    for name in v8.WINDOWS:
        path = tmp_path / (name + ".xml")
        live = ledger.live[name]
        edges = ET.parse(path)
        lanes = ET.parse(path.with_suffix(".lanes.xml"))
        for row, values in ((edges.find(".//edge[@id='in']"), live.by_edge["in"]),
                            (edges.find(".//edge[@id='up']"), live.by_edge["up"]),
                            (lanes.find(".//lane[@id='up_0']"), live.by_split_lane["up_0"])):
            assert float(row.get("sampledSeconds")) == pytest.approx(sampled, abs=1e-10)
            assert values[:5] == pytest.approx([float(row.get(k)) for k in v8.XML_FIELDS], rel=1e-6)
        rec = ledger.window(name, initial, final, 12., path, 2)["reconciliation"]
        assert max(rec["zone_self_rel_error_v2"]["outside"].values()) < 1e-6
        assert rec["within_0_2_percent_v1"] and rec["within_0_2_percent_v2"]


@pytest.mark.parametrize("legacy_speed", [False, True])
@pytest.mark.parametrize("prev,arrival,corrupt", [
    (8.09, 7.97878691, False), (8.0900003, 7.9787874, False), (8.09, 7.97878691, True),
])
def test_live_delivery_arrival_at_hbefa4_cutoff(scenario, tmp_path, prev, arrival, corrupt, legacy_speed):
    cfg = dict(scenario, begin_s=0., scoring_start_s=0., scoring_end_s=2., clearance_end_s=2., step_length=.5)
    net = v8.build_frozen_catchment(cfg["net_xml"], {"in"})
    (tmp_path / "routes.xml").write_text(
        '<routes><vType id="van" vClass="delivery" emissionClass="HBEFA4/LCV_diesel_N1-III_Euro-6ab"/>'
        f'<vehicle id="v" type="van" depart="0" departSpeed="{prev}" departPos="7" arrivalPos="14">'
        '<route edges="in"/></vehicle></routes>')
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        ledger = v8.LiveLedger(cfg, net, tc)
        for k, speed in enumerate((None, prev, arrival, None)):
            if speed is not None:
                sim.vehicle.setSpeedMode("v", 0)
                sim.vehicle.setSpeed("v", speed)
            sim.simulationStep()
            ledger.step(sim, .5*k, set())
    finally:
        sim.close()
    trips = tmp_path / "trips.xml"
    xml = ET.parse(trips)
    trip = xml.find("tripinfo")
    assert trip.get("arrivalSpeed") == f"{arrival:.10f}"
    prior = ledger.arrivals["v"][1]
    assert (float(trip.find("emissions").get("CO2_abs")) == round(prior[0], 10)) == (arrival < 7.978787)
    if legacy_speed:
        # Both sides of the fuel cutoff were serialized as the same speed in six-decimal tripinfo.
        assert f"{arrival:.6f}" == "7.978787"
        trip.set("arrivalSpeed", f"{arrival:.6f}")
    if corrupt:
        trip.find("emissions").set("NOx_abs", str(prior[1] * 1.01))
    if legacy_speed or corrupt:
        xml.write(trips)
    ledger.finish_trips(trips, None)
    report = ledger.tripinfo_conservation
    assert report["n_vehicles_checked"] == 1
    assert report["fuel_cutoff_bracket_matches"] == int(legacy_speed and not corrupt)
    assert report["n_vehicles_failed"] == int(corrupt)
    assert report["within_0_2_percent"] is not corrupt
    assert (report["max_vehicle_rel_error"] <= .002) is not corrupt


def test_same_step_collision_reinsertion_has_no_stop_line_crossing(mask):
    import traci.constants as tc

    ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=0., scoring_end_s=10.), mask, tc)
    ledger.previous["v"] = v8.Vehicle("core_1", 50., 8.)
    ledger.lifetime["v"] = [0.] * 5
    ledger.cycle_models["v"] = ("car", 1500., 2.1)
    obs = _observer(mask)
    obs.step(0., ledger.previous, {"T": "GGr"})
    obs.queued.add("v")
    # A direct core_1 -> r_1 move would look like a green-light discharge,
    # but the collider actually stopped short of the line and was transferred.
    crash = SimpleNamespace(collider="v", lane="core_1", pos=51., colliderSpeed=2.)
    sim = SimpleNamespace(getDepartedIDList=tuple, getArrivedIDList=tuple, getPendingVehicles=tuple,
                          getStartingTeleportIDList=lambda: ["v"], getEndingTeleportIDList=lambda: ["v"],
                          getCollisions=lambda: [crash])
    row = dict.fromkeys(ledger.variables, 0.)
    row.update({tc.VAR_LANE_ID: "r_1", tc.VAR_LANEPOSITION: 2., tc.VAR_SPEED: 8.})
    api = SimpleNamespace(getAllSubscriptionResults=lambda: {"v": row}, getNextLinks=lambda _: [])
    vehicles = ledger.step(SimpleNamespace(simulation=sim, vehicle=api), .5, set(), obs.queued)
    assert vehicles["v"].lane == "r_1" and "v" not in ledger.transitions
    assert not ledger.incomplete and ledger.teleported_vehicle_ticks == 1
    obs.step(.5, vehicles, {"T": "GGr"}, ledger.transitions)
    assert not obs.crossings and not any(obs.discharges.values())
    assert not obs.current["T"]["Q_x"] and "v" not in obs.queued


@pytest.mark.parametrize("teleport", [True, False])
def test_unfinished_unobserved_movement_fails_even_with_matching_tripinfo(mask, tmp_path, teleport):
    import traci.constants as tc

    ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=0., scoring_end_s=10.), mask, tc)
    ledger.previous["v"] = v8.Vehicle("core_0", 40., 8.)
    ledger.lifetime["v"] = [100., 0., 0., 0., 0.]
    sim = SimpleNamespace(getDepartedIDList=tuple, getArrivedIDList=tuple, getPendingVehicles=tuple,
                          getStartingTeleportIDList=lambda: ["v"] if teleport else [],
                          getEndingTeleportIDList=tuple, getCollisions=tuple)
    row = {tc.VAR_LANE_ID: "", tc.VAR_SPEED: 0., tc.VAR_STOPSTATE: 0}
    api = SimpleNamespace(getAllSubscriptionResults=lambda: {"v": row})
    ledger.step(SimpleNamespace(simulation=sim, vehicle=api), .5, set())
    trips = tmp_path / "trips.xml"
    trips.write_text('<tripinfos><tripinfo id="v"><emissions CO2_abs="100" NOx_abs="0" PMx_abs="0" '
                     'CO_abs="0" electricity_abs="0"/></tripinfo></tripinfos>')
    ledger.finish_trips(trips, None)
    report = ledger.tripinfo_conservation
    assert ledger.incomplete == {"v"} and ledger.invalid == 1
    assert report["incomplete_teleported_vehicles"] == int(teleport)
    assert report["unfinished_vehicles"] == 1 and report["max_rel_error"] == 0.
    assert not report["within_0_2_percent"]


@pytest.mark.parametrize("blocked,terminal,start", [
    (False, False, 0.), (True, False, 0.), (False, True, 0.), (True, False, 2.),
])
def test_live_collision_motion_absence_and_reinsertion(scenario, tmp_path, blocked, terminal, start):
    tree = ET.parse(scenario["net_xml"])
    tree.find(".//edge[@id='out']/lane").set("length", "12")
    tree.write(scenario["net_xml"])
    route = "in" if terminal else "in out"
    block = ('<vehicle id="block" depart="0" type="zero" departPos="6"><route edges="out"/></vehicle>'
             if blocked else "")
    (tmp_path / "routes.xml").write_text(
        '<routes><vType id="zero" emissionClass="Zero"/><vType id="p" emissionClass="HBEFA4/PC_petrol_Euro-6ab"/>'
        f'<route id="r" edges="{route}"/><vehicle id="lead" depart="0" type="zero" departPos="50" route="r"/>'
        f'<vehicle id="v" type="p" depart="0" departPos="40" route="r"/>{block}</routes>')
    probe = tmp_path / "ticks.add.xml"
    probe.write_text('<additional><edgeData id="probe" type="emissions" withInternal="true" period=".5" '
                     'excludeEmpty="true" file="ticks.xml"/></additional>')
    cfg = dict(scenario, begin_s=0., scoring_start_s=start, scoring_end_s=6., clearance_end_s=10.,
               step_length=.5, extra_additional_files=[probe])
    net = v8.build_frozen_catchment(cfg["net_xml"], {"in"})
    assert "out" not in net["split_edges"]
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        ledger = v8.LiveLedger(cfg, net, tc)
        for k in range(20):
            if k * .5 == start:
                initial = v8._stats(sim.simulation)
            if k == 1:
                sim.vehicle.setSpeed("lead", 0.)
                sim.vehicle.setSpeedMode("v", 0)
                sim.vehicle.setSpeed("v", 16.)
                if blocked:
                    sim.vehicle.setSpeed("block", 0.)
            if k == 8 and blocked:
                sim.vehicle.setSpeed("block", -1.)
            sim.simulationStep()
            ledger.step(sim, k * .5, set())
            if k == 1:
                assert set(sim.simulation.getCollidingVehiclesIDList()) == {"v", "lead"}
                assert tuple(sim.simulation.getStartingTeleportIDList()) == ("v",)
            if k == 11:
                fixed = v8._stats(sim.simulation)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    ticks = {float(row.get("begin")): sum(float(e.get("CO2_abs")) for e in row.iter("edge"))
             for row in ET.parse(tmp_path / "ticks.xml").iter("interval")}
    assert ticks[.5] == pytest.approx(55155.65168)
    if blocked:
        assert all(ticks[t] == 0 for t in ticks if .5 < t <= 6.) and ticks[6.5] > 0.
    ledger.finish_trips(tmp_path / "trips.xml", None)
    assert ledger.teleported_vehicle_ticks == (12 if blocked else 1)
    assert ledger.invalid == ledger.unobserved_arrivals == ledger.unresolved_transitions == 0
    assert ledger.tripinfo_conservation["within_0_2_percent"]
    for name, snap, end in zip(v8.WINDOWS, (fixed, final), (6., 10.)):
        window = ledger.window(name, initial, snap, end, tmp_path / (name + ".xml"), cfg["_cohort_due_count"])
        service = window["service_ledger"]
        assert initial["collisions_total"] == initial["teleports_total"] == int(start > 0.)
        assert service["collisions_total"] == service["teleports_total"] == int(start == 0.)
        assert service["cohort_conservation_ok"]
        assert window["mfd_anomalies_count"] == 0
        rec = window["reconciliation"]
        assert "teleport_lane_delta" not in rec
        if start and name == "complete_clearance":
            # Only the probe was active when the vehicle entered out virtually.
            assert not rec["within_0_2_percent_v1"]
            restored = sum(mass for t, mass in ticks.items() if t > 6.) * 1e-6
            assert rec["zero_time_lane_entries"]["co2_kg"] == pytest.approx(restored)
        assert rec["within_0_2_percent_v2"]


def test_live_teleport_reminder_on_downstream_emergency_stop(scenario, tmp_path):
    # Only out_1 reaches the short red approach, but out_0 owns the reminder.
    (tmp_path / "e.xml").write_text(
        '<edges><edge id="in" from="W" to="S"/><edge id="out" from="S" to="E" numLanes="2" length="7"/>'
        '<edge id="short" from="E" to="J" length="0.73"/><edge id="far" from="J" to="N"/></edges>')
    (tmp_path / "c.xml").write_text(
        '<connections><connection from="in" to="out" fromLane="0" toLane="1"/>'
        '<connection from="out" to="short" fromLane="1" toLane="0"/>'
        '<connection from="short" to="far" fromLane="0" toLane="0"/></connections>')
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "-x", "c.xml", "--no-internal-links",
                    "-o", "test.net.xml"], cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / "routes.xml").write_text(
        '<routes><route id="r" edges="in out short far"/><vehicle id="lead" depart="0" departPos="50" route="r"/>'
        '<vehicle id="v" depart="0" departPos="40.005" route="r"/></routes>')
    cfg = dict(scenario, begin_s=0., scoring_start_s=0., scoring_end_s=1.5, clearance_end_s=2., step_length=.5)
    net = v8.build_frozen_catchment(cfg["net_xml"], {"short"})
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        ledger = v8.LiveLedger(cfg, net, tc)
        initial = v8._stats(sim.simulation)
        sim.trafficlight.setRedYellowGreenState("J", "r")
        for k in range(4):
            if k == 1:
                sim.vehicle.setSpeed("lead", 0.)
                sim.vehicle.setSpeedMode("v", 0)
                sim.vehicle.setSpeed("v", 5.)
            if k == 2:
                sim.vehicle.setSpeedMode("v", 16)
                sim.vehicle.setSpeed("v", 12.)
            if k == 3:
                sim.vehicle.setSpeedMode("v", 31)
                sim.vehicle.setSpeed("v", -1.)
            sim.simulationStep()
            car = ledger.step(sim, k * .5, set())["v"]
            if k == 1:
                assert (car.lane, car.teleport_reminder) == ("out_1", "out_0")
            if k == 2:
                assert (car.lane, car.pos, car.speed) == ("short_0", .73, 0.)
                fixed = v8._stats(sim.simulation)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    ledger.finish_trips(tmp_path / "trips.xml", None)
    assert ledger.tripinfo_conservation["within_0_2_percent"]
    for name, snap, end in zip(v8.WINDOWS, (fixed, final), (1.5, 2.)):
        path = tmp_path / (name + ".xml")
        window = ledger.window(name, initial, snap, end, path, cfg["_cohort_due_count"])
        service = window["service_ledger"]
        assert service["collisions_total"] == service["teleports_total"] == 1
        raw = {}
        v8.read_edge_emissions(path, net, split_lane_totals=raw)
        live = ledger.live[name].by_split_lane
        assert live["out_0"][0] == 0.
        assert raw["out_0"][0] > live["out_1"][0] > 0.
        rec = window["reconciliation"]
        assert rec["emergency_stop_meandata_audit"]["entry_ticks"] == 1
        delta = rec["teleport_lane_delta"]
        assert [delta["out_1"][key] for key in v8.XML_FIELDS] == pytest.approx(raw["out_0"])
        assert delta["out_1"] == {key: -value for key, value in delta["out_0"].items()}
        assert rec["within_0_2_percent_v2"]


@pytest.mark.parametrize("case,length", [
    ("lateral", 227.37), ("electric", 227.37), ("blocked", 12.), ("short_exit", 13.01), ("arrival", 227.37),
    ("short_arrival", 5.01),
])
def test_live_collision_split_lane_reminder(scenario, tmp_path, case, length):
    # Only out_1 connects to far. SUMO activates out_0's detector before
    # selecting the physical lane, even when insertion must wait a step.
    (tmp_path / "e.xml").write_text(
        '<edges><edge id="in" from="W" to="J"/><edge id="side" from="S" to="J"/>'
        f'<edge id="out" from="J" to="E" numLanes="2" length="{length}"/>'
        '<edge id="north" from="J" to="N"/><edge id="far" from="E" to="N"/></edges>')
    (tmp_path / "c.xml").write_text(
        '<connections><connection from="in" to="out" fromLane="0" toLane="1"/>'
        '<connection from="side" to="north" fromLane="0" toLane="0"/>'
        '<connection from="out" to="far" fromLane="1" toLane="0"/></connections>')
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "-x", "c.xml", "-o", "test.net.xml"],
                   cwd=tmp_path, check=True, capture_output=True)
    blocked = case == "blocked"
    direct = case in ("arrival", "short_arrival")
    route, block, arrival = "in out far", "", ""
    if blocked:
        block = ('<vehicle id="block" type="zero" depart="0" departLane="1" departPos="6">'
                 '<route edges="out"/></vehicle>')
    elif direct:
        # Both lanes can finish the route. Occupy out_0 to make out_1 freer.
        route, arrival = "in out", 'arrivalPos="12"' if case == "arrival" else 'arrivalPos="max"'
        pos = 160 if case == "arrival" else 4
        block = (f'<vehicle id="block" type="zero" depart="0" departLane="0" departPos="{pos}">'
                 '<route edges="out"/></vehicle>')
    emission = "HBEFA4/PC_BEV" if case == "electric" else "HBEFA4/PC_petrol_Euro-6ab"
    (tmp_path / "routes.xml").write_text(
        f'<routes><vType id="zero" emissionClass="Zero"/><vType id="p" emissionClass="{emission}"/>'
        f'<route id="r" edges="{route}"/><vehicle id="lead" type="p" depart="0" departPos="50" route="r"/>'
        f'<vehicle id="v" type="p" depart="0" departPos="40.005" route="r" {arrival}/>{block}</routes>')
    cfg = dict(scenario, begin_s=0., scoring_start_s=0., scoring_end_s=6., clearance_end_s=10., step_length=.5)
    net = v8.build_frozen_catchment(cfg["net_xml"], {"in"})
    assert "out" in net["split_edges"] and "out_0" in net["outside_lanes"]
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    inserted = 2 if blocked else 1
    lateral = case in ("lateral", "electric")
    expected = [0.] * 5
    try:
        ledger = v8.LiveLedger(cfg, net, tc)
        initial = v8._stats(sim.simulation)
        for k in range(20):
            if k == 1:
                sim.vehicle.setSpeed("lead", 0.)
                sim.vehicle.setLaneChangeMode("v", 0)
                sim.vehicle.setSpeedMode("v", 0)
                sim.vehicle.setSpeed("v", 5.)
                if blocked or case == "short_arrival":
                    sim.vehicle.setSpeed("block", 0.)
            if blocked and k == 2:
                sim.vehicle.setSpeedMode("block", 0)
                sim.vehicle.setSpeed("block", 16.)
            if k == inserted + 1:
                sim.vehicle.setSpeed("v", 16.)
            if case == "electric" and k == 3:
                sim.vehicle.setSpeed("v", 13.)
            if lateral and k in (5, 7):
                sim.vehicle.changeLane("v", 0 if k == 5 else 1, 1.)
            sim.simulationStep()
            cars = ledger.step(sim, k * .5, set())
            if k == inserted:
                assert tuple(sim.simulation.getEndingTeleportIDList()) == ("v",)
                assert cars["v"].lane == "out_1" and cars["v"].pos == 5.
                assert cars["v"].teleport_reminder == "out_0"
                assert "v" not in ledger.transitions
            if lateral and k in (5, 7):
                assert cars["v"].lane == ("out_0" if k == 5 else "out_1")
            # Longitudinal sampling precedes the lateral move. The 12 m edge
            # has 7 m left at reinsertion. The 0.01 m exit is dropped by SUMO.
            if direct and k == 2:
                assert "v" in ledger.arriving
            elif k == inserted + 1 or (lateral and 2 < k <= 5):
                dt = 7. / 16. if blocked else .5
                sample = sim.vehicle.getSubscriptionResults("v")
                if case == "electric" and k == 3:
                    assert sample[tc.VAR_ELECTRICITYCONSUMPTION] < 0.
                for i, key in enumerate(ledger.rates):
                    expected[i] += dt * sample[key]
            if k == 11:
                fixed = v8._stats(sim.simulation)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    ledger.finish_trips(tmp_path / "trips.xml", None)
    assert ledger.teleported_vehicle_ticks == inserted and not ledger.incomplete_teleports
    assert ledger.tripinfo_conservation["within_0_2_percent"] is True
    for name, snap, end in zip(v8.WINDOWS, (fixed, final), (6., 10.)):
        path = tmp_path / (name + ".xml")
        window = ledger.window(name, initial, snap, end, path, cfg["_cohort_due_count"])
        service = window["service_ledger"]
        assert service["collisions_total"] == service["teleports_total"] == 1
        assert service["cohort_conservation_ok"]
        raw = {}
        v8.read_edge_emissions(path, net, split_lane_totals=raw)
        live = ledger.live[name].by_split_lane
        if case == "arrival":
            assert raw["out_0"][0] > 0. and live["out_0"][0] == 0.
            assert raw["out_0"] == pytest.approx(live["out_1"][:5])
        else:
            assert raw["out_0"] == pytest.approx([x + d for x, d in zip(live["out_0"], expected)])
        rec = window["reconciliation"]
        assert rec["within_0_2_percent_v1"] is False
        assert ("submillisecond_lane_exits" in rec) == (case in ("short_exit", "short_arrival"))
        if case == "short_arrival":
            # The final 0.01 m at 16 m/s takes 0.000625 s. Neither detector samples it.
            assert "teleport_lane_delta" not in rec
            assert live["out_1"][0] > 0.
            assert ledger.short_exit_drop[name].by_split_lane["out_1"][:5] == pytest.approx(live["out_1"][:5])
        else:
            delta = rec["teleport_lane_delta"]
            assert delta["out_1"] == {key: -value for key, value in delta["out_0"].items()}
            assert delta["out_1"]["electricity_abs" if case == "electric" else "CO2_abs"] > 0.
        assert rec["emergency_stop_meandata_audit"]["max_corrected_rel_error"] <= 1e-6
        assert max(rec["lane_grouped_edge_rel_error_v2"].values()) <= 1e-6
        assert max(rec["split_lane_rel_error_v2"].values()) <= 1e-6
        assert max(rec["split_edge_self_rel_error_v2"].values()) <= 1e-6
        assert rec["within_0_2_percent_v2"] is True

    if case == "lateral":
        # The measured transfer cannot absorb an unrelated sibling error.
        live = ledger.live["complete_clearance"]
        live.add("out_0", 500., 0., 0., 0., 0.)
        live.add("out_1", -500., 0., 0., 0., 0.)
        bad = ledger.window("complete_clearance", initial, final, 10., tmp_path / "complete_clearance.xml",
                            cfg["_cohort_due_count"])["reconciliation"]
        assert bad["teleport_lane_delta"] == delta
        assert bad["within_0_2_percent_v2"] is False


def test_live_grg_native_and_replayed_decisions_match(scenario, tmp_path):
    scenario["scoring_end_s"] = 50.  # Includes both the red-to-green and green-to-red boundaries.
    net = ET.parse(scenario["net_xml"])
    tl = net.find("tlLogic")
    link = int(net.find("connection[@from='in'][@to='out']").get("linkIndex"))
    red, green = (next(p.get("state") for p in tl.findall("phase") if p.get("state")[link] in states)
                  for states in ("rR", "gG"))
    tl.set("type", "static")
    tl[:] = []
    for _ in range(4):
        ET.SubElement(tl, "phase", duration="30", state=red)
        ET.SubElement(tl, "phase", duration="12", state=green)
    net.write(scenario["net_xml"])
    trace = tmp_path / "tls.json"
    baseline = v8.run_v8_simulation(dict(scenario, record_tls_trace=trace))
    cfg = dict(scenario, strategy="grg_v8", expected_catchment_sha256=baseline["catchment_sha256"])
    native = v8.run_v8_simulation(cfg)
    replay = v8.run_v8_simulation(dict(cfg, replay_tls_trace=trace))
    assert native["advisory_telemetry"]["commanded_steps"] > 0
    assert native["advisory_telemetry"] == replay["advisory_telemetry"]
    assert native["detector_telemetry"]["Q_x"] == replay["detector_telemetry"]["Q_x"]
    def intervals(run):
        return [(p["phase_index"], p["start_s"], p["end_s"]) for p in run["detector_telemetry"]["phases"]]
    assert intervals(native) == intervals(replay)
    assert replay["complete_clearance"]["emissions_live"]["system_total"] == pytest.approx(
        native["complete_clearance"]["emissions_live"]["system_total"])


def test_grg_restoration_never_accelerates_on_red_or_yellow(mask):
    lights = Lights()
    cfg = dict(strategy="grg_v8", seed=3, advisory_start_s=0., advisory_end_s=10., step_length=.5)
    hook = v8.Intervention(dict(type="restore_discharge_slot", movement_id="core_0|T|0|r_0", t0=1., t1=8.))
    dispatch = v8.Commands(cfg, mask, v8._controller(cfg, None), hook, v8.SignalTrace(["T"]))
    cars = {"a": v8.Vehicle("core_0", 60., 8., 12.)}
    issued = []
    api = SimpleNamespace(getNextTLS=lambda vid: [("T", 0, 15., lights.state[0])],
                          getLeader=lambda *args: None, setSpeed=lambda vid, speed: issued.append(speed))
    conn = SimpleNamespace(trafficlight=lights, vehicle=api)
    mask["tls_programs"]["T"]["0"]["phases"].append(dict(state="yyr", duration=3., minDur=3., maxDur=3.))
    for step, (phase, state) in enumerate([(1, "rrG"), (2, "yyr"), (0, "GGr")], 2):
        lights.phase, lights.state = phase, state
        dispatch.step(conn, step * .5, cars, {"a"}, _sensors(), step)
    assert issued == [7.25, -1., 12.]
    assert dispatch.stats["restored_slot_steps"] == 1


def test_live_frozen_clearance_mixed_routes_and_isolated_summary(scenario, tmp_path):
    cfg = scenario["sumocfg"]
    cfg.write_text('<configuration><input><net-file value="test.net.xml"/>'
                   '<route-files value="cars.rou.gz,service.rou.xml"/></input>'
                   '<processing><route-steps value="200"/></processing>'
                   '<output><summary-output value="shared-summary.xml"/></output></configuration>')
    with gzip.open(tmp_path / "cars.rou.gz", "wt") as routes:
        routes.write('<routes><route id="r" edges="in out"/>'
                     '<vehicle id="before_begin" depart="0" route="r"/>'
                     '<vehicle id="warm" depart="3" route="r"/>'
                     '<vehicle id="due" depart="249.5" route="r"/>'
                     '<vehicle id="boundary" depart="250" route="r"/>'
                     '<vehicle id="post" depart="251" route="r"/></routes>')
    (tmp_path / "service.rou.xml").write_text(
        '<routes><route id="s" edges="side north"/>'
        '<flow id="line" begin="0" end="375" period="125" route="s"/></routes>')
    events = tmp_path / "cohort-events.json"
    run = v8.run_v8_simulation(dict(scenario, warmup_s=218., scoring_start_s=220., scoring_end_s=250.,
                                    clearance_end_s=400., export_event_trace=events))
    assert not (tmp_path / "shared-summary.xml").exists()
    assert {e["vehicle_id"] for e in json.loads(events.read_text())["crossings"]} == {"warm", "line.0", "due"}
    total = run["service_ledger"]
    assert total["cohort_due_count"] == total["cohort_arrived"] == total["inserted"] == 1
    assert total["warmup_arrived_before_scoring"] == 2
    assert total["completed_demand_ratio"] == 1.
    fixed, cleared = (run[name]["service_ledger"] for name in v8.WINDOWS)
    assert fixed["cohort_due_count"] == cleared["cohort_due_count"] == 1
    assert fixed["cohort_arrived"] == 0 and cleared["cohort_arrived"] == 1
    assert cleared["completed_demand_ratio"] == 1.


BERLIN_NET = Path(__file__).resolve().parents[3] / "04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml"


@pytest.fixture(scope="module")
def berlin_mask():
    return v8.build_frozen_catchment(BERLIN_NET, {"188283090#0", "-438644356#1", "387211430#0"})


@pytest.mark.parametrize("emission,speed,index,field", [
    ("HBEFA4/PC_petrol_Euro-6ab", 11.2, 3, "co_g"),
    ("HBEFA4/PC_BEV", 13.86, 4, "net_elec_kwh"),
])
def test_live_berlin_short_internal_edge_precision(berlin_mask, scenario, tmp_path, emission, speed, index, field):
    pytest.importorskip("libsumo")
    edge = ":5313339453_0"
    net = dict(berlin_mask, split_edges={edge})
    lane, sibling = net["edge_lanes"][edge]
    assert net["lane_lengths"][lane] == .30
    (tmp_path / "routes.xml").write_text(
        f'<routes><vType id="car" emissionClass="{emission}"/>'
        '<vehicle id="v" type="car" depart="0" departPos="198.8" departSpeed="10" departLane="0">'
        '<route edges="4493124 550086271#0"/></vehicle></routes>')
    cfg = dict(scenario, net_xml=BERLIN_NET, begin_s=0., scoring_start_s=.5, scoring_end_s=1.,
               clearance_end_s=1., step_length=.5)
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        ledger = v8.LiveLedger(cfg, net, tc)
        sim.simulationStep()
        ledger.step(sim, 0., set())
        sim.vehicle.setSpeedMode("v", 0)
        sim.vehicle.setSpeed("v", speed)
        sim.simulationStep()
        car = ledger.step(sim, .5, set())["v"]
        assert car.lane == "550086271#0_0" and sim.vehicle.getAcceleration("v") == pytest.approx(2*(speed - 10))
        expected = sim.vehicle.getSubscriptionResults("v")[ledger.rates[index]] * .30 / car.speed
    finally:
        sim.close()
    live = ledger.live["fixed_window"]
    edges, split = {}, {}
    xml = v8.read_edge_emissions(tmp_path / "fixed_window.xml", net, edges, split)
    assert expected > 0 and split[lane][index] == edges[edge][index] == round(expected, 10)
    if index == 4:
        assert .78 < expected < .81 and abs(round(expected, 2) - expected) / expected > .002
        for suffix, tag, key in [(".xml", "edge", edge), (".lanes.xml", "lane", lane)]:
            row = ET.parse(tmp_path / ("fixed_window" + suffix)).find(f".//{tag}[@id='{key}']")
            assert row.get("electricity_abs") == f"{expected:.10f}"
    rec = v8.reconcile(live.totals(), xml, live.by_edge, edges, live.by_split_lane, split)
    assert rec["split_edge_self_rel_error_v2"][field] < 1e-6
    assert rec["within_0_2_percent_v1"] and rec["within_0_2_percent_v2"]
    # Transfer the connector's entire contribution without changing edge totals.
    live.by_split_lane[sibling][index], live.by_split_lane[lane][index] = live.by_split_lane[lane][index], 0.
    bad = v8.reconcile(live.totals(), xml, live.by_edge, edges, live.by_split_lane, split)
    assert bad["split_edge_self_rel_error_v2"][field] == pytest.approx(2.)
    assert bad["within_0_2_percent_v2"] is False


def test_live_berlin_stop_across_short_via(berlin_mask, scenario, tmp_path):
    libsumo = pytest.importorskip("libsumo")
    upstream, via, stub = "29277836#0", ":1753097247_0", "29277836#1"
    net = dict(berlin_mask, split_edges={upstream, via, stub})
    assert [net["lane_lengths"][e + "_1"] for e in (upstream, via, stub)] == [12.86, .75, .73]
    begin = 25698.5
    # Replay the recorded pre-clip speeds and first-lane durations in two
    # groups. The second BEV keeps its lane, with identical longitudinal motion.
    # (departure step, vehicle, initial lane, lane before stop, speed, duration)
    cases = [
        (0, "122269", 2, 1, 5.674579039009453, .1085775232742111),
        (0, "control27", 0, 0, 5.674579039009453, .1085775232742111),
        (0, "175472", 3, 3, 6.251429775962592, .13790910182012928),
        (40, "148573", 1, 0, 4.801551533934383, .18109034160720147),
        (40, "207046", 2, 1, 6.827137554809211, .024938046839870276),
    ]
    routes = ET.Element("routes")
    ET.SubElement(routes, "route", id="r", edges="29277836#0 29277836#1 29277837#0")
    for step, vid, src, _, speed, duration in cases:
        # 207046 crosses both the via and the stub on the stopping tick.
        tail = 1.48 if vid == "207046" else .73
        pos = 12.86 + 1.48 - tail * .5 / (.5 - duration) - .5 * (speed + 4.5)
        ET.SubElement(routes, "vehicle", id=vid, route="r", depart=str(begin + step * .5),
                      departLane=str(src), departPos=str(pos), departSpeed=str(speed + 4.5))
    ET.ElementTree(routes).write(tmp_path / "routes.xml")
    probe = tmp_path / "probe.add.xml"
    probe.write_text('<additional><laneData id="probe" type="emissions" period=".5" withInternal="true" '
                     'edges="29277836#0 :1753097247_0 29277836#1" file="ticks.xml" excludeEmpty="true"/></additional>')
    cfg = dict(scenario, net_xml=BERLIN_NET, begin_s=begin, scoring_start_s=begin, scoring_end_s=begin+22,
               clearance_end_s=begin+24, step_length=.5, seed=1002, fleet_profile="berlin_2022_official",
               extra_additional_files=[probe])
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        assert sim is libsumo
        ledger = v8.LiveLedger(cfg, net, tc)
        initial = v8._stats(sim.simulation)
        tls = "joined_theodorheuss"
        size = len(sim.trafficlight.getRedYellowGreenState(tls))
        for i in range(48):
            if i in (0, 2, 13, 42):
                sim.trafficlight.setRedYellowGreenState(tls, ("G" if i in (0, 13) else "r") * size)
            for step, vid, src, dst, speed, _ in cases:
                if i == step + 1:
                    sim.vehicle.setSpeed(vid, speed + 4.5)
                    sim.vehicle.setLaneChangeMode(vid, 0)
                    if src != dst:
                        sim.vehicle.changeLane(vid, dst, .5)
                if i == step + 2:
                    sim.vehicle.setSpeed(vid, -1.)
            sim.simulationStep()
            cars = ledger.step(sim, begin + i * .5, set())
            for step, vid, _, dst, speed, duration in cases:
                if i == step + 2:
                    assert cars[vid].lane == f"{stub}_{dst}" and cars[vid].speed == 0.
                    assert sim.vehicle.getAcceleration(vid) == 0.
                    assert sim.vehicle.getSpeedWithoutTraCI(vid) == pytest.approx(speed)
                    first, dt = ledger.transitions[vid][0]
                    assert first == f"{upstream if vid == '207046' else via}_{dst}"
                    assert dt == pytest.approx(duration)
            if i == 43:
                fixed = v8._stats(sim.simulation)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    assert ledger.cycle_models["122269"][0] == ledger.cycle_models["control27"][0] == "HBEFA4/PC_BEV"
    # A lateral move on the via cleared the old reminder for 122269 and
    # 148573. The other three upstream charges are observed independently.
    ticks = {(float(it.get("begin")), row.get("id")): (float(row.get("CO2_abs")), float(row.get("electricity_abs")))
             for it in ET.parse(tmp_path / "ticks.xml").iter("interval")
             if float(it.get("begin")) in (begin + 1, begin + 21) for row in it.iter("lane")}
    assert ticks == {(begin + 1, "29277836#0_0"): (0., .4645522863),
                     (begin + 1, "29277836#0_3"): (786.6957322395, 0.),
                     (begin + 21, "29277836#0_1"): (684.3932905691, 0.)}
    ledger.finish_trips(tmp_path / "trips.xml", _observer(net))
    assert ledger.tripinfo_conservation["n_vehicles_failed"] == 0
    for name, snapshot, end in zip(v8.WINDOWS, (fixed, final), (begin + 22, begin + 24)):
        rec = ledger.window(name, initial, snapshot, end, tmp_path / (name + ".xml"), 5)["reconciliation"]
        assert not rec["within_0_2_percent_v1"] and rec["within_0_2_percent_v2"]
        audit = rec["emergency_stop_meandata_audit"]
        assert audit["vehicles"] == 5 and audit["max_corrected_rel_error"] < 1e-7
        entries = {e["veh_id"]: e for e in audit["entry_deltas"]}
        assert set(entries) == {"control27", "175472", "207046"}
        assert entries["control27"]["delta"]["electricity_abs"] == pytest.approx(-.4645522863, abs=1e-10)
        assert entries["175472"]["lane_id"] == "29277836#0_3" and entries["175472"]["duration_s"] == 0.
        assert entries["207046"]["duration_s"] == pytest.approx(.024938046839870276)
        assert ledger.live[name].by_split_lane[":1753097247_0_1"][4] == pytest.approx(.8055 * cases[0][-1])


def test_live_berlin_submillisecond_exit_without_stop(berlin_mask, scenario, tmp_path):
    edge = "188865514#1"
    net = dict(berlin_mask, split_edges={edge})
    (tmp_path / "routes.xml").write_text(
        '<routes><vehicle id="ego" depart="0" departPos="202.70926" departLane="0" departSpeed="7.5">'
        '<route edges="33231767 188865514#1 69166154#1"/></vehicle></routes>')
    cfg = dict(scenario, net_xml=BERLIN_NET, begin_s=0., scoring_start_s=0., scoring_end_s=1.5,
               clearance_end_s=1.5, step_length=.5)
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        ledger = v8.LiveLedger(cfg, net, tc)
        initial = v8._stats(sim.simulation)
        sim.trafficlight.setRedYellowGreenState("joinedS_154", "GGGGGGGrrr")
        for k in range(3):
            if k == 1:
                sim.vehicle.setSpeedMode("ego", 0)
                sim.vehicle.setLaneChangeMode("ego", 0)
                sim.vehicle.setSpeed("ego", 7.5)
            sim.simulationStep()
            car = ledger.step(sim, k * .5, set())["ego"]
            if k == 1:
                assert car.lane == edge + "_0" and car.pos == pytest.approx(.19926)
        expected = sim.vehicle.getCO2Emission("ego") * .00074 / 7.5
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    ledger.finish_trips(tmp_path / "trips.xml", None)
    assert ledger.tripinfo_conservation["within_0_2_percent"]
    for name in v8.WINDOWS:
        rec = ledger.window(name, initial, final, 1.5, tmp_path / (name + ".xml"), 1)["reconciliation"]
        assert rec["emergency_stop_meandata_audit"]["ticks"] == 0
        assert rec["split_edge_self_rel_error"]["co2_kg"] == pytest.approx(.003714, abs=.000001)
        assert rec["submillisecond_lane_exits"]["co2_kg"] * 1e6 == pytest.approx(expected)
        assert rec["within_0_2_percent_v2"] and not rec["within_0_2_percent_v1"]


def test_live_berlin_zero_time_internal_entry(berlin_mask, scenario, tmp_path):
    libsumo = pytest.importorskip("libsumo")
    edge, lane = ":610197930_4", ":610197930_4_0"
    upstream = ":cluster_26629162_26738443_610197932_8_0"
    lengths = berlin_mask["lane_lengths"]
    assert [lengths[key] for key in (upstream, "47973246_0", lane, "158579659#3_1")] == [5.2, .2, 2.28, .2]
    assert edge not in berlin_mask["split_edges"] and lane in berlin_mask["outside_lanes"]
    # Entry speed, distance beyond the boundary, then controlled post-entry speeds.
    # The first car enters before detector initialization. The slow car reaches
    # the same tiny positive position as 195846 but keeps its reminder.
    cases = [
        ("warm", 5.5276, 0., [3.3, 3.3]),
        ("slow", 3.5, 0., [3.5, 3.5]),
        ("short", 5.53, 1e-6, [4.555, 4.555]),
        ("195846", 5.5276, 0., [3.3, 3.3]),
        ("wait", 5.53, 0., [1.03, 0., 0., 2., 4.]),
    ]
    routes = ET.Element("routes")
    ET.SubElement(routes, "route", id="through", edges="327000613 47973246 158579659#3 158579659#4")
    ET.SubElement(routes, "route", id="end", edges="327000613 47973246 158579659#3")
    for i, (vid, speed, _, _) in enumerate(cases):
        # Nine movements at 6 m/s lead into the second via of the upstream turn.
        pos = lengths["327000613_1"] + 21.32 + 5.2 + .2 - 9 * 3. - .5 * speed
        ET.SubElement(routes, "vehicle", id=vid, route="end" if vid == "wait" else "through",
                      depart=str(i * 8), departLane="1",
                      departPos=str(pos), departSpeed="0")
    ET.ElementTree(routes).write(tmp_path / "routes.xml")
    probe = tmp_path / "ticks.add.xml"
    probe.write_text('<additional>' + ''.join(
        f'<{tag} id="{tag}" type="emissions" withInternal="true" edges="{edge}" begin="5.5" '
        f'period=".5" excludeEmpty="true" file="{tag}.xml"/>' for tag in ("edgeData", "laneData")) + '</additional>')
    cfg = dict(scenario, net_xml=BERLIN_NET, begin_s=0., scoring_start_s=5.5, scoring_end_s=37.5,
               clearance_end_s=40., step_length=.5, seed=1002, fleet_profile="berlin_2022_official",
               extra_additional_files=[probe])
    sim, tc = v8._start(cfg, tmp_path, berlin_mask["split_edges"])
    try:
        assert sim is libsumo
        ledger = v8.LiveLedger(cfg, berlin_mask, tc)
        for k in range(80):
            i, step = divmod(k, 16)
            vid, speed, offset, following = cases[i]
            if k == 11:
                initial = v8._stats(sim.simulation)
            if step == 1:
                sim.vehicle.setSpeedMode(vid, 96)
                sim.vehicle.setLaneChangeMode(vid, 0)
                sim.vehicle.setSpeed(vid, 6.)
            if step == 10:
                car = ledger.previous[vid]
                assert car.lane == upstream
                sim.vehicle.setSpeed(vid, (5.2 + .2 - car.pos + offset) / .5)
            if 11 <= step < 11 + len(following):
                sim.vehicle.setSpeed(vid, following[step - 11])
            sim.simulationStep()
            cars = ledger.step(sim, k * .5, set())
            if step == 10:
                car = cars[vid]
                assert car.lane == lane and car.speed == pytest.approx(speed + 2 * offset)
                assert car.pos == pytest.approx(offset, abs=1e-15)
                assert car.missing_reminder == (vid in ("195846", "wait"))
            if vid == "195846" and step == 12:
                dt = (lengths[lane] - 3.3 * .5) / 3.3
                expected = [sim.vehicle.getSubscriptionResults(vid)[key] * dt for key in ledger.rates]
                assert expected[0] == pytest.approx(283.1790188984)
            if k == 74:
                fixed = v8._stats(sim.simulation)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    for tag, key in (("edge", edge), ("lane", lane)):
        ticks = {float(it.get("begin")): float(row.get("CO2_abs"))
                 for it in ET.parse(tmp_path / (tag + "Data.xml")).iter("interval")
                 for row in it.iter(tag) if row.get("id") == key}
        assert ticks[6.] > 0 and ticks[13.5] > 0 and ticks[14.] > 0
        assert 21. in ticks and 22. not in ticks  # A normal submillisecond exit.
        assert not any(t >= 29. for t in ticks)  # Both lost reminders, including the wait.
    assert set(ledger.arrivals) == {"wait"}  # Exits the turn on its terminal movement.
    ledger.finish_trips(tmp_path / "trips.xml", _observer(berlin_mask))
    trips = ledger.tripinfo_conservation
    assert trips["n_vehicles_checked"] == len(cases) and trips["n_vehicles_failed"] == 0
    assert trips["max_vehicle_rel_error"] < 1e-6
    fixed_drop = ledger.zero_entry_drop["fixed_window"].by_edge
    assert set(fixed_drop) == {edge} and fixed_drop[edge] == pytest.approx(expected)
    assert ledger.zero_entry_drop["complete_clearance"].by_edge[edge][0] > expected[0] + 1000.
    # The short exit brings this quiet, non-split edge into the local check.
    # Network-wide V1 passes even with the entire later contribution missing.
    live = ledger.live["fixed_window"]
    edges, lanes = {}, {}
    xml = v8.read_edge_emissions(tmp_path / "fixed_window.xml", berlin_mask, edges, lanes)
    args = live.totals(), xml, live.by_edge, edges, live.by_split_lane, lanes
    short = ledger.short_exit_drop["fixed_window"]
    lost = ledger.zero_entry_drop["fixed_window"]
    before = v8.reconcile(*args, short_exit_drop=short, tripinfo_conservation=trips)
    assert before["within_0_2_percent_v1"] and not before["within_0_2_percent_v2"]
    assert before["emergency_stop_meandata_audit"]["max_corrected_rel_error"] > .002
    blocked = v8.reconcile(*args, zero_entry_drop=lost, tripinfo_conservation={"within_0_2_percent": False})
    assert "zero_time_lane_entries" not in blocked and not blocked["within_0_2_percent_v2"]
    edges[edge][0] += 10.
    bad = v8.reconcile(*args, short_exit_drop=short, zero_entry_drop=lost, tripinfo_conservation=trips)
    assert bad["lane_grouped_edge_rel_error_v2"]["co2_kg"] < .002
    assert bad["emergency_stop_meandata_audit"]["max_corrected_rel_error"] > .002
    assert not bad["within_0_2_percent_v2"]
    for name, snapshot, end in zip(v8.WINDOWS, (fixed, final), (37.5, 40.)):
        assert 0 < ledger.short_exit_drop[name].by_edge[edge][0] < 1.
        rec = ledger.window(name, initial, snapshot, end, tmp_path / (name + ".xml"), len(cases))["reconciliation"]
        audit = rec["emergency_stop_meandata_audit"]
        assert audit["ticks"] == 0 and audit["max_corrected_rel_error"] < 1e-6
        assert max(rec["lane_grouped_edge_rel_error_v2"].values()) < 1e-6
        assert rec["within_0_2_percent_v2"]


def test_live_berlin_early_arrival_on_split_stub(berlin_mask, scenario, tmp_path):
    pytest.importorskip("libsumo")
    edge = "188865514#1"
    net = dict(berlin_mask, split_edges={edge})
    assert [net["lane_lengths"][lane] for lane in net["edge_lanes"][edge]] == [.2, .2]
    (tmp_path / "routes.xml").write_text(
        '<routes><vType id="car" emissionClass="HBEFA4/PC_petrol_Euro-6ab"/>'
        '<route id="end" edges="33231767 188865514#1"/>'
        '<vehicle id="116206" type="car" route="end" depart="0" departPos="202.70922" departLane="0" departSpeed="7.5"/>'
        '<vehicle id="174963" type="car" route="end" depart="0" departPos="202.515" departLane="1" departSpeed="2.375"/>'
        '<vehicle id="through" type="car" depart="2" departPos="202.70926" departLane="0" departSpeed="7.5">'
        '<route edges="33231767 188865514#1 69166154#1"/></vehicle></routes>')
    cfg = dict(scenario, net_xml=BERLIN_NET, begin_s=0., scoring_start_s=0., scoring_end_s=3.5,
               clearance_end_s=4., step_length=.5)
    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
    try:
        ledger = v8.LiveLedger(cfg, net, tc)
        initial = v8._stats(sim.simulation)
        sim.trafficlight.setRedYellowGreenState("joinedS_154", "GGGGGGGrrr")
        for i in range(8):
            sim.simulationStep()
            cars = ledger.step(sim, .5 * i, set())
            for vid in sim.simulation.getDepartedIDList():
                sim.vehicle.setSpeedMode(vid, 0)
                sim.vehicle.setLaneChangeMode(vid, 0)
                sim.vehicle.setSpeed(vid, cars[vid].speed)
            if i == 2:
                assert cars["174963"].pos == pytest.approx(1.96)
                sim.vehicle.setSpeed("174963", 3.)
            if i == 6:
                fixed = v8._stats(sim.simulation)
        final = v8._stats(sim.simulation)
    finally:
        sim.close()
    trips = tmp_path / "trips.xml"
    rows = {r.get("id"): r for r in ET.parse(trips).iter("tripinfo")}
    # Both requested .20 m. Euler motion reaches .19922 m and .13 m.
    assert set(ledger.arrivals) == {"116206", "174963"}
    for vid in ledger.arrivals:
        assert float(rows[vid].get("arrivalPos")) == .2
    ledger.finish_trips(trips, _observer(net))
    assert ledger.tripinfo_conservation["n_vehicles_checked"] == 3
    assert ledger.tripinfo_conservation["within_0_2_percent"]
    for name, snapshot, end in zip(v8.WINDOWS, (fixed, final), (3.5, 4.)):
        lanes = {l.get("id"): l for l in ET.parse(tmp_path / (name + ".lanes.xml")).iter("lane")}
        # Prorating to the requested endpoint shifts 0.37% of the first
        # arrival's stub mass without changing its total.
        first_seconds = float(lanes[edge + "_0"].get("sampledSeconds")) - .19926 / 7.5
        assert first_seconds == pytest.approx(.19922 / 7.5, abs=1e-10)
        assert .5 * .2 / 3.75078 / first_seconds - 1 == pytest.approx(.0037065, abs=1e-7)
        assert float(lanes[edge + "_1"].get("sampledSeconds")) == pytest.approx(.13 / 3., abs=1e-10)
        for lane, row in lanes.items():
            live = ledger.live[name].by_split_lane[lane]
            drop = ledger.short_exit_drop[name].by_split_lane[lane]
            xml = [float(row.get(field)) for field in v8.XML_FIELDS]
            assert [x - d for x, d in zip(live[:5], drop)] == pytest.approx(xml, abs=1e-8)
        rec = ledger.window(name, initial, snapshot, end, tmp_path / (name + ".xml"), 3)["reconciliation"]
        audit = rec["emergency_stop_meandata_audit"]
        assert audit["vehicles"] == 0 and rec["submillisecond_lane_exits"]["co2_kg"] > 0
        assert max(rec["split_edge_self_rel_error_v2"].values()) < 1e-7
        assert audit["max_uncorrected_sibling_rel_error"] < 1e-7
        assert rec["within_0_2_percent_v2"]


def test_live_berlin_gneJ2_phase_2_detector_eligibility(berlin_mask):
    sim = pytest.importorskip("libsumo")
    tid, mixed, eligible = "gneJ2", "gneJ2_0_D2.2", "gneJ2_0_D0.3"
    sim.start(["sumo", "-n", str(BERLIN_NET), "--step-length", ".5", "--tls.actuated.show-detectors", "true",
               "--no-step-log", "true", "--no-warnings", "true"])
    try:
        net = dict(berlin_mask, controlled_tls_ids={tid})
        obs = v8.TrueSignalDischargeObserver(sim, net)
        assert obs.links[tid]["387211430#0_2"] == {10, 11}
        assert obs.loop_info[mixed]["lane_id"] == "387211430#0_2"
        assert obs.loop_info[eligible]["lane_id"] == "387211432#0_3"
        assert obs.loop_info["gneJ2_0_D3.1"]["approach_lane"] == "387211456#0_1"
        lights = sim.trafficlight
        override = sim.inductionloop.overrideTimeSinceDetection
        for d in obs.native[tid]:
            override(d, 3.5)

        def advance():
            now = sim.simulation.getTime()
            assert now < 300
            sim.simulationStep()
            obs.step(now, {}, {tid: lights.getRedYellowGreenState(tid)})

        for mixed_age, eligible_age in ((1., 3.5), (3.5, 3.5), (3.5, 1.)):
            while lights.getPhase(tid) != 2:
                advance()
            assert lights.getRedYellowGreenState(tid)[10:12] == "rG"
            override(mixed, mixed_age)
            override(eligible, 1.)
            while lights.getSpentDuration(tid) < 5.5:
                advance()
            override(eligible, eligible_age)
            while lights.getPhase(tid) == 2 and lights.getSpentDuration(tid) < 12:
                advance()
            if eligible_age == 1.:
                assert lights.getPhase(tid) == 2
            else:
                assert lights.getPhase(tid) == 3
                phase = obs.phases[-1]
                assert phase["phase_index"] == 2 and phase["duration_s"] == 6.
                assert phase["termination"] == "GAP_OUT_CONFIRMED"
                assert phase["termination_evidence"] == {
                    eligible: {"time_since_last_detection": 3.5, "max_gap_s": 3.}}
    finally:
        sim.close()


def test_permissive_green_jam_and_joined_detector_rules(berlin_mask):
    topology = berlin_mask["detector_topology"]["gneJ2"]
    program = berlin_mask["tls_programs"]["gneJ2"]["0"]

    def eligible(phase, **params):
        return v8._detector_lanes(topology, dict(program, params=params), program["phases"][phase]["state"],
                                  set(topology["links"]))
    mixed = "387211430#0_2"
    assert mixed not in eligible(0)  # Gg, with a conflicting protected turn in another phase
    assert "387211432#0_3" not in eligible(0)
    assert "-6081917#2_0" in eligible(4)  # GGg on the single-lane approach
    assert "-6081917#2_0" not in eligible(6)
    assert mixed in eligible(2, **{"jam-threshold:" + mixed: "30"})
    assert mixed not in eligible(2, **{"jam-threshold": "30", "jam-threshold:" + mixed: "-1"})
    for color in "rRyYsOo":
        state = list(program["phases"][2]["state"])
        state[10] = color
        assert mixed not in v8._detector_lanes(topology, program, state, set(topology["links"]))
    assert "387211456#0_1" in eligible(6)
    # A red downstream loop on the same controller also rules out extension.
    lane, next_lane = "387211432#0_3", "387211430#0_0"
    joined = dict(topology, onward={lane: {next_lane}})
    state = program["phases"][2]["state"]
    assert lane in v8._detector_lanes(joined, program, state, {lane})
    assert lane not in v8._detector_lanes(joined, program, state, {lane, next_lane})


def test_berlin_split_lane_transfer_fails_even_with_identical_edge_totals(berlin_mask):
    start, end = "24968394#4_1", "24968394#4_0"
    assert start in berlin_mask["outside_lanes"] and end in berlin_mask["catchment_ring_lanes"]
    reference, wrong = (v8.SpatialAccountant(berlin_mask, track_edges=True) for _ in range(2))
    for account, lane in ((reference, start), (wrong, end)):
        account.add(lane, 1000., 0., 0., 0., -2., dt=.5)
    assert wrong.by_edge == reference.by_edge
    errors = v8.reconcile(wrong.totals(), reference.totals(), wrong.by_edge, reference.by_edge,
                          wrong.by_split_lane, reference.by_split_lane)
    assert max(errors["lane_grouped_edge_rel_error"].values()) == 0
    for field in ("co2_kg", "net_elec_kwh"):
        assert errors["split_lane_rel_error"][field] == 2.
        assert errors["zone_rel_error"]["outside"][field] == 1.
    assert not errors["within_0_2_percent"]
    # Isolate the split-lane check, even when compensating transfers preserve zone totals.
    totals = reference.totals()
    assert not v8.reconcile(totals, totals, wrong.by_edge, reference.by_edge,
                            wrong.by_split_lane, reference.by_split_lane)["within_0_2_percent"]
    assert not v8.reconcile(totals, totals, live_split_lanes=wrong.by_split_lane,
                            xml_split_lanes=reference.by_split_lane)["within_0_2_percent"]
    assert v8._lane_times([(start, 0.)], v8.Vehicle(end, 12., 0.), .5) == [(start, .5)]


def test_berlin_split_lane_swap_with_matched_background(berlin_mask):
    reference, wrong = (v8.SpatialAccountant(berlin_mask, track_edges=True) for _ in range(2))
    for account, lane in ((reference, "24968394#4_1"), (wrong, "24968394#4_0")):
        account.add(lane, 1000., 3., 1., 5., -2., dt=1.)
        account.add("387211430#0_2", 1000., 3., 1., 5., -2., dt=1000.)
    errors = v8.reconcile(wrong.totals(), reference.totals(), wrong.by_edge, reference.by_edge,
                          wrong.by_split_lane, reference.by_split_lane)
    assert max(errors["lane_grouped_edge_rel_error"].values()) == 0
    assert max(errors["split_lane_rel_error"].values()) == pytest.approx(2 / 1001)
    assert max(max(row.values()) for row in errors["zone_rel_error"].values()) < .002
    assert errors["split_edge_self_rel_error"] == dict.fromkeys(v8.FIELDS[:5], 2.)
    assert not errors["within_0_2_percent"]


@pytest.mark.parametrize("final_lane", ["-438644356#0_1", "-438644356#0_0"])
def test_berlin_joinedS_168_short_crossing(berlin_mask, final_lane):
    previous = v8.Vehicle("-438644356#1_1", 15.76, 12.5)
    current = v8.Vehicle(final_lane, 5.25, 12.5)
    parts = v8._lane_times(v8._lane_distances(berlin_mask, previous, current, .5), current, .5)
    assert [lane for lane, _ in parts] == [previous.lane, ":4363544528_2_1", "-438644356#0_1"]
    core = berlin_mask["core_lanes"] | berlin_mask["core_internal_lanes"]
    assert sum(dt for lane, dt in parts if lane in core) == pytest.approx(.080)
    obs = _observer(berlin_mask)
    signals = {tid: programs["0"]["phases"][0]["state"] for tid, programs in berlin_mask["tls_programs"].items()}
    obs.step(-.5, {"v": previous}, signals)
    obs.step(0., {"v": current}, signals)
    event, = obs.crossings
    assert event["movement_id"] == "-438644356#1_1|joinedS_168|3|-438644356#0_1"
    assert event["t_s"] == pytest.approx(.060)


@pytest.mark.parametrize("extra, speed, expected", [(40., 10., "r_0"), (1., 10., "r_1"), (0., 18., "r_1")])
def test_receiving_lane_kinematic_detour_and_tie(mask, extra, speed, expected):
    # Five metres by the direct path. A tight fit or equal errors favor the observed lane.
    mask["lane_successors"]["core_0"] = ("r_0", ":J_0_0")
    mask["lane_successors"][":J_0_0"] = ("r_1",)
    mask["lane_lengths"][":J_0_0"] = extra
    path = v8._lane_distances(mask, v8.Vehicle("core_0", 73., speed), v8.Vehicle("r_1", 3., speed), .5)
    assert path[-1] == (expected, 3.)


def test_live_berlin_longitudinal_motion_before_lane_changes(berlin_mask, tmp_path):
    sim = pytest.importorskip("libsumo")
    import traci.constants as tc
    definitions = ET.Element("additional")
    for tag, file in (("edgeData", "probe.xml"), ("laneData", "probe.lanes.xml")):
        ET.SubElement(definitions, tag, id=tag, file=file, type="emissions", withInternal="true",
                      edges="24968394#4 -438644356#1 :4363544528_2 -438644356#0", begin=".5", end="1",
                      excludeEmpty="true")
    extra = tmp_path / "measure.add.xml"
    ET.ElementTree(definitions).write(extra)
    sim.start(["sumo", "-n", str(BERLIN_NET), "-a", str(extra), "--step-length", ".5",
               "--precision", "12", "--no-step-log", "true", "--no-warnings", "true"])
    try:
        ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=.5, scoring_end_s=1.), berlin_mask, tc)
        obs = v8.TrueSignalDischargeObserver(sim, berlin_mask, .5, True)
        for vid, route in (("split", ["24968394#4"]), ("cross", ["-438644356#1", "-438644356#0"])):
            sim.route.add(vid, route)
            sim.vehicle.add(vid, vid, departLane="1", departPos="15.76", departSpeed="12.5")
        for t in (0., .5):
            sim.simulationStep()
            vehicles = ledger.step(sim, t, set())
            obs.step(t, vehicles, {tid: sim.trafficlight.getRedYellowGreenState(tid) for tid in obs.tls},
                     ledger.transitions)
            if t == 0.:
                for vid in ("split", "cross"):
                    sim.vehicle.setSpeedMode(vid, 0)
                    sim.vehicle.setSpeed(vid, 12.5)
                    sim.vehicle.setLaneChangeMode(vid, 0)
                    sim.vehicle.changeLane(vid, 0, 1.)
        assert (vehicles["split"].lane, vehicles["cross"].lane) == ("24968394#4_0", "-438644356#0_0")
        rate = sim.vehicle.getCO2Emission("cross")
    finally:
        sim.close()
    assert ledger.unresolved_transitions == 0
    event, = obs.crossings
    assert event["t_s"] == pytest.approx(.560) and event["to_lane"] == "-438644356#0_1"
    lanes = {l.get("id"): float(l.get("CO2_abs")) for l in ET.parse(tmp_path / "probe.lanes.xml").iter("lane")}
    assert lanes == pytest.approx({"24968394#4_1": rate * .5, "-438644356#1_1": rate * .06,
                                   ":4363544528_2_1": rate * .02, "-438644356#0_1": rate * .42})
    edges, split = {}, {}
    xml = v8.read_edge_emissions(tmp_path / "probe.xml", berlin_mask, edges, split)
    live = ledger.live["fixed_window"]
    errors = v8.reconcile(live.totals(), xml, live.by_edge, edges, live.by_split_lane, split)
    assert errors["within_0_2_percent"], errors
    # Misassign the measured half-second lane change under 1,000 s of matched traffic.
    live.add("387211430#0_2", rate, 0., 0., 0., 0., dt=1000.)
    edges["387211430#0"] = [rate * 1000., 0., 0., 0., 0.]
    wrong = dict(split)
    wrong["24968394#4_0"] = wrong.pop("24968394#4_1")
    errors = v8.reconcile(live.totals(), live.totals(), live.by_edge, edges, wrong, split)
    assert errors["split_lane_rel_error"]["co2_kg"] < .002
    assert errors["split_edge_self_rel_error"]["co2_kg"] == 2.
    assert not errors["within_0_2_percent"]


@pytest.fixture(scope="module")
def parallel_berlin_mask():
    return v8.build_frozen_catchment(BERLIN_NET, {"307098734#1", "4782481"})


@pytest.mark.parametrize("dt,route,pos,tid,index,reason", [
    (1., ["307098734#1", "307098733", "4790801"], "16.5", "joinedS_47", 6, "speedGain"),
    (.5, ["4782481", "440061668#0"], "179", "cluster_282771047_2992788271", 2, "traci"),
])
def test_live_berlin_parallel_connectors(parallel_berlin_mask, tmp_path, dt, route, pos, tid, index, reason):
    sim = pytest.importorskip("libsumo")
    import traci.constants as tc
    net = parallel_berlin_mask
    changes = tmp_path / "changes.xml"
    sim.start(["sumo", "-n", str(BERLIN_NET), "--step-length", str(dt), "--lanechange-output", str(changes),
               "--no-step-log", "true", "--no-warnings", "true"])
    try:
        ledger = v8.LiveLedger(dict(step_length=dt, scoring_start_s=0., scoring_end_s=2 * dt), net, tc)
        obs = v8.TrueSignalDischargeObserver(sim, net, dt, True)
        api = sim.vehicle
        if reason == "speedGain":
            sim.route.add("leader", route[1:])
            api.add("leader", "leader", departLane="2", departPos="28", departSpeed="0")
        sim.route.add("ego", route)
        api.add("ego", "ego", departLane="2", departPos=pos, departSpeed="12")
        for t in (0., dt):
            sim.simulationStep()
            vehicles = ledger.step(sim, t, set())
            obs.step(t, vehicles, {s: sim.trafficlight.getRedYellowGreenState(s) for s in obs.tls}, ledger.transitions)
            if t == 0.:
                previous = vehicles["ego"]
                link = api.getNextLinks("ego")[0]
                assert api.getNextTLS("ego")[0][:2] == (tid, index)
                assert ledger.planned_next_lane["ego"] == link[0] == route[1] + "_2"
                if reason == "speedGain":
                    # A slow leader motivates SUMO's own lane-change model. No speed or lane command.
                    api.setParameter("ego", "laneChangeModel.lcSpeedGain", "100")
                else:
                    api.setSpeedMode("ego", 0)
                    api.setSpeed("ego", 20.)
                    api.setLaneChangeMode("ego", 0)
                    api.changeLane("ego", 3, 1.)
    finally:
        sim.close()
    change, = ET.parse(changes).iterfind("change[@id='ego']")
    current = vehicles["ego"]
    assert change.get("reason").split("|")[0] == reason and float(change.get("time")) == dt
    assert change.get("from") == link[0] and change.get("to") == current.lane == route[1] + "_3"
    assert ledger.unresolved_transitions == 0
    parts = ledger.transitions["ego"]
    assert [lane for lane, _ in parts] == [previous.lane, link[4], link[0]]
    assert parts[-1][1] == pytest.approx(current.pos / current.speed)
    # The internal connector also identifies the movement when the next tick starts on it.
    via = v8.Vehicle(link[4], 0., current.speed)
    assert v8._lane_distances(net, previous, current, dt, hint_lane=via.lane)[-1][0] == link[0]
    assert v8._lane_distances(net, via, current, dt - parts[0][1])[-1][0] == link[0]
    event, = obs.crossings
    assert event["movement_id"] == f"{previous.lane}|{tid}|{index}|{link[0]}"
    assert event["to_lane"] == change.get("from")


@pytest.mark.parametrize("hints,expected", [
    (None, 1),
    ("4463570_0", 1),  # A shared prefix says nothing about the branch.
    (("4463570_0", ":3293178658_0_0", ":3293178658_0_1"), 1),
    (("4463570_0", "322543974_0", "322543974_1"), 1),
    (("4463570_0", ":3293178658_0_1", "322543974_1"), 1),
    (("4463570_0", ":3293178658_0_1", "322543974_0"), 0),  # Equal hits, explicit receiving lane.
    (("4463570_0", ":3293178658_0_0", "322543974_0"), 0),  # Lateral change after crossing.
])
def test_berlin_short_fanout_hint_precedence(berlin_mask, hints, expected):
    previous = v8.Vehicle("322543969_0", 111.58, 5.)
    current = v8.Vehicle("322543974_1", .76, 27.)
    path = v8._lane_distances(berlin_mask, previous, current, .5, hint_lane=hints)
    assert [lane for lane, _ in path] == [
        previous.lane, ":26908820_0_0", "4463570_0", f":3293178658_0_{expected}", f"322543974_{expected}"]


def test_implausible_connector_cannot_win_on_hints(mask):
    mask["lane_successors"]["core_0"] = ("r_0", ":J_0_0")
    mask["lane_successors"][":J_0_0"] = ("r_1",)
    previous = v8.Vehicle("core_0", 73., 10.)
    current = v8.Vehicle("r_1", 3., 10.)
    # Five metres observed, but the hinted connector adds four more metres.
    assert v8._lane_distances(mask, previous, current, .5, (":J_0_0", "r_1")) == [
        ("core_0", 2.), ("r_0", 3.)]


def test_live_berlin_short_fanout_split_lane_mass(berlin_mask, tmp_path):
    sim = pytest.importorskip("libsumo")
    import traci.constants as tc

    # Place a test boundary between the real Berlin connector's two siblings.
    edge, via = ":3293178658_0", ":3293178658_0_1"
    net = dict(berlin_mask, split_edges={edge},
               catchment_ring_lanes=berlin_mask["catchment_ring_lanes"] | {via},
               outside_lanes=berlin_mask["outside_lanes"] - {via})
    assert net["lane_lengths"]["4463570_0"] == .20
    assert net["lane_successors"]["4463570_0"] == (":3293178658_0_0", via)
    extra = tmp_path / "measures.add.xml"
    extra.write_text(
        '<additional><edgeData id="e" file="probe.xml" type="emissions" withInternal="true" '
        'excludeEmpty="true" begin=".5" end="1"/><laneData id="l" file="probe.lanes.xml" '
        'type="emissions" withInternal="true" edges=":3293178658_0" begin=".5" end="1"/></additional>')
    sim.start(["sumo", "-n", str(BERLIN_NET), "-a", str(extra), "--step-length", ".5",
               "--precision", "12", "--no-step-log", "true", "--no-warnings", "true"])
    try:
        ledger = v8.LiveLedger(dict(step_length=.5, scoring_start_s=.5, scoring_end_s=1.), net, tc)
        sim.route.add("r", ["322543969", "4463570", "322543974"])
        sim.vehicle.add("ego", "r", departLane="0", departPos="111.58", departSpeed="5", arrivalLane="1")
        sim.simulationStep()
        ledger.step(sim, 0., set())
        assert ledger.planned_next_lane["ego"] == "4463570_0"
        assert {via, "322543974_1"} <= set(ledger.planned_links["ego"])
        # Force one tick across 1.00 + 3.03 + 0.20 + 8.51 m into receiving lane 1.
        sim.vehicle.setSpeedMode("ego", 0)
        sim.vehicle.setLaneChangeMode("ego", 0)
        sim.vehicle.setSpeed("ego", 27.)
        sim.simulationStep()
        current = ledger.step(sim, .5, set())["ego"]
        assert current.lane == "322543974_1" and current.pos == pytest.approx(.76)
        assert ledger.transitions["ego"][-2][0] == via
    finally:
        sim.close()
    live = ledger.live["fixed_window"]
    edges, split = {}, {}
    xml = v8.read_edge_emissions(tmp_path / "probe.xml", net, edges, split)
    assert split[via][0] > 0 and split[":3293178658_0_0"][0] == 0
    errors = v8.reconcile(live.totals(), xml, live.by_edge, edges, live.by_split_lane, split)
    assert max(errors["split_edge_self_rel_error"].values()) <= 1e-5
    assert max(errors["split_edge_self_rel_error_v2"].values()) <= 1e-5
    assert errors["within_0_2_percent_v1"] and errors["within_0_2_percent_v2"]


@pytest.mark.parametrize("dt", [.5, 1.])
@pytest.mark.parametrize("flows", [False, True])
def test_live_fixed_window_last_insertion_tick(scenario, tmp_path, dt, flows):
    end = 20.
    if flows:
        # The first periodic flow contributes one eligible and one deferred departure.
        demand = (f'<flow id="a" route="r" begin="{end-dt}" period="{dt/2}" end="30"/>'
                  f'<flow id="b" route="r" begin="{end-.01}" period="10" end="30"/>')
    else:
        demand = ''.join(f'<vehicle id="v{i}" route="r" depart="{t}"/>'
                         for i, t in enumerate((end-dt, end-dt/2, end-.01, end)))
    (tmp_path / "routes.xml").write_text(f'<routes><route id="r" edges="in out"/>{demand}</routes>')
    run = v8.run_v8_simulation(dict(scenario, step_length=dt, scoring_end_s=end))
    assert run["engine"] == "libsumo"
    fixed, cleared = (run[name]["service_ledger"] for name in v8.WINDOWS)
    assert fixed["cohort_due_count"] == cleared["cohort_due_count"] == 3
    assert fixed["fixed_window_due_count"] == fixed["running_end"] == fixed["inserted"] == 1
    assert fixed["waiting_end"] == 0 and fixed["deferred_substep_departures"] == 2
    # SUMO reads explicit vehicle definitions ahead of time but instantiates flows on demand.
    assert fixed["loaded"] == (1 if flows else 3)
    assert cleared["loaded"] == cleared["arrived"] == 3
    for ledger in (fixed, cleared):
        assert ledger["cohort_conservation_ok"] is True and ledger["cohort_conservation_residual"] == 0
