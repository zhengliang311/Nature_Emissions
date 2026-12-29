"""Stage 1B manifest, execution, calibration and paired tournament tests."""
import csv
import hashlib
import json
import os
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import v8_3_batch_worker_and_tournament as tournament


SEEDS = tuple(range(1001, 1006))
CORRIDORS = tuple(f"c{i:02}" for i in range(13))
ANCHORS = ("no_eco", "grg_v8", "pure_red_v8")


def _cli(*args):
    return tournament.main(list(map(str, args)))


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, allow_nan=False), encoding="utf-8")
    return path


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _meta(tmp_path):
    return _write(tmp_path / "meta.json", {
        c: dict(net_xml=f"{c}.net.xml", controlled_edges=[c], sumocfg=f"{c}.sumocfg")
        for c in reversed(CORRIDORS)
    })


def _result(corridor, strategy, seed, eligible=100, red=20):
    window = dict(emissions_live={"catchment_total": {"co2_kg": 100.}, "system_total": {"co2_kg": 140.}},
                  reconciliation={"within_0_2_percent": True})
    return dict(strategy=strategy, seed=seed, catchment_sha256=f"sha-{corridor}",
                fixed_window=window, complete_clearance=window,
                service_ledger=dict(collisions_total=0, teleports_total=1, completed_demand_ratio=.99),
                advisory_telemetry=dict(eligible_red_steps=eligible, commanded_steps=red,
                                        commanded_red_steps=red, empirical_advisory_rate=red / eligible))


def test_shard_slice_atomic_progress_and_resume(tmp_path, monkeypatch, capsys):
    manifest, progress = tmp_path / "jobs.jsonl", tmp_path / "progress.jsonl"
    explicit = str(tmp_path / "special.json.gz")
    paths = [tmp_path / f"{i}.json" for i in range(6)]
    jobs = [dict(job_id=str(i), corridor_id="c00",
                 cfg=dict(strategy="grg_v8", seed=i, out_json=str(path),
                          export_event_trace={1: True, 2: explicit}.get(i, False)))
            for i, path in enumerate(paths)]
    manifest.write_text("".join(json.dumps(row, allow_nan=False) + "\n" for row in jobs), encoding="utf-8")

    def completed(i):
        return dict(_result("c00", "grg_v8", i), job_fingerprint=tournament.compute_job_fingerprint(jobs[i]["cfg"]))

    _write(paths[3], completed(3))
    _write(paths[4], {"partial": True})
    calls, replacements = [], []
    replace = os.replace

    def publish(src, dst):
        replacements.append((Path(src), Path(dst)))
        return replace(src, dst)

    def simulate(cfg):
        i = cfg["seed"]
        calls.append(i)
        tmp = Path(cfg["out_json"])
        assert tmp == paths[i].with_name(paths[i].name + f".tmp.{os.getpid()}")
        assert all(os.environ[var] == "1" for var in
                   ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"))
        if i == 4:
            _write(tmp, {"interrupted": True})
            raise RuntimeError("simulation interrupted")
        assert not paths[i].exists()
        assert str(cfg["export_event_trace"]) == (str(paths[1].with_suffix(".events.json.gz")) if i == 1 else explicit)
        Path(cfg["export_event_trace"]).write_bytes(b"events")
        result = _result("c00", cfg["strategy"], i)
        _write(tmp, result)
        return result

    monkeypatch.setattr(tournament, "run_v8_simulation", simulate)
    monkeypatch.setattr(os, "replace", publish)
    args = ("run-shard", "--manifest", manifest, "--start", 1, "--progress-jsonl", progress)
    assert _cli(*args, "--end", 5, "--workers", 1) == 1
    assert "SHARD_DONE total=4 ok=2 skipped=1 failed=1" in capsys.readouterr().out
    assert calls == [1, 2, 4]
    assert replacements == [(p.with_name(p.name + f".tmp.{os.getpid()}"), p) for p in paths[1:3]]
    assert not paths[0].exists() and not paths[5].exists()
    assert _read(paths[4]) == {"partial": True}
    for i in (1, 2, 3):
        assert _read(paths[i]) == completed(i)
    rows = _jsonl(progress)
    assert [r["status"] for r in rows] == ["ok", "ok", "skipped_existing", "failed"]
    assert "simulation interrupted" in rows[3]["error"]
    for i, row in enumerate(rows[:3], 1):
        assert (row["job_id"], row["corridor_id"], row["strategy"], row["seed"]) == (str(i), "c00", "grg_v8", i)
        assert row["wall_s"] >= 0 and row["within_0_2_percent"] is True
        assert (row["completed_demand_ratio"], row["collisions"], row["teleports"]) == (.99, 0, 1)
        assert (row["catchment_co2_kg"], row["system_co2_kg"]) == (100., 140.)
    assert _cli(*args, "--end", 4, "--workers", 2) == 0
    appended = _jsonl(progress)
    assert appended[:4] == rows
    assert sorted((r["seed"], r["status"]) for r in appended[4:]) == [(i, "skipped_existing") for i in (1, 2, 3)]


def test_resume_replaces_stale_config_code_and_pre_v2_results(tmp_path, monkeypatch):
    out, progress = tmp_path / "result.json", tmp_path / "progress.jsonl"
    cfg = dict(strategy=tournament.WITHHOLDING, seed=1001, out_json=str(out), withhold_keep_prob=.3)
    job = dict(job_id="one", corridor_id="c00", cfg=cfg)
    manifest = tmp_path / "jobs.jsonl"
    original = _result("c00", cfg["strategy"], cfg["seed"])
    _write(out, original)  # Complete keys, no fingerprint.
    calls = []

    def simulate(config):
        calls.append(config["withhold_keep_prob"])
        _write(Path(config["out_json"]), original)
        return original.copy()

    def run(status):
        _write(manifest, job)
        assert _cli("run-shard", "--manifest", manifest, "--start", 0, "--end", 1, "--workers", 1,
                    "--progress-jsonl", progress) == 0
        assert _jsonl(progress)[-1]["status"] == status
        assert _read(out)["job_fingerprint"] == tournament.compute_job_fingerprint(cfg)

    monkeypatch.setattr(tournament, "run_v8_simulation", simulate)
    run("ok")
    fp = _read(out)["job_fingerprint"]
    source = Path(tournament.__file__).parent
    code = ((source / "v8_1_controllers_and_qualification.py").read_bytes()
            + (source / "v8_2_catchment_observer_and_runner.py").read_bytes())
    assert fp["code_sha256"] == hashlib.sha256(code).hexdigest()
    assert fp["accounting_version"] == "ACCOUNTING_V2"
    reordered = dict(reversed(list(cfg.items())))
    assert fp == tournament.compute_job_fingerprint(dict(reordered, out_json="moved", export_event_trace=False))
    assert fp != tournament.compute_job_fingerprint(dict(reordered, export_event_trace=True))
    run("skipped_existing")
    cfg["withhold_keep_prob"] = .4
    run("ok")
    monkeypatch.setattr(tournament, "compute_code_fingerprint", lambda: "new-code")
    run("ok")
    stale = _read(out)
    stale["job_fingerprint"]["accounting_version"] = "ACCOUNTING_V1"
    _write(out, stale)
    run("ok")
    run("skipped_existing")
    assert calls == [.3, .4, .4, .4]


def test_worker_preserves_prospective_provenance_and_rejects_stale_resume(tmp_path, monkeypatch):
    out = tmp_path / "run.json"
    cfg = dict(strategy="grg_v8", seed=1001, out_json=str(out))
    job = dict(job_id="treatment", corridor_id="c00", cfg=cfg)
    fingerprint = tournament.compute_job_fingerprint(cfg)
    cfg["prospective_provenance"] = dict(prediction_lock_sha256="a" * 64, git_commit_sha="b" * 40,
                                         prediction_lock_file="locked.json")

    def simulate(config):
        assert "prospective_provenance" not in config
        result = _result("c00", config["strategy"], config["seed"])
        _write(Path(config["out_json"]), result)
        return result

    monkeypatch.setattr(tournament, "run_v8_simulation", simulate)
    assert tournament._run_job(job)["status"] == "ok"
    saved = _read(out)
    assert saved["job_fingerprint"] == fingerprint == tournament.compute_job_fingerprint(cfg)
    assert saved["prospective_provenance"] == cfg["prospective_provenance"]
    assert tournament._run_job(job)["status"] == "skipped_existing"
    del saved["prospective_provenance"]
    _write(out, saved)
    assert tournament._run_job(job)["status"] == "ok"
    cfg["prospective_provenance"]["git_commit_sha"] = "c" * 40
    assert tournament._run_job(job)["status"] == "ok"
    assert _read(out)["prospective_provenance"] == cfg["prospective_provenance"]


def test_resume_same_path_inputs_include_routes_and_additional_files(tmp_path, monkeypatch):
    config = tmp_path / "case.sumocfg"
    config.write_text('<configuration><input><route-files value="first.xml, second.xml"/>'
                      '<additional-files value="additional.xml, unused.poly.xml"/></input></configuration>',
                      encoding="utf-8")
    names = ("first.xml", "second.xml", "additional.xml", "net.xml", "intervention.json",
             "tls.json.gz", "extra.xml", "more.xml")
    for name in names:
        (tmp_path / name).write_bytes(b"original")
    cfg = dict(strategy="grg_v8", seed=1001, out_json=str(tmp_path / "run.json"),
               sumocfg=str(config), net_xml=str(tmp_path / "net.xml"),
               single_cycle_intervention=str(tmp_path / "intervention.json"),
               replay_tls_trace=str(tmp_path / "tls.json.gz"),
               extra_additional_files=[str(tmp_path / "extra.xml"), str(tmp_path / "more.xml")])
    job = dict(job_id="inputs", corridor_id="c00", cfg=cfg)

    def simulate(inputs):
        run = _result("c00", inputs["strategy"], inputs["seed"])
        _write(Path(inputs["out_json"]), run)
        return run

    monkeypatch.setattr(tournament, "run_v8_simulation", simulate)
    assert tournament._run_job(job)["status"] == "ok"
    for path in [config, *(tmp_path / name for name in names)]:
        assert tournament._run_job(job)["status"] == "skipped_existing"
        path.write_bytes(path.read_bytes() + b" ")
        assert tournament._run_job(job)["status"] == "ok"
        hashes = _read(Path(cfg["out_json"]))["job_fingerprint"]["input_files_sha256"]
        assert hashes[str(path)] == hashlib.sha256(path.read_bytes()).hexdigest()
    # In-memory intervention specs are part of the config itself.
    cfg["single_cycle_intervention"] = {"type": "inject_single_cycle", "t0": 1, "t1": 3}
    assert tournament._run_job(job)["status"] == "ok"
    assert tournament._run_job(job)["status"] == "skipped_existing"


@pytest.mark.parametrize("key,explicit", [
    ("export_event_trace", False), ("export_advisory_trace", False),
    ("export_event_trace", True), ("export_advisory_trace", True), ("record_tls_trace", True),
])
def test_resume_requires_requested_trace_file(tmp_path, monkeypatch, key, explicit):
    out = tmp_path / "out.json"
    trace = (tmp_path / "custom.gz" if explicit else out.with_suffix(".events.json.gz")
             if key == "export_event_trace" else tmp_path / "out.json.advisory.json.gz")
    cfg = dict(strategy="no_eco", seed=1001, out_json=str(out))
    job = dict(job_id="trace", corridor_id="c00", cfg=cfg)

    def simulate(inputs):
        if inputs.get(key):
            assert Path(inputs[key]) == trace
            trace.write_bytes(b"observations")
        run = _result("c00", inputs["strategy"], inputs["seed"])
        _write(Path(inputs["out_json"]), run)
        return run

    monkeypatch.setattr(tournament, "run_v8_simulation", simulate)
    assert tournament._run_job(job)["status"] == "ok"
    cfg[key] = str(trace) if explicit else True
    assert tournament._run_job(job)["status"] == "ok"
    assert tournament._run_job(job)["status"] == "skipped_existing"
    trace.unlink()
    assert tournament._run_job(job)["status"] == "ok"
    assert trace.is_file()


@pytest.fixture
def phase1a(tmp_path, monkeypatch):
    calls = []

    def freeze(net_xml, controlled_edges):
        c, = controlled_edges
        calls.append(c)
        assert str(net_xml) == f"{c}.net.xml"
        return dict(catchment_sha256=f"sha-{c}", core_lanes={c}, catchment_2c_lanes={c, "side"},
                    controlled_tls_ids={"tl"}, split_edges=set(), truncated_boundary_2c=True)

    monkeypatch.setattr(tournament, "build_frozen_catchment", freeze)
    common = ("--corridors-meta", _meta(tmp_path), "--out-root", tmp_path, "--sumo-bin", "sumo")
    manifest = tmp_path / "phase1a.jsonl"
    assert _cli("build-stage1b-phase1a", *common, "--manifest-out", manifest) == 0
    assert calls == list(CORRIDORS)
    return common, tmp_path / "STAGE1B_FROZEN_CATCHMENTS.json", _jsonl(manifest)


def _assert_panel(rows, arms, seeds, root, keep=None):
    assert len(rows) == len({r["job_id"] for r in rows}) == len(CORRIDORS) * len(arms) * len(seeds)
    assert {(r["corridor_id"], r["cfg"]["strategy"], r["cfg"]["seed"]) for r in rows} == set(
        product(CORRIDORS, arms, seeds))
    for row in rows:
        c, cfg = row["corridor_id"], row["cfg"]
        arm, seed = cfg["strategy"], cfg["seed"]
        assert Path(cfg["out_json"]) == root / "runs" / c / f"{arm}_seed{seed}.json"
        assert cfg["expected_catchment_sha256"] == f"sha-{c}"
        if arm == "grg_withholding_v8":
            assert cfg["withhold_keep_prob"] == keep[c]
        else:
            assert "withhold_keep_prob" not in cfg


def test_phase1a_freezes_once_and_includes_no_eco(tmp_path, phase1a):
    _, frozen, rows = phase1a
    _assert_panel(rows, ANCHORS, SEEDS, tmp_path)
    assert _read(frozen)["c00"] == dict(catchment_sha256="sha-c00", core_lanes_n=1,
                                       catchment_2c_lanes_n=2, controlled_tls_n=1,
                                       split_edges_n=0, truncated_boundary_2c=True)
    cfg = rows[0]["cfg"]
    assert (cfg["warmup_s"], cfg["scoring_start_s"], cfg["scoring_end_s"], cfg["clearance_end_s"]) == (
        1800, 25200, 28800, 30600)
    assert (cfg["fleet_profile"], cfg["time_to_teleport"]) == ("berlin_2022_official", -1)


@pytest.fixture
def anchors(tmp_path, phase1a):
    for i, c in enumerate(CORRIDORS):
        for j, seed in enumerate(SEEDS):
            for arm, eligible, red in (("grg_v8", 100 + 10 * i + j, 10 + i), ("pure_red_v8", 100, 50)):
                result = _result(c, arm, seed, eligible, red)
                result["advisory_telemetry"]["commanded_steps"] += 2
                _write(tmp_path / "runs" / c / f"{arm}_seed{seed}.json", result)
    return ("calibrate-stage1b-withholding", "--corridors-meta", tmp_path / "meta.json", "--out-root", tmp_path)


def test_calibration_missing_anchor_fails_closed(tmp_path, anchors):
    (tmp_path / "runs" / "c12" / "pure_red_v8_seed1005.json").unlink()
    with pytest.raises(FileNotFoundError):
        _cli(*anchors)
    assert not (tmp_path / "STAGE1B_WITHHOLDING_CALIBRATION.json").exists()


def test_pooled_calibration_phase1b_and_finalists(tmp_path, phase1a, anchors):
    common, frozen, _ = phase1a
    assert _cli(*anchors) == 0
    calibration = tmp_path / "STAGE1B_WITHHOLDING_CALIBRATION.json"
    audit = _read(calibration)
    assert audit["seeds"] == list(SEEDS)

    def expected(i):
        return tournament.compute_matched_withhold_prob(
            dict(eligible_red_steps=510 + 50 * i, commanded_steps=50 + 5 * i),
            dict(eligible_red_steps=500, commanded_steps=250))

    keep = {c: expected(i) for i, c in enumerate(CORRIDORS)}
    assert audit["per_corridor_keep_prob"] == pytest.approx(keep)
    assert audit["global_pooled_keep_prob"] == pytest.approx(expected(6))
    assert audit["per_corridor"]["c01"]["grg_v8"]["eligible_red_steps"] == 560
    assert audit["per_corridor"]["c01"]["seed_count"] == 5
    manifest = tmp_path / "next.jsonl"
    args = (*common, "--frozen-catchments", frozen, "--calibration-json", calibration, "--manifest-out", manifest)
    others = set(tournament.V8_STRATEGIES) - set(ANCHORS)
    assert len(others) == 16 and "grg_h_v8" in others
    assert _cli("build-stage1b-phase1b", *args) == 0
    _assert_panel(_jsonl(manifest), others, SEEDS, tmp_path, keep)
    assert _cli("build-stage1b-phase1b", *args, "--withhold-mode", "global") == 0
    _assert_panel(_jsonl(manifest), others, SEEDS, tmp_path, dict.fromkeys(CORRIDORS, audit["global_pooled_keep_prob"]))

    ranking = list(reversed(tournament.V8_STRATEGIES))
    summary = _write(tmp_path / "summary.json", dict(ranking=ranking, seeds=SEEDS))
    assert _cli("build-stage1b-phase2", *args, "--phase1-summary", summary) == 0
    finalists = (*tournament.COMPARATORS, "grg_v8", "grg_h_v8", "pure_red_storage_v8",
                 "eco_mpc_di_v8", "queue_di_v8")
    _assert_panel(_jsonl(manifest), finalists, range(1006, 1011), tmp_path, keep)
    with pytest.raises(ValueError, match="disjoint"):
        _cli("build-stage1b-phase2", *args, "--phase1-summary", summary, "--extra-seeds", 1005)


@pytest.mark.parametrize("top_k", range(5))
def test_finalists_keep_full_comparison_panel_and_ranked_challengers(top_k):
    challengers = list(reversed(tournament.CHALLENGERS))
    ranking = ["pure_red_v7", challengers[0], *challengers]
    finalists = tournament._finalists({"ranking": ranking}, top_k)
    required = {"no_eco", *tournament.ORIGINALS, *tournament.V7_DI, "pure_red_v7", "pure_red_v8",
                "grg_withholding_v8", "grg_v8", "grg_h_v8", "pure_red_storage_v8"}
    assert len(finalists) == len(set(finalists)) == len(required) + top_k
    assert set(finalists) == required | set(challengers[:top_k])
    assert "grg_h_v8" in tournament.CANDIDATES and "grg_h_v8" in tournament.LOCKED


def _panel_result(cid, arm, seed):
    run = _result(cid, arm, seed, red=0 if arm == "no_eco" else 20)
    run.update(accounting_version="ACCOUNTING_V2", invalid_live_samples=0, missing_arrival_intervals=0,
               unresolved_lane_transitions=0)
    run["service_ledger"].update(completed_demand_ratio=1., cohort_due_count=100, cohort_arrived=100,
                                 cohort_conservation_ok=True, cohort_conservation_residual=0, loaded=100,
                                 arrived=100, running_end=0, waiting_end=0, reservoir_removed=0,
                                 unfinished_running_end=0, uninserted_waiting_end=0,
                                 total_travel_time_s=1000., bus_co2_kg=55., bus_delay_s=12.)
    if arm == "grg_v8":
        # The seed residuals sum to zero but have a nonzero median.
        delta = -70 + int(cid[1:]) + [-40, -40, -40, 10, 110][seed - 1001]
    else:
        delta = {"no_eco": 0, "grg_withholding_v8": -15, "pure_red_v7": -10}.get(arm, -5)
    outside = 250 + delta / 2 - (100 if arm == "grg_h_v8" else 0)
    for name, scale in (("fixed_window", .5), ("complete_clearance", 1.)):
        live = {}
        for zone, co2 in (("core", 600), ("catchment_ring", 400 + delta), ("outside", outside),
                          ("catchment_total", 1000 + delta), ("system_total", 1000 + delta + outside)):
            live[zone] = dict(co2_kg=scale * co2, nox_g=2., pm10_g=3., co_g=4.,
                              net_elec_kwh=-1., gross_elec_kwh=2., regen_elec_kwh=3.)
        rec = dict(within_0_2_percent=True, within_0_2_percent_v2=True,
                   within_0_2_percent_v1=(arm, cid, seed, name) != ("no_eco", "c00", 1001, "fixed_window"),
                   co2_rel_error=.0001, net_elec_rel_error=.0002,
                   lane_grouped_edge_rel_error={"pm10_g": .0003}, split_lane_rel_error={"co_g": .0004},
                   split_edge_self_rel_error={"co2_kg": .001 * scale},
                   zone_rel_error={"core": {"nox_g": .0005}})
        run[name] = dict(emissions_live=live, reconciliation=rec, service_ledger=run["service_ledger"].copy())
    run["fixed_window"]["service_ledger"].update(fixed_window_due_count=100, deferred_substep_departures=0)
    return run


def _legacy_result(deferred):
    run = _panel_result("c00", "grg_h_v8", 1001)
    fixed = run["fixed_window"]["service_ledger"]
    del fixed["fixed_window_due_count"], fixed["deferred_substep_departures"]
    fixed.update(loaded=100-deferred, arrived=94-deferred, running_end=3, waiting_end=2,
                 reservoir_removed=1, cohort_conservation_ok=deferred == 0, cohort_conservation_residual=deferred)
    return run


@pytest.mark.parametrize("deferred", [-1, 0, 1, 2, 3, 10, 11])
def test_legacy_fixed_window_requires_exact_loaded_balance_and_full_clearance(deferred):
    run = _legacy_result(deferred)
    fixed, cleared = (run[w]["service_ledger"] for w in tournament.WINDOWS)

    def passes(exact=None):
        return tournament._audit_run(run, "c00", "sha-c00", exact_substep_count=exact)["accounting_integrity_ok"]

    assert passes() is (deferred == 0)
    assert passes(0) is (deferred == 0)  # 100 due and 99 loaded without a scheduled deferral fails.
    assert passes(deferred) is (deferred >= 0)
    assert not passes(deferred + 1)
    if deferred == 2:
        for ledger, key in ((fixed, "running_end"), (fixed, "cohort_conservation_residual"),
                            (cleared, "loaded"), (cleared, "cohort_conservation_residual")):
            ledger[key] += 1
            assert not passes(2)
            ledger[key] -= 1
        cleared["cohort_conservation_ok"] = False
        assert not passes(2)
        cleared["cohort_conservation_ok"] = True
        fixed.update(cohort_conservation_ok=True, cohort_conservation_residual=0)
        assert passes(2) and not passes()
        fixed.update(cohort_conservation_ok=False, cohort_conservation_residual=2)
        fixed.update(fixed_window_due_count=98, deferred_substep_departures=2)
        assert not passes(2)  # No legacy fallback for a failed modern ledger.
        fixed.update(cohort_conservation_ok=True, cohort_conservation_residual=0)
        assert passes()
        fixed["loaded"] = 100
        assert passes()  # Native read-ahead of two explicit vehicles.
        fixed["waiting_end"] -= 1
        assert not passes()


@pytest.mark.parametrize("scope", [None, *tournament.WINDOWS])
def test_passing_flags_do_not_override_numerical_losses(scope):
    run = _legacy_result(0)
    service = (run if scope is None else run[scope])["service_ledger"]
    service["arrived"] -= 1
    assert not tournament._audit_run(run, "c00", "sha-c00")["accounting_integrity_ok"]


def test_evaluate_legacy_counts_exact_open_interval_across_route_files(tmp_path):
    cfg = tmp_path / "case.sumocfg"
    cfg.write_text('<configuration><input><route-files value="cars.xml, buses.xml"/></input></configuration>')
    (tmp_path / "cars.xml").write_text(
        '<routes><vehicle depart="9.5"/><trip depart="9.6"/><vehicle depart="9.999"/><trip depart="10"/></routes>')
    (tmp_path / "buses.xml").write_text(
        '<routes><flow begin="0" period=".25" end="20"/><flow begin="9.8" period=".1" end="9.9"/></routes>')
    # The 9.5 and 10 ticks are excluded. The two flows contribute 9.75 and 9.8 only.
    assert tournament.count_deferred_substep_departures(cfg, 10., .5) == 4
    meta = _write(tmp_path / "meta.json", {"c00": dict(sumocfg=str(cfg), step_length=.5)})
    _write(tmp_path / tournament.FROZEN, {"c00": dict(catchment_sha256="sha-c00")})
    for arm, missing in (("no_eco", 4), ("grg_h_v8", 3)):
        run = _legacy_result(missing)
        run["strategy"] = arm
        run["fixed_window"]["end_s"] = 10.
        _write(tournament._run_path(tmp_path, "c00", arm, 1001), run)
    summary = tmp_path / "summary.json"
    assert _cli("evaluate-stage1b", "--corridors-meta", meta, "--out-root", tmp_path, "--out-summary", summary,
                "--arms", "grg_h_v8", "--seeds", 1001, "--n-bootstrap", 2) == 0
    assert _read(summary)["accounting_integrity_by_arm"] == {"no_eco": True, "grg_h_v8": False}


def _evaluation_args(root):
    _write(root / "STAGE1B_FROZEN_CATCHMENTS.json", {c: {"catchment_sha256": f"sha-{c}"} for c in CORRIDORS})
    return ("evaluate-stage1b", "--corridors-meta", _meta(root), "--out-root", root,
            "--out-summary", root / "summary.json")


def test_full_gate_corridor_bootstrap_and_csv(tmp_path):
    for cid, arm, seed in product(CORRIDORS, tournament.V8_STRATEGIES, SEEDS):
        _write(tmp_path / "runs" / cid / f"{arm}_seed{seed}.json", _panel_result(cid, arm, seed))
    runs, pairs = tmp_path / "runs.csv", tmp_path / "pairs.csv"
    args = _evaluation_args(tmp_path)
    assert _cli(*args, "--out-runs-csv", runs, "--out-pairwise-csv", pairs) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["n_runs"] == 1235 and summary["n_bootstrap"] == 10000
    assert summary["accounting_v1_pass_count"] == 1234
    assert summary["accounting_v2_pass_count"] == 1235
    assert summary["gate_verdict"] == "FORK1_PASS"
    assert summary["ranking"][0] == summary["locked_winner"] == "grg_v8"
    assert summary["ranking_system"][0] == "grg_h_v8"
    passed = summary["candidates"]["grg_v8"]
    assert len(passed["criteria"]) == 7 and all(passed["criteria"].values())
    assert passed["failed_criteria"] == [] and passed["advisory_rate_absolute_gap"] == 0.
    comparisons = summary["pairwise"]
    assert set(comparisons) == set(tournament.V8_STRATEGIES) - {"no_eco"}
    assert len(summary["candidates"]) == 7
    for name in summary["candidates"]:
        assert set(comparisons[name]) == set(tournament.COMPARATORS)
        assert len(comparisons[name]) == 12
    for pairs_by_arm in comparisons.values():
        for stats in pairs_by_arm.values():
            bounds = stats["residual_demand_bounds"]
            assert bounds["max_residual_unfinished_veh"] == 0
            for statistic in ("mean", "median"):
                high = stats["catchment_complete"][f"{statistic}_ci95"][1]
                assert bounds[f"upper_bound_{statistic}_ci95_high"] == high
                assert bounds[f"adjusted_upper_bound_{statistic}_ci95_high"] == high

    # Compute reference intervals from the 13 known corridor effects directly.
    ref = np.random.default_rng(20261228).choice(np.arange(-70, -57), size=(10000, 13))
    grg = comparisons["grg_v8"]["no_eco"]
    bounds = grg["residual_demand_bounds"]
    assert bounds["max_residual_unfinished_veh"] == bounds["mean_residual_unfinished_veh"] == 0
    assert bounds["upper_bound_mean_ci95_high"] == grg["catchment_complete"]["mean_ci95"][1]
    assert bounds["symmetric_delta_upper_kg"] == bounds["residual_adjusted_delta_upper_kg"] == -64.
    for name, scale in (("catchment_complete", 1.), ("system_complete", 1.5),
                        ("outside_complete", .5), ("catchment_fixed", .5)):
        result = grg[name]
        assert result["equal_corridor_mean"] == result["equal_corridor_median"] == -64 * scale
        assert result["pooled_paired_median"] != result["equal_corridor_median"]
        for key, statistic in (("mean_ci95", np.mean), ("median_ci95", np.median)):
            expected = np.quantile(statistic(ref, axis=1) * scale, [.025, .975])
            assert result[key] == pytest.approx(expected)
    assert (grg["wins_corridors"], grg["n_pairs"], grg["max_paired_delta_kg"]) == (13, 65, 52.)
    with runs.open(encoding="utf-8") as f:
        records = list(csv.DictReader(f))
    assert len(records) == 1235
    row = records[0]
    assert [float(row[f"max_{field}_rel_error"]) for field in ("co2", "nox", "pm10", "co", "net_elec")] == [
        .001, .0005, .0003, .0004, .0002]
    for window, zone, field in product(tournament.WINDOWS, tournament.ZONES, tournament.FIELDS):
        assert f"{window}_{zone}_{field}" in row
    assert float(row["fixed_window_outside_net_elec_kwh"]) == -1.
    assert float(row["complete_clearance_system_total_regen_elec_kwh"]) == 3.
    with pairs.open(encoding="utf-8") as f:
        contrasts = list(csv.DictReader(f))
    assert len(contrasts) == 18 + 7 * 11
    assert len({(r["strategy"], r["comparator"]) for r in contrasts}) == len(contrasts)
    for row in contrasts:
        assert float(row["system_complete_equal_corridor_mean"]) == pytest.approx(
            float(row["catchment_complete_equal_corridor_mean"]) + float(row["outside_complete_equal_corridor_mean"]))

    # Preserve identity errors, report a missing result without computing unmatched contrasts.
    path = tmp_path / "runs/c00/no_eco_seed1001.json"
    _write(path, _panel_result("c00", "no_eco", 1002))
    with pytest.raises(ValueError, match="misidentified"):
        _cli(*args)
    path.unlink()
    assert _cli(*args) == 0
    incomplete = _read(tmp_path / "summary.json")
    assert incomplete["gate_verdict"] == "INCOMPLETE_EVIDENCE" and incomplete["n_runs"] == 1234
    assert incomplete["missing_runs"] == [dict(corridor_id="c00", strategy="no_eco", seed=1001)]
    assert not incomplete["pairwise"] and not incomplete["locked_winner"]


DOMINANCE = "beats_all_baselines_mean_and_median_ci95_lt_0"
SAFETY = "zero_treatment_only_safety_failure"


@pytest.mark.parametrize("fault,criterion", [
    ("tail", "no_adverse_tail_gt_150kg"),
    ("travel", "service_preserved"),
    ("one_corridor_cdr", "service_preserved"),
    ("grg_withholding_v8", "beats_matched_withholding"),
    ("frequency", "beats_matched_withholding"),
    ("pure_red_v7", DOMINANCE),
    ("median_only", DOMINANCE),
    ("reconciliation", "accounting_integrity_ok"),
    ("comparator_sha", "accounting_integrity_ok"),
    ("collision", SAFETY),
    ("teleport", SAFETY),
    ("backlog", SAFETY),
])
def test_gate_fails_closed_one_criterion_at_a_time(tmp_path, monkeypatch, fault, criterion):
    def read_run(root, cid, arm, seed):
        run = _panel_result(cid, arm, seed)
        service = run["service_ledger"]
        catchment = run["complete_clearance"]["emissions_live"]["catchment_total"]
        if arm == "grg_v8":
            if fault == "travel":
                service["total_travel_time_s"] = 1015.
            if fault == "one_corridor_cdr" and cid == "c00":
                service["completed_demand_ratio"] = .98
            if (cid, seed) == ("c00", 1001):
                if fault == "tail":
                    catchment["co2_kg"] = 1151.
                if fault == "reconciliation":
                    run["fixed_window"]["reconciliation"]["within_0_2_percent"] = False
                if fault == "collision":
                    service["collisions_total"] = 1
                if fault == "teleport":
                    service["teleports_total"] = 2
                if fault == "backlog":
                    service.update(unfinished_running_end=5, uninserted_waiting_end=6)
        if arm == fault:
            catchment["co2_kg"] = 900.
        if fault == "frequency" and arm == "grg_withholding_v8":
            run["advisory_telemetry"].update(commanded_steps=23, commanded_red_steps=23,
                                             empirical_advisory_rate=.23)
        if fault == "comparator_sha" and (arm, cid, seed) == ("queue_di_v7", "c00", 1001):
            run["catchment_sha256"] = "other"
        if fault == "median_only" and arm == "glosa_std_v8":
            # Nine wins, four ties. The resampled mean stays negative but the median can reach zero.
            effect = _panel_result(cid, "grg_v8", seed)["complete_clearance"]["emissions_live"]
            catchment["co2_kg"] = effect["catchment_total"]["co2_kg"] + (100 if cid < "c09" else 0)
        return run

    monkeypatch.setattr(tournament, "_read_run", read_run)
    assert _cli(*_evaluation_args(tmp_path), "--n-bootstrap", 500) == 0
    summary = _read(tmp_path / "summary.json")
    expected = "INTEGRITY_HOLD" if criterion == "accounting_integrity_ok" else "FORK2_ELIGIBLE"
    assert summary["gate_verdict"] == expected
    assert summary["locked_winner"] is None
    assert summary["candidates"]["grg_v8"]["failed_criteria"] == [criterion]
    assert all(c["failed_criteria"] for c in summary["candidates"].values())
    if fault == "tail":
        stats = summary["pairwise"]["grg_v8"]["no_eco"]
        assert (stats["adverse_tails_gt_150kg"], stats["max_paired_delta_kg"]) == (1, 151.)
    if fault == "median_only":
        ci = summary["pairwise"]["grg_v8"]["glosa_std_v8"]["catchment_complete"]
        assert ci["mean_ci95"][1] < 0 == ci["median_ci95"][1]


@pytest.mark.parametrize("fault", ["reconciliation", "cohort", "fixed_cohort", "other_candidate", *tournament.DIAGNOSTICS])
def test_integrity_hold_takes_priority_over_winner_or_incomplete_evidence(tmp_path, monkeypatch, fault):
    failed_arm = "grg_h_v8" if fault == "other_candidate" else "no_eco"

    def read_run(root, cid, arm, seed):
        run = _panel_result(cid, arm, seed)
        if (arm, cid, seed) == (failed_arm, "c00", 1001):
            if fault == "reconciliation":
                run["complete_clearance"]["reconciliation"].update(within_0_2_percent=False, within_0_2_percent_v2=False)
            elif fault == "cohort":
                run["service_ledger"]["cohort_conservation_ok"] = False
            elif fault == "fixed_cohort":
                run["fixed_window"]["service_ledger"]["cohort_conservation_ok"] = False
            elif fault == "other_candidate":
                run["invalid_live_samples"] = 1
            else:
                run[fault] = 1
        return run

    monkeypatch.setattr(tournament, "_read_run", read_run)
    arms = tournament.LOCKED if fault == "fixed_cohort" else tournament.V8_STRATEGIES
    assert _cli(*_evaluation_args(tmp_path), "--arms", *arms, "--n-bootstrap", 50) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["gate_verdict"] == "INTEGRITY_HOLD" and summary["locked_winner"] is None
    failure, = summary["accounting_failures"]
    assert failure["strategy"] == failed_arm
    if fault == "other_candidate":
        assert summary["candidates"]["grg_v8"]["passed"]
    if fault == "fixed_cohort":
        assert summary["missing_comparators"]


def test_missing_comparators_are_incomplete(tmp_path, monkeypatch):
    monkeypatch.setattr(tournament, "_read_run", lambda root, *keys: _panel_result(*keys))
    assert _cli(*_evaluation_args(tmp_path), "--arms", *tournament.LOCKED, "--n-bootstrap", 100) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["gate_verdict"] == "INCOMPLETE_EVIDENCE" and summary["locked_winner"] is None
    assert set(summary["missing_comparators"]) == set(tournament.ORIGINALS) | set(tournament.V7_DI)
    assert summary["candidates"]["grg_v8"]["criteria"]["accounting_integrity_ok"]
    assert DOMINANCE in summary["candidates"]["grg_v8"]["failed_criteria"]


def test_matching_95_percent_completion_can_reverse_dominance(tmp_path, monkeypatch):
    def read_run(root, cid, arm, seed):
        run = _panel_result(cid, arm, seed)
        for ledger in (run["service_ledger"], *(run[w]["service_ledger"] for w in tournament.WINDOWS)):
            ledger.update(cohort_arrived=95, completed_demand_ratio=.95,
                          unfinished_running_end=3, uninserted_waiting_end=2)
        return run

    monkeypatch.setattr(tournament, "_read_run", read_run)
    assert _cli(*_evaluation_args(tmp_path), "--n-bootstrap", 100) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["gate_verdict"] == "FORK2_ELIGIBLE" and summary["locked_winner"] is None
    assert summary["candidates"]["grg_v8"]["failed_criteria"] == ["residual_bounds_preserve_dominance"]
    stats = summary["pairwise"]["grg_v8"]["no_eco"]
    bounds = stats["residual_demand_bounds"]
    observed = stats["catchment_complete"]["mean_ci95"][1]
    assert observed < 0 < bounds["upper_bound_mean_ci95_high"]
    assert bounds["max_residual_unfinished_veh"] == bounds["mean_residual_unfinished_veh"] == 5
    assert bounds["adjusted_upper_bound_mean_ci95_high"] == observed
    assert bounds["upper_bound_mean_ci95_high"] == pytest.approx(observed + 10 * 1250 / 95)


@pytest.mark.parametrize("comparator,statistic", [
    ("pure_red_v8", "mean"), ("no_eco", "median"),
    (tournament.WITHHOLDING, "mean"), (tournament.WITHHOLDING, "median"),
])
def test_residual_sensitivity_by_comparator_and_statistic(tmp_path, monkeypatch, comparator, statistic):
    def read_run(root, cid, arm, seed):
        run = _panel_result(cid, arm, seed)
        for ledger in (run["service_ledger"], *(run[w]["service_ledger"] for w in tournament.WINDOWS)):
            ledger.update(cohort_arrived=95, completed_demand_ratio=.95,
                          unfinished_running_end=3, uninserted_waiting_end=2)
        # Four small wins let the median reverse while the mean stays negative.
        grg = 940. if statistic == "median" and cid >= "c09" else 700.
        challenged = 701. if statistic == "mean" else 1000.
        catchment = {"grg_v8": grg, comparator: challenged}.get(arm, 1100.)
        live = run["complete_clearance"]["emissions_live"]
        live["catchment_ring"]["co2_kg"] = catchment - 600.
        live["catchment_total"]["co2_kg"] = catchment
        live["outside"]["co2_kg"] = 250.
        live["system_total"]["co2_kg"] = catchment + 250.
        return run

    monkeypatch.setattr(tournament, "_read_run", read_run)
    assert _cli(*_evaluation_args(tmp_path)) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["n_runs"] == 1235 and summary["n_bootstrap"] == 10000
    candidate = summary["candidates"]["grg_v8"]
    # Withholding requires mean dominance only.
    if comparator == tournament.WITHHOLDING and statistic == "median":
        assert candidate["criteria"]["residual_bounds_preserve_dominance"]
        assert summary["gate_verdict"] == "FORK1_PASS"
    else:
        assert candidate["failed_criteria"] == ["residual_bounds_preserve_dominance"]
        assert summary["gate_verdict"] == "FORK2_ELIGIBLE" and summary["locked_winner"] is None
    stats = summary["pairwise"]["grg_v8"][comparator]
    observed = stats["catchment_complete"][f"{statistic}_ci95"][1]
    assert observed == (-1. if statistic == "mean" else -60.)
    bounds = stats["residual_demand_bounds"]
    kg_per_vehicle = (1250. if comparator == "no_eco" else 1350.) / 95
    assert bounds[f"adjusted_upper_bound_{statistic}_ci95_high"] == observed
    assert bounds[f"upper_bound_{statistic}_ci95_high"] == pytest.approx(observed + 10 * kg_per_vehicle)
    assert bounds[f"upper_bound_{statistic}_ci95_high"] > 0
    if statistic == "median":
        assert bounds["upper_bound_mean_ci95_high"] < 0


def test_unfinished_bounds_price_each_seed_at_its_own_untreated_rate():
    treatment = [dict(residual_unfinished_veh=n) for n in (5, 0)]
    baseline = [dict(residual_unfinished_veh=2) for _ in treatment]
    untreated = [dict(cohort_arrived=n, complete_clearance_system_total_co2_kg=kg)
                 for n, kg in ((100, 1000), (50, 100))]
    bounds = tournament._residual_bounds(treatment, baseline, untreated, np.array([-10., -20.]), np.array([[0]]))
    assert bounds["residual_adjusted_delta_upper_kg"] == (-10 + 3 * 10 - 20 + 0 * 2) / 2
    assert bounds["symmetric_delta_upper_kg"] == (-10 + 7 * 10 - 20 + 2 * 2) / 2
    assert bounds["upper_bound_mean_ci95_high"] == bounds["symmetric_delta_upper_kg"]


def test_one_rejected_candidate_among_845_runs_cannot_eliminate_missing_candidates(tmp_path, monkeypatch):
    monkeypatch.setattr(tournament, "_read_run", lambda root, *keys: _panel_result(*keys))
    args = (*_evaluation_args(tmp_path), "--n-bootstrap", 50)
    assert _cli(*args, "--arms", *tournament.COMPARATORS, "grg_h_v8") == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["n_runs"] == 845 and not summary["missing_comparators"]
    assert summary["gate_verdict"] == "INCOMPLETE_EVIDENCE" and summary["locked_winner"] is None
    assert summary["missing_candidates"] == [a for a in tournament.CANDIDATES if a != "grg_h_v8"]
    assert not summary["candidates"]["grg_h_v8"]["passed"]
    assert _cli(*args, "--arms", *tournament.COMPARATORS, "grg_v8") == 0
    winner = _read(tmp_path / "summary.json")
    assert winner["gate_verdict"] == "FORK1_PASS" and winner["locked_winner"] == "grg_v8"


def test_fork2_finalist_requires_valid_full_panel_prior_rejections(tmp_path, monkeypatch):
    def read_run(root, cid, arm, seed):
        run = _panel_result(cid, arm, seed if seed <= 1005 else seed - 5)
        run["seed"] = seed
        if seed > 1005 and arm == "grg_v8":
            run["complete_clearance"]["emissions_live"]["catchment_total"]["co2_kg"] = 1060.
        return run

    monkeypatch.setattr(tournament, "_read_run", read_run)
    args = (*_evaluation_args(tmp_path), "--n-bootstrap", 50)
    assert _cli(*args) == 0
    prior = _read(tmp_path / "summary.json")
    assert prior["locked_winner"] == "grg_v8"
    path = tmp_path / "phase1.json"
    finalists = tournament._finalists(prior, 2)
    omitted = [a for a in tournament.CANDIDATES if a not in finalists]
    assert len(omitted) == 2

    def evaluate(panel, arms=finalists):
        _write(path, panel)
        assert _cli(*args, "--arms", *arms, "--seeds", *range(1006, 1011), "--prior-phase1-summary", path) == 0
        return _read(tmp_path / "summary.json")

    valid = evaluate(prior)
    assert valid["gate_verdict"] == "FORK2_ELIGIBLE"
    assert valid["prior_phase1_rejected_candidates"] == valid["missing_candidates"] == omitted
    # A Phase 1 winner cannot be eliminated by omission.
    assert evaluate(prior, [a for a in finalists if a != "grg_v8"])["gate_verdict"] == "INCOMPLETE_EVIDENCE"
    assert evaluate(dict(prior, n_runs=1234))["gate_verdict"] == "INCOMPLETE_EVIDENCE"
    assert evaluate(dict(prior, gate_verdict="INTEGRITY_HOLD"))["gate_verdict"] == "INCOMPLETE_EVIDENCE"
    prior["accounting_integrity_by_arm"][omitted[0]] = False
    assert evaluate(prior)["gate_verdict"] == "INCOMPLETE_EVIDENCE"


@pytest.mark.parametrize("bad_integrity", [True, False])
def test_missing_withholding_file_preserves_present_run_integrity_priority(tmp_path, monkeypatch, bad_integrity):
    def read_run(root, cid, arm, seed):
        if (arm, cid, seed) == (tournament.WITHHOLDING, "c00", 1001):
            raise FileNotFoundError
        run = _panel_result(cid, arm, seed)
        if bad_integrity and (arm, cid, seed) == (tournament.WITHHOLDING, "c00", 1002):
            run["invalid_live_samples"] = 1
        return run

    monkeypatch.setattr(tournament, "_read_run", read_run)
    assert _cli(*_evaluation_args(tmp_path), "--n-bootstrap", 50) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["gate_verdict"] == ("INTEGRITY_HOLD" if bad_integrity else "INCOMPLETE_EVIDENCE")
    assert len(summary["missing_runs"]) == 1 and summary["locked_winner"] is None
    assert tournament.WITHHOLDING not in summary["pairwise"]["grg_v8"]


@pytest.mark.parametrize("missing", ["corridor", "seed", "candidate", "only_no_eco"])
def test_incomplete_evidence_cannot_choose_a_fork(tmp_path, monkeypatch, missing):
    monkeypatch.setattr(tournament, "_read_run", lambda root, *keys: _panel_result(*keys))
    args = _evaluation_args(tmp_path)
    if missing == "corridor":
        meta = _read(tmp_path / "meta.json")
        meta.pop("c12")
        _write(tmp_path / "meta.json", meta)
    elif missing == "seed":
        args += ("--seeds", *SEEDS[:-1])
    elif missing == "candidate":
        args += ("--arms", *tournament.COMPARATORS)
    else:
        args += ("--arms", "no_eco", "--out-pairwise-csv", tmp_path / "pairs.csv")
    assert _cli(*args, "--n-bootstrap", 50) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["gate_verdict"] == "INCOMPLETE_EVIDENCE" and summary["locked_winner"] is None
    assert not summary["accounting_failures"]
    if missing in ("corridor", "seed"):
        assert summary["candidates"]["grg_v8"]["passed"]


def test_evaluation_rejects_foreign_corridors(tmp_path):
    args = _evaluation_args(tmp_path)
    meta = _read(tmp_path / "meta.json")
    meta["other"] = meta.pop("c12")
    _write(tmp_path / "meta.json", meta)
    with pytest.raises(ValueError, match="outside the frozen registry"):
        _cli(*args)
    assert not (tmp_path / "summary.json").exists()


def test_inclusive_service_and_tail_limits_and_shared_safety_events(tmp_path, monkeypatch):
    def read_run(root, cid, arm, seed):
        run = _panel_result(cid, arm, seed)
        service = run["service_ledger"]
        if arm == "grg_v8":
            service.update(completed_demand_ratio=.99, total_travel_time_s=1010.)
            if (cid, seed) == ("c00", 1001):
                run["complete_clearance"]["emissions_live"]["catchment_total"]["co2_kg"] = 1150.
        if (cid, seed) == ("c01", 1002):
            service.update(collisions_total=1, teleports_total=2, unfinished_running_end=11)
        return run

    monkeypatch.setattr(tournament, "_read_run", read_run)
    assert _cli(*_evaluation_args(tmp_path), "--n-bootstrap", 200) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["locked_winner"] == "grg_v8"
    stats = summary["pairwise"]["grg_v8"]["no_eco"]
    assert stats["max_paired_delta_kg"] == 150.
    assert stats["treatment_only_persistent_collapses"] == stats["treatment_only_collisions"] == 0
    assert stats["treatment_only_teleports"] == 0
