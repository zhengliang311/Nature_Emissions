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
    assert len(runs) == len({r["job_id"] for r in runs}) == 6*11*8*(1+16+8)
    assert len({r["cfg"]["out_json"] for r in runs}) == 13200
    assert Counter(r["axis"] for r in runs) == dict(baseline=528, penetration=8448, epsilon=4224)
    assert {r["d"] for r in runs} == {i/100 for i in range(70, 131, 6)}
    assert {r["p"] for r in runs if r["axis"] != "epsilon"} == {i/8 for i in range(9)}
    assert {r["epsilon"] for r in runs} == {i/40 for i in range(9)}
    assert {r["cfg"]["strategy"] for r in runs if r["axis"] == "penetration"} == {
        "glidepath_ead_v8", "grg_v8"}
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
    assert len(ramps) == len({r["job_id"] for r in ramps}) == 6*3*2*8
    assert {r["initial"] for r in ramps} == {"free", "pre_congested"}
    assert all(r["cfg"]["scoring_end_s"] - r["cfg"]["scoring_start_s"] == 8100 for r in ramps)
    assert phase.RAMP[:30] == phase.RAMP[30:60][::-1]
    assert phase.RAMP[0] == .7 and phase.RAMP[29] == 1.25 and phase.RAMP[-30:] == (.7,)*30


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


def test_berlin_grid_frozen_schedules_and_v83(assets, tmp_path):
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
    assert cli(*args) == 0
    jobs = read_jobs(manifest)
    assert len(jobs) == len({j["cfg"]["out_json"] for j in jobs}) == 180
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

    for job in jobs[::6]:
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
    assert phase.batch.main(["run-shard", "--manifest", str(manifest), "--start", "0", "--end", "2",
                             "--workers", "1"]) == 0
    subset = tmp_path / "pair.jsonl"
    phase._manifest(subset, jobs[:2])
    assert cli("evaluate-stage2ab", "--out-root", tmp_path, "--manifests", subset) == 0
    with (tmp_path / "STAGE2A_SURFACE_GRID.csv").open() as f:
        base, treated = csv.DictReader(f)
    assert base["strategy"] == "no_eco" and treated["strategy"] == phase.FOCAL
    assert float(base["delta_co2_kg"]) == 0
    assert float(base["A_observed"]) > 0 and float(base["Pi_2"]) > 0


def test_four_groups_criticality_and_load_boundary():
    static = phase.observables(85, 100, 70, .5, .9, "static")
    assert static["Pi_1"] == static["X_eff"] == .85 and static["Pi_4"] == 0.
    assert static["R"] == .9
    act = phase.observables(85, 100, 80, 1.02, .9, "actuated")
    assert act["Pi_4"] == .2 and act["R"] == act["X_eff"] == pytest.approx(85/80)
    assert phase.observables(1, 4, 4, 1.1, .5, "static")["R"] == 1.1
    base = dict(corridor_id="test", seed=1, d=1., p=0., epsilon=0., mask="mask", axis="baseline",
                obs=dict(S_H=100, green_service=90, actuated=True, Pi_2=.6, Pi_3=.7, A_observed=81),
                strategy="no_eco", completed=1., collapse=False, reconciled=True,
                collisions=0, teleports=0, co2_kg=100)
    treatment = dict(base, axis="epsilon", p=.5, epsilon=.2,
                     obs=dict(base["obs"], Pi_2=1.2, green_service=70), co2_kg=98)
    result = phase._surface_row(treatment, base, {})
    assert result["d_crit_service"] == pytest.approx(.9/(.85*1.1))
    assert result["R"] == pytest.approx(.85*1.1/.9)
    assert result["observed_R"] == pytest.approx(.85*1.1/.7)
    assert result["delta_co2_kg"] == -2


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
        obs = dict(Pi_2=.5, Pi_3=.55, actuated=False, A_observed=100*d, S_H=100., green_service=100.)
        ref = dict(corridor_id="A", mode="static", axis="baseline", d=d, p=0., epsilon=0.,
                   seed=1, strategy="no_eco", obs=obs, mask="A", co2_kg=100., completed=1.,
                   collapse=False, collisions=0, teleports=0, reconciled=True)
        data.extend([ref, dict(ref, p=1., epsilon=.2, axis="epsilon", co2_kg=100+d-.85,
                               collapse=d >= 1., completed=.8 if d >= 1. else 1.)])
    data.extend(dict(_ramp(seed, initial, False, 1), axis="hysteresis")
                for seed, initial in product(range(8), ("free", "pre_congested")))
    monkeypatch.setattr(phase, "_read_runs", lambda _: iter(data))
    monkeypatch.setattr(phase, "_platoon_responses", lambda _: {"no_eco": 0.})
    phase.evaluate_stage2ab(tmp_path, [], None)
    result = json.loads((tmp_path / "STAGE2AB_PHASE_SUMMARY.json").read_text())
    assert result["terminology_recommendation"] == "metastable_hysteresis"
    gate = result["boundary_gate"]
    assert gate["passed"] and gate["supported"] == 1
    estimate = gate["slices"][1]
    assert estimate["d_crit_anal"] == pytest.approx(1/(.85*1.2))
    assert estimate["d_zero_CO2"] == pytest.approx(.85)
    for name, count in (("SURFACE_GRID", 22), ("HYSTERESIS", 16*90)):
        with (tmp_path / f"STAGE2A_{name}.csv").open() as f:
            assert len(list(csv.DictReader(f))) == count


def test_live_matched_arms_and_imposed_tau(tmp_path, assets):
    jobs = list(phase.stage2a_jobs(assets, [1001], chains=[3], modes=["actuated"]))
    batch = [jobs[i] for i in (0, 15, 16, 24)]
    manifest = tmp_path / "paired.jsonl"
    for i, job in enumerate(batch):
        job["cfg"].update(warmup_s=0, scoring_start_s=0, scoring_end_s=90, clearance_end_s=540,
                          out_json=str(tmp_path / f"{i}.json"))
    phase._manifest(manifest, batch)
    assert cli("run-stage2a-shard", "--manifest", manifest, "--start", 0, "--end", 4, "--workers", 1) == 0
    results = [phase.batch._read(job["cfg"]["out_json"]) for job in batch]
    assert len({r["service_ledger"]["cohort_due_count"] for r in results}) == 1
    assert results[1]["advisory_telemetry"]["eligible_vehicle_steps"] > 0
    assert results[2]["advisory_telemetry"]["eligible_vehicle_steps"] > 0
    assert results[3]["advisory_telemetry"]["commanded_steps"] == 0
    assert cli("evaluate-stage2ab", "--out-root", tmp_path, "--manifests", manifest) == 0
    with (tmp_path / "STAGE2A_SURFACE_GRID.csv").open() as f:
        baseline, focal, grg, imposed = csv.DictReader(f)
    assert float(imposed["Pi_1"]) == pytest.approx(1.2 * float(baseline["Pi_1"]))
    assert float(focal["headway_change"]) != float(grg["headway_change"])
    gate = phase.batch._read(tmp_path / "STAGE2AB_PHASE_SUMMARY.json")["boundary_gate"]
    assert not gate["passed"] and gate["supported"] == 0


def test_live_cycle_observations_and_preloading(monkeypatch, assets):
    # Exercise native E2, edgeData and MFD clocks without a 90-cycle unit test.
    monkeypatch.setattr(phase, "RAMP", (.70, 1.25, .70))
    jobs = list(phase.stage2a_jobs(assets, [1001], hysteresis=True, chains=[3], modes=["static"]))
    for job in jobs:
        job["cfg"].update(warmup_s=90, scoring_start_s=90, scoring_end_s=360, clearance_end_s=900)
    free, congested = (phase.run_chain(jobs[i]) for i in (0, 3))
    assert congested["fixed_window"]["service_ledger"]["running_start"] > free["fixed_window"]["service_ledger"]["running_start"]
    for run in (free, congested):
        window = run["fixed_window"]
        bins = window["mfd_30s_series"]
        assert len(bins) == 9 and bins[0]["begin_s"] == 90 and bins[-1]["t_s"] == 360
        assert {"N_running", "N_halting", "P_veh_km_h", "G_outflow_veh_h"} <= bins[0].keys()
        assert [c["d"] for c in run["cycles"]] == list(phase.RAMP)
        assert sum(c["co2_kg"] for c in run["cycles"]) == pytest.approx(
            window["emissions_live"]["catchment_total"]["co2_kg"], rel=.002)
