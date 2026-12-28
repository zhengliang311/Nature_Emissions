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
    # tripinfo includes entry and a full last tick. edgeData stops at arrivalPos.
    trips = tmp_path / "trips.xml"
    trip = ET.parse(trips).find("tripinfo[@id='b']")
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
                          subscribe=lambda *args: None, getAllSubscriptionResults=dict)
    cfg = dict(step_length=.5, scoring_start_s=1., scoring_end_s=20., seed=30, fleet_profile="berlin_2022_official",
               penetration=penetration, compliance=compliance)
    ledger = v8.LiveLedger(cfg, mask, tc)
    ledger.step(SimpleNamespace(simulation=sim, vehicle=api), 0., set())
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


def test_live_berlin_reservoir_removal(berlin_mask):
    sim = pytest.importorskip("libsumo")
    import traci.constants as tc
    cfg = dict(step_length=.5, scoring_start_s=0., scoring_end_s=20., strategy="no_eco",
               advisory_start_s=0., advisory_end_s=20., virtual_downstream_reservoir=True)
    ledger = v8.LiveLedger(cfg, berlin_mask, tc)
    dispatch = v8.Commands(cfg, berlin_mask, None, v8.Intervention(), v8.SignalTrace([]))
    sim.start(["sumo", "-n", str(BERLIN_NET), "--step-length", ".5", "--no-step-log", "true",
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
    assert total["cohort_due_count"] == total["cohort_arrived"] == total["inserted"] == 3
    assert total["completed_demand_ratio"] == 1.
    fixed, cleared = (run[name]["service_ledger"] for name in v8.WINDOWS)
    assert fixed["cohort_due_count"] == cleared["cohort_due_count"] == 1
    assert fixed["cohort_arrived"] == 0 and cleared["cohort_arrived"] == 1
    assert cleared["completed_demand_ratio"] == 1.


BERLIN_NET = Path(__file__).resolve().parents[3] / "04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml"


@pytest.fixture(scope="module")
def berlin_mask():
    return v8.build_frozen_catchment(BERLIN_NET, {"188283090#0", "-438644356#1", "387211430#0"})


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
