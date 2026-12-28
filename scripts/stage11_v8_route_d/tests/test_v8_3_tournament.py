"""Stage 1B manifest, execution, calibration and paired tournament tests."""
import csv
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
    path.write_text(json.dumps(value), encoding="utf-8")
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
    manifest.write_text("".join(json.dumps(row) + "\n" for row in jobs), encoding="utf-8")
    _write(paths[3], _result("c00", "grg_v8", 3))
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
        assert _read(paths[i]) == _result("c00", "grg_v8", i)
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
    assert len(others) == 15
    assert _cli("build-stage1b-phase1b", *args) == 0
    _assert_panel(_jsonl(manifest), others, SEEDS, tmp_path, keep)
    assert _cli("build-stage1b-phase1b", *args, "--withhold-mode", "global") == 0
    _assert_panel(_jsonl(manifest), others, SEEDS, tmp_path, dict.fromkeys(CORRIDORS, audit["global_pooled_keep_prob"]))

    ranking = list(reversed(tournament.V8_STRATEGIES))
    summary = _write(tmp_path / "summary.json", dict(ranking=ranking, seeds=SEEDS))
    assert _cli("build-stage1b-phase2", *args, "--phase1-summary", summary) == 0
    finalists = (*ANCHORS, "pure_red_v7", "pure_red_storage_v8", "grg_withholding_v8",
                 "eco_mpc_v8", "eco_mpc_di_v7", "eco_mpc_di_v8", "queue_di_v8")
    _assert_panel(_jsonl(manifest), finalists, range(1006, 1011), tmp_path, keep)
    with pytest.raises(ValueError, match="disjoint"):
        _cli("build-stage1b-phase2", *args, "--phase1-summary", summary, "--extra-seeds", 1005)


def _panel_result(cid, arm, seed):
    run = _result(cid, arm, seed, red=0 if arm == "no_eco" else 20)
    run.update(invalid_live_samples=0, missing_arrival_intervals=0, unresolved_lane_transitions=0)
    run["service_ledger"].update(completed_demand_ratio=1., cohort_due_count=100,
                                 unfinished_running_end=0, uninserted_waiting_end=0,
                                 total_travel_time_s=1000., bus_co2_kg=55., bus_delay_s=12.)
    if arm == "grg_v8":
        # The seed residuals sum to zero but have a nonzero median.
        delta = -70 + int(cid[1:]) + [-40, -40, -40, 10, 110][seed - 1001]
    else:
        delta = {"no_eco": 0, "grg_withholding_v8": -15, "pure_red_v7": -10}.get(arm, -5)
    for name, scale in (("fixed_window", .5), ("complete_clearance", 1.)):
        live = {}
        for zone, co2 in (("core", 600), ("catchment_ring", 400 + delta), ("outside", 250 + delta / 2),
                          ("catchment_total", 1000 + delta), ("system_total", 1250 + 1.5 * delta)):
            live[zone] = dict(co2_kg=scale * co2, nox_g=2., pm10_g=3., co_g=4.,
                              net_elec_kwh=-1., gross_elec_kwh=2., regen_elec_kwh=3.)
        rec = dict(within_0_2_percent=True, co2_rel_error=.0001, net_elec_rel_error=.0002,
                   lane_grouped_edge_rel_error={"pm10_g": .0003}, split_lane_rel_error={"co_g": .0004},
                   split_edge_self_rel_error={"co2_kg": .001 * scale},
                   zone_rel_error={"core": {"nox_g": .0005}})
        run[name] = dict(emissions_live=live, reconciliation=rec)
    return run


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
    assert summary["n_runs"] == 1170 and summary["n_bootstrap"] == 10000
    assert summary["gate_verdict"] == "FORK1_CANDIDATE_PASSED"
    assert summary["ranking"][0] == summary["locked_winner"] == "grg_v8"
    passed = summary["candidates"]["grg_v8"]
    assert len(passed["criteria"]) == 6 and all(passed["criteria"].values())
    assert passed["failed_criteria"] == [] and passed["advisory_rate_absolute_gap"] == 0.
    comparisons = summary["pairwise"]
    assert set(comparisons) == set(tournament.V8_STRATEGIES) - {"no_eco"}
    assert len(summary["candidates"]) == 6
    for name in summary["candidates"]:
        assert set(comparisons[name]) == set(tournament.COMPARATORS)
        assert len(comparisons[name]) == 12

    # Compute reference intervals from the 13 known corridor effects directly.
    ref = np.random.default_rng(20261228).choice(np.arange(-70, -57), size=(10000, 13))
    grg = comparisons["grg_v8"]["no_eco"]
    for name, scale in (("catchment_complete", 1.), ("system_complete", 1.5), ("catchment_fixed", .5)):
        result = grg[name]
        assert result["equal_corridor_mean"] == result["equal_corridor_median"] == -64 * scale
        assert result["pooled_paired_median"] != result["equal_corridor_median"]
        for key, statistic in (("mean_ci95", np.mean), ("median_ci95", np.median)):
            expected = np.quantile(statistic(ref, axis=1) * scale, [.025, .975])
            assert result[key] == pytest.approx(expected)
    assert (grg["wins_corridors"], grg["n_pairs"], grg["max_paired_delta_kg"]) == (13, 65, 52.)
    with runs.open(encoding="utf-8") as f:
        records = list(csv.DictReader(f))
    assert len(records) == 1170
    row = records[0]
    assert [float(row[f"max_{field}_rel_error"]) for field in ("co2", "nox", "pm10", "co", "net_elec")] == [
        .001, .0005, .0003, .0004, .0002]
    for window, zone, field in product(tournament.WINDOWS, tournament.ZONES, tournament.FIELDS):
        assert f"{window}_{zone}_{field}" in row
    assert float(row["fixed_window_outside_net_elec_kwh"]) == -1.
    assert float(row["complete_clearance_system_total_regen_elec_kwh"]) == 3.
    with pairs.open(encoding="utf-8") as f:
        contrasts = list(csv.DictReader(f))
    assert len(contrasts) == 17 + 6 * 11
    assert len({(r["strategy"], r["comparator"]) for r in contrasts}) == len(contrasts)

    # A missing or misplaced expected result must stop evaluation.
    path = tmp_path / "runs/c00/no_eco_seed1001.json"
    _write(path, _panel_result("c00", "no_eco", 1002))
    with pytest.raises(ValueError, match="misidentified"):
        _cli(*args)
    path.unlink()
    with pytest.raises(FileNotFoundError):
        _cli(*args)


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
    assert summary["gate_verdict"] == "FORK2_PHYSICAL_LIMITS_TRIGGERED"
    assert summary["locked_winner"] is None
    assert summary["candidates"]["grg_v8"]["failed_criteria"] == [criterion]
    assert all(c["failed_criteria"] for c in summary["candidates"].values())
    if fault == "tail":
        stats = summary["pairwise"]["grg_v8"]["no_eco"]
        assert (stats["adverse_tails_gt_150kg"], stats["max_paired_delta_kg"]) == (1, 151.)
    if fault == "median_only":
        ci = summary["pairwise"]["grg_v8"]["glosa_std_v8"]["catchment_complete"]
        assert ci["mean_ci95"][1] < 0 == ci["median_ci95"][1]


def test_finalists_alone_cannot_clear_full_gate(tmp_path, monkeypatch):
    monkeypatch.setattr(tournament, "_read_run", lambda root, *keys: _panel_result(*keys))
    assert _cli(*_evaluation_args(tmp_path), "--arms", *tournament.LOCKED, "--n-bootstrap", 100) == 0
    summary = _read(tmp_path / "summary.json")
    assert summary["gate_verdict"] == "FORK2_PHYSICAL_LIMITS_TRIGGERED"
    assert set(summary["missing_comparators"]) == set(tournament.ORIGINALS) | set(tournament.V7_DI)
    assert DOMINANCE in summary["candidates"]["grg_v8"]["failed_criteria"]


@pytest.mark.parametrize("replace", [False, True])
def test_evaluation_requires_the_frozen_corridor_panel(tmp_path, replace):
    args = _evaluation_args(tmp_path)
    meta = _read(tmp_path / "meta.json")
    removed = meta.pop("c12")
    if replace:
        meta["other"] = removed
    _write(tmp_path / "meta.json", meta)
    with pytest.raises(ValueError, match="same 13 corridors"):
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
