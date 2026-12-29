"""Stage 2C tests with synthetic panels and a live SUMO treatment fixture."""
import csv
import gzip
import hashlib
import json
import math
import sys
import xml.etree.ElementTree as ET
from itertools import combinations, product
from pathlib import Path
from statistics import mean

import numpy as np
import pytest
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.stage11_v8_route_d import v8_6_stage2c_prospective as stage
from test_v8_2_accounting import scenario


def cli(*args):
    assert stage.main(list(map(str, args))) == 0


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
    return path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def jobs(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def assert_sealed(payload, key):
    raw = json.dumps({k: v for k, v in payload.items() if k != key}, sort_keys=True,
                     allow_nan=False, separators=(",", ":"))
    assert payload[key] == hashlib.sha256(raw.encode()).hexdigest()


def network(root, city):
    """Two neighboring junctions feed the same lane in each spatial block."""
    n = stage.CITIES[city]
    xml = ET.Element("net")
    for i in range(n):
        for edge in [f"in{i}"] + ([f"out{i//2}"] if not i % 2 else []):
            e = ET.SubElement(xml, "edge", id=edge)
            ET.SubElement(e, "lane", id=edge+"_0", length="100", speed="10")
        t = f"T{i}"
        kind = "static" if city == "bologna" or i % 4 == 0 else "actuated"
        plan = ET.SubElement(xml, "tlLogic", id=t, type=kind)
        ET.SubElement(plan, "phase", duration="2", state="G", minDur="1", maxDur="3")
        ET.SubElement(xml, "connection", {"from": f"in{i}", "to": f"out{i//2}", "tl": t, "linkIndex": "0"})
    net = root / "test.net.xml"
    ET.ElementTree(xml).write(net)
    cfg = root / "test.sumocfg"
    cfg.write_text('<configuration><time><begin value="0"/><end value="2"/></time></configuration>')
    meta = root / "sites.json"
    cli("select-catchments", "--city", city, "--n-catchments", n, "--net-xml", net,
        "--sumocfg", cfg, "--out-json", meta)
    return meta


def reference(x, actuated=False):
    # Vary only queue storage. The scalar predictor cannot rank these examples.
    ring = dict(start_s=0, phase_index=0, phases=[
        dict(minDur=2, maxDur=2, detector_gaps={}, lanes=["u"])])
    shadow = dict(K_u={"u": 100}, K_d={"v": 100}, initial={"u": x*100, "v": 0}, travel_s={"u": 1},
                  turns={"u": {"v": 1.}}, calls={}, rings={"T": ring},
                  cycles=[dict(begin_s=i, end_s=i+1, arrivals={}, other_inflow={}, downstream_service={})
                          for i in range(2)])
    return dict(S_H=1., A_observed=.3, actuated=actuated, shadow=shadow, sustained=False)


def result(site, strategy, seed, x, delta=None, cdr=1.):
    base = strategy == stage.BASE
    effect = 0. if base else (400*(x-.9) if delta is None else delta)
    service = dict(cohort_conservation_ok=True, cohort_due_count=100, cohort_arrived=round(100*cdr),
                   loaded=100, arrived=round(100*cdr), running_end=100-round(100*cdr),
                   waiting_end=0, reservoir_removed=0, cohort_conservation_residual=0,
                   completed_demand_ratio=cdr, total_travel_time_s=1000 if base else 1050,
                   unfinished_running_end=100-round(100*cdr), uninserted_waiting_end=0)
    rec = dict(within_0_2_percent=True, within_0_2_percent_v2=True, accounting_version="ACCOUNTING_V2")
    emissions = dict(catchment_total=dict(co2_kg=2000+effect), outside=dict(co2_kg=3000+.25*effect),
                     system_total=dict(co2_kg=5000+1.25*effect))
    kind = site.get("tls_types", ["static"])[0]
    obs = reference(x, kind == "actuated") if base else dict(sustained=x >= 1.1)
    return dict(strategy=strategy, seed=seed, controlled_edges=site["controlled_edges"], fleet_profile="default",
                begin_s=0, clearance_end_s=1802, step_length=1., time_to_teleport=-1, penetration=float(not base),
                advisory_start_s=0, advisory_end_s=2,
                advisory_telemetry=dict(eligible_vehicle_steps=0, eligible_red_steps=0, commanded_steps=0,
                                        commanded_red_steps=0, empirical_advisory_rate=0.),
                compliance=1., speed_noise_mps=0., rerouting=False,
                catchment_sha256=site["catchment_sha256"], accounting_version="ACCOUNTING_V2",
                invalid_live_samples=0, missing_arrival_intervals=0, unresolved_lane_transitions=0,
                service_ledger=service.copy(), observations=obs,
                detector_telemetry=dict(phases=[dict(tls_type=kind, termination="STATIC_SWITCH")],
                                        right_censored_phases=[]),
                edge_vkt_km={edge: 100*x for edge in site["controlled_edges"]},
                fixed_window=dict(start_s=0, end_s=2, reconciliation=rec.copy(),
                                  service_ledger=dict(service, fixed_window_due_count=100, deferred_substep_departures=0)),
                complete_clearance=dict(reconciliation=rec.copy(), emissions_live=emissions, service_ledger=service.copy()))


@pytest.fixture(scope="module")
def development(tmp_path_factory):
    root = tmp_path_factory.mktemp("berlin")
    headways = {arm: 2.+.1*i for i, arm in enumerate((stage.BASE, *stage.ARMS))}
    cases = [dict(strategy=arm, mode=mode, offset_s=offset, demand=demand, passed=True,
                  discharge_headways_s=[headways.get(arm, 2.)] * (demand-1))
             for mode, demand in (("static", 1), ("actuated", 8))
             for offset, arm in product(range(0, 90, 5), stage.batch.V8_STRATEGIES)]
    qual = write(root / "V8_1_QUALIFICATION_684.json",
                 dict(passed=True, cases_run=684, cases_passed=684, cases=cases))
    runs = []
    for i, cid in enumerate(stage.BERLIN):
        site = dict(controlled_edges=[cid], catchment_sha256=f"mask{i}")
        for arm, seed in product((stage.BASE, *stage.ARMS), [1001, 1002]):
            row = result(site, arm, seed, .4+i/12)
            runs.append(dict(row, corridor_id=cid))
    summary = write(root / "berlin.json", dict(city="berlin", runs=runs))
    model = root / "STAGE2C_DEV_MODEL.json"
    cli("fit-dev-model", "--berlin-summary", summary, "--qualification-json", qual, "--out-json", model)
    return qual, model, summary


def test_dev_models_only_berlin_and_paired_runs(tmp_path, development):
    qual, model, summary = development
    fitted = read(model)
    assert_sealed(fitted, "model_sha256")
    assert fitted["feature_basis"] == "legacy_instantaneous"
    assert fitted["R_star"] == 1.
    assert stage.ARMS == ("glidepath_ead_v8", "pure_red_v8", "grg_v8", "grg_h_v8")
    assert set(fitted["models"]) == set(fitted["responses"]) == set(stage.ARMS)
    for arm in stage.ARMS:
        m = fitted["models"][arm]
        assert m["collapse_logistic"]
        for target in stage.TARGETS:
            assert len(m[target]["physical"]["coefficients"]) == 5
            assert len(m[target]["scalar"]["coefficients"]) == 1
            assert 0 < m[target]["physical"]["sigma_loco"] < m[target]["scalar"]["sigma_loco"]
    data = read(summary)
    path = tmp_path / "fit.json"
    legacy = next(row for row in data["runs"] if row["strategy"] == "glidepath_ead_v8")
    fixed = legacy["fixed_window"]["service_ledger"]
    del fixed["fixed_window_due_count"], fixed["deferred_substep_departures"]
    fixed.update(cohort_conservation_ok=False, cohort_conservation_residual=1, loaded=99, arrived=99)
    with pytest.raises(ValueError, match="fixed_window"):
        cli("fit-dev-model", "--berlin-summary", write(tmp_path/"unexplained.json", data),
            "--qualification-json", qual, "--out-json", path)
    fixed.update(cohort_conservation_ok=True, cohort_conservation_residual=0, loaded=100, arrived=100)
    for arm in set(stage.batch.V8_STRATEGIES) - {stage.BASE, *stage.ARMS}:
        data["runs"].append(dict(data["runs"][0], strategy=arm))
    cli("fit-dev-model", "--berlin-summary", write(tmp_path/"all_arms.json", data),
        "--qualification-json", qual, "--out-json", path)
    assert read(path) == fitted
    for r in data["runs"]:
        write(stage.batch._run_path(tmp_path, r["corridor_id"], r["strategy"], r["seed"]), r)
    cli("fit-dev-model", "--berlin-runs-root", tmp_path, "--qualification-json", qual, "--out-json", path)
    assert read(path) == fitted
    data["runs"][0]["city"] = "munich"
    with pytest.raises(ValueError, match="identity"):
        cli("fit-dev-model", "--berlin-summary", write(tmp_path/"bad.json", data),
            "--qualification-json", qual, "--out-json", path)
    data["runs"].pop(0)
    with pytest.raises(ValueError, match="Unpaired"):
        cli("fit-dev-model", "--berlin-summary", write(tmp_path/"bad.json", data),
            "--qualification-json", qual, "--out-json", path)


def test_live_treatment_measurements_and_paired_audit(tmp_path, scenario):
    meta = dict(net_xml=str(scenario["net_xml"]), sumocfg=str(scenario["sumocfg"]),
                horizon=dict(warmup_s=2, scoring_start_s=2, scoring_end_s=102, clearance_end_s=180, step_length=.5))
    net = stage.runner.build_frozen_catchment(meta["net_xml"], ["in"])
    site = dict(corridor_id="demo", controlled_edges=["in"], catchment_sha256=net["catchment_sha256"])
    for arm in (stage.BASE, *stage.ARMS):
        cfg = stage._job(tmp_path, meta, site, arm, 2001, "default", net)["cfg"]
        run = stage.runner.run_v8_simulation(cfg)
        assert run["engine"] == "libsumo"
        identity = stage._audit(run, site, arm, 2001, "munich", "default", meta["horizon"])
        if arm == stage.BASE:
            baseline = identity
        else:
            stage._check_pair(baseline, identity)
            obs = stage._observations(run, Path(cfg["out_json"]), net, False)
            assert not obs["sustained"]


@pytest.mark.parametrize("upper,cdr,support,expected", [
    (.999999, .99, True, True), (1., 1., True, False), (1.001, 1., True, False),
    (.75, .98999, True, False), (.5, 1., False, False), (None, 1., False, False)])
def test_exact_certification_boundary(upper, cdr, support, expected):
    assert stage.certify(upper, [1., 1., cdr, 1., 1.], support) is expected


def test_student_upper_and_stage2c_criticality():
    assert stage.upper95([1.]*5) == 1.
    assert stage.upper95([.8, .8, .8, .8, 1.2]) > 1.
    obs = reference(.4, True)
    obs["S_H"], obs["A_observed"] = 2., 1.6
    row = stage._shadow(obs, 0)
    assert row["Pi_4"] == .5
    assert row["R"] == .8  # X_eff would be 1.6.
    obs["shadow"]["rings"].clear()
    assert not stage._supported(obs)


def test_cycle90_anchoring_and_actuated_gap_out():
    ref = reference(.4, actuated=True)
    ref.update(S_H=20., A_observed=16., A_conserved=12., Pi_2_cycle90=.31, Pi_3_cycle90=.26)
    shadow = ref["shadow"]
    # A 3.25 s headway leaves the loop clear for 2.75 s, below the 3 s gap.
    shadow["calls"] = {"u": [(3.25*i, 10.) for i in range(3, 11)]}
    shadow["rings"]["T"]["phases"] = [
        dict(minDur=12, maxDur=40, detector_gaps={"u": 3.}, lanes=["u"]),
        dict(minDur=90, maxDur=90, detector_gaps={}, lanes=[])]
    shadow["cycles"] = [dict(begin_s=t, end_s=t+1, arrivals={}, other_inflow={}, downstream_service={})
                        for t in range(90)]
    null = stage._shadow(ref, 0.)
    assert null["Pi_2"] == ref["Pi_2_cycle90"] and null["Pi_3"] == ref["Pi_3_cycle90"]
    assert null["Pi_1"] == .6 and null["Pi_4"] == .1
    expanded = stage._shadow(ref, .2)
    assert expanded["Pi_1"] == pytest.approx(.72)
    assert expanded["Pi_2"] > null["Pi_2"] and expanded["Pi_4"] > null["Pi_4"]
    assert 0. < expanded["Pi_3"] < null["Pi_3"]
    assert expanded["R"] == max(expanded[key] for key in stage.PIS)
    for factor in (1., 1.2):
        assert stage.phase._shadow_service_cycle90(ref, factor)[0] == stage.phase._shadow_service(ref, factor)[0]


@pytest.mark.parametrize("seeds", [(1002,), (1001, 1002)])
def test_fit_rejects_mixed_feature_bases(tmp_path, development, seeds):
    qual, _, summary = development
    data = read(summary)
    for run in data["runs"]:
        if run["strategy"] == stage.BASE and run["corridor_id"] == stage.BERLIN[-1] and run["seed"] in seeds:
            run["observations"].update(A_conserved=.2, Pi_2_cycle90=.4, Pi_3_cycle90=.2)
    with pytest.raises(ValueError, match="Mixed feature bases"):
        cli("fit-dev-model", "--berlin-summary", write(tmp_path / "mixed.json", data),
            "--qualification-json", qual, "--out-json", tmp_path / "model.json")


@pytest.fixture(scope="module")
def cycle90_development(tmp_path_factory, development):
    root = tmp_path_factory.mktemp("berlin_cycle90")
    qual, _, summary = development
    data = read(summary)
    # Raw demand is constant across the synthetic development corridors.
    for run in data["runs"]:
        if run["strategy"] == stage.BASE:
            demand = .1 + .01 * stage.BERLIN.index(run["corridor_id"])
            run["observations"].update(A_conserved=demand, Pi_2_cycle90=.4, Pi_3_cycle90=.2)
    summary = write(root / "dev.json", data)
    model = root / "STAGE2C_DEV_MODEL.json"
    cli("fit-dev-model", "--berlin-summary", summary, "--qualification-json", qual, "--out-json", model)
    return qual, model, summary


def test_conserved_scalar_in_development_and_freeze(tmp_path, cycle90_development):
    _, model, _ = cycle90_development
    fitted_model = read(model)
    assert fitted_model["feature_basis"] == "cycle90_conserved"
    assert_sealed(fitted_model, "model_sha256")
    for fitted in fitted_model["models"].values():
        assert fitted["catchment_complete"]["scalar"]["coefficients"][0] > 0

    meta = network(tmp_path, "bologna")
    for site, seed in product(read(meta)["catchments"], stage.SEEDS):
        run = result(site, stage.BASE, seed, .4)
        run["observations"].update(A_conserved=.2, Pi_2_cycle90=.4, Pi_3_cycle90=.2)
        write(stage.batch._run_path(tmp_path/"panel", site["corridor_id"], stage.BASE, seed), run)
    args = freeze_args(tmp_path, meta, cycle90_development)
    cli(*args)
    for arm, panel in read(args[-1])["arms"].items():
        row = panel["predictions"]["bologna_c01"]["seeds"][0]
        assert row["Pi_1_0"] == .2
        assert row["Pi_1"] == pytest.approx(.2 * (1 + fitted_model["responses"][arm]))


@pytest.mark.parametrize("basis", ["legacy_instantaneous", None, "cycle90_conserved"])
def test_freeze_rejects_feature_basis_mismatch(tmp_path, development, cycle90_development, basis):
    cycle90 = basis == "cycle90_conserved"
    qual, model, summary = cycle90_development if cycle90 else development
    if basis is None:  # Models fitted before the basis was recorded.
        legacy = read(model)
        del legacy["feature_basis"], legacy["model_sha256"]
        model = tmp_path / "legacy.json"
        stage._write(model, legacy, "model_sha256")
    meta = network(tmp_path, "bologna")
    sites = read(meta)["catchments"]
    for site, seed in product(sites, stage.SEEDS):
        run = result(site, stage.BASE, seed, .4)
        # Only the last observation differs from the development model.
        last = site == sites[-1] and seed == stage.SEEDS[-1]
        if cycle90 != last:
            run["observations"].update(A_conserved=.2, Pi_2_cycle90=.4, Pi_3_cycle90=.2)
        write(stage.batch._run_path(tmp_path/"panel", site["corridor_id"], stage.BASE, seed), run)
    args = freeze_args(tmp_path, meta, (qual, model, summary))
    with pytest.raises(ValueError, match="Feature basis mismatch between dev model and prospective baselines"):
        cli(*args)
    assert not args[-1].exists()


def test_baseline_manifest_and_passive_observations(tmp_path):
    meta = network(tmp_path, "bologna")
    manifest = tmp_path / "base.jsonl"
    cli("build-baseline-manifest", "--catchments-meta", meta, "--out-root", tmp_path,
        "--fleet-profile", "berlin_2022_official", "--manifest-out", manifest)
    panel = jobs(manifest)
    assert len(panel) == len({j["job_id"] for j in panel}) == 60
    assert {j["cfg"]["seed"] for j in panel} == set(stage.SEEDS)
    for job in panel:
        cfg = job["cfg"]
        assert cfg["strategy"] == "no_eco" and cfg["penetration"] == 0 and cfg["export_event_trace"] is True
        assert cfg["time_to_teleport"] == -1 and cfg["fleet_profile"] == "berlin_2022_official"
        xml = ET.parse(cfg["extra_additional_files"][0])
        assert xml.find("edgeData").get("file") == "vkt.xml.gz"
        assert xml.find("laneAreaDetector").get("period") == "1"
    site = read(meta)["catchments"][0]
    net = stage._network(read(meta), site)
    path = Path(panel[0]["cfg"]["out_json"])
    folder = path.with_suffix("")
    run = result(site, stage.BASE, 2001, .5)
    del run["observations"]
    run["fixed_window"].update(start_s=0, end_s=2, Q_x={})
    run["detector_telemetry"]["phases"][0].update(
        tl_id=site["controlled_tls_ids"][0], start_s=0, end_s=2, program="0", state="G", phase_index=0)
    with gzip.open(folder / "storage.xml.gz", "wt") as stream:
        stream.write("<detector>")
        incoming, receiving = stage.phase._lanes(net)
        for lane, t0 in product(incoming | receiving, range(2)):
            stream.write(f'<interval begin="{t0}" end="{t0+1}" id="s2_{lane}" maxVehicleNumber="1" '
                         'meanVehicleNumber="1" nVehEntered="0" nVehSeen="1" nVehLeft="0"/>')
        stream.write("</detector>")
    with gzip.open(folder / "vkt.xml.gz", "wt") as stream:
        stream.write('<data><interval><edge id="test" sampledSeconds="100" speed="20"/></interval></data>')
    del run["edge_vkt_km"]
    assert stage._edge_vkt(path, run) == {"test": 2.}
    assert stage._shadow(stage._observations(run, path, net, True), 0.)["Pi_4"] == 0.


def freeze_args(root, meta, development):
    qual, model, _ = development
    return ("freeze-predictions", "--dev-model", model, "--qualification-json", qual,
            "--catchments-meta", meta, "--baseline-runs-root", root/"panel", "--out-json",
            root/"STAGE2C_PROSPECTIVE_PREDICTIONS_LOCKED.json")


def test_extra_treatment_rejected_before_shadow(tmp_path, development):
    meta = network(tmp_path, "munich")
    args = freeze_args(tmp_path, meta, development)
    path = write(tmp_path/"panel"/"extra"/"run.json", dict(strategy="grg_v8"))
    with pytest.raises(ValueError, match="only strategy=no_eco"):
        cli(*args)
    assert not args[-1].exists()
    site = read(meta)["catchments"][0]
    run = dict(result(site, stage.BASE, 2001, .5), corridor_id=site["corridor_id"])
    run["fixed_window"]["service_ledger"]["cohort_conservation_ok"] = 1
    write(path, run)
    with pytest.raises(ValueError, match="conservation"):
        cli(*args)
    run["fixed_window"]["service_ledger"]["cohort_conservation_ok"] = True
    run["catchment_sha256"] = "stale"
    write(path, run)
    with pytest.raises(ValueError, match="mismatch"):
        cli(*args)


@pytest.mark.parametrize("change", [
    {"signal_mode": "replay"}, {"counterfactual_mode": "virtual_downstream_reservoir"},
    {"single_cycle_intervention": {"type": "inject_single_cycle"}}, {"time_to_teleport": 300},
    {"penetration": 1.}, {"step_length": .5}])
def test_untreated_identity_excludes_diagnostics(change):
    site = dict(corridor_id="test", controlled_edges=["X"], catchment_sha256="a")
    run = result(site, stage.BASE, 2001, .7)
    horizon = dict(warmup_s=0, scoring_start_s=0, scoring_end_s=2, clearance_end_s=1802, step_length=1.)
    with pytest.raises(ValueError):
        stage._audit(run | change, site, stage.BASE, 2001, "munich", "default", horizon)


def test_reject_failed_qualification_case(tmp_path, development):
    qual = read(development[0])
    qual["cases"][0]["passed"] = False
    with pytest.raises(ValueError, match="684"):
        stage._responses(write(tmp_path/"bad.json", qual))


@pytest.mark.parametrize("defect", ["four_repeated", "duplicate_identity", "off_grid"])
def test_reject_noncanonical_qualification_panel(tmp_path, development, defect):
    qual = read(development[0])
    cases = qual["cases"]
    if defect == "four_repeated":
        four = [c for c in cases if c["mode"] == "actuated" and c["offset_s"] == 0
                and c["strategy"] in stage.ARMS]
        assert len(four) == 4
        qual["cases"] = four * 171
    elif defect == "duplicate_identity":
        cases[-1] = dict(cases[-2], discharge_headways_s=[3.]*7)
    else:
        cases[-1]["offset_s"] = 86
    with pytest.raises(ValueError, match="684"):
        stage._responses(write(tmp_path/"bad.json", qual))


def prepare(root, city, development):
    meta = network(root, city)
    fields = read(meta)
    sites = fields["catchments"]
    for i, site in enumerate(sites):
        for seed in stage.SEEDS:
            cdr = .98 if i == 2 and seed == 2005 else 1.
            r = result(site, stage.BASE, seed, .4+i/24, cdr=cdr)
            if i == 3 and seed == 2002:
                r["observations"]["physical_measurements_supported"] = False
            write(stage.batch._run_path(root/"panel", site["corridor_id"], stage.BASE, seed), r)
    args = freeze_args(root, meta, development)
    cli(*args)
    lock = args[-1]
    assert_sealed(read(lock), "predictions_sha256")
    return meta, lock


def treatment_args(root, meta, lock):
    return ("build-treatment-manifest", "--locked-predictions", lock, "--catchments-meta", meta,
            "--out-root", root/"panel", "--manifest-out", root/"jobs.jsonl")


def test_git_sha_lock_and_metadata_binding(tmp_path, development):
    meta, lock = prepare(tmp_path, "bologna", development)
    args = treatment_args(tmp_path, meta, lock)
    with pytest.raises(SystemExit):
        cli(*args)
    for bad in ("a"*39, "A"*40, "g"*40, "a"*41, ""):
        with pytest.raises(ValueError, match="git-commit-sha"):
            cli(*args, "--git-commit-sha", bad)
    frozen = read(lock)
    altered = read(meta)
    altered["overlap_matrix"][0][1] = .125
    write(meta, altered)
    with pytest.raises(ValueError, match="metadata"):
        cli(*args, "--git-commit-sha", "f"*40)
    write(meta, frozen["catchments_meta"])
    frozen["arms"]["grg_v8"]["predictions"]["bologna_c01"]["certified"] = False
    write(lock, frozen)
    with pytest.raises(ValueError, match="predictions_sha256"):
        cli(*args, "--git-commit-sha", "f"*40)
    assert not args[-1].exists()


def treatments(root, meta, lock, simultaneous):
    args = treatment_args(root, meta, lock)
    cli(*args, "--git-commit-sha", "af"*20, *(["--include-simultaneous"] if simultaneous else []))
    panel = jobs(args[-1])
    sites = {s["corridor_id"]: s for s in read(meta)["catchments"]}
    frozen = read(lock)
    assert len(panel) == len({j["job_id"] for j in panel})
    assert {(j["corridor_id"], j["cfg"]["strategy"], j["cfg"]["seed"]) for j in panel if "policy" not in j} == set(
        product(sites, frozen["arms"], stage.SEEDS))
    trials = [j["cfg"] for j in panel if "policy" in j]
    expected_trials = len(frozen["arms"])*len(stage.POLICIES)*len(stage.SEEDS) if simultaneous else 0
    assert sum(cfg["strategy"] != stage.BASE for cfg in trials) == expected_trials
    masks = [(tuple(cfg["controlled_edges"]), cfg["seed"]) for cfg in trials if cfg["strategy"] == stage.BASE]
    assert len(masks) == len(set(masks))
    assert set(masks) == {(tuple(cfg["controlled_edges"]), cfg["seed"]) for cfg in trials
                          if cfg["strategy"] != stage.BASE}
    for j in panel:
        assert j["metadata"]["git_commit_sha"] == "af"*20
        assert j["metadata"]["locked_predictions_sha256"] == frozen["predictions_sha256"]
        cid, cfg = j["corridor_id"], j["cfg"]
        assert cfg["prospective_provenance"] == dict(git_commit_sha="af"*20,
            prediction_lock_sha256=frozen["predictions_sha256"], prediction_lock_file=str(lock.resolve()))
        arm, seed = cfg["strategy"], cfg["seed"]
        if "policy" in j:
            edges = cfg["controlled_edges"]
            if arm != stage.BASE:
                key = stage.POLICIES[j["policy"]]
                selected = [c for c, p in frozen["arms"][arm]["predictions"].items() if not key or p[key]]
                assert set(j["deployed"]) == set(selected)
                assert edges == sorted({e for c in selected for e in sites[c]["controlled_edges"]})
            elif cid == "simultaneous/no_eco/no_eco":
                assert edges == sorted({e for site in sites.values() for e in site["controlled_edges"]})
            site = dict(controlled_edges=edges, catchment_sha256=cfg["expected_catchment_sha256"])
            run = result(site, arm, seed, .5, delta=-80.)
        else:
            i = int(cid[-2:])-1
            run = result(sites[cid], arm, seed, .4+i/24)
            if arm == "pure_red_v8":
                run["observations"]["sustained"] = i < 2 and seed == 2001
        run["prospective_provenance"] = cfg["prospective_provenance"]
        write(Path(cfg["out_json"]), run)


def evaluate(root, meta, lock, commit="af"*20):
    out, table = root/"summary.json", root/"table.csv"
    cli("evaluate-stage2c", "--locked-predictions", lock, "--catchments-meta", meta, "--runs-root",
        root/"panel", "--out-summary", out, "--out-table-csv", table, "--git-commit-sha", commit)
    with table.open(encoding="utf-8") as stream:
        return read(out), list(csv.DictReader(stream))


def test_one_certification_arm_round_trip(tmp_path, development, monkeypatch):
    meta, _ = prepare(tmp_path, "munich", development)
    lock = tmp_path/"one_arm.json"
    cli(*freeze_args(tmp_path, meta, development)[:-1], lock, "--focal-arms", "grg_h_v8")
    assert set(read(lock)["arms"]) == {"grg_h_v8"}
    treatments(tmp_path, meta, lock, True)
    # Exercise the real worker for one synthetic treatment, including its saved JSON.
    job = jobs(tmp_path/"jobs.jsonl")[0]
    path = Path(job["cfg"]["out_json"])
    raw = read(path)
    del raw["prospective_provenance"]
    path.unlink()

    def synthetic_runner(cfg):
        write(Path(cfg["out_json"]), raw)
        return raw

    monkeypatch.setattr(stage.batch, "run_v8_simulation", synthetic_runner)
    assert stage.batch._run_job(job)["status"] == "ok"
    assert read(path)["prospective_provenance"] == job["cfg"]["prospective_provenance"]
    summary, table = evaluate(tmp_path, meta, lock)
    assert summary["verdict"] == "PREDICTION_GATES_PASS"
    assert len(table) == 24 and {r["strategy"] for r in table} == {"grg_h_v8"}
    assert set(summary["prediction_gates"]) == {"grg_h_v8"}
    assert set(summary["simultaneous"]) == {"no_eco", "grg_h_v8"}
    assert "certified_grg_h_v8" in summary["policies"] and "no_eco" in summary["policies"]
    assert "certified_grg_v8" not in summary["policies"]
    assert summary["git_commit_sha"] == "af"*20
    summary, table = evaluate(tmp_path, meta, lock, commit="b"*40)
    assert summary["verdict"] == "INTEGRITY_HOLD" and not table
    assert len(summary["integrity_failures"]) == (24+4)*5


def test_pure_red_only_lock_cannot_release_or_score_480_treatments(tmp_path, development):
    meta, full = prepare(tmp_path, "munich", development)
    partial = tmp_path/"pure_red.json"
    with pytest.raises(ValueError, match="certification arm"):
        cli(*freeze_args(tmp_path, meta, development)[:-1], partial, "--focal-arms", "pure_red_v8")
    assert not partial.exists()
    data = read(full)
    del data["predictions_sha256"], data["focal_arms"]
    data["arms"] = {"pure_red_v8": data["arms"]["pure_red_v8"]}
    stage._write(partial, data, "predictions_sha256")
    args = treatment_args(tmp_path, meta, partial)
    with pytest.raises(ValueError, match="treatment arms"):
        cli(*args, "--git-commit-sha", "a"*40)
    assert not args[-1].exists()
    treatments(tmp_path, meta, full, False)
    assert len(jobs(args[-1])) == 480
    summary, table = evaluate(tmp_path, meta, partial)
    assert summary["verdict"] == "INTEGRITY_HOLD" and not table
    assert "treatment arms" in summary["integrity_failures"][0]["reason"]
    assert "prediction_gates" not in summary and "policies" not in summary


@pytest.mark.parametrize("arm,missing", [
    ("glidepath_ead_v8", "arm"), ("pure_red_v8", "arm"), ("grg_v8", "arm"), ("grg_h_v8", "arm"),
    ("pure_red_v8", "catchment"), ("grg_v8", "certified"), ("grg_h_v8", "permutation_draws"),
    ("grg_h_v8", "system_complete")])
def test_resealed_incomplete_lock_is_rejected(tmp_path, prospective, arm, missing):
    root, meta, full = prospective
    data = read(full)
    del data["predictions_sha256"]
    info = data["arms"][arm]
    if missing == "arm":
        del data["arms"][arm]
    elif missing == "catchment":
        del info["predictions"]["munich_c24"]
    elif missing == "certified":
        del info["predictions"]["munich_c01"]["certified"]
    elif missing == "system_complete":
        del info["predictions"]["munich_c04"][missing]  # Unsupported still requires a recorded prediction.
    else:
        del info[missing]
    partial = tmp_path/"partial.json"
    stage._write(partial, data, "predictions_sha256")
    args = treatment_args(tmp_path, meta, partial)
    with pytest.raises(ValueError, match=arm):
        cli(*args, "--git-commit-sha", "a"*40, "--include-simultaneous")
    assert not args[-1].exists() and not (tmp_path/"panel").exists()
    summary, table = evaluate(root, meta, partial)
    assert summary["verdict"] == "INTEGRITY_HOLD" and not table
    assert arm in summary["integrity_failures"][0]["reason"]


def test_bologna_static_negative_control(tmp_path, development):
    meta, lock = prepare(tmp_path, "bologna", development)
    for info in read(lock)["arms"].values():
        for p in info["predictions"].values():
            assert all(row["Pi_4"] == 0. for row in p["seeds"] if row["supported"])
    treatments(tmp_path, meta, lock, False)
    summary, _ = evaluate(tmp_path, meta, lock)
    assert summary["static_negative_control"] == dict(max_predicted_pi4=0., actuated_gap_out_events=0, passed=True)
    path = stage.batch._run_path(tmp_path/"panel", "bologna_c01", "grg_v8", 2005)
    run = read(path)
    run["detector_telemetry"]["phases"][0]["termination"] = "GAP_OUT_CONFIRMED"
    write(path, run)
    summary, _ = evaluate(tmp_path, meta, lock)
    assert summary["verdict"] == "INTEGRITY_HOLD"
    assert summary["static_negative_control"]["actuated_gap_out_events"] == 1


@pytest.fixture(scope="module")
def prospective(tmp_path_factory, development):
    root = tmp_path_factory.mktemp("paired")
    meta, lock = prepare(root, "munich", development)
    treatments(root, meta, lock, True)
    return root, meta, lock


@pytest.mark.parametrize("cid,key,value", [
    ("munich_c01", None, None),
    ("munich_c01", "prediction_lock_sha256", "e"*64),
    ("simultaneous/grg_v8/certified_simultaneous", "git_commit_sha", "e"*40)])
def test_treatment_provenance_required(prospective, cid, key, value):
    path = stage.batch._run_path(prospective[0]/"panel", cid, "grg_v8", 2001)
    original = path.read_bytes()
    run = json.loads(original)
    if key is None:
        del run["prospective_provenance"]
    else:
        run["prospective_provenance"][key] = value
    try:
        write(path, run)
        summary, table = evaluate(*prospective)
        assert summary["verdict"] == "INTEGRITY_HOLD" and not table
        failure, = summary["integrity_failures"]
        assert failure["path"] == str(path) and "prospective_provenance" in failure["reason"]
        assert "prediction_gates" not in summary and "policies" not in summary
    finally:
        path.write_bytes(original)


@pytest.mark.parametrize("arms", [(), ("grg_v8", "unknown"), ("grg_v8", "grg_v8")])
def test_invalid_focal_arms(arms):
    with pytest.raises(ValueError, match="treatment arms"):
        stage._validate_arms(arms)


@pytest.mark.parametrize("arm", ["grg_v8", "grg_h_v8"])
def test_both_certification_comparisons_required(prospective, monkeypatch, arm):
    original = stage._policies

    def omit_comparison(*args):
        policies = original(*args)
        del policies["certified_" + arm]
        return policies

    monkeypatch.setattr(stage, "_policies", omit_comparison)
    summary, table = evaluate(*prospective)
    assert summary["verdict"] == "INTEGRITY_HOLD" and not table
    assert arm in summary["integrity_failures"][0]["reason"]


def test_e2e_all_eligible_policies_and_city_interactions(prospective):
    root, meta, lock = prospective
    frozen = read(lock)
    summary, table = evaluate(*prospective)
    assert summary["verdict"] == "PREDICTION_GATES_PASS"
    assert summary["n_runs"] == 120 + len(jobs(root/"jobs.jsonl")) and len(table) == 96
    assert set(summary["prediction_gates"]) == set(frozen["arms"]) == set(stage.ARMS)
    assert {row["strategy"] for row in table} == set(stage.ARMS)
    assert len(summary["overlap_clusters"]) == 12
    assert all(len(g) == 2 for g in summary["overlap_clusters"])
    for arm, info in frozen["arms"].items():
        forecasts = info["predictions"]
        k = info["K_cert"]
        assert 0 < k < 23
        assert info["prediction_coverage"] == 23/24 and info["deployed_coverage"] == k/24
        assert len(info["permutation_draws"]) == 100
        assert all(len(set(s)) == k for s in info["permutation_draws"])
        assert not forecasts["munich_c03"]["baseline_clears"] and not forecasts["munich_c03"]["certified"]
        assert not forecasts["munich_c04"]["supported"] and not forecasts["munich_c04"]["certified"]
        for key in ("certified", "random_withheld", "scalar_coverage_matched"):
            assert sum(p[key] for p in forecasts.values()) == k
        for target in stage.TARGETS:
            forecast = forecasts["munich_c01"][target]
            for model in ("physical", "scalar", "zero"):
                low, high = forecast[model]["pi95_kg"]
                assert low <= forecast[model]["point_kg"] <= high
            assert forecast["zero"]["point_kg"] == 0
            g = summary["prediction_gates"][arm][target]
            assert g["spearman_ci95_low"] > 0 and g["prediction_coverage"] >= .8
            assert g["mae_gain_vs_zero_pct"] >= 35 and g["mae_gain_vs_scalar_pct"] >= 35
            for method in ("overlap_cluster_bootstrap", "catchment_bootstrap"):
                assert g[method]["spearman_ci95"][0] > 0
            if arm == "pure_red_v8":
                assert g["n_collapse"] == 2 and g["collapse_auroc"] == "insufficient_events_not_identified"
            else:
                assert g["collapse_auroc"] >= .85
    policies = summary["policies"]
    assert policies["no_eco"]["system_co2_delta_kg"] == 0
    assert all(policies[a+"_everywhere"]["n_deployed"] == 24 for a in stage.ARMS)
    assert stage.CERTIFICATION_ARMS == ("grg_v8", "grg_h_v8")
    for arm in stage.CERTIFICATION_ARMS:
        chosen = policies["certified_"+arm]
        ids = [int(cid[-2:])-1 for cid, p in frozen["arms"][arm]["predictions"].items() if p["certified"]]
        for label in ("certified_", "random_withheld_", "scalar_certified_"):
            p = policies[label+arm]
            assert p["n_eligible"] == 24 and p["n_deployed"] == len(ids)
        effect = sum(400*(i/24-.5) for i in ids)
        assert chosen["catchment_co2_delta_kg"] == pytest.approx(effect/24)
        assert chosen["system_co2_delta_kg"] == pytest.approx(1.25*effect/24)
        assert chosen["outside_co2_delta_kg"] == pytest.approx(.25*effect/24)
        assert chosen["mean_travel_time_ratio"] == pytest.approx(1+.05*len(ids)/24)
        assert chosen["avoided_adverse_tails_gt_150kg"] == 10
        assert 0 < chosen["covered_vkt_share"] < chosen["deployed_coverage"]
        perm = chosen["permutation"]["catchment_complete"]
        assert perm["n_random"] == 1000 and 0 < perm["monte_carlo_p"] < .05
        assert perm["n_assignments"] == math.comb(24, len(ids)) and 0 < perm["exact_p"] < .05
        city = summary["simultaneous"]
        assert set(city[arm]) == set(stage.POLICIES) and city["no_eco"]["system_co2_kg"] == 5000
        trial = city[arm]["certified_simultaneous"]
        assert trial["system_co2_delta_kg"] == -100.
        assert trial["non_additivity_gap_kg"] == pytest.approx(-100.-1.25*effect)


def test_simultaneous_delta_uses_only_the_same_mask_baseline(prospective):
    root, _, _ = prospective
    panel = jobs(root/"jobs.jsonl")
    cid = "simultaneous/grg_v8/certified_simultaneous"
    mask = next(j["cfg"]["expected_catchment_sha256"] for j in panel
                if j["corridor_id"] == cid and j["cfg"]["strategy"] == "grg_v8")
    path, = [Path(j["cfg"]["out_json"]) for j in panel if j["cfg"]["strategy"] == stage.BASE
             and j["cfg"]["expected_catchment_sha256"] == mask and j["cfg"]["seed"] == 2001]
    original = path.read_bytes()
    try:
        r = json.loads(original)
        for zone in ("outside", "system_total"):
            r["complete_clearance"]["emissions_live"][zone]["co2_kg"] += 5.
        write(path, r)
        summary, _ = evaluate(*prospective)
        city = summary["simultaneous"]
        assert city["no_eco"]["system_co2_kg"] == 5000.
        assert city["grg_v8"]["certified_simultaneous"]["system_co2_delta_kg"] == -101.
        path.unlink()
        summary, table = evaluate(*prospective)
        assert summary["verdict"] == "INCOMPLETE_EVIDENCE" and not table
        assert summary["missing_runs"] == [str(path)]
    finally:
        path.write_bytes(original)


def test_fail_closed_missing_and_failed_runs(prospective):
    root, meta, lock = prospective
    base = stage.batch._run_path(root/"panel", "munich_c01", "no_eco", 2001)
    treatment = stage.batch._run_path(root/"panel", "munich_c02", "grg_v8", 2004)
    city = stage.batch._run_path(root/"panel", "simultaneous/grg_v8/unconditional_all", "grg_v8", 2001)
    original = {path: path.read_bytes() for path in (base, treatment, city)}
    try:
        city.unlink()
        summary, table = evaluate(*prospective)
        assert not table and summary["verdict"] == "INCOMPLETE_EVIDENCE"
        assert summary["missing_runs"] == [str(city)]
        r = read(base)
        r["complete_clearance"]["reconciliation"]["within_0_2_percent_v2"] = False
        write(base, r)
        r = read(treatment)
        r["unresolved_lane_transitions"] = 1
        write(treatment, r)
        summary, table = evaluate(*prospective)
        assert not table and summary["verdict"] == "INTEGRITY_HOLD"
        assert len(summary["integrity_failures"]) == 2 and "policies" not in summary
    finally:
        for path, data in original.items():
            path.write_bytes(data)


@pytest.mark.parametrize("change", [
    {"advisory_end_s": 0}, {"advisory_start_s": 1}, {"advisory_end_s": 1},
    {"advisory_end_s": 3}, {"advisory_telemetry": {"advisory_window_active": False}},
    {"advisory_telemetry": {"advisory_window_active_steps": 1}}])
def test_full_advisory_window_required(prospective, change):
    path = stage.batch._run_path(prospective[0]/"panel", "munich_c01", "grg_v8", 2001)
    original = read(path)
    try:
        write(path, original | change)
        summary, table = evaluate(*prospective)
        assert summary["verdict"] == "INTEGRITY_HOLD" and not table
        failure, = summary["integrity_failures"]
        assert failure["path"] == str(path) and "Advisory window" in failure["reason"]
    finally:
        write(path, original)


def test_advisory_timing_uses_scoring_steps_not_vehicle_commands():
    site = dict(corridor_id="test", catchment_sha256="a", controlled_edges=["X"])
    r = result(site, "grg_v8", 2001, .6)
    r.update(step_length=.5, advisory_start_s=1)
    r["fixed_window"]["start_s"] = 1
    stage._audit(r, site, "grg_v8", 2001, "munich")
    r["advisory_telemetry"].update(advisory_window_active=True, advisory_window_active_steps=2)
    stage._audit(r, site, "grg_v8", 2001, "munich")
    r["fixed_window"]["end_s"] = r["advisory_end_s"] = 1
    with pytest.raises(ValueError, match="positive duration"):
        stage._audit(r, site, "grg_v8", 2001, "munich")


@pytest.mark.parametrize("cid", ["munich_c01", "simultaneous/grg_v8/certified_simultaneous"])
def test_conserved_100_vs_80_is_not_a_pair(prospective, cid):
    root = prospective[0]/"panel"
    path = stage.batch._run_path(root, cid, "grg_v8", 2001)
    original = path.read_bytes()
    r = json.loads(original)
    for row in (r, r["fixed_window"], r["complete_clearance"]):
        service = row["service_ledger"]
        assert service["completed_demand_ratio"] == 1. and service["cohort_conservation_ok"]
        service.update(cohort_due_count=80, cohort_arrived=80, loaded=80, arrived=80)
    r["fixed_window"]["service_ledger"]["fixed_window_due_count"] = 80
    try:
        write(path, r)
        summary, table = evaluate(*prospective)
        assert summary["verdict"] == "INTEGRITY_HOLD" and not table
        failure, = summary["integrity_failures"]
        assert failure["path"] == str(path)
        assert "cohort_due_count mismatch: no_eco=100, treatment=80" in failure["reason"]
    finally:
        path.write_bytes(original)


@pytest.mark.parametrize("key,value", [
    ("start_s", 1), ("end_s", 3), ("clearance_end_s", 1803), ("seed", 2002), ("catchment_sha256", "other")])
def test_pair_requires_matching_clocks_seed_and_mask(prospective, key, value):
    path = stage.batch._run_path(prospective[0]/"panel", "munich_c01", "pure_red_v8", 2001)
    original = path.read_bytes()
    r = json.loads(original)
    if key in ("start_s", "end_s"):
        r["fixed_window"][key] = r["advisory_" + key] = value
    else:
        r[key] = value
    try:
        write(path, r)
        summary, table = evaluate(*prospective)
        assert summary["verdict"] == "INTEGRITY_HOLD" and not table
        failure, = summary["integrity_failures"]
        assert failure["path"] == str(path)
    finally:
        path.write_bytes(original)


@pytest.mark.parametrize("file,broken,reason", [
    ("vkt.xml.gz", gzip.compress(b"<data/>")[:-4], "EOFError"),
    ("vkt.xml.gz", gzip.compress(b"<data>"), "ParseError"),
    ("storage.xml.gz", b"not gzip", "BadGzipFile"),
    ("run.json.gz", gzip.compress(b"{}")[:-4], "EOFError"),
    ("run.json.gz", gzip.compress(b'{"strategy":'), "JSONDecodeError"),
    ("run.json", b"{", "JSONDecodeError")])
def test_corrupt_evidence_replaces_stale_summary(prospective, file, broken, reason):
    root = prospective[0]
    arm = stage.BASE if file == "vkt.xml.gz" else "grg_v8"
    path = stage.batch._run_path(root/"panel", "munich_c02", arm, 2001)
    original = path.read_bytes()
    source = path
    write(root/"summary.json", dict(verdict="PREDICTION_GATES_PASS", stale=True))
    try:
        if file == "run.json.gz":
            path.unlink()
            source = path.with_suffix(".json.gz")
            source.write_bytes(broken)
        elif file == "run.json":
            path.write_bytes(broken)
        else:
            r = json.loads(original)
            del r["edge_vkt_km" if arm == stage.BASE else "observations"]
            write(path, r)
            folder = path.with_suffix("")
            folder.mkdir(exist_ok=True)
            (folder/file).write_bytes(broken)
        summary, table = evaluate(*prospective)
        assert summary["verdict"] == "INTEGRITY_HOLD" and not table
        assert "stale" not in summary and not summary["missing_runs"]
        failure, = summary["integrity_failures"]
        assert failure["path"] == str(source) and reason in failure["reason"]
    finally:
        path.write_bytes(original)
        if source != path:
            source.unlink(missing_ok=True)


@pytest.mark.parametrize("field,value", [
    ("within_0_2_percent", 1), ("catchment_sha256_match", False), ("accounting_version", "ACCOUNTING_V1"),
    ("missing_arrival_intervals", 1), ("invalid_live_samples", 1), ("cohort_conservation_ok", False),
    ("incomplete_teleported_vehicles", 1)])
def test_integrity_is_exact(field, value):
    site = dict(corridor_id="test", catchment_sha256="a", controlled_edges=["X"])
    run = result(site, "no_eco", 2001, .6)
    run[field] = value
    with pytest.raises(ValueError):
        stage._audit(run, site, "no_eco", 2001, "munich")


def test_positive_flag_cannot_hide_uncounted_arrival():
    site = dict(corridor_id="test", catchment_sha256="a", controlled_edges=["X"])
    run = result(site, stage.BASE, 2001, .6)
    run["fixed_window"]["service_ledger"]["arrived"] -= 1
    with pytest.raises(ValueError, match="fixed_window"):
        stage._audit(run, site, stage.BASE, 2001, "munich")


def test_bootstrap_ranks_with_ties_and_inseparable_cluster():
    x, y = np.array([1., 1., 2., 4.]), np.array([2., 2., 4., 3.])
    weights = np.array([[2., 0., 1., 1.]])
    idx = [0, 0, 2, 3]
    values = stage._weighted_stats(weights, y, x, x, np.zeros(4), x)
    assert values["spearman"][0] == pytest.approx(spearmanr(x[idx], y[idx])[0])
    rows = [dict(supported=True, collapse_events=0, collapse_score=1., y=i, y_physical=i, y_scalar=1.)
            for i in range(4)]
    g = stage._gate(dict(prediction_coverage=1., deployed_coverage=.5), rows, "y",
                    dict(overlap_cluster_bootstrap=np.ones((10, 4))), [[0, 1, 2, 3]])
    assert not g["passed"] and g["spearman_ci95_low"] is None


def test_small_exact_randomization_including_ties():
    rows = [dict(corridor_id=str(i), effect=x, certified=i < 2) for i, x in enumerate([-1., 1., 0., 0., 3.])]
    draws = stage._draws([r["corridor_id"] for r in rows], 2, 101)
    test = stage._permutation(rows, dict(K_cert=2, permutation_draws=draws[1:]), "effect")
    assert test["exact_p"] == mean(a["effect"]+b["effect"] <= 0 for a, b in combinations(rows, 2))


def test_rare_collapses_count_as_events_within_whole_corridors():
    x = np.arange(4.)
    events = np.array([0, 0, 1, 2])
    metrics = stage._weighted_stats(np.ones((1, 4)), x, x, x, events, x)
    # Each event beats all non-events in lower-scoring groups, with half credit for ties.
    assert metrics["collapse_auroc"][0] == pytest.approx((12 + 2*15.5)/(3*17))


def test_no_certified_sites_reuses_city_baseline(tmp_path):
    meta = read(network(tmp_path, "bologna"))
    ps = {site["corridor_id"]: dict(certified=False, scalar_upper95=None, supported=False)
          for site in meta["catchments"]}
    info = stage._assign(ps)
    assert info["K_cert"] == 0 and info["permutation_draws"] == [[]]*100
    trials = list(stage._simultaneous(meta, {"arms": {"grg_v8": info}}))
    assert all(not trial["controlled_edges"] for trial in trials[2:])
    results = {(trials[0]["corridor_id"], stage.BASE, s): dict(system_complete=10., time=100., cdr=.96)
               for s in stage.SEEDS}
    out = stage._city_trials(results, [trials[0], *trials[2:]])
    assert out["grg_v8"]["certified_simultaneous"]["system_co2_delta_kg"] == 0.
    assert out["grg_v8"]["certified_simultaneous"]["cdr"] == .96


def test_vkt_overlapping_approaches_counted_once():
    sites = [dict(corridor_id="a", controlled_edges=["x", "y"]), dict(corridor_id="b", controlled_edges=["y"])]
    results = {(cid, stage.BASE, seed): dict(vkt={"x": 5., "y": 7.}) for cid, seed in product("ab", stage.SEEDS)}
    exposure = stage._exposure(sites, results)
    assert exposure.sum() == 12.
    assert exposure[:, exposure[1] > 0].sum() == 7.
    rows = [dict(certified=flag, cdr=1., baseline_cdr=1., travel_time_ratio=1., catchment_complete=0.,
                 outside=0., system_complete=0., adverse_tails_gt_150kg=0) for flag in (False, True)]
    for draw, share in [([2, 0], 0.), ([1, 1], 7/12), ([0, 2], 1.)]:
        policy = stage._policy(rows, "certified", exposure, {"catchment_bootstrap": np.array([draw])})
        assert policy["covered_vkt_share"] == 7/12
        sample = policy["catchment_bootstrap"]
        assert sample["deployed_coverage_ci95"] == [draw[1]/2]*2
        assert sample["covered_vkt_share_ci95"] == [share, share]


def test_bologna_utopia_untreated_predictions(tmp_path, cycle90_development):
    meta = network(tmp_path, "bologna")
    original = read(meta)
    # One signal has only an additional plan. The others also retain their network plan.
    network_xml = ET.parse(original["net_xml"])
    first = network_xml.find("tlLogic")
    network_xml.getroot().remove(first)
    network_xml.write(original["net_xml"])
    plans = [ET.Element("additional"), ET.Element("additional")]
    for i, site in enumerate(original["catchments"]):
        tid, = site["controlled_tls_ids"]
        logic = ET.SubElement(plans[i % 2], "tlLogic", id=tid, programID="utopia", type="static")
        ET.SubElement(logic, "phase", state="G", duration="2")
    ET.ElementTree(plans[0]).write(tmp_path / "joined_tls.add.xml")
    with gzip.open(tmp_path / "more.add.xml.gz", "wb") as stream:
        ET.ElementTree(plans[1]).write(stream)
    cfg = Path(original["sumocfg"])
    xml = ET.parse(cfg)
    ET.SubElement(ET.SubElement(xml.getroot(), "input"), "additional-files",
                  value="joined_tls.add.xml more.add.xml.gz, optional.add.xml")
    xml.write(cfg)
    cli("select-catchments", "--city", "bologna", "--n-catchments", stage.CITIES["bologna"],
        "--net-xml", original["net_xml"], "--sumocfg", cfg, "--out-json", meta)
    selected = read(meta)
    assert selected["catchments"] == original["catchments"]
    for site in selected["catchments"]:
        net = stage._network(selected, site)
        tid, = site["controlled_tls_ids"]
        assert net["catchment_sha256"] == site["catchment_sha256"]
        expected = {"utopia"} if tid == first.get("id") else {"0", "utopia"}
        assert set(net["tls_programs"][tid]) == expected
        incoming, receiving = stage.phase._lanes(net)
        storage = ET.Element("detector")
        for lane, t in product(incoming | receiving, range(2)):
            ET.SubElement(storage, "interval", id="s2_"+lane, begin=str(t), end=str(t+1),
                          maxVehicleNumber="1", meanVehicleNumber="1", nVehEntered="0", nVehSeen="1", nVehLeft="0")
        for seed in stage.SEEDS:
            run = result(site, stage.BASE, seed, .5)
            del run["observations"]
            run["fixed_window"]["Q_x"] = {}
            run["detector_telemetry"]["phases"][0].update(
                tl_id=tid, start_s=0, end_s=2, program="utopia", state="G", phase_index=0)
            path = stage.batch._run_path(tmp_path/"panel", site["corridor_id"], stage.BASE, seed)
            write(path, run)
            path.with_suffix("").mkdir()
            with gzip.open(path.with_suffix("") / "storage.xml.gz", "wb") as stream:
                ET.ElementTree(storage).write(stream)
    args = freeze_args(tmp_path, meta, cycle90_development)
    cli(*args)
    for arm in read(args[-1])["arms"].values():
        for prediction in arm["predictions"].values():
            assert prediction["supported"] is True
            assert all(row["Pi_4"] == 0. for row in prediction["seeds"])
