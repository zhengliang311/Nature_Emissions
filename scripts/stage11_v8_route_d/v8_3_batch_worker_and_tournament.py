#!/usr/bin/env python3
"""Run a Scheduleurm slice or build and evaluate the Stage 1B tournament.

Calibrate once on the two phase 1a red arms. Use the same calibration on
fresh phase 2 seeds. Only a full comparator panel can win.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import ExitStack
from itertools import islice
from pathlib import Path


def _single_thread():
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[key] = "1"


# Limit threads before the controller loads SciPy in a lease.
if sys.argv[1:2] == ["run-shard"]:
    _single_thread()
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
from scripts.stage11_v8_route_d.v8_1_controllers_and_qualification import (
    V8_STRATEGIES, ORIGINALS, CHALLENGERS, compute_matched_withhold_prob,
)
from scripts.stage11_v8_route_d.v8_2_catchment_observer_and_runner import (
    FIELDS, WINDOWS, build_frozen_catchment, run_v8_simulation,
)

ANCHORS = ("no_eco", "grg_v8", "pure_red_v8")
WITHHOLDING = "grg_withholding_v8"
V7_DI = tuple(a for a in V8_STRATEGIES if a.endswith("_di_v7"))
BASELINES = ("no_eco", *ORIGINALS, *V7_DI, "pure_red_v7", "pure_red_v8")
COMPARATORS = (*BASELINES, WITHHOLDING)
CANDIDATES = ("grg_v8", "pure_red_storage_v8", *CHALLENGERS)
LOCKED = ("no_eco", "pure_red_v7", "pure_red_v8", "pure_red_storage_v8", "grg_v8", WITHHOLDING)
SEEDS = list(range(1001, 1006))
FROZEN = "STAGE1B_FROZEN_CATCHMENTS.json"
CALIBRATION = "STAGE1B_WITHHOLDING_CALIBRATION.json"
RESULT_KEYS = {"catchment_sha256", *WINDOWS, "service_ledger", "advisory_telemetry"}


def _read(path):
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f)


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")


def _is_valid_completed_result(path):
    try:
        result = _read(path)
    except (OSError, ValueError):
        return False
    return isinstance(result, dict) and RESULT_KEYS <= result.keys()


def _progress(job, status, wall_s, result=None, error=None):
    cfg = job["cfg"]
    result = result or {}
    emissions = result.get("complete_clearance", {}).get("emissions_live", {})
    service = result.get("service_ledger", {})
    checks = [result.get(w, {}).get("reconciliation", {}).get("within_0_2_percent") for w in WINDOWS]
    return dict(job_id=job["job_id"], corridor_id=job["corridor_id"], strategy=cfg["strategy"],
                seed=cfg["seed"], status=status, wall_s=wall_s,
                within_0_2_percent=all(checks) if None not in checks else None,
                completed_demand_ratio=service.get("completed_demand_ratio"),
                catchment_co2_kg=emissions.get("catchment_total", {}).get("co2_kg"),
                system_co2_kg=emissions.get("system_total", {}).get("co2_kg"),
                collisions=service.get("collisions_total"), teleports=service.get("teleports_total"),
                error=error)


def _run_job(job):
    start = time.monotonic()
    cfg = job["cfg"].copy()
    out = Path(cfg["out_json"])
    tmp = out.with_name(out.name + f".tmp.{os.getpid()}")
    try:
        if out.exists() and _is_valid_completed_result(out):
            result = _read(out)
            status = "skipped_existing"
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            cfg["out_json"] = str(tmp)
            if cfg.get("export_event_trace") is True:
                cfg["export_event_trace"] = str(out.with_suffix(".events.json.gz"))
            result = run_v8_simulation(cfg)
            if not _is_valid_completed_result(tmp):
                raise ValueError(f"Incomplete runner output: {tmp}")
            os.replace(tmp, out)
            status = "ok"
        return _progress(job, status, time.monotonic() - start, result)
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        return _progress(job, "failed", time.monotonic() - start, error=f"{type(exc).__name__}: {exc}")


def run_shard(args):
    _single_thread()
    if not 0 <= args.start <= args.end or args.workers < 1:
        raise ValueError("Expected 0 <= start <= end and at least one worker")
    with args.manifest.open(encoding="utf-8") as f:
        jobs = [json.loads(line) for line in islice(f, args.start, args.end)]
    counts = Counter()
    with ExitStack() as stack:
        progress = None
        if args.progress_jsonl:
            args.progress_jsonl.parent.mkdir(parents=True, exist_ok=True)
            progress = stack.enter_context(args.progress_jsonl.open("a", encoding="utf-8"))

        def record(row):
            counts[row["status"]] += 1
            if progress:
                print(json.dumps(row), file=progress, flush=True)
            if row["error"]:
                print(f'{row["job_id"]} failed: {row["error"]}', file=sys.stderr, flush=True)

        if args.workers == 1:
            for job in jobs:
                record(_run_job(job))
        else:
            pool = stack.enter_context(ProcessPoolExecutor(max_workers=args.workers))
            pending = {pool.submit(_run_job, job): job for job in jobs}
            for future in as_completed(pending):
                try:
                    row = future.result()
                except Exception as exc:
                    row = _progress(pending[future], "failed", None, error=f"{type(exc).__name__}: {exc}")
                record(row)
    print(f"SHARD_DONE total={len(jobs)} ok={counts['ok']} skipped={counts['skipped_existing']} "
          f"failed={counts['failed']}", flush=True)
    return int(counts["failed"] > 0)


def _run_path(root, cid, arm, seed):
    return root / "runs" / cid / f"{arm}_seed{seed}.json"


def _read_run(root, cid, arm, seed):
    path = _run_path(root, cid, arm, seed)
    result = _read(path)
    if not RESULT_KEYS <= result.keys() or (result["strategy"], result["seed"]) != (arm, seed):
        raise ValueError(f"Incomplete or misidentified run: {path}")
    return result


def _freeze(meta):
    net = build_frozen_catchment(meta["net_xml"], meta["controlled_edges"])
    return dict(catchment_sha256=net["catchment_sha256"], core_lanes_n=len(net["core_lanes"]),
                catchment_2c_lanes_n=len(net["catchment_2c_lanes"]),
                controlled_tls_n=len(net["controlled_tls_ids"]), split_edges_n=len(net["split_edges"]),
                truncated_boundary_2c=net["truncated_boundary_2c"])


def _red_counts(telemetry):
    commands = (telemetry["commanded_red_steps"] if "commanded_red_steps" in telemetry
                else telemetry["commanded_steps"])
    eligible = telemetry["eligible_red_steps"]
    if not 0 <= commands <= eligible:
        raise ValueError("Invalid red advisory counts")
    return dict(eligible_red_steps=eligible, commanded_steps=commands)


def _match(counts, seed_count):
    # The controller helper expects the red-command numerator under commanded_steps.
    keep = compute_matched_withhold_prob(counts["grg_v8"], counts["pure_red_v8"])
    rates = {arm: dict(row, empirical_advisory_rate=row["commanded_steps"] / row["eligible_red_steps"])
             for arm, row in counts.items()}
    return dict(**rates, seed_count=seed_count, withhold_keep_prob=max(math.nextafter(0., 1.), keep))


def calibrate(args, corridors):
    registry = args.frozen_catchments or args.out_root / FROZEN
    frozen = _read(registry) if args.frozen_catchments or registry.exists() else {}
    global_counts = {arm: Counter() for arm in ANCHORS[1:]}
    audit = {}
    for cid in corridors:
        counts = {arm: Counter() for arm in global_counts}
        expected = frozen[cid]["catchment_sha256"] if frozen else None
        for arm in counts:
            for seed in args.seeds:
                run = _read_run(args.out_root, cid, arm, seed)
                if expected is None:
                    expected = run["catchment_sha256"]
                if run["catchment_sha256"] != expected:
                    raise ValueError(f"Calibration catchment mismatch: {cid} {arm} {seed}")
                counts[arm].update(_red_counts(run["advisory_telemetry"]))
            global_counts[arm].update(counts[arm])
        audit[cid] = dict(_match(counts, len(args.seeds)), catchment_sha256=expected)
    pooled = _match(global_counts, len(args.seeds))
    pooled["corridor_seed_count"] = len(corridors) * len(args.seeds)
    _write(args.out_json or args.out_root / CALIBRATION, dict(
        seeds=args.seeds, per_corridor=audit, global_pooled=pooled,
        per_corridor_keep_prob={cid: row["withhold_keep_prob"] for cid, row in audit.items()},
        global_pooled_keep_prob=pooled["withhold_keep_prob"]))


def _finalists(summary, top_k):
    ranking = summary["ranking"]
    if not 0 <= top_k <= len(CHALLENGERS):
        raise ValueError("Invalid number of challengers")
    selected = list(LOCKED)
    for family, n in ((ORIGINALS, 1), (V7_DI, 1), (CHALLENGERS, top_k)):
        ranked = [arm for arm in dict.fromkeys(ranking) if arm in family]
        if len(ranked) < n:
            raise ValueError(f"Phase 1 ranking lacks {n} entries from {list(family)}")
        selected.extend(ranked[:n])
    return list(dict.fromkeys(selected))


def build_manifest(args, corridors):
    seeds = args.seeds
    keep = {}
    if args.command == "build-stage1b-phase1a":
        frozen = {cid: _freeze(meta) for cid, meta in corridors.items()}
        _write(args.freeze_catchments_out or args.out_root / FROZEN, frozen)
        arms = ANCHORS
    else:
        frozen, calibration = _read(args.frozen_catchments), _read(args.calibration_json)
        original_seeds = set(calibration["seeds"])
        if args.command == "build-stage1b-phase2":
            summary = _read(args.phase1_summary)
            if original_seeds != set(summary["seeds"]) or original_seeds.intersection(seeds):
                raise ValueError("Phase 2 requires the phase 1 calibration and disjoint extra seeds")
            arms = _finalists(summary, args.top_k_challengers)
        else:
            if original_seeds != set(seeds):
                raise ValueError("Phase 1b seeds must match calibration")
            arms = [arm for arm in V8_STRATEGIES if arm not in ANCHORS]
        for cid in corridors:
            if calibration["per_corridor"][cid]["catchment_sha256"] != frozen[cid]["catchment_sha256"]:
                raise ValueError(f"Calibration catchment mismatch: {cid}")
            keep[cid] = (calibration["per_corridor_keep_prob"][cid] if args.withhold_mode == "per_corridor"
                         else calibration["global_pooled_keep_prob"])
            if not 0 < keep[cid] <= 1:
                raise ValueError(f"Invalid withholding probability: {cid}")

    args.manifest_out.parent.mkdir(parents=True, exist_ok=True)
    with args.manifest_out.open("w", encoding="utf-8") as f:
        for cid, meta in corridors.items():
            common = dict(sumocfg=meta["sumocfg"], net_xml=meta["net_xml"],
                          controlled_edges=meta["controlled_edges"], step_length=meta.get("step_length", .5),
                          rerouting=meta.get("rerouting", False), fleet_profile=args.fleet_profile,
                          warmup_s=args.warmup_s, scoring_start_s=args.scoring_start_s,
                          scoring_end_s=args.scoring_end_s, clearance_end_s=args.clearance_end_s,
                          time_to_teleport=args.time_to_teleport,
                          expected_catchment_sha256=frozen[cid]["catchment_sha256"])
            if args.sumo_bin:
                common["sumo_bin"] = args.sumo_bin
            for arm in arms:
                for seed in seeds:
                    cfg = dict(common, strategy=arm, seed=seed, out_json=str(_run_path(args.out_root, cid, arm, seed)))
                    if arm == WITHHOLDING:
                        cfg["withhold_keep_prob"] = keep[cid]
                    job = dict(job_id=f"{cid}_{arm}_seed{seed}", corridor_id=cid, cfg=cfg)
                    print(json.dumps(job, allow_nan=False), file=f)
    print(f"{args.command} jobs={len(corridors) * len(arms) * len(seeds)} arms={len(arms)}")


ZONES = ("catchment_total", "core", "catchment_ring", "outside", "system_total")
SERVICE = ("collisions_total", "teleports_total", "completed_demand_ratio", "total_travel_time_s",
           "bus_co2_kg", "bus_delay_s", "unfinished_running_end", "uninserted_waiting_end", "cohort_due_count")
DIAGNOSTICS = ("invalid_live_samples", "missing_arrival_intervals", "unresolved_lane_transitions")
CO2 = {"catchment_complete": "complete_clearance_catchment_total_co2_kg",
       "system_complete": "complete_clearance_system_total_co2_kg",
       "catchment_fixed": "fixed_window_catchment_total_co2_kg"}
RATE_TOLERANCE = .025  # Absolute difference in pooled red advisory rates.


def _audit_run(run, cid, expected):
    service = run["service_ledger"]
    telemetry = run["advisory_telemetry"]
    red = _red_counts(telemetry)
    row = dict(corridor_id=cid, strategy=run["strategy"], seed=run["seed"],
               catchment_sha256=run["catchment_sha256"], expected_catchment_sha256=expected,
               catchment_sha256_match=run["catchment_sha256"] == expected,
               eligible_red_steps=red["eligible_red_steps"], commanded_red_steps=red["commanded_steps"],
               empirical_advisory_rate=telemetry["empirical_advisory_rate"])
    row.update({k: run[k] for k in DIAGNOSTICS})
    row.update({k: service[k] for k in SERVICE})
    row["persistent_collapse"] = (row["completed_demand_ratio"] < .90 or
                                  row["unfinished_running_end"] + row["uninserted_waiting_end"]
                                  > .10 * row["cohort_due_count"])
    for window in WINDOWS:
        data = run[window]
        rec = data["reconciliation"]
        row[f"{window}_within_0_2_percent"] = rec["within_0_2_percent"] is True
        for zone in ZONES:
            values = data["emissions_live"][zone]
            for field in FIELDS:
                row[f"{window}_{zone}_{field}"] = values[field]
        errors = [rec.get(k, {}) for k in ("lane_grouped_edge_rel_error", "split_lane_rel_error",
                                           "split_edge_self_rel_error")]
        errors.extend(rec.get("zone_rel_error", {}).values())
        for field in FIELDS[:5]:
            key = field.rsplit("_", 1)[0] + "_rel_error"
            worst = max([rec.get(key, 0.)] + [group[field] for group in errors if field in group])
            row[f"{window}_max_{key}"] = worst
            row[f"max_{key}"] = max(row.get(f"max_{key}", 0.), worst)
    row["within_0_2_percent"] = all(row[f"{w}_within_0_2_percent"] for w in WINDOWS)
    row["accounting_integrity_ok"] = row["within_0_2_percent"] and row["catchment_sha256_match"]
    return row


def _mean_ratio(treatment, baseline):
    if np.any(baseline == 0):
        return None
    return float(np.mean(treatment / baseline))


def _service_stats(treatment, baseline, n_corridors):
    def paired(key):
        return (np.array([row[key] for row in arm]).reshape(n_corridors, -1) for arm in (treatment, baseline))

    cdr, base_cdr = paired("completed_demand_ratio")
    tt, base_tt = paired("total_travel_time_s")
    cdr_means, base_means = cdr.mean(axis=1), base_cdr.mean(axis=1)
    stats = dict(mean_cdr=float(cdr_means.mean()), baseline_mean_cdr=float(base_means.mean()),
                 mean_cdr_ratio=_mean_ratio(cdr, base_cdr),
                 min_corridor_cdr_ratio=float(min(cdr_means / base_means)) if all(base_means) else None,
                 mean_travel_time_s=float(tt.mean(axis=1).mean()),
                 baseline_mean_travel_time_s=float(base_tt.mean(axis=1).mean()),
                 mean_travel_time_ratio=_mean_ratio(tt, base_tt))
    for event in ("collisions", "teleports"):
        t, b = paired(event + "_total")
        stats["treatment_only_" + event] = int(np.count_nonzero(t > b))
        stats["excess_" + event] = int(np.maximum(0, t - b).sum())
    t, b = paired("persistent_collapse")
    stats["treatment_only_persistent_collapses"] = int(np.count_nonzero(t & ~b))
    return stats


def _contrast(treatment, baseline, draws):
    """Both lists have the same corridor-major, seed-minor ordering."""
    n_corridors = draws.shape[1]
    stats = _service_stats(treatment, baseline, n_corridors)
    for metric, field in CO2.items():
        delta = np.array([t[field] - b[field] for t, b in zip(treatment, baseline, strict=True)])
        means = delta.reshape(n_corridors, -1).mean(axis=1)
        # Sampling means retains all paired seeds of every sampled corridor.
        blocks = means[draws]
        stats[metric] = dict(
            equal_corridor_mean=float(means.mean()), equal_corridor_median=float(np.median(means)),
            mean_ci95=np.percentile(blocks.mean(axis=1), [2.5, 97.5]).tolist(),
            median_ci95=np.percentile(np.median(blocks, axis=1), [2.5, 97.5]).tolist(),
            pooled_paired_mean=float(delta.mean()), pooled_paired_median=float(np.median(delta)))
        if metric == "catchment_complete":
            worst = treatment[int(delta.argmax())]
            stats.update(n_pairs=len(delta), n_corridors=n_corridors, wins_corridors=int(sum(means < 0)),
                         max_paired_delta_kg=float(delta.max()), adverse_tails_gt_150kg=int(sum(delta > 150.)),
                         worst_corridor_id=worst["corridor_id"], worst_seed=worst["seed"])
    return stats


def _pooled_rate(rows):
    eligible = sum(r["eligible_red_steps"] for r in rows)
    return sum(r["commanded_red_steps"] for r in rows) / eligible if eligible else None


def _gate(arm, pairs, integrity, rates):
    failed_baselines = []
    for comparator in BASELINES:
        if comparator not in pairs:
            failed_baselines.append(comparator)
            continue
        effect = pairs[comparator]["catchment_complete"]
        if not (effect["mean_ci95"][1] < 0 and effect["median_ci95"][1] < 0):
            failed_baselines.append(comparator)

    base = pairs["no_eco"]
    gap = None
    if rates[arm] is not None and rates.get(WITHHOLDING) is not None:
        gap = abs(rates[arm] - rates[WITHHOLDING])
    criteria = dict(
        beats_all_baselines_mean_and_median_ci95_lt_0=not failed_baselines,
        service_preserved=(base["mean_cdr"] >= .99 * base["baseline_mean_cdr"]
                           and base["min_corridor_cdr_ratio"] is not None
                           and base["min_corridor_cdr_ratio"] >= .99
                           and base["mean_travel_time_s"] <= 1.01 * base["baseline_mean_travel_time_s"]),
        zero_treatment_only_safety_failure=not any((
            base["treatment_only_persistent_collapses"], base["treatment_only_collisions"],
            base["treatment_only_teleports"])),
        no_adverse_tail_gt_150kg=base["adverse_tails_gt_150kg"] == 0,
        beats_matched_withholding=(gap is not None and gap < RATE_TOLERANCE and
                                   pairs[WITHHOLDING]["catchment_complete"]["mean_ci95"][1] < 0),
        accounting_integrity_ok=all(integrity.get(a, False) for a in (arm, *COMPARATORS)))
    failed = [key for key, ok in criteria.items() if not ok]
    return dict(passed=not failed, criteria=criteria, failed_criteria=failed,
                failed_baselines=failed_baselines, advisory_rate_absolute_gap=gap)


def _pairwise_rows(pairs):
    for arm, comparisons in pairs.items():
        for comparator, stats in comparisons.items():
            row = dict(strategy=arm, comparator=comparator)
            row.update({k: v for k, v in stats.items() if k not in CO2})
            for metric in CO2:
                for name, value in stats[metric].items():
                    key = f"{metric}_{name}"
                    if name.endswith("_ci95"):
                        row[key + "_low"], row[key + "_high"] = value
                    else:
                        row[key] = value
            yield row


def _csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def evaluate(args, corridors):
    if args.n_bootstrap < 1:
        raise ValueError("n-bootstrap must be positive")
    arms = list(dict.fromkeys(["no_eco", *args.arms]))
    if len(arms) == 1:
        raise ValueError("Select at least one arm to compare with no_eco")
    frozen = _read(args.frozen_catchments or args.out_root / FROZEN)
    if len(corridors) != 13 or corridors.keys() != frozen.keys():
        raise ValueError("Stage 1B evaluation requires the same 13 corridors as the frozen registry")
    panel = {}
    for arm in arms:
        panel[arm] = [_audit_run(_read_run(args.out_root, cid, arm, seed), cid, frozen[cid]["catchment_sha256"])
                      for cid in corridors for seed in args.seeds]
    rows = [r for data in panel.values() for r in data]
    integrity = {a: all(r["accounting_integrity_ok"] for r in data) for a, data in panel.items()}
    rates = {a: _pooled_rate(data) for a, data in panel.items()}
    rng = np.random.default_rng(args.bootstrap_seed)
    draws = rng.integers(len(corridors), size=(args.n_bootstrap, len(corridors)))
    pairs, candidates = {}, {}
    for arm in arms[1:]:
        comparators = COMPARATORS if arm in CANDIDATES else ("no_eco",)
        pairs[arm] = {b: _contrast(panel[arm], panel[b], draws) for b in comparators if b in panel}
        if arm in CANDIDATES:
            candidates[arm] = _gate(arm, pairs[arm], integrity, rates)

    def rank(arm):
        effect = pairs[arm]["no_eco"]["catchment_complete"]
        return effect["equal_corridor_mean"], effect["equal_corridor_median"], arm

    ranking = sorted(pairs, key=rank)
    winner = next((a for a in ranking if a in candidates and candidates[a]["passed"]), None)
    verdict = "FORK1_CANDIDATE_PASSED" if winner else "FORK2_PHYSICAL_LIMITS_TRIGGERED"
    summary = dict(
        gate_verdict=verdict, locked_winner=winner, candidates=candidates,
        corridors=list(corridors), seeds=args.seeds, arms=arms, n_runs=len(rows),
        missing_comparators=[a for a in COMPARATORS if a not in panel],
        n_bootstrap=args.n_bootstrap, bootstrap_seed=args.bootstrap_seed,
        bootstrap="Paired corridor resampling with replacement, all seeds retained, percentile 95% intervals",
        ranking=ranking, ranking_rule="Ascending complete catchment CO2 delta vs no_eco by corridor mean, median, arm",
        co2_delta_kg=CO2, pairwise=pairs,
        persistent_collapse_rule="CDR < 0.90 or unfinished running plus uninserted waiting > 10% of cohort due",
        pooled_empirical_advisory_rate=rates, advisory_rate_absolute_gap_lt=RATE_TOLERANCE,
        accounting_integrity_by_arm=integrity,
        accounting_failures=[{k: r[k] for k in ("corridor_id", "strategy", "seed", "catchment_sha256_match",
                                                "fixed_window_within_0_2_percent",
                                                "complete_clearance_within_0_2_percent")}
                             for r in rows if not r["accounting_integrity_ok"]])
    if args.out_runs_csv:
        _csv(args.out_runs_csv, rows)
    if args.out_pairwise_csv:
        _csv(args.out_pairwise_csv, list(_pairwise_rows(pairs)))
    _write(args.out_summary, summary)
    print(f"{verdict} locked_winner={winner} runs={len(rows)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    shard = commands.add_parser("run-shard")
    shard.add_argument("--manifest", required=True, type=Path)
    for name in ("start", "end", "workers"):
        shard.add_argument("--" + name, type=int, required=True)
    shard.add_argument("--progress-jsonl", type=Path)

    first = commands.add_parser("build-stage1b-phase1a")
    calibration = commands.add_parser("calibrate-stage1b-withholding")
    rest = commands.add_parser("build-stage1b-phase1b")
    finalists = commands.add_parser("build-stage1b-phase2")
    evaluation = commands.add_parser("evaluate-stage1b")
    for cmd in (first, calibration, rest, finalists, evaluation):
        cmd.add_argument("--corridors-meta", type=Path, required=True)
        cmd.add_argument("--out-root", type=Path, required=True)
        if cmd is finalists:
            cmd.add_argument("--extra-seeds", dest="seeds", nargs="+", type=int, default=list(range(1006, 1011)))
        else:
            cmd.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
        if cmd is not first:
            cmd.add_argument("--frozen-catchments", type=Path, required=cmd in (rest, finalists))
    for cmd in (first, rest, finalists):
        cmd.add_argument("--manifest-out", type=Path, required=True)
        cmd.add_argument("--sumo-bin", default=None)
        cmd.add_argument("--fleet-profile", default="berlin_2022_official")
        cmd.add_argument("--warmup-s", type=float, default=1800)
        cmd.add_argument("--scoring-start-s", type=float, default=25200)
        cmd.add_argument("--scoring-end-s", type=float, default=28800)
        cmd.add_argument("--clearance-end-s", type=float, default=30600)
        cmd.add_argument("--time-to-teleport", type=float, default=-1)
    first.add_argument("--freeze-catchments-out", type=Path)
    calibration.add_argument("--out-json", type=Path)
    for cmd in (rest, finalists):
        cmd.add_argument("--calibration-json", type=Path, required=True)
        cmd.add_argument("--withhold-mode", choices=("per_corridor", "global"), default="per_corridor")
    finalists.add_argument("--phase1-summary", type=Path, required=True)
    finalists.add_argument("--top-k-challengers", type=int, default=2)
    evaluation.add_argument("--arms", nargs="+", choices=V8_STRATEGIES, default=V8_STRATEGIES)
    evaluation.add_argument("--out-summary", type=Path, required=True)
    evaluation.add_argument("--out-runs-csv", type=Path)
    evaluation.add_argument("--out-pairwise-csv", type=Path)
    evaluation.add_argument("--n-bootstrap", type=int, default=10000)
    evaluation.add_argument("--bootstrap-seed", type=int, default=20261228)
    args = parser.parse_args(argv)
    if args.command == "run-shard":
        return run_shard(args)
    corridors = dict(sorted(_read(args.corridors_meta).items()))
    if not corridors or len(set(args.seeds)) != len(args.seeds):
        raise ValueError("Expected a nonempty corridor panel and unique seeds")
    if args.command == "calibrate-stage1b-withholding":
        calibrate(args, corridors)
    elif args.command == "evaluate-stage1b":
        evaluate(args, corridors)
    else:
        build_manifest(args, corridors)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
