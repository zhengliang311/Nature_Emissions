"""Stage 1C from a Stage 1B panel through both worker manifests and paired attribution."""
import csv
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import v8_4_stage1c_causal_factorial as causal
from scripts.stage11_v8_route_d import v8_2_catchment_observer_and_runner as runner
from scripts.stage11_v8_route_d import v8_3_batch_worker_and_tournament as worker
from test_v8_2_accounting import scenario


ARM = "queue_ead_v8"
CIDS = [f"c{i:02}" for i in range(13)]
START = 25200
CHECK = {"within_0_2_percent": True}


def _cli(root, command, *params):
    assert causal.main([command, "--out-root", str(root), *map(str, params)]) == 0


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with (gzip.open if path.suffix == ".gz" else open)(path, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    return path


def _read(path):
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f)


def _jobs(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_live_idm_changes_following_and_reconciles_both_windows(tmp_path, scenario, monkeypatch):
    import libsumo

    # Give the second passenger an independent, explicit IDM reference in the fixture.
    routes = tmp_path / "routes.xml"
    xml = ET.parse(routes)
    for typ in xml.iter("vType"):
        typ.set("speedDev", "0")
    xml.find("vType[@id='bev']").set("carFollowModel", "IDM")
    xml.write(routes)
    originals = {p: p.read_bytes() for p in (routes, scenario["sumocfg"], scenario["net_xml"])}
    idm = causal.build_idm_config(scenario, tmp_path / "idm_configs" / "c00")
    override = ET.parse(ET.parse(idm).find(".//route-files").get("value"))
    assert {v.get("id"): v.get("carFollowModel") for v in override.iter("vType")} == {
        "car": "IDM", "bev": "IDM", "bus": None}
    step = libsumo.simulationStep
    observed = {}

    def sample(*args):
        result = step(*args)
        for vid in libsumo.vehicle.getIDList():
            if vid not in observed:
                observed[vid] = tuple(libsumo.vehicle.getFollowSpeed(vid, 10., gap, 5., 4.5)
                                      for gap in (8., 15., 30.))
        return result

    monkeypatch.setattr(libsumo, "simulationStep", sample)
    baseline = runner.run_v8_simulation(scenario)
    original = observed.copy()
    observed.clear()
    result = runner.run_v8_simulation(dict(scenario, sumocfg=idm, expected_catchment_sha256=baseline["catchment_sha256"]))
    assert result["engine"] == "libsumo"
    assert original["gas"] != pytest.approx(original["ev"])
    assert observed["gas"] == pytest.approx(original["ev"])
    assert observed["b"] == pytest.approx(original["b"])
    assert all(result[w]["reconciliation"]["within_0_2_percent"] is True for w in runner.WINDOWS)
    assert all(p.read_bytes() == content for p, content in originals.items())


def test_idm_gz_additional_and_default_passenger(tmp_path):
    config = tmp_path / "base.sumocfg"
    config.write_text('<configuration><input><net-file value="n.xml"/><route-files value="trips.rou.gz"/>'
                      '<additional-files value="types.add.xml,stops.add.xml"/></input></configuration>')
    with gzip.open(tmp_path / "trips.rou.gz", "wt") as f:
        f.write('<routes><trip id="a" depart="0" from="u" to="v"/></routes>')
    (tmp_path / "types.add.xml").write_text('<additional><vType id="car" vClass="passenger" '
                                             'carFollowModel="Krauss"/></additional>')
    (tmp_path / "stops.add.xml").write_text("<additional/>")
    generated = causal.build_idm_config(dict(sumocfg=config, net_xml=tmp_path / "n.xml"), tmp_path / "out")
    xml = ET.parse(generated)
    assert xml.find(".//route-files").get("value") == str(tmp_path / "trips.rou.gz")
    types, stops, default = xml.find(".//additional-files").get("value").split(",")
    assert stops == str(tmp_path / "stops.add.xml")
    assert ET.parse(types).find("vType").get("carFollowModel") == "IDM"
    assert ET.parse(default).find("vType").attrib == dict(id="DEFAULT_VEHTYPE", carFollowModel="IDM")


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    root = tmp_path_factory.mktemp("stage1b")
    net = root / "n.xml"
    net.write_text('<net><edge id="a"><lane id="a_0" length="200" speed="14"/></edge>'
                   '<edge id="z"><lane id="z_0" length="100" speed="14"/></edge>'
                   '<connection from="a" to="z" tl="J" linkIndex="0"/></net>')
    sha = runner.build_frozen_catchment(net, ["a"])["catchment_sha256"]
    (root / "r.xml").write_text('<routes><vType id="car"/></routes>')
    cfg = root / "case.sumocfg"
    cfg.write_text('<configuration><input><net-file value="n.xml"/><route-files value="r.xml"/></input></configuration>')
    meta = _write(root / "meta.json", {c: dict(net_xml=str(net), sumocfg=str(cfg), controlled_edges=["a"])
                                       for c in reversed(CIDS)})
    means = {"glosa_std_v8": .5, "glidepath_ead_v8": -.5, ARM: 2, "eco_mpc_v8": 1, "grg_v8": -1,
             "glosa_di_v8": 100}
    pairs = {a: {"no_eco": {"catchment_complete": {"equal_corridor_mean": x}}} for a, x in means.items()}
    summary = _write(root / "summary.json", dict(pairwise=pairs, seeds=worker.SEEDS, corridors=CIDS))
    runs = root / "runs.csv"
    with runs.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["strategy", "seed", "corridor_id", "catchment_sha256", "accounting_integrity_ok",
                         worker.CO2["catchment_complete"]])
        for i, cid in enumerate(CIDS):
            for s in worker.SEEDS:
                base = (13 - i) * 100 + s
                for arm, delta in (("no_eco", 0), (ARM, i - 4 + s - 1003), ("grg_v8", -2 if s <= 1003 else .5)):
                    writer.writerow([arm, s, cid, sha, True, base + delta])
    return ("--stage1b-summary", summary, "--corridors-meta", meta, "--stage1b-runs-csv", runs)


def test_select_worst_original_paired_sites_and_locked_seeds(tmp_path, panel):
    _cli(tmp_path, "select-stage1c-sites", *panel)
    lock = _read(tmp_path / causal.SELECTION)
    assert lock["focal_arm"] == ARM
    assert lock["adverse_sites"] == ["c12", "c11", "c10"]
    assert lock["stable_sites"] == ["c00", "c01", "c02"]
    assert lock["focal_deep_sites"] == ["c12", "c11"]
    assert lock["paired_means_kg"]["c12"] == 8
    for c, seeds in lock["seeds_by_site"].items():
        assert seeds == list(range(1001, 1011 if c in ("c11", "c12") else 1006))
    with pytest.raises(ValueError, match="already locked"):
        _cli(tmp_path, "select-stage1c-sites", *panel, "--adverse-sites", "c10", "c12", "c11")


def test_overrides_and_no_site_information_in_aggregate(tmp_path, panel):
    with pytest.raises(ValueError, match="individual runs"):
        _cli(tmp_path, "select-stage1c-sites", *panel[:4])
    override = (*panel[:4], "--focal-arm", "glosa_v8", "--adverse-sites", "c11", "c09", "c12", "--stable-sites")
    with pytest.raises(ValueError, match="disjoint"):
        _cli(tmp_path, "select-stage1c-sites", *override, "c11", "c01", "c02")
    _cli(tmp_path, "select-stage1c-sites", *override, "c04", "c00", "c01")
    locked = _read(tmp_path / causal.SELECTION)
    assert locked["focal_arm"] == "glosa_std_v8" and locked["focal_deep_sites"] == ["c11", "c09"]


def test_stage1b_native_run_layout_and_missing_pair(tmp_path, panel):
    summary = _read(panel[1])
    for i, cid in enumerate(CIDS):
        for seed in summary["seeds"]:
            for arm in ("no_eco", ARM):
                win = dict(emissions_live={"catchment_total": {"co2_kg": 100 + (i - 4 if arm == ARM else 0)}},
                           reconciliation=CHECK)
                path = worker._run_path(tmp_path, cid, arm, seed)
                _write(path, dict(strategy=arm, seed=seed, fixed_window=win, complete_clearance=win,
                                  catchment_sha256=cid, service_ledger={}, advisory_telemetry={}))
    _cli(tmp_path, "select-stage1c-sites", *panel[:4], "--stage1b-root", tmp_path)
    assert _read(tmp_path / causal.SELECTION)["adverse_sites"] == ["c12", "c11", "c10"]
    _write(path, dict(_read(path), seed=999))
    with pytest.raises(ValueError, match="misidentified"):
        _cli(tmp_path, "select-stage1c-sites", *panel[:4], "--stage1b-root", tmp_path)


@pytest.fixture(scope="module")
def wave_a(tmp_path_factory, panel):
    root = tmp_path_factory.mktemp("factorial")
    _cli(root, "select-stage1c-sites", *panel)
    _cli(root, "build-stage1c-wave1a")
    return root, _jobs(root / "STAGE1C_WAVE1A.jsonl")


def test_wave1a_paired_records_and_masks(wave_a):
    root, jobs = wave_a
    assert len(jobs) == len({job["job_id"] for job in jobs}) == 80
    assert len({job["cfg"]["out_json"] for job in jobs}) == 80
    for a, b in zip(jobs[::2], jobs[1::2]):
        assert set(a) == set(b) == {"job_id", "corridor_id", "cfg"}
        cid = a["corridor_id"]
        base, adv = a["cfg"], b["cfg"]
        seed = base["seed"]
        assert (b["corridor_id"], adv["seed"]) == (cid, seed)
        assert (base["strategy"], adv["strategy"]) == ("no_eco", ARM)
        assert "cell01_no_eco_native_finite" in a["job_id"] and "cell05_adv_native_finite" in b["job_id"]
        assert base["expected_catchment_sha256"] == adv["expected_catchment_sha256"]
        assert Path(base["record_tls_trace"]) == root / "traces" / f"{cid}_seed{seed}_tls.json.gz"
        assert "record_tls_trace" not in adv
        for cfg, role in ((base, "no_eco"), (adv, "adv")):
            assert Path(cfg["export_event_trace"]) == root / "traces" / f"{cid}_{role}_seed{seed}.events.json.gz"


MOVE = "a_0|J|0|z_0"


def _phase(start, duration, term="INTERMEDIATE_DURATION", tl="J", idx=2):
    return dict(start_s=START + start, duration_s=duration, tls_type="actuated", tl_id=tl,
                phase_index=idx, termination=term)


def _events(advised):
    phase = _phase(40, 10, "GAP_OUT_CONFIRMED") if advised else _phase(37, 16)
    phases = [_phase(220, 25), phase, _phase(5, 15, "GAP_OUT_CONFIRMED", idx=1)]
    times = [-1, 99, 180] if advised else [-2, -1, 119, 99, 105, 180]
    crosses = [dict(t_s=START + t, movement_id=MOVE, tl_id="J") for t in times]
    return dict(phases=phases, crossings=crosses, right_censored_phases=[])


def _bins(high):
    return [dict(begin_s=START + t, t_s=START + t + 30, N_halting=1 + 5 * (t in high))
            for t in range(0, 3600, 30)]


def _localized(base, treat, high):
    site = dict(tls=["J"], movements=[MOVE], cfg=dict(scoring_start_s=START, scoring_end_s=START + 3600))
    return causal.localize_pair(base, treat, _bins([]), _bins(high), site)


def test_confirmed_divergence_precedence_uses_event_time_and_paired_duration():
    record = _localized(_events(False), _events(True), [0, 120, 150])
    gap = record["gap_out_event"]
    assert (gap["t0"], gap["t1"], gap["tl_id"], gap["phase_index"]) == (START + 40, START + 56, "J", 2)
    assert gap["gap_out_t"] == START + 50
    assert record["slot_loss_event"] == dict(t0=START + 90, t1=START + 180, lost_slots=2,
                                              slot_loss_t=START + 119, movement_id=MOVE)
    assert record["queue_divergence_t"] == START + 120
    assert record["precedence_signal_before_queue"] and record["precedence_slot_before_queue"]
    earlier = _localized(_events(False), _events(True), [90, 120])
    assert earlier["precedence_signal_before_queue"] and not earlier["precedence_slot_before_queue"]


@pytest.mark.parametrize("shift,shorter,detected", [(5, 2, True), (5.5, 2, False), (0, 1.5, False)])
def test_phase_matching_bounds_and_controlled_movements(shift, shorter, detected):
    base = dict(phases=[_phase(30, 10)], crossings=[dict(t_s=START + t, movement_id="outside") for t in (1, 2)])
    treated = dict(phases=[_phase(30 + shift, 10 - shorter)], crossings=[])
    r = _localized(base, treated, [0, 60, 120])
    assert (r["gap_out_event"] is not None) == detected
    assert r["slot_loss_event"] is r["queue_divergence_t"] is None
    assert not r["precedence_signal_before_queue"] and not r["precedence_slot_before_queue"]
    assert not r["interventions"]["restore_detector_call"]["had_native_gap_out"]


def test_confirmed_gap_requires_lost_green_but_permits_sub_two_second_loss():
    base = dict(phases=[_phase(30, 10), _phase(90, 15)], crossings=[])
    treat = dict(phases=[_phase(30, 11, "GAP_OUT_CONFIRMED"), _phase(90, 14, "GAP_OUT_CONFIRMED")],
                 crossings=[])
    r = _localized(base, treat, [120, 150])
    assert r["gap_out_event"]["t0"] == START + 90
    assert r["interventions"]["restore_detector_call"]["had_native_gap_out"]


def _synthetic_result(job):
    cfg, cid = job["cfg"], job["corridor_id"]
    seed, arm = cfg["seed"], cfg["strategy"]
    adverse = cid in ("c12", "c11", "c10")
    scale = (2 if cid == "c12" else 1) if adverse else -.5
    # A nonzero seed effect distinguishes the three matched IDM seeds from the full panel.
    jitter = seed - (1005.5 if cid in ("c12", "c11") else 1003)
    if "idm_" in job["job_id"]:
        delta = {"no_eco": 0, ARM: 6, "grg_v8": 1}[arm]
        queue = 0
    else:
        i = int(Path(cfg["out_json"]).name[4:6])
        delta = scale * [0, 3, 5, 7, 20, 6, 10, 5, 8, 11, 10, 14][i - 1] + (jitter if i == 5 else 0)
        queue = [0, 2, 3, 4, 100, 10, 20, 0, 60, 70, 50, 65][i - 1] if adverse else 0
        if i == 11:
            queue = {"c12": 50, "c11": 51, "c10": 40}.get(cid, 0)
    if "record_tls_trace" in cfg:
        _write(Path(cfg["record_tls_trace"]), {"0": {}})
    if "export_event_trace" in cfg:
        _write(Path(cfg["export_event_trace"]), _events(adverse and arm == ARM))
    bins = _bins([120, 150] if adverse and arm == ARM else [])
    fixed = dict(start_s=START, end_s=START + 3600, mfd_30s_series=bins, reconciliation=CHECK)
    # Equal base queue, with only the partial last bin contributing the specified excess.
    remaining = 600 + queue - (300 if adverse and arm == ARM else 0)
    last = dict(begin_s=START + 3600, t_s=START + 3615, N_halting=remaining / 15)
    complete = dict(emissions_live={"catchment_total": {"co2_kg": 100 + delta}}, reconciliation=CHECK,
                    mfd_30s_series=bins + [last])
    return dict(strategy=arm, seed=seed, catchment_sha256=cfg["expected_catchment_sha256"],
                fixed_window=fixed, complete_clearance=complete, advisory_telemetry={},
                service_ledger=dict(total_travel_time_s=10000 + 4 * delta),
                signal_mode="replay" if "replay_tls_trace" in cfg else "native",
                counterfactual_mode="virtual_downstream_reservoir" if cfg.get("virtual_downstream_reservoir")
                else "finite_storage", single_cycle_intervention=_read(cfg["single_cycle_intervention"])
                if "single_cycle_intervention" in cfg else {})


@pytest.fixture(scope="module")
def wave_b(wave_a):
    root, anchors = wave_a
    for job in anchors:
        _write(Path(job["cfg"]["out_json"]), _synthetic_result(job))
    _cli(root, "localize-focal-cycles")
    _cli(root, "build-stage1c-wave1b")
    return root, _jobs(root / "STAGE1C_WAVE1B.jsonl")


def test_localization_from_gz_and_fixed_mfd_with_marked_stable_fallback(wave_b):
    root, _ = wave_b
    records = _read(root / causal.CYCLES)
    assert sum(map(len, records.values())) == 40
    assert len(list((root / "interventions").glob("*.json"))) == 160
    for cid in ("c12", "c00"):
        record = records[cid]["1001"]
        for kind, spec in record["interventions"].items():
            path = root / "interventions" / f"{cid}_seed1001_{kind}.json"
            assert runner.Intervention(path).spec == spec
            assert spec["type"] == kind
    observed = records["c12"]["1001"]
    assert observed["precedence_signal_before_queue"] and observed["precedence_slot_before_queue"]
    assert observed["interventions"]["restore_detector_call"]["t1"] == START + 56
    slot = observed["interventions"]["restore_discharge_slot"]
    assert slot["movement_id"] == MOVE and slot["t0"] == START + 90 and slot["had_slot_loss"]
    assert observed["interventions"]["inject_single_cycle"]["t0"] == START + 40
    stable = records["c00"]["1001"]
    assert stable["fallback_window"] and not stable["precedence_signal_before_queue"]
    assert stable["gap_out_event"] is stable["slot_loss_event"] is stable["queue_divergence_t"] is None
    specs = stable["interventions"]
    for kind in ("inject_single_cycle", "remove_single_cycle"):
        assert specs[kind] == dict(type=kind, t0=START + 900, t1=START + 990, fallback_window=True)
    assert not specs["restore_detector_call"]["had_native_gap_out"]
    assert specs["restore_detector_call"]["phase_index"] == 1
    assert not specs["restore_discharge_slot"]["had_slot_loss"]
    assert specs["restore_discharge_slot"]["movement_id"] == MOVE


def test_wave1b_ten_counterfactuals_and_matched_idm(wave_a, wave_b):
    root, jobs = wave_b
    assert len(jobs) == 454
    all_jobs = wave_a[1] + jobs
    assert len({j["job_id"] for j in all_jobs}) == len({j["cfg"]["out_json"] for j in all_jobs}) == 534
    pairs = {}
    for job in jobs[:400]:
        cid, cfg = job["corridor_id"], job["cfg"]
        seed = cfg["seed"]
        i = int(Path(cfg["out_json"]).name[4:6])
        pairs.setdefault((cid, seed), []).append(i)
        assert cfg["strategy"] == ("no_eco" if i < 5 else ARM)
        assert cfg.get("virtual_downstream_reservoir", False) == (i in [2, 4, 6, 8])
        assert ("replay_tls_trace" in cfg) == (i in [3, 4, 7, 8])
        if "replay_tls_trace" in cfg:
            assert Path(cfg["replay_tls_trace"]) == root / "traces" / f"{cid}_seed{seed}_tls.json.gz"
        assert ("single_cycle_intervention" in cfg) == (i >= 9)
        if i >= 9:
            assert _read(cfg["single_cycle_intervention"])["type"] == causal.TARGETS[i - 9]
        assert not {"record_tls_trace", "export_event_trace"}.intersection(cfg)
    assert len(pairs) == 40 and all(v == [2, 3, 4, 6, 7, 8, 9, 10, 11, 12] for v in pairs.values())
    assert {(j["corridor_id"], j["cfg"]["strategy"], j["cfg"]["seed"]) for j in jobs[400:]} == {
        (cid, arm, seed) for cid in ("c12", "c11", "c10", "c00", "c01", "c02")
        for arm in ("no_eco", ARM, "grg_v8") for seed in (1001, 1002, 1003)}
    for j in jobs[400:]:
        cfg = j["cfg"]
        assert Path(cfg["sumocfg"]).parent == root / "idm_configs" / j["corridor_id"]
        assert not {"virtual_downstream_reservoir", "replay_tls_trace", "single_cycle_intervention"}.intersection(cfg)
    _cli(root, "build-stage1c-wave1b", "--no-include-idm", "--manifest-out", root / "plain.jsonl")
    assert _jobs(root / "plain.jsonl") == jobs[:400]


@pytest.fixture(scope="module")
def evaluated(wave_b):
    root, jobs = wave_b
    for job in jobs:
        _write(Path(job["cfg"]["out_json"]), _synthetic_result(job))
    _cli(root, "evaluate-stage1c", "--no-include-idm")
    plain = _read(root / "STAGE1C_CAUSAL_SUMMARY.json")
    assert plain["n_runs"] == 480 and not plain["overall"]["idm_vs_krauss"]
    _cli(root, "evaluate-stage1c")
    return _read(root / "STAGE1C_CAUSAL_SUMMARY.json")


def test_exact_factorial_and_equal_site_weighting(evaluated, wave_b):
    assert evaluated["n_runs"] == 534
    strata, overall = evaluated["per_stratum"], evaluated["overall"]
    assert (strata["adverse_3"]["n_pairs"], strata["stable_3"]["n_pairs"], overall["n_pairs"]) == (25, 15, 40)
    assert overall["metrics"]["catchment_complete_co2_kg"]["total_adverse_effect"] == pytest.approx(50 / 6)
    site = evaluated["per_site"]["c11"]["metrics"]
    co2 = site["catchment_complete_co2_kg"]
    assert [co2[k] for k in causal.COMPONENTS] == [-2, 5, 7, 10]
    assert site["total_travel_time_s"]["total_adverse_effect"] == 80
    assert site["queue_veh_s"]["total_adverse_effect"] == 100
    assert [co2[k] for k in causal.FRACTIONS] == pytest.approx([.4, .45, .5, .3])
    with (wave_b[0] / "STAGE1C_FACTORIAL_TABLE.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 27
    for row in rows:
        assert abs(sum(float(row[k]) for k in causal.COMPONENTS) - float(row["total_adverse_effect"])) <= 1e-9


def test_queue_rescue_boundary_failure_and_temporal_counts(evaluated):
    sites = evaluated["per_site"]
    for cid, fraction, passed in (("c12", .5, True), ("c11", .49, False)):
        gate = sites[cid]["rescue_gate"]
        assert gate["implicated"] and gate["max_rescue_fraction"] == fraction
        assert gate["passed"] is gate["all_pair_threshold_met"] is passed
    assert sites["c00"]["rescue_gate"]["passed"] is None
    assert sites["c00"]["metrics"]["queue_veh_s"]["remove_cycle_rescue_fraction"] is None
    assert evaluated["rescue_gate"]["passing_sites"] == ["c12", "c10"]
    assert evaluated["rescue_gate"]["passed"] is False
    counts = evaluated["overall"]["temporal_counts"]
    assert counts["precedence_signal_before_queue"] == counts["precedence_slot_before_queue"] == 25
    assert counts["fallback_window"] == 15


def test_fallback_cannot_establish_targeted_rescue():
    queue = dict(total_adverse_effect=20, remove_cycle_rescue_fraction=.25,
                 restore_call_rescue_fraction=.4, restore_slot_rescue_fraction=.9)
    targeted = dict(remove_cycle_rescue_fraction=[(5, 20)], restore_call_rescue_fraction=[(8, 20)],
                    restore_slot_rescue_fraction=[])
    gate = causal._gate(dict(metrics={"queue_veh_s": queue}), True, targeted)
    assert gate["all_pair_threshold_met"] and gate["all_pair_max_rescue_fraction"] == .9
    assert not gate["passed"] and gate["max_rescue_fraction"] == .4
    assert gate["targeted_fractions"]["restore_slot_rescue_fraction"] is None


def test_krauss_grg_pairs_and_matching_three_seed_contrasts(evaluated):
    assert evaluated["idm_seeds"] == [1001, 1002, 1003]
    result = evaluated["per_site"]["c12"]["idm_vs_krauss"]
    assert result[ARM] == dict(krauss_delta_kg=36.5, idm_delta_kg=6, same_sign=True, idm_minus_krauss_kg=-30.5)
    assert result["grg_v8"] == dict(krauss_delta_kg=-2, idm_delta_kg=1, same_sign=False, idm_minus_krauss_kg=3)
    assert not evaluated["per_stratum"]["stable_3"]["idm_vs_krauss"][ARM]["same_sign"]


@pytest.mark.parametrize("field,value", [("signal_mode", "replay"), ("catchment_sha256", "other"), ("seed", 99)])
def test_wrong_worker_cell_is_rejected(tmp_path, wave_a, field, value):
    root, jobs = wave_a
    cfg = jobs[0]["cfg"]
    run = _synthetic_result(dict(jobs[0], cfg={k: v for k, v in cfg.items() if not k.endswith("trace")}))
    run[field] = value
    _write(tmp_path / "runs" / "c12" / Path(cfg["out_json"]).name, run)
    with pytest.raises(ValueError, match="Misidentified"):
        causal._cell_run(tmp_path, "c12", 1001, 1, "no_eco", cfg)


def test_live_worker_runs_one_complete_pair_with_real_traces(tmp_path, scenario):
    # Exercise the actual v8_3 JSONL reader, atomic result writer and v8_2 replay clock.
    meta = dict(sumocfg=str(scenario["sumocfg"]), net_xml=str(scenario["net_xml"]), controlled_edges=["in"])
    lock = dict(corridors={"demo": meta}, seeds_by_site={"demo": [1001]}, focal_arm="glosa_std_v8",
                stage1b_masks={})
    _write(tmp_path / causal.SELECTION, lock)
    first, second = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    _cli(tmp_path, "build-stage1c-wave1a", "--manifest-out", first, "--warmup-s", 2,
         "--scoring-start-s", 2, "--scoring-end-s", 102, "--clearance-end-s", 120)

    def shard(path, n):
        assert worker.main(["run-shard", "--manifest", str(path), "--start", "0", "--end", str(n),
                            "--workers", "1"]) == 0

    shard(first, 2)
    _cli(tmp_path, "localize-focal-cycles")
    _cli(tmp_path, "build-stage1c-wave1b", "--manifest-out", second)
    shard(second, 11)
    frozen = _read(tmp_path / causal.FROZEN)
    events = _read(tmp_path / causal.CYCLES)
    data = causal._site_data(tmp_path, lock, "demo", frozen["demo"]["cfg"], events["demo"], None)
    assert data["n_pairs"] == 1
    idm = _read(_jobs(second)[10]["cfg"]["out_json"])
    assert idm["engine"] == "libsumo" and idm["complete_clearance"]["reconciliation"]["within_0_2_percent"]
