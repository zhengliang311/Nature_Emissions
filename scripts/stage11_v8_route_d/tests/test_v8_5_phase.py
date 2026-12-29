"""Live chain, worker, frozen Berlin schedule and phase inference tests."""
import csv
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from itertools import product
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.stage11_v8_route_d import v8_5_stage2_phase_diagram as phase


def cli(*args):
    return phase.main([str(a) for a in args])


def read_jobs(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


@pytest.fixture
def qualification(tmp_path):
    cases = [dict(strategy=arm, passed=True, demand=2, discharge_headways_s=[h])
             for arm, h in (("no_eco", 2.), (phase.FOCAL, 2.2), ("grg_v8", 2.1), ("grg_h_v8", 2.05))]
    path = tmp_path / "V8_1_QUALIFICATION_684.json"
    path.write_text(json.dumps({"cases": cases}, allow_nan=False), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def assets(tmp_path_factory):
    folder = tmp_path_factory.mktemp("assets")
    assert cli("build-chain-assets", "--out-root", folder) == 0
    return folder


def small_job(folder, n=3, mode="static", seed=1001):
    job = next(phase.stage2a_jobs(folder, [seed], chains=[n], modes=[mode]))
    job["cfg"].update(warmup_s=0, scoring_start_s=0, scoring_end_s=90, clearance_end_s=900)
    return job


@pytest.mark.parametrize("n,mode", product((3, 6, 12), ("static", "actuated")))
def test_live_libsumo_all_chains(assets, n, mode):
    job = small_job(assets, n, mode)
    path = Path(job["cfg"]["net_xml"])
    net = ET.parse(path)
    positions = sorted(float(j.get("x")) for j in net.iter("junction") if j.get("type") == "traffic_light")
    assert len(positions) == n
    assert all(b-a == 250 for a, b in zip(positions, positions[1:]))
    for edge in net.iter("edge"):
        if edge.get("function") == "internal":
            continue
        assert len(edge.findall("lane")) == (2 if edge.get("id")[0] in "EW" else 1)
        assert all(float(l.get("speed")) == 13.89 for l in edge.findall("lane"))
    for logic in net.iter("tlLogic"):
        assert logic.get("type") == mode
        phases = logic.findall("phase")
        assert [int(p.get("duration")) for p in phases] == [42, 3, 3, 36, 3, 3]
        assert [p.get("state").count("G") for p in phases] == [4, 0, 0, 2, 0, 0]
        if mode == "actuated":
            assert all((p.get("minDur"), p.get("maxDur")) == ("12", "52") for p in phases[::3])
            assert {p.get("key"): p.get("value") for p in logic.findall("param")} == {
                "max-gap": "3.0", "detector-gap": "2.0"}
    add = ET.parse(path.with_name("signals.add.xml"))
    assert len(add.findall("inductionLoop")) == (6*n if mode == "actuated" else 0)
    run = phase.run_chain(job)
    assert run["engine"] == "libsumo"
    service = run["service_ledger"]
    assert service["collisions_total"] == service["teleports_total"] == 0
    assert service["arrived"] == service["cohort_due_count"] > 0
    for name in phase.runner.WINDOWS:
        assert run[name]["reconciliation"]["within_0_2_percent"] is True
        assert run[name]["mfd_anomalies_count"] == 0
    obs = run["observations"]
    assert obs["Pi_2"] > 0 and obs["Pi_3"] > 0
    assert obs["actuated"] == (mode == "actuated")
    assert (obs["Pi_4"] == 0) == (mode == "static")
    assert obs["Pi_4"] == pytest.approx(1-obs["green_service"]/obs["S_H"])


def test_paired_poisson_routes_and_equipment(tmp_path):
    regular, expanded = tmp_path / "a.xml", tmp_path / "b.xml"
    phase.generate_routes(regular, 3, 1., 22, 2160)
    phase.generate_routes(expanded, 3, 1., 22, 2160, p=.375, epsilon=.175)
    data = expanded.read_bytes()
    phase.generate_routes(expanded, 3, 1., 22, 2160, p=.375, epsilon=.175)
    assert expanded.read_bytes() == data
    tree = ET.parse(expanded)
    tau = {t.get("id"): float(t.get("tau")) for t in tree.findall("vType")}
    assert tau["equipped"] == pytest.approx(1.175 * tau["passenger"])
    cars = tree.findall("vehicle")
    counts = Counter(v.get("route") for v in cars)
    for name, count in counts.items():
        assert count / .6 == pytest.approx(1428 if name in ("W", "E") else 612, rel=.16)
    assert set(counts) == {"W", "E", "N1", "N2", "N3", "S1", "S2", "S3"}
    for before, after in zip(ET.parse(regular).findall("vehicle"), cars, strict=True):
        assert all(before.get(k) == after.get(k) for k in ("id", "depart", "route"))
        expected = phase.runner._det_u01(f"eq:22:{after.get('id')}") < .375
        assert (after.get("type") == "equipped") == expected
    with pytest.raises(ValueError):
        phase.generate_routes(regular, 3, 1., 22, 90, epsilon=.201)


def test_default_surface_and_ramp_counts(assets, tmp_path):
    path = tmp_path / "surfaces.jsonl"
    assert cli("build-stage2a-surfaces", "--out-root", assets, "--manifest-out", path) == 0
    runs = read_jobs(path)
    assert len(runs) == len({r["job_id"] for r in runs}) == 6*11*8*(1+24+8)
    assert len({r["cfg"]["out_json"] for r in runs}) == 17424
    assert Counter(r["axis"] for r in runs) == dict(baseline=528, penetration=12672, epsilon=4224)
    assert {r["d"] for r in runs} == {i/100 for i in range(70, 131, 6)}
    assert {r["p"] for r in runs if r["axis"] != "epsilon"} == {i/8 for i in range(9)}
    assert {r["epsilon"] for r in runs} == {i/40 for i in range(9)}
    assert {r["cfg"]["strategy"] for r in runs if r["axis"] == "penetration"} == {
        "glidepath_ead_v8", "grg_v8", "grg_h_v8"}
    for row in runs:
        cfg = row["cfg"]
        assert [cfg[k] for k in phase.HORIZON] == [360, 360, 2160, 3060]
        assert cfg["fleet_profile"] == "berlin_2022_official"
        if row["axis"] == "epsilon":
            assert cfg["strategy"] == "no_eco" and row["epsilon"] > 0 and cfg["penetration"] == 1
        if row["p"] == 0:
            assert row["axis"] == "baseline" and cfg["strategy"] == "no_eco"
    path = tmp_path / "ramps.jsonl"
    assert cli("build-stage2a-hysteresis", "--out-root", assets, "--manifest-out", path) == 0
    ramps = read_jobs(path)
    assert len(ramps) == len({r["job_id"] for r in ramps}) == 6*4*2*8
    assert Counter(r["cfg"]["strategy"] for r in ramps) == {
        arm: 6*2*8 for arm in ("no_eco", phase.FOCAL, "grg_v8", "grg_h_v8")}
    assert {r["initial"] for r in ramps} == {"free", "pre_congested"}
    assert all(r["cfg"]["scoring_end_s"] - r["cfg"]["scoring_start_s"] == 8100 for r in ramps)
    assert phase.RAMP[:30] == phase.RAMP[30:60][::-1]
    assert phase.RAMP[0] == .7 and phase.RAMP[29] == 1.25 and phase.RAMP[-30:] == (.7,)*30


def test_single_guard_and_duplicate_arm(assets, tmp_path):
    path = tmp_path / "single.jsonl"
    args = ("--out-root", assets, "--manifest-out", path, "--chains", 3, "--n-seeds", 1,
            "--guarded-arms", "grg_v8")
    for command, count in (("build-stage2a-surfaces", 2*11*25), ("build-stage2a-hysteresis", 2*2*3)):
        assert cli(command, *args) == 0
        jobs = read_jobs(path)
        assert len(jobs) == count
        assert {r["cfg"]["strategy"] for r in jobs} == {"no_eco", phase.FOCAL, "grg_v8"}
    with pytest.raises(ValueError, match="distinct"):
        cli("build-stage2a-surfaces", *args, "grg_v8")
    with pytest.raises(ValueError, match="distinct"):
        cli("build-stage2a-hysteresis", *args, "--focal-adverse-arm", "grg_v8")


def test_worker_process_pool_progress_and_partial_resume(assets, tmp_path):
    jobs = [small_job(assets, seed=s) for s in (11, 12, 13)]
    for job in jobs:
        job["cfg"]["out_json"] = str(tmp_path / f"{job['job_id']}.json")
    one, two, bad = [Path(r["cfg"]["out_json"]) for r in jobs]
    jobs[2]["cfg"]["net_xml"] = str(tmp_path / "absent.net.xml")
    manifest, log = tmp_path / "jobs.jsonl", tmp_path / "progress.jsonl"
    phase._manifest(manifest, jobs)
    args = ("run-stage2a-shard", "--manifest", manifest, "--start", 0, "--progress-jsonl", log)
    assert cli(*args, "--end", 2, "--workers", 2) == 0
    assert all(phase.batch._is_valid_completed_result(path) for path in (one, two))
    assert not list(tmp_path.glob("*.tmp.*"))
    assert len(list(tmp_path.glob("*.json"))) == 2
    before = one.stat().st_mtime_ns
    two.write_text('{"interrupted":', encoding="utf-8")
    assert cli(*args, "--end", 3, "--workers", 1) == 1
    assert one.stat().st_mtime_ns == before
    assert phase.batch._is_valid_completed_result(two)
    assert not bad.exists()
    assert [r["status"] for r in read_jobs(log)] == ["ok", "ok", "skipped_existing", "ok", "failed"]
    assert read_jobs(log)[-1]["error"]
    with pytest.raises(RuntimeError):
        with phase._atomic(one) as f:
            f.write("{")
            raise RuntimeError("interrupted commit")
    assert one.stat().st_mtime_ns == before and not list(tmp_path.glob("*.tmp.*"))


def test_berlin_grid_frozen_schedules_and_v83(assets, tmp_path, qualification):
    folder = tmp_path / "source"
    folder.mkdir()
    net = assets / "chains/chain3_static/chain.net.xml"
    source = folder / "berlin.sumocfg"
    source.write_text(f'<configuration><input><net-file value="{net}"/>'
                      '<route-files value="cars.rou.gz,bus.rou.xml"/>'
                      '<additional-files value="stops.add.xml"/></input></configuration>', encoding="utf-8")
    (folder / "stops.add.xml").write_text("<additional/>", encoding="utf-8")
    with gzip.open(folder / "cars.rou.gz", "wt") as f:
        f.write('<routes><vType id="car"/><vType id="freight" vClass="truck"/>'
                '<route id="r" edges="E0 E1 E2 E3"/>')
        for i in range(21):
            f.write(f'<vehicle id="v{i}" type="car" route="r" depart="{i*9}"/>')
        f.write('<vehicle id="truck" type="freight" route="r" depart="179"/></routes>')
    (folder / "bus.rou.xml").write_text(
        '<routes><vType id="coach" vClass="bus"/><route id="b" edges="W3 W2 W1 W0"/>'
        '<flow id="b1" type="coach" route="b" begin="0" end="180" period="60"/></routes>', encoding="utf-8")
    originals = {f: f.read_bytes() for f in folder.iterdir()}
    manifest = tmp_path / "jobs.jsonl"
    args = ("build-stage2b-berlin-slice", "--sumocfg", source, "--out-root", tmp_path,
            "--manifest-out", manifest, "--warmup-s", 0, "--scoring-start-s", 0,
            "--scoring-end-s", 180, "--clearance-end-s", 540)
    assert cli(*args, "--guarded-arms", "grg_v8", "--n-seeds", 1) == 0
    single = read_jobs(manifest)
    assert len(single) == 6*(1+5*2)
    assert {j["cfg"]["strategy"] for j in single} == {"no_eco", phase.FOCAL, "grg_v8"}
    assert cli(*args) == 0
    jobs = read_jobs(manifest)
    assert len(jobs) == len({j["cfg"]["out_json"] for j in jobs}) == 30*(1+5*3)
    assert len({j["job_id"] for j in jobs}) == len(jobs)
    assert len({j["cfg"]["extra_additional_files"][0] for j in jobs}) == len(jobs)
    assert len({j["cfg"]["sumocfg"] for j in jobs}) == 30
    assert {(j["d"], j["p"], j["cfg"]["seed"]) for j in jobs} == set(product(
        (.75, .85, .95, 1., 1.05, 1.15), (0., .2, .4, .6, .8, 1.), range(1001, 1006)))

    def schedule(job):
        config = Path(job["cfg"]["sumocfg"])
        a, b = ET.parse(config).find(".//route-files").get("value").split(",")
        with gzip.open(config.parent / b) as f:
            assert ET.parse(f).find("flow").get("period") == "60"
        with gzip.open(config.parent / a) as f:
            return ET.parse(f).findall("vehicle")

    for job in (j for j in jobs if not j["p"]):
        rows = schedule(job)
        assert len(rows) == len({v.get("id") for v in rows}) == round(20*job["d"])+1
        times = [float(v.get("depart")) for v in rows]
        assert times == sorted(times) and times[-1] < 180
        assert next(v for v in rows if v.get("id") == "truck").get("depart") == "179"
        for v in rows:
            if v.get("id").endswith(".stage2clone"):
                original = int(v.get("id").split(".")[0][1:]) * 9
                assert original != float(v.get("depart")) and v.get("route") == "r"
    sample = [[v.attrib for v in schedule(j)] for j in (jobs[0], jobs[-1])]
    assert cli(*args) == 0
    assert sample == [[v.attrib for v in schedule(j)] for j in (jobs[0], jobs[-1])]
    assert {f: f.read_bytes() for f in folder.iterdir()} == originals
    assert phase.batch.main(["run-shard", "--manifest", str(manifest), "--start", "0", "--end", "4",
                             "--workers", "1"]) == 0
    subset = tmp_path / "pair.jsonl"
    phase._manifest(subset, jobs[:4])
    assert cli("evaluate-stage2ab", "--out-root", tmp_path, "--manifests", subset,
               "--platoon-json", qualification) == 0
    with (tmp_path / "STAGE2A_SURFACE_GRID.csv").open() as f:
        base, *treated = csv.DictReader(f)
    assert base["strategy"] == "no_eco"
    assert [r["strategy"] for r in treated] == [phase.FOCAL, "grg_v8", "grg_h_v8"]
    assert [float(r["headway_change"]) for r in treated] == pytest.approx([.1, .05, .025])
    assert float(base["delta_co2_kg"]) == 0
    assert float(base["A_observed"]) > 0 and float(base["Pi_2"]) > 0


def _ring_phase(lanes, low, high=None):
    return dict(lanes=lanes, minDur=low, maxDur=high or low,
                detector_gaps={lane: 3. for lane in lanes} if high else {})


def _surface_reference(d=1., actuated=True):
    # Untreated vehicles cover the loop for 0.5 s. The last exit at 33 s
    # yields 36 s green. At 20% expansion the clear gaps grow from 2.75 to 3.3 s.
    greens = [_ring_phase(["u"], 12, 40), _ring_phase([], 54)] if actuated else [
        _ring_phase(["u"], 40), _ring_phase([], 50)]
    calls = [(t + 3.25*i, 10.) for t in range(0, 450, 90) for i in range(3, 11)]
    shadow = dict(K_u={"u": 20}, K_d={"v": 20}, initial={"u": 0, "v": 0}, travel_s={"u": 1},
                  turns={"u": {"v": 1.}}, calls={"u": calls} if actuated else {},
                  rings={"A": dict(start_s=0, phase_index=0, phases=greens)}, cycles=[])
    for t in range(450):
        rate = 1/40 if t % 90 < 40 else 0.
        shadow["cycles"].append(dict(begin_s=t, end_s=t+1, arrivals={"u": 17*d*rate},
                                     other_inflow={"v": rate}, downstream_service={"v": 17*rate}))
    obs = dict(S_H=100, green_service=90 if actuated else 100, actuated=actuated,
               Pi_2=.6, Pi_3=.7, A_observed=85*d, shadow=shadow)
    return dict(corridor_id="test", mode="actuated" if actuated else "static", seed=1,
                d=d, p=0., epsilon=0., mask="mask", axis="baseline", obs=obs,
                strategy="no_eco", completed=1., collapse=False, reconciled=True,
                collisions=0, teleports=0, co2_kg=100)


def test_four_groups_criticality_and_load_boundary():
    static = phase.observables(85, 100, 70, .5, .9, "static")
    assert static["Pi_1"] == static["X_eff"] == .85 and static["Pi_4"] == 0.
    assert static["R"] == .9
    act = phase.observables(85, 100, 80, 1.02, .9, "actuated")
    assert act["Pi_4"] == .2 and act["R"] == act["X_eff"] == pytest.approx(85/80)
    assert phase.observables(1, 4, 4, 1.1, .5, "static")["R"] == 1.1
    base = _surface_reference()
    calls = base["obs"]["shadow"]["calls"]
    calls["u"] = [(t / 1.1, speed * 1.1) for t, speed in calls["u"]]
    treatment = dict(base, axis="epsilon", p=.5, epsilon=.2,
                     obs=dict(base["obs"], Pi_2=1.2, green_service=70), co2_kg=98)
    result = phase._surface_row(treatment, base, {})
    assert result["d_crit_service"] == pytest.approx(.9/(.85*1.1))
    assert result["R"] == pytest.approx(.85*1.1/.9)
    assert result["observed_R"] == pytest.approx(.85*1.1/.7)
    assert result["delta_co2_kg"] == -2


def test_actuated_shadow_gap_threshold_storage_and_treatment_blindness():
    base = _surface_reference()
    shadow = base["obs"]["shadow"]
    phase0 = shadow["rings"]["A"]["phases"][0]
    assert phase._shadow_green(phase0, 0, phase._loop_occupancy(shadow["calls"], 0, 1.), 0) == 36.
    assert phase._shadow_green(phase0, 0, phase._loop_occupancy(shadow["calls"], 0, 1.2), 0) == pytest.approx(15.3)
    treated = dict(base, axis="epsilon", p=1., epsilon=.2,
                   obs=dict(base["obs"], green_service=50, Pi_2=1.5, Pi_3=1.6, A_observed=30))
    del treated["obs"]["shadow"]
    null = phase._surface_row(dict(treated, p=0.), base, {})
    full = phase._surface_row(treated, base, {})
    assert null["Pi_4"] == pytest.approx(.1)
    assert full["Pi_4"] > null["Pi_4"]
    assert full["Pi_1"] == pytest.approx(.85*1.2)
    assert full["X_eff"] == pytest.approx(full["Pi_1"]/(1-full["Pi_4"]))
    # Unconstrained queue exceeds storage. Untreated and shadow clocks remain distinct.
    assert full["R"] == full["Pi_2"] > 1 > null["Pi_2"]
    assert full["Pi_3"] != null["Pi_3"]
    assert full["observed_Pi_4"] == .5
    unchanged = phase._surface_row(dict(treated, epsilon=0.), base, {})
    arm = dict(treated, axis="penetration", epsilon=0., strategy=phase.FOCAL)
    frozen = phase._surface_row(arm, base, {phase.FOCAL: .2})
    alternative = phase._surface_row(dict(treated, obs=base["obs"], collapse=True), base, {})
    assert alternative["observed_Pi_4"] == pytest.approx(.1)
    for field in ("Pi_1", "Pi_2", "Pi_3", "Pi_4", "X_eff", "R"):
        assert unchanged[field] == null[field]
        assert full[field] == frozen[field] == alternative[field]
    static = _surface_reference(actuated=False)
    for p in (0., .5, 1.):
        assert phase._surface_row(dict(static, axis="epsilon", p=p, epsilon=.2), static, {})["Pi_4"] == 0.


def test_loop_occupied_at_minimum_and_last_exit_gap(tmp_path):
    with gzip.open(tmp_path / "arrivals.xml.gz", "wt", encoding="utf-8") as stream:
        stream.write('<detector><instantOut id="s2_u" state="enter" time="8" speed="1"/>'
                     '<instantOut id="s2_u" state="leave" time="13" speed="1"/></detector>')
    calls = phase._arrival_calls(tmp_path)
    occ = phase._loop_occupancy(calls, 0, 1.)
    assert occ["u"] == [(8., 13.)]
    green = _ring_phase(["u"], 12, 52)
    assert phase._shadow_green(green, 0, occ, 0) == 16.
    assert phase._shadow_green(green, 0, {"u": [(8., 9.)]}, 0) == 12.
    assert phase._shadow_green(green, 0, {"u": [(8., 9.), (12., 13.)]}, 0) == 16.
    # Occupancy can cross the start of a new phase and still extend it.
    assert phase._shadow_green(_ring_phase(["u"], 2, 20), 10, occ, 10) == 16.
    assert phase._loop_occupancy({"u": [(8., 1.), (9., .1)]}, 0, 1.25)["u"] == [
        (10., 16.25), (11.25, 21.25)]


def test_shadow_propagates_through_full_ring_and_uses_calls_after_untreated_end():
    states = [("Gr", 12, 52), ("yr", 3, 3), ("rr", 3, 3),
              ("rG", 12, 52), ("ry", 3, 3), ("rr", 3, 3)]
    program = dict(type="actuated", params={"max-gap": "3"},
                   phases=[dict(state=state, minDur=low, maxDur=high, duration=low)
                           for state, low, high in states])
    topology = dict(links={"a": {0}, "b": {1}}, onward={})
    first = dict(start_s=0, end_s=12, phase_index=0)
    ring = phase._phase_inputs(first, program, topology,
                               lambda state: [lane for i, lane in enumerate("ab") if state[i] == "G"])
    occ = phase._loop_occupancy({"a": [(8., 1.), (15., 1.)], "b": [(38., 1.)]}, 0, 1.)
    actual = list(phase._shadow_phases(ring, 0, 60, occ))
    assert actual == [(0, 23, ["a"]), (23, 26, []), (26, 29, []), (29, 46, ["b"]),
                      (46, 49, []), (49, 52, []), (52, 60, ["a"])]
    # Early gap-out starts the cross street and following cycle earlier.
    assert list(phase._shadow_phases(ring, 0, 48, {}))[::3] == [
        (0, 12, ["a"]), (18, 30, ["b"]), (36, 48, ["a"])]
    # Scoring can begin halfway through a clearance interval.
    ring.update(start_s=358, phase_index=2)
    assert list(phase._shadow_phases(ring, 360, 374, {})) == [
        (360, 361, []), (361, 373, ["b"]), (373, 374, [])]


def test_post_green_arrivals_cannot_consume_earlier_service():
    obs = _surface_reference(actuated=False)["obs"]
    shadow = obs["shadow"]
    shadow["rings"]["A"]["phases"] = [_ring_phase(["u"], 42), _ring_phase([], 48)]
    shadow["cycles"] = [dict(begin_s=t, end_s=t+1, arrivals={"u": int(43 <= t < 48)},
                             other_inflow={}, downstream_service={}) for t in range(60)]
    service, pi2, pi3 = phase._shadow_service(obs, 1.)
    assert service == 21 and pi3 == 0
    assert pi2 * shadow["K_u"]["u"] == 5
    # An entrance in the last fractional green second cannot discharge before
    # traversing the lane, even if the bin contains an earlier half-second of service.
    shadow["rings"]["A"]["phases"][0] = _ring_phase(["u"], 42.5)
    shadow["cycles"][42]["arrivals"]["u"] = 1
    assert phase._shadow_service(obs, 1.) == (21.25, 6/20, 0.)


def test_two_junctions_share_one_stock_and_route_only_actual_discharge():
    shadow = dict(K_u={"E0": 20, "E1": 10}, K_d={"E1": 10, "E2": 1},
                  initial={"E0": 1, "E1": 0, "E2": 0}, travel_s={"E0": 1, "E1": 2},
                  turns={"E0": {"E1": 1.}, "E1": {"E2": 1.}}, calls={},
                  rings={"a": dict(start_s=0, phase_index=0, phases=[_ring_phase([], 4)]),
                         "b": dict(start_s=0, phase_index=0, phases=[_ring_phase(["E1"], 4)])})
    obs = {"shadow": shadow}
    # The untreated E2 sensor observed traffic on E1. A red first light in
    # the shadow cannot feed E1 or E2 even when the second light is green.
    steps = [dict(begin_s=t, end_s=t+1, arrivals={"E1": int(t == 0)}, other_inflow={},
                  downstream_service={"E1": int(t == 1)}) for t in range(4)]
    shadow["cycles"] = steps
    assert phase._shadow_service(obs, 1.) == (2., 1/20, 0.)
    shadow["rings"]["a"]["phases"] = [_ring_phase(["E0"], 4)]
    # The vehicle occupies E1 in both storage metrics during its traversal.
    shadow["cycles"] = steps[:2]
    assert phase._shadow_service(obs, 1.) == (2., 1/10, 1/10)
    shadow["cycles"] = steps
    assert phase._shadow_service(obs, 1.) == (4., 1/10, 1.)


@pytest.mark.parametrize("source", ["u", "cross"])
def test_interior_lane_change_counts_one_vehicle(source):
    # The car enters v from the first junction, then changes to the adjacent
    # left-turn lane before the second junction turns green.
    other = {16: {"v": 1}} if source == "cross" else {}
    arrivals = {16: {"v": 1}, 17: {"adjacent": 1}}
    shadow = dict(K_u={"u": 10, "v": 10, "adjacent": 10}, K_d={"v": 10, "through": 1, "left": 10},
                  initial=dict(u=int(source == "u"), v=0, adjacent=0, through=0, left=0),
                  travel_s={"u": 1, "v": 1, "adjacent": 1}, calls={},
                  turns={"u": {"v": 1.}, "v": {"through": 1.}, "adjacent": {"left": 1.}},
                  rings={"a": dict(start_s=15, phase_index=0, phases=[_ring_phase(["u"], 5)]),
                         "b": dict(start_s=15, phase_index=0,
                                   phases=[_ring_phase([], 3), _ring_phase(["v", "adjacent"], 2)])},
                  cycles=[dict(begin_s=t, end_s=t+1, arrivals=arrivals.get(t, {}),
                               other_inflow=other.get(t, {}), downstream_service={}) for t in range(15, 20)])
    shadow.update(phase._flow_scales(set(shadow["K_u"]), set(shadow["K_d"]),
                                     {f"{source}|a|0|v": 1, "adjacent|b|1|left": 1}, other,
                                     Counter(v=1, adjacent=1, left=1), Counter(v=1, adjacent=1)))
    assert shadow["phi_u"] == {"u": 1., "v": 0., "adjacent": 1.}
    _, service = phase._shadow_schedule(shadow, 1.)
    stocks = {row["begin_s"]: stock.copy() for row, stock in phase._shadow_steps(
        shadow, 1., service, conserved=True)}
    assert sum(stocks[17].values()) == stocks[17]["adjacent"] == 1.
    assert stocks[19]["through"] == 0. and stocks[19]["left"] == 1.
    # Legacy Stage 2A still fills the one-slot through lane.
    assert phase._shadow_service({"shadow": shadow}, 1.) == (4.5, .1, 1.)


def test_shadow_peaks_include_initial_stock_and_survive_later_clearance():
    ref = _surface_reference(actuated=False)
    ref["obs"]["A_observed"] = 35
    shadow = ref["obs"]["shadow"]
    shadow["initial"] = {"u": 4, "v": 5}
    for cycle in shadow["cycles"]:
        k, second = divmod(cycle["begin_s"], 90)
        rate = 1/40 if second < 40 else 0.
        cycle.update(arrivals={"u": [30, 5, 0, 0, 0][k] * rate},
                     downstream_service={"v": (20 if k else 10) * rate})
    row = phase._surface_row(ref, ref, {"no_eco": 0.})
    assert row["Pi_1"] == pytest.approx(35/100)
    assert row["Pi_2"] == pytest.approx((4+30-20)/20)
    # In the next 37 seconds of green, upstream discharges at capacity, so
    # receiving stock continues to rise at the cross-street inflow rate.
    assert row["Pi_3"] == row["R"] == pytest.approx((5+20+1-10+37/40)/20)


def test_cross_street_inflow_keeps_baseline_crossing_clock(tmp_path):
    events = [dict(t_s=t, movement_id="cross") for t in (359, 360, 365, 390, 450)]
    events.append(dict(t_s=401, movement_id="controlled"))
    with gzip.open(tmp_path / "crossings.json.gz", "wt", encoding="utf-8") as stream:
        json.dump(dict(crossings=events), stream)
    other = phase._cross_inflow(tmp_path, {"cross": "v"}, 360, 450)
    assert [other[t]["v"] for t in (360, 365, 390, 420)] == [1, 1, 1, 0]


@pytest.mark.parametrize("approaches,crossed", [(("u_0", "u_1"), 323), (("u_1",), 441)])
def test_conserved_approach_entries_and_cycle_storage(tmp_path, approaches, crossed):
    moves = {(u, "T", i): dict(from_lane=u, to_lane="v", movement_id=f"{u}|T|{i}|v")
             for i, u in enumerate(approaches)}
    slots = {**dict.fromkeys(approaches, 10), "v": 1}
    net = dict(core_lanes=approaches, movement_map=moves, tls_link_movements={}, detector_topology={"T": {}},
               lane_storage_slots=slots, lane_lengths=dict.fromkeys(slots, 10), lane_speeds=dict.fromkeys(slots, 10))
    state = "G" * len(approaches)
    net["tls_programs"] = {"T": {"0": dict(type="static", params={}, phases=[dict(duration=90, state=state)])}}
    signal = dict(tl_id="T", program="0", phase_index=0, tls_type="static", state=state, start_s=0)
    mid = moves["u_1", "T", len(approaches)-1]["movement_id"]
    run = dict(fixed_window=dict(start_s=0, end_s=900, Q_x={mid: crossed}),
               detector_telemetry=dict(phases=[], right_censored_phases=[signal]))
    with gzip.open(tmp_path / "storage.xml.gz", "wt") as stream:
        stream.write("<detector>")
        for lane, t in product(slots, range(900)):
            n = int(lane != "u_0" and t < 882 and t % 2 == 0)
            stream.write(f'<interval begin="{t}" end="{t+1}" id="s2_{lane}" maxVehicleNumber="{n}" '
                         f'meanVehicleNumber="{n}" nVehEntered="{n}" nVehSeen="{n}" nVehLeft="{n}"/>')
        stream.write("</detector>")
    obs = phase._observations(tmp_path, net, run, baseline=True)
    assert obs["A_observed"] == 441 and obs["A_conserved"] == crossed
    assert obs["shadow"]["phi_u"]["u_1"] == crossed / 441
    assert obs["shadow"]["out_scale_v"]["v"] == crossed / 441
    assert obs["Pi_2"] == .1 and obs["Pi_2_cycle90"] == .05
    assert obs["Pi_3"] == 1. and obs["Pi_3_cycle90"] == .5


def test_cycle_storage_one_passing_car_and_partial_window():
    stocks = {10: {"u": 0, "v": 1}, 100: {"u": 1, "v": 1}}
    slots = {"u": 1, "v": 1}
    # A trailing partial cycle is excluded if a full cycle exists.
    assert phase._cycle_storage(stocks, 10, 101, slots, {"u"}, {"v"})[1:] == (0., 1/90)
    assert phase._cycle_storage(stocks, 10, 12, slots, {"u"}, {"v"})[1:] == (0., .5)


def test_cycle_shadow_terminal_balance_keeps_early_exits():
    ref = _surface_reference(actuated=False)["obs"]
    shadow = ref["shadow"]
    # Two corridor crossings and two cross-street entries map to two E2 entries.
    scales = phase._flow_scales({"u"}, {"v"}, {"u|T|0|v": 2, "cross|T|1|v": 2},
                                {1: {"v": 2}}, Counter(u=4, v=2), Counter(u=4, v=2))
    assert scales == dict(phi_u={"u": .5}, psi_v={"v": .5}, out_scale_v={"v": 1.})
    shadow.update(scales)
    shadow["cycles"] = [dict(begin_s=t, end_s=t+1, arrivals={"u": 4} if t == 0 else {},
                             other_inflow={"v": 2} if t == 1 else {},
                             downstream_service={"v": 1} if t < 2 else {}) for t in range(5)]
    # The two early exits cancel the scaled cross inflow and four half-vehicle discharges.
    assert phase._shadow_service_cycle90(ref, 1.) == (2.5, .05, 0.)
    assert phase._shadow_service(ref, 1.) == (2.5, .2, .15)


def test_persistent_same_lane_or_uncleared_demand():
    assert phase._persistent({"u": [0., .85, .9, .85]})
    assert phase._persistent({"u": [0.]*3, "v": [.85]*3})
    assert not phase._persistent({"u": [.9, .9, .84, .9], "v": [0., 0., .9, 0.]})
    service = dict(completed_demand_ratio=.95, unfinished_running_end=0, uninserted_waiting_end=1)
    assert phase._collapse(service, True)
    assert not phase._collapse(service, False)
    service.update(completed_demand_ratio=.949)
    assert phase._collapse(service, False)
    assert not phase._collapse(dict(service, uninserted_waiting_end=0), False)


@pytest.mark.parametrize("failed", [None, "top", "fixed_window", "complete_clearance", "unbalanced"])
def test_stage2_requires_conserved_cohorts_at_all_levels(tmp_path, failed):
    cfg = dict(out_json=str(tmp_path / "run.json"), seed=1, strategy="no_eco", scoring_start_s=0,
               scoring_end_s=90, expected_catchment_sha256="mask")
    job = dict(cfg=cfg, corridor_id="c", mode="static", job_id="test", axis="baseline",
               p=0., d=1., epsilon=0.)
    service = dict(collisions_total=0, teleports_total=0, completed_demand_ratio=1.,
                   cohort_due_count=3, loaded=3, arrived=3, running_end=0, waiting_end=0,
                   reservoir_removed=0, cohort_conservation_residual=0,
                   unfinished_running_end=0, uninserted_waiting_end=0, cohort_conservation_ok=failed != "top")
    run = dict(job=job, seed=1, strategy="no_eco", penetration=0., catchment_sha256="mask",
               service_ledger=service, observations=dict(sustained=False))
    for name in phase.runner.WINDOWS:
        run[name] = dict(start_s=0, end_s=90, service_ledger=dict(service, cohort_conservation_ok=failed != name),
                         reconciliation=dict(within_0_2_percent=True), mfd_anomalies_count=0,
                         emissions_live=dict(catchment_total=dict(co2_kg=1.)))
    if failed == "unbalanced":
        run["complete_clearance"]["service_ledger"]["arrived"] -= 1
    Path(cfg["out_json"]).write_text(json.dumps(run, allow_nan=False), encoding="utf-8")
    manifest = tmp_path / "test.jsonl"
    phase._manifest(manifest, [job])
    row, = phase._read_runs([manifest])
    assert row["reconciled"] is (failed is None)


def test_grg_h_qualification_default_response_and_missing_arm_error(tmp_path, qualification, monkeypatch):
    defaults = []
    monkeypatch.setattr(phase, "evaluate_stage2ab", lambda root, manifests, path, **kw: defaults.append(path))
    assert cli("evaluate-stage2ab", "--out-root", tmp_path, "--manifests", "pair.jsonl") == 0
    assert defaults[0].name == "V8_1_QUALIFICATION_684.json"
    base = _surface_reference(actuated=False)
    treated = dict(base, axis="penetration", p=1., strategy="grg_h_v8")
    responses = phase._platoon_responses(qualification)
    assert phase._surface_row(treated, base, responses)["headway_change"] == pytest.approx(.025)
    cases = phase.batch._read(qualification)["cases"][:-1]
    old = tmp_path / "V8_1_QUALIFICATION_648.json"
    old.write_text(json.dumps({"cases": cases}, allow_nan=False), encoding="utf-8")
    with pytest.raises(ValueError, match="grg_h_v8.*--platoon-json"):
        phase._surface_row(treated, base, phase._platoon_responses(old))


def test_missing_guarded_arm_requires_explicit_reduced_panel(tmp_path, monkeypatch, qualification):
    rows = []
    for d in phase.DEMAND:
        base = _surface_reference(d, actuated=False)
        base["collapse"] = d >= 1.
        base["obs"]["A_observed"] = 100*d
        rows.append(base)
        for p, (arm, response) in product(phase.PENETRATION[1:], [(phase.FOCAL, .1), ("grg_v8", .05)]):
            rows.append(dict(base, axis="penetration", strategy=arm, p=p, collapse=d*(1+p*response) >= 1.))
        for eps in phase.EXPANSION[1:]:
            rows.append(dict(base, axis="epsilon", p=1., epsilon=eps, collapse=d*(1+eps) >= 1.))
    monkeypatch.setattr(phase, "_read_runs", lambda _: iter(rows))
    monkeypatch.setattr(phase, "_shadow_service", lambda ref, factor: (100., .1, .1))
    args = ("evaluate-stage2ab", "--out-root", tmp_path, "--manifests", "panel.jsonl",
            "--platoon-json", qualification)
    with pytest.raises(ValueError, match="missing.*grg_h_v8"):
        cli(*args)
    summary = tmp_path / "STAGE2AB_PHASE_SUMMARY.json"
    assert not summary.exists()
    assert cli(*args, "--expected-guarded-arms", "grg_v8") == 0
    gate = phase.batch._read(summary)["boundary_gate"]
    assert gate["passed"] and gate["supported"] == gate["total"] == 25


@pytest.mark.parametrize("axis", ["berlin", "hysteresis"])
def test_controller_completeness_is_per_seed_and_level(axis):
    arms = ("no_eco", "pure_red_v8", *phase.GUARDED_ARMS)
    levels = [(1., "free"), (1., "pre_congested")] if axis == "hysteresis" else [(.2, None), (.4, None)]
    rows = [dict(corridor_id="c", mode="static", axis=axis, d=1., initial=initial, seed=seed,
                 p=0. if arm == "no_eco" else p, strategy=arm)
            for seed, (p, initial), arm in product((1, 2), levels, arms)
            if axis == "hysteresis" or arm != "no_eco" or p == .2]
    phase._check_controller_panels(rows, "pure_red_v8", phase.GUARDED_ARMS)
    with pytest.raises(ValueError, match="missing.*grg_h_v8"):
        phase._check_controller_panels(rows[:-1], "pure_red_v8", phase.GUARDED_ARMS)


def test_gate_denominator_local_spacing_and_carbon():
    rows = []
    for i, d, seed in product(range(6), phase.BERLIN_D, range(2)):
        rows.append(dict(corridor_id=str(i), mode="static", axis="berlin", strategy=phase.FOCAL,
                         p=.4, epsilon=0., seed=seed, d=d, valid_pair=True,
                         R=d/(1. if i < 4 else .85), collapse=d >= 1.05 and i < 5, delta_co2_kg=d-.9))
    gate = phase.boundary_gate(rows)
    assert (gate["hits"], gate["supported"], gate["total"]) == (4, 5, 6)
    assert gate["fraction"] == .8 and gate["passed"]
    first = gate["slices"][0]
    assert first["d_crit_anal"] == 1. and first["d_crit_emp"] == 1.05
    assert first["error_grid_steps"] == pytest.approx(1)
    assert first["d_zero_CO2"] == pytest.approx(.9)
    assert gate["slices"][-1]["unsupported_reason"] == "no_observed_onset"
    # All four bracketed predictions are accurate. A fifth slice is censored.
    perfect = [dict(r, delta_co2_kg=1.) for r in rows if r["corridor_id"] != "4"]
    threshold = phase.boundary_gate(perfect)
    assert threshold["passed"] and threshold["fraction"] == 1. and threshold["coverage"] == .8
    assert all(s["d_zero_CO2"] is None for s in threshold["slices"])
    # Censor one more at the low-demand end. Accuracy remains 100%.
    for row in perfect:
        if row["corridor_id"] == "3":
            row["collapse"] = True
    sparse = phase.boundary_gate(perfect)
    assert sparse["supported"] == sparse["hits"] == 3 and sparse["total"] == 5
    assert sparse["fraction"] == 1. and not sparse["passed"]
    for row in rows:
        if row["corridor_id"] == "0":
            row["R"] = .5
    gate = phase.boundary_gate(rows)
    assert not gate["passed"] and gate["fraction"] == .6
    assert not phase.boundary_gate([])["passed"]
    assert phase._crossing([.7, .8, .9], [0, 0, 0], True) is None
    assert phase._crossing([.7, .8, .9], [1, 0, 1], True) is None


def _ramp(seed, initial, recovery, effect):
    cycles = []
    for k, d in enumerate(phase.RAMP):
        shift = effect if 30 <= k < 60 else 0
        q = 6 + shift if k < 60 else (6 if recovery else 14)
        cycles.append(dict(cycle=k+1, d=d, branch="up" if k < 30 else "down" if k < 60 else "recovery",
                           queue=q, co2_kg=15+2*shift))
    return dict(corridor_id="chain3_static", seed=seed, mode="static", strategy="grg_v8",
                initial=initial, cycles=cycles, reconciled=True, collisions=0, teleports=0)


@pytest.mark.parametrize("recoveries,effect,metastable", [(3, True, True), (4, True, False), (0, False, False)])
def test_paired_loops_recovery_and_terminology(recoveries, effect, metastable):
    ramps = [_ramp(seed, initial, seed < recoveries, seed+1 if effect else 0)
             for seed, initial in product(range(8), ("free", "pre_congested"))]
    result, csv_rows = phase._hysteresis(ramps)
    assert result["seeds"] == 8 and result["runs"] == 16
    assert result["queue"]["p"] == (pytest.approx(2/256) if effect else 1.)
    assert result["co2_kg"]["mean"] == (9 if effect else 0)
    assert result["recovery_fraction"] == recoveries/8
    assert result["terminology_recommendation"] == (
        "metastable_hysteresis" if metastable else "finite_network_nonlinear_crossover")
    assert len(csv_rows) == 16*90
    assert csv_rows[0]["queue_area"] == pytest.approx(.55 if effect else 0.)
    assert phase._paired_test([1.])["p"] == 1.
    with pytest.raises(ValueError, match="initialization"):
        phase._hysteresis(ramps[1:])


def test_evaluation_outputs_paired_baseline_and_hysteresis(tmp_path, monkeypatch):
    data = []
    for d in phase.DEMAND:
        ref = _surface_reference(d, actuated=False)
        data.extend([ref, dict(ref, p=1., epsilon=.2, axis="epsilon", co2_kg=100+d-.85,
                               collapse=d >= 1., completed=.8 if d >= 1. else 1.)])
        data.extend(dict(ref, axis="penetration", strategy=arm, p=1.)
                    for arm in (phase.FOCAL, *phase.GUARDED_ARMS))
    effects = {"no_eco": 0, phase.FOCAL: 3, "grg_v8": 2, "grg_h_v8": 1}
    data.extend(dict(_ramp(seed, initial, False, effects[arm]), axis="hysteresis", strategy=arm)
                for seed, initial, arm in product(range(8), ("free", "pre_congested"), effects))
    monkeypatch.setattr(phase, "_read_runs", lambda _: iter(data))
    monkeypatch.setattr(phase, "_platoon_responses", lambda _: dict.fromkeys(effects, 0.))
    phase.evaluate_stage2ab(tmp_path, [], None)
    result = json.loads((tmp_path / "STAGE2AB_PHASE_SUMMARY.json").read_text())
    assert result["terminology_recommendation"] == "metastable_hysteresis"
    by_arm = result["hysteresis"]["by_strategy"]
    assert {arm: stats["queue"]["mean"] for arm, stats in by_arm.items()} == effects
    assert all(stats["seeds"] == 8 and stats["runs"] == 16 for stats in by_arm.values())
    gate = result["boundary_gate"]
    assert not gate["passed"] and gate["supported"] == 1
    assert gate["total"] == 5 and gate["coverage"] == .2 and gate["fraction"] == 1.
    estimate = gate["slices"][1]
    assert estimate["d_crit_anal"] == pytest.approx(1/(.85*1.2))
    assert estimate["d_zero_CO2"] == pytest.approx(.85)
    for name, count in (("SURFACE_GRID", 55), ("HYSTERESIS", 4*16*90)):
        with (tmp_path / f"STAGE2A_{name}.csv").open() as f:
            assert len(list(csv.DictReader(f))) == count


def test_live_matched_arms_and_imposed_tau(tmp_path, assets, qualification):
    jobs = list(phase.stage2a_jobs(assets, [1001], chains=[3], modes=["actuated"]))
    batch = [j for j in jobs if j["d"] == phase.DEMAND[0] and (
        j["axis"] == "baseline" or j["axis"] == "penetration" and j["p"] == 1. or j["epsilon"] == .2)]
    manifest = tmp_path / "paired.jsonl"
    for i, job in enumerate(batch):
        job["cfg"].update(warmup_s=0, scoring_start_s=0, scoring_end_s=90, clearance_end_s=540,
                          out_json=str(tmp_path / f"{i}.json"))
    phase._manifest(manifest, batch)
    assert cli("run-stage2a-shard", "--manifest", manifest, "--start", 0, "--end", 5, "--workers", 1) == 0
    results = [phase.batch._read(job["cfg"]["out_json"]) for job in batch]
    assert len({r["service_ledger"]["cohort_due_count"] for r in results}) == 1
    obs = results[0]["observations"]
    shadow = obs["shadow"]
    assert shadow["K_u"] and shadow["K_d"]
    bins = shadow["cycles"]
    assert (bins[0]["begin_s"], bins[-1]["end_s"]) == (0, 90)
    assert len(bins) == 90 and all(b["end_s"]-b["begin_s"] == 1 for b in bins)
    assert sum(sum(b["arrivals"].values()) for b in bins) == obs["A_observed"] > 0
    assert any(speed > 0 for calls in shadow["calls"].values() for _, speed in calls)
    assert len(shadow["rings"]) == 3
    for ring in shadow["rings"].values():
        assert len(ring["phases"]) == 6
        assert all(set(p["detector_gaps"].values()) == {3.} and (p["minDur"], p["maxDur"]) == (12., 52.)
                   for p in ring["phases"][::3])
    assert all(r["advisory_telemetry"]["eligible_vehicle_steps"] > 0 for r in results[1:4])
    assert results[4]["advisory_telemetry"]["commanded_steps"] == 0
    assert cli("evaluate-stage2ab", "--out-root", tmp_path, "--manifests", manifest,
               "--platoon-json", qualification) == 0
    with (tmp_path / "STAGE2A_SURFACE_GRID.csv").open() as f:
        baseline, focal, grg, grg_h, imposed = csv.DictReader(f)
    assert float(imposed["Pi_1"]) == pytest.approx(1.2 * float(baseline["Pi_1"]))
    assert [r["strategy"] for r in (focal, grg, grg_h)] == [phase.FOCAL, "grg_v8", "grg_h_v8"]
    assert [float(r["headway_change"]) for r in (focal, grg, grg_h)] == pytest.approx([.1, .05, .025])
    gate = phase.batch._read(tmp_path / "STAGE2AB_PHASE_SUMMARY.json")["boundary_gate"]
    assert {s["strategy"] for s in gate["slices"]} == {"no_eco", phase.FOCAL, "grg_v8", "grg_h_v8"}
    assert not gate["passed"] and gate["supported"] == 0


@pytest.mark.parametrize("arm", ["no_eco", "grg_h_v8"])
def test_live_cycle_observations_and_preloading(monkeypatch, assets, arm):
    # Exercise native E2, edgeData and MFD clocks without a 90-cycle unit test.
    monkeypatch.setattr(phase, "RAMP", (.70, 1.25, .70))
    jobs = list(phase.stage2a_jobs(assets, [1001], hysteresis=True, chains=[3], modes=["static"]))
    for job in jobs:
        job["cfg"].update(warmup_s=90, scoring_start_s=90, scoring_end_s=360, clearance_end_s=900)
    free, congested = (phase.run_chain(j) for j in jobs if j["cfg"]["strategy"] == arm)
    assert congested["fixed_window"]["service_ledger"]["running_start"] > free["fixed_window"]["service_ledger"]["running_start"]
    for run in (free, congested):
        window = run["fixed_window"]
        bins = window["mfd_30s_series"]
        assert len(bins) == 9 and bins[0]["begin_s"] == 90 and bins[-1]["t_s"] == 360
        assert {"N_running", "N_halting", "P_veh_km_h", "G_outflow_veh_h"} <= bins[0].keys()
        assert [c["d"] for c in run["cycles"]] == list(phase.RAMP)
        assert sum(c["co2_kg"] for c in run["cycles"]) == pytest.approx(
            window["emissions_live"]["catchment_total"]["co2_kg"], rel=.002)
