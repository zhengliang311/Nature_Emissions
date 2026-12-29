#!/usr/bin/env python3
"""Run a Scheduleurm slice or build and evaluate the Stage 1B tournament.

Calibrate once on the two phase 1a red arms. Use the same calibration on
fresh phase 2 seeds. Only a full comparator panel can win.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
import time
import xml.etree.ElementTree as ET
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
    ACCOUNTING_VERSION, FIELDS, WINDOWS, _write_json, build_frozen_catchment, count_deferred_substep_departures,
    run_v8_simulation,
)

ANCHORS = ("no_eco", "grg_v8", "pure_red_v8")
WITHHOLDING = "grg_withholding_v8"
V7_DI = tuple(a for a in V8_STRATEGIES if a.endswith("_di_v7"))
BASELINES = ("no_eco", *ORIGINALS, *V7_DI, "pure_red_v7", "pure_red_v8")
COMPARATORS = (*BASELINES, WITHHOLDING)
CANDIDATES = ("grg_v8", "grg_h_v8", "pure_red_storage_v8", *CHALLENGERS)
LOCKED = ("no_eco", "pure_red_v7", "pure_red_v8", "pure_red_storage_v8", "grg_v8", "grg_h_v8", WITHHOLDING)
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


def compute_code_fingerprint():
    digest = hashlib.sha256()
    for module in ("v8_1_controllers_and_qualification.py", "v8_2_catchment_observer_and_runner.py"):
        digest.update(Path(__file__).with_name(module).read_bytes())
    return digest.hexdigest()


def compute_job_fingerprint(cfg):
    inputs = {k: v for k, v in cfg.items() if k not in ("out_json", "prospective_provenance")}
    inputs.setdefault("export_event_trace", False)
    inputs.setdefault("export_advisory_trace", False)
    files = [Path(cfg[k]) for k in ("sumocfg", "net_xml", "single_cycle_intervention", "replay_tls_trace")
             if isinstance(cfg.get(k), (str, Path))]
    files.extend(map(Path, cfg.get("extra_additional_files", ())))
    if cfg.get("sumocfg"):
        config = Path(cfg["sumocfg"])
        settings = ET.parse(config)
        for tag in ("route-files", "additional-files"):
            entry = settings.find(".//" + tag)
            if entry is not None:
                for name in map(str.strip, entry.attrib["value"].split(",")):
                    if name and not (tag == "additional-files" and name.lower().endswith((".poly.xml", ".poly.xml.gz"))):
                        files.append(config.parent / name)
    digests = {}
    for path in dict.fromkeys(files):
        digest = hashlib.sha256()
        with path.open("rb") as src:
            for chunk in iter(lambda: src.read(1 << 20), b""):
                digest.update(chunk)
        digests[str(path)] = digest.hexdigest()
    canonical = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False, default=os.fspath)
    return dict(cfg_sha256=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                input_files_sha256=digests,
                code_sha256=compute_code_fingerprint(), accounting_version=ACCOUNTING_VERSION)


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
    provenance = cfg.pop("prospective_provenance", None)
    out = Path(cfg["out_json"])
    tmp = out.with_name(out.name + f".tmp.{os.getpid()}")
    try:
        expected_fingerprint = compute_job_fingerprint(cfg)
        traces = [Path(cfg["record_tls_trace"])] if cfg.get("record_tls_trace") else []
        for key, default in (("export_event_trace", out.with_suffix(".events.json.gz")),
                             ("export_advisory_trace", Path(str(out) + ".advisory.json.gz"))):
            if cfg.get(key) is True:
                cfg[key] = str(default)
            if cfg.get(key):
                traces.append(Path(cfg[key]))
        existing = _read(out) if out.exists() and _is_valid_completed_result(out) else {}
        if (existing.get("job_fingerprint") == expected_fingerprint
                and existing.get("prospective_provenance") == provenance and all(p.is_file() for p in traces)):
            result = existing
            status = "skipped_existing"
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            cfg["out_json"] = str(tmp)
            result = run_v8_simulation(cfg)
            if not _is_valid_completed_result(tmp) or not all(p.is_file() for p in traces):
                raise ValueError(f"Incomplete runner output: {tmp}")
            result["job_fingerprint"] = expected_fingerprint
            if provenance is not None:
                result["prospective_provenance"] = provenance
            _write_json(tmp, result)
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
                print(json.dumps(row, allow_nan=False), file=progress, flush=True)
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
    if not 0 <= top_k <= len(CHALLENGERS):
        raise ValueError("Invalid number of challengers")
    ranked = [arm for arm in dict.fromkeys(summary["ranking"]) if arm in CHALLENGERS]
    if len(ranked) < top_k:
        raise ValueError(f"Phase 1 ranking lacks {top_k} challengers")
    return list(dict.fromkeys((*LOCKED, *COMPARATORS, *ranked[:top_k])))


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
           "bus_co2_kg", "bus_delay_s", "unfinished_running_end", "uninserted_waiting_end",
           "cohort_due_count", "cohort_arrived")
DIAGNOSTICS = ("invalid_live_samples", "missing_arrival_intervals", "unresolved_lane_transitions")
CO2 = {"catchment_complete": "complete_clearance_catchment_total_co2_kg",
       "outside_complete": "complete_clearance_outside_co2_kg",
       "system_complete": "complete_clearance_system_total_co2_kg",
       "catchment_fixed": "fixed_window_catchment_total_co2_kg"}
RATE_TOLERANCE = .025  # Absolute difference in pooled red advisory rates.


def _balanced(service, eligible):
    due, loaded = service.get("cohort_due_count"), service.get("loaded")
    counts = [service.get(k) for k in ("arrived", "running_end", "waiting_end", "reservoir_removed")]
    # SUMO may pre-read a departure before it becomes eligible for insertion.
    return (all(type(x) is int and x >= 0 for x in (due, loaded, eligible, *counts))
            and sum(counts) == eligible <= loaded <= due)


def _clearance_conserved(service):
    return (service.get("cohort_conservation_ok") is True
            and service.get("cohort_conservation_residual") == 0
            and _balanced(service, service.get("cohort_due_count")))


def _legacy_substep_count(run, meta, cache):
    window = run["fixed_window"]
    if "fixed_window_due_count" in window.get("service_ledger", {}) or not meta.get("sumocfg"):
        return None
    end = window.get("end_s", meta.get("scoring_end_s", meta.get("end_s")))
    if end is None:
        return None
    key = (meta["sumocfg"], end, run.get("step_length", meta.get("step_length", .5)))
    if key not in cache:
        cache[key] = count_deferred_substep_departures(*key)
    return cache[key]


def _fixed_window_conserved(run, exact_substep_count=None):
    fixed = run["fixed_window"].get("service_ledger", {})
    cleared = run["complete_clearance"].get("service_ledger", {})
    due = fixed.get("cohort_due_count")
    if type(due) is not int or due != cleared.get("cohort_due_count"):
        return False
    passed = fixed.get("cohort_conservation_ok")
    residual = fixed.get("cohort_conservation_residual")
    if "fixed_window_due_count" in fixed:
        eligible = fixed["fixed_window_due_count"]
        deferred = fixed.get("deferred_substep_departures", fixed.get("unloaded_substep_boundary"))
        return (passed is True and residual == 0 and _balanced(fixed, eligible)
                and deferred == due - eligible)

    # 48b9b55 measured fixed residuals against all departures before end.
    # Only a schedule-derived count can explain a nonzero historical residual.
    deferred = 0 if exact_substep_count is None else exact_substep_count
    if type(deferred) is not int or not _balanced(fixed, due - deferred):
        return False
    if passed is True:
        return residual == 0
    return (run.get("accounting_version") == ACCOUNTING_VERSION and passed is False
            and deferred > 0 and residual == deferred
            and _clearance_conserved(cleared))


def _cohort_checks(run, exact_substep_count=None):
    service = run.get("service_ledger", {})
    cleared = run["complete_clearance"].get("service_ledger", {})
    complete = _clearance_conserved(cleared) and cleared["cohort_due_count"] == service.get("cohort_due_count")
    fixed = _fixed_window_conserved(run, exact_substep_count)
    return dict(complete_clearance_cohort_conservation_ok=complete, fixed_window_cohort_conservation_ok=fixed,
                cohort_conservation_ok=complete and fixed and _clearance_conserved(service))


def _accounting_checks(run, expected, exact_substep_count=None):
    """Shared Stage 1B export and raw-input checks for both scoring windows."""
    row = _cohort_checks(run, exact_substep_count)
    row.update({key: run.get(key) for key in DIAGNOSTICS})
    row["incomplete_teleported_vehicles"] = run.get("incomplete_teleported_vehicles", 0)
    row["catchment_sha256_match"] = run.get("catchment_sha256") == expected
    for suffix in ("", "_v1", "_v2"):
        key = "within_0_2_percent" + suffix
        for w in WINDOWS:
            row[f"{w}_{key}"] = run[w]["reconciliation"].get(key) is True
        row[key] = all(row[f"{w}_{key}"] for w in WINDOWS)
    row["accounting_integrity_ok"] = (row["within_0_2_percent"] and row["within_0_2_percent_v2"]
                                      and row["catchment_sha256_match"] and row["cohort_conservation_ok"]
                                      and row["incomplete_teleported_vehicles"] == 0
                                      and all(row[key] == 0 for key in DIAGNOSTICS))
    return row


def _audit_run(run, cid, expected, exact_substep_count=None):
    service = run["service_ledger"]
    telemetry = run["advisory_telemetry"]
    red = _red_counts(telemetry)
    row = dict(corridor_id=cid, strategy=run["strategy"], seed=run["seed"],
               catchment_sha256=run["catchment_sha256"], expected_catchment_sha256=expected,
               eligible_red_steps=red["eligible_red_steps"], commanded_red_steps=red["commanded_steps"],
               empirical_advisory_rate=telemetry["empirical_advisory_rate"])
    row.update(_accounting_checks(run, expected, exact_substep_count))
    row.update({k: service[k] for k in SERVICE})
    row["residual_unfinished_veh"] = row["unfinished_running_end"] + row["uninserted_waiting_end"]
    row["persistent_collapse"] = (row["completed_demand_ratio"] < .90 or
                                  row["residual_unfinished_veh"] > .10 * row["cohort_due_count"])
    for window in WINDOWS:
        data = run[window]
        rec = data["reconciliation"]
        for zone in ZONES:
            values = data["emissions_live"][zone]
            for field in FIELDS:
                row[f"{window}_{zone}_{field}"] = values[field]
        for suffix in ("", "_v2"):
            errors = [rec.get(k + suffix, {}) for k in ("lane_grouped_edge_rel_error", "split_lane_rel_error",
                                                        "split_edge_self_rel_error")]
            errors.extend(rec.get("zone_rel_error" + suffix, {}).values())
            if suffix:
                errors.extend(rec.get("zone_self_rel_error_v2", {}).values())
            for field in FIELDS[:5]:
                key = field.rsplit("_", 1)[0] + "_rel_error" + suffix
                worst = max([rec.get(key, 0.)] + [group[field] for group in errors if field in group])
                row[f"{window}_max_{key}"] = worst
                row[f"max_{key}"] = max(row.get(f"max_{key}", 0.), worst)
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


def _residual_bounds(treatment, baseline, untreated, delta, draws):
    """Price both unfinished stocks at each matched untreated run's mean emissions."""
    arm, base = (np.array([r["residual_unfinished_veh"] for r in rows]) for rows in (treatment, baseline))
    kg_per_vehicle = np.array([r[CO2["system_complete"]] / max(1, r["cohort_arrived"]) for r in untreated])
    adjusted = delta + np.maximum(0, arm - base) * kg_per_vehicle
    symmetric = delta + (arm + base) * kg_per_vehicle

    def highs(values):
        blocks = values.reshape(draws.shape[1], -1).mean(axis=1)[draws]
        return (float(np.percentile(blocks.mean(axis=1), 97.5)),
                float(np.percentile(np.median(blocks, axis=1), 97.5)))

    adjusted_mean, adjusted_median = highs(adjusted)
    symmetric_mean, symmetric_median = highs(symmetric)
    return dict(max_residual_unfinished_veh=int(max(arm.max(), base.max())),
                mean_residual_unfinished_veh=float(np.mean([arm, base])),
                residual_adjusted_delta_upper_kg=float(adjusted.mean()),
                symmetric_delta_upper_kg=float(symmetric.mean()),
                adjusted_upper_bound_mean_ci95_high=adjusted_mean,
                adjusted_upper_bound_median_ci95_high=adjusted_median,
                upper_bound_mean_ci95_high=symmetric_mean,
                upper_bound_median_ci95_high=symmetric_median)


def _contrast(treatment, baseline, untreated, draws):
    """All three panels have the same corridor-major, seed-minor ordering."""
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
            stats["residual_demand_bounds"] = _residual_bounds(treatment, baseline, untreated, delta, draws)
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

    def preserves_dominance(comparator):
        bounds = pairs[comparator]["residual_demand_bounds"]
        return (bounds["max_residual_unfinished_veh"] == 0 or
                (bounds["upper_bound_mean_ci95_high"] < 0 and
                 (comparator == WITHHOLDING or bounds["upper_bound_median_ci95_high"] < 0)))

    base = pairs["no_eco"]
    gap = None
    if WITHHOLDING in pairs and rates[arm] is not None and rates.get(WITHHOLDING) is not None:
        gap = abs(rates[arm] - rates[WITHHOLDING])
    criteria = dict(
        beats_all_baselines_mean_and_median_ci95_lt_0=not failed_baselines,
        residual_bounds_preserve_dominance=all(preserves_dominance(b) for b in COMPARATORS if b in pairs),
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
        accounting_integrity_ok=all(integrity[a] for a in (arm, *pairs)))
    failed = [key for key, ok in criteria.items() if not ok]
    return dict(passed=not failed, criteria=criteria, failed_criteria=failed,
                failed_baselines=failed_baselines, advisory_rate_absolute_gap=gap)


def _pairwise_rows(pairs):
    for arm, comparisons in pairs.items():
        for comparator, stats in comparisons.items():
            row = dict(strategy=arm, comparator=comparator)
            row.update({k: v for k, v in stats.items() if k not in CO2 and k != "residual_demand_bounds"})
            row.update(stats.get("residual_demand_bounds", {}))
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
        writer = csv.DictWriter(f, fieldnames=rows[0].keys() if rows else ("strategy", "comparator"))
        writer.writeheader()
        writer.writerows(rows)


def _prior_rejections(path, catchments, missing):
    """Only a complete Phase 1 panel on the same frozen corridors can eliminate candidates."""
    if not path or not missing:
        return []
    try:
        prior = _read(path)
    except (FileNotFoundError, ValueError):
        return []
    seeds = set(prior.get("seeds", []))
    integrity = prior.get("accounting_integrity_by_arm", {})
    if (prior.get("gate_verdict") not in ("FORK1_PASS", "FORK2_ELIGIBLE")
            or prior.get("catchment_sha256_by_corridor") != catchments
            or set(prior.get("arms", [])) != set(V8_STRATEGIES)
            or len(seeds) < 5 or prior.get("n_runs") != len(catchments) * len(seeds) * len(V8_STRATEGIES)
            or prior.get("missing_runs") or prior.get("missing_comparators") or prior.get("missing_candidates")
            or prior.get("accounting_failures") or not all(integrity.get(a) is True for a in V8_STRATEGIES)):
        return []
    candidates = prior.get("candidates", {})
    return [a for a in missing if candidates.get(a, {}).get("passed") is False
            and candidates[a].get("criteria", {}).get("accounting_integrity_ok") is True
            and candidates[a].get("failed_criteria")]


def evaluate(args, corridors):
    if args.n_bootstrap < 1:
        raise ValueError("n-bootstrap must be positive")
    arms = list(dict.fromkeys(["no_eco", *args.arms]))
    frozen = _read(args.frozen_catchments or args.out_root / FROZEN)
    if not corridors.keys() <= frozen.keys():
        raise ValueError("Stage 1B evaluation includes a corridor outside the frozen registry")
    catchments = {cid: frozen[cid]["catchment_sha256"] for cid in corridors}
    substeps = {}
    panel, missing_runs = {}, []
    for arm in arms:
        panel[arm] = []
        for cid in corridors:
            for seed in args.seeds:
                try:
                    run = _read_run(args.out_root, cid, arm, seed)
                except FileNotFoundError:
                    missing_runs.append(dict(corridor_id=cid, strategy=arm, seed=seed))
                    continue
                deferred = _legacy_substep_count(run, corridors[cid], substeps)
                panel[arm].append(_audit_run(run, cid, catchments[cid], deferred))
    rows = [r for data in panel.values() for r in data]
    integrity = {a: all(r["accounting_integrity_ok"] for r in data) for a, data in panel.items()}
    rates = {a: _pooled_rate(data) for a, data in panel.items()}
    rng = np.random.default_rng(args.bootstrap_seed)
    draws = rng.integers(len(corridors), size=(args.n_bootstrap, len(corridors)))
    pairs, candidates = {}, {}
    incomplete = {r["strategy"] for r in missing_runs}
    for arm in arms[1:]:
        if arm in incomplete or "no_eco" in incomplete:
            continue
        comparators = COMPARATORS if arm in CANDIDATES else ("no_eco",)
        pairs[arm] = {b: _contrast(panel[arm], panel[b], panel["no_eco"], draws)
                      for b in comparators if b in panel and b not in incomplete}
        if arm in CANDIDATES:
            candidates[arm] = _gate(arm, pairs[arm], integrity, rates)

    def ranked_by(metric):
        def rank(arm):
            effect = pairs[arm]["no_eco"][metric]
            return effect["equal_corridor_mean"], effect["equal_corridor_median"], arm
        return sorted(pairs, key=rank)

    ranking = ranked_by("catchment_complete")
    missing = [a for a in COMPARATORS if a not in panel]
    missing_candidates = [a for a in CANDIDATES if a not in panel]
    prior_rejected = []
    winner = None
    if not all(integrity.values()):
        verdict = "INTEGRITY_HOLD"
    elif missing_runs or missing or len(corridors) != 13 or len(args.seeds) < 5 or not candidates:
        verdict = "INCOMPLETE_EVIDENCE"
    else:
        winner = next((a for a in ranking if a in candidates and candidates[a]["passed"]), None)
        if winner:
            verdict = "FORK1_PASS"
        else:
            prior_rejected = _prior_rejections(getattr(args, "prior_phase1_summary", None), catchments, missing_candidates)
            verdict = "FORK2_ELIGIBLE" if prior_rejected == missing_candidates else "INCOMPLETE_EVIDENCE"
    summary = dict(
        gate_verdict=verdict, locked_winner=winner, candidates=candidates,
        corridors=list(corridors), seeds=args.seeds, arms=arms, n_runs=len(rows),
        catchment_sha256_by_corridor=catchments, missing_runs=missing_runs, missing_comparators=missing,
        missing_candidates=missing_candidates, prior_phase1_rejected_candidates=prior_rejected,
        n_bootstrap=args.n_bootstrap, bootstrap_seed=args.bootstrap_seed,
        bootstrap="Paired corridor resampling with replacement, all seeds retained, percentile 95% intervals",
        ranking=ranking, ranking_system=ranked_by("system_complete"),
        ranking_rule="Ascending complete catchment or system CO2 delta vs no_eco by corridor mean, median, arm",
        co2_delta_kg=CO2, pairwise=pairs,
        persistent_collapse_rule="CDR < 0.90 or unfinished running plus uninserted waiting > 10% of cohort due",
        pooled_empirical_advisory_rate=rates, advisory_rate_absolute_gap_lt=RATE_TOLERANCE,
        accounting_v1_pass_count=sum(r["within_0_2_percent_v1"] for r in rows),
        accounting_v2_pass_count=sum(r["within_0_2_percent_v2"] for r in rows),
        accounting_integrity_by_arm=integrity,
        accounting_failures=[{k: r[k] for k in ("corridor_id", "strategy", "seed", "catchment_sha256_match",
                                                "cohort_conservation_ok", *DIAGNOSTICS, "incomplete_teleported_vehicles",
                                                "within_0_2_percent_v2",
                                                "fixed_window_within_0_2_percent", "complete_clearance_within_0_2_percent")}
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
    evaluation.add_argument("--prior-phase1-summary", type=Path)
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
