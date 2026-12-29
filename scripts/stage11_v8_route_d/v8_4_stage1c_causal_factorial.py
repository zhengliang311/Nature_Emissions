#!/usr/bin/env python3
"""Build and evaluate Stage 1C. Use a single --out-root for the factorial commands.

Run select-stage1c-sites with the Stage 1B summary and Berlin corridor metadata.
Stage 1B keeps individual observations in runs/ beside the summary (override with
--stage1b-root), or supply its --out-runs-csv as --stage1b-runs-csv.
Build wave 1A, execute it with v8_3 run-shard, localize focal cycles, then build
and execute wave 1B before evaluation. Use --no-include-idm on both the second
builder and evaluator for descriptive results only. The independent
build-stage1c-grg-patient-zero command writes a separate forensic manifest.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.stage11_v8_route_d.v8_1_controllers_and_qualification import ORIGINALS
from scripts.stage11_v8_route_d.v8_2_catchment_observer_and_runner import build_frozen_catchment
from scripts.stage11_v8_route_d.v8_3_batch_worker_and_tournament import (
    CO2, _accounting_checks, _csv, _legacy_substep_count, _read, _read_run, _write,
)

SELECTION = "STAGE1C_SELECTION.json"
FROZEN = "STAGE1C_FROZEN_CATCHMENTS.json"
CYCLES = "STAGE1C_FOCAL_CYCLES.json"
IDM_SEEDS = (1001, 1002, 1003)
GRG_ARMS = ("grg_v8", "grg_h_v8")
TARGETS = ("inject_single_cycle", "remove_single_cycle", "restore_detector_call", "restore_discharge_slot")
CELLS = {
    1: "cell01_no_eco_native_finite", 2: "cell02_no_eco_native_reservoir",
    3: "cell03_no_eco_replay_finite", 4: "cell04_no_eco_replay_reservoir",
    5: "cell05_adv_native_finite", 6: "cell06_adv_native_reservoir",
    7: "cell07_adv_replay_finite", 8: "cell08_adv_replay_reservoir",
    **{i: f"cell{i:02}_{kind}" for i, kind in enumerate(TARGETS, 9)},
    11: "cell11_phase_extension_rescue",
    13: "cell13_sham_neutral_window",
}
MECHANISMS = {"signal_gap_out": 11, "discharge_slot": 12, "single_cycle_removal": 10}
DELETIONS = (2, 4, 6, 8)
PATIENT_ZERO = (
    ("berlin_sat_c02", "grg_v8", 1005), ("berlin_sat_c02", "pure_red_v8", 1002),
    *(("berlin_sat_c04", "grg_v8", s) for s in (1003, 1005, 1001, 1004)),
    *(("berlin_sat_c06", "grg_v8", s) for s in (1001, 1003)),
    ("berlin_mitte_c01", "pure_red_v8", 1003), ("berlin_mitte_c01", "grg_v8", 1005),
)
METRICS = ("catchment_complete_co2_kg", "total_travel_time_s", "queue_veh_s")


def _original(arm):
    return "glosa_std_v8" if arm == "glosa_v8" else arm


def _co2(run):
    return run["complete_clearance"]["emissions_live"]["catchment_total"]["co2_kg"]


def _reconciled(run, *, stage1b=False, expected=None, exact_substep_count=None):
    if expected is None:
        expected = run.get("catchment_sha256")
    checks = _accounting_checks(run, expected, exact_substep_count if stage1b else None)
    return checks["accounting_integrity_ok"]


def _stage1b_panel(source, cids, arms, seeds, expected_masks=None):
    """Reconstruct paired observations, which v8_3 omits from its aggregate summary."""
    keys = {(cid, a, seed) for cid in cids for a in ("no_eco", *arms) for seed in seeds}
    values, masks = {}, {}
    expected_masks = expected_masks or {}

    def add(key, value, mask, valid):
        if (key in values or not valid or not math.isfinite(value) or masks.setdefault(key[0], mask) != mask
                or expected_masks.get(key[0], mask) != mask):
            raise ValueError(f"Duplicate, unreconciled or mismatched Stage 1B observation: {key}")
        values[key] = value

    if source["runs_csv"]:
        with open(source["runs_csv"], encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                key = row["corridor_id"], _original(row["strategy"]), int(row["seed"])
                if key in keys:
                    add(key, float(row[CO2["catchment_complete"]]), row["catchment_sha256"],
                        row["accounting_integrity_ok"] == "True")
    else:
        root = Path(source["root"])
        if not (root / "runs").is_dir():
            raise ValueError("Stage 1B summary lacks individual runs. Supply --stage1b-root or --stage1b-runs-csv")
        substeps = {}
        for key in sorted(keys):
            run = _read_run(root, *key)
            meta = cids[key[0]] if isinstance(cids, dict) else {}
            deferred = _legacy_substep_count(run, meta, substeps)
            add(key, _co2(run), run["catchment_sha256"],
                _reconciled(run, stage1b=True, expected=expected_masks.get(key[0]), exact_substep_count=deferred))
    if missing := keys - values.keys():
        raise ValueError(f"Missing Stage 1B observation: {min(missing)}")
    return values, masks


def select_sites(args):
    summary = _read(args.stage1b_summary)
    meta = _read(args.corridors_meta)
    seeds = summary["seeds"]
    if (len(meta) != 13 or set(summary["corridors"]) != meta.keys() or not seeds or len(set(seeds)) != len(seeds)
            or any(m.get("city", "berlin").lower() != "berlin" for m in meta.values())):
        raise ValueError("Expected the same 13 Berlin development corridors and unique Stage 1B seeds")
    scores = {_original(arm): comparisons["no_eco"]["catchment_complete"]["equal_corridor_mean"]
              for arm, comparisons in summary["pairwise"].items() if _original(arm) in ORIGINALS}
    if not args.focal_arm and scores.keys() != ORIGINALS.keys():
        raise ValueError("Automatic selection requires all four Stage 1B originals")
    arm = _original(args.focal_arm) if args.focal_arm else min(scores, key=lambda a: (-scores[a], a))
    source = dict(root=str((args.stage1b_root or args.stage1b_summary.parent).resolve()),
                  runs_csv=str(args.stage1b_runs_csv.resolve()) if args.stage1b_runs_csv else None)
    adverse, stable = args.adverse_sites, args.stable_sites
    means, masks = {}, {}
    if not (adverse and stable):
        values, masks = _stage1b_panel(source, meta, (arm,), seeds, summary.get("catchment_sha256_by_corridor"))
        means = {c: fmean(values[c, arm, s] - values[c, "no_eco", s] for s in seeds) for c in meta}
        if not adverse:
            adverse = sorted((c for c in means if c not in (stable or []) and means[c] > 0),
                             key=lambda c: (-means[c], c))[:3]
        if not stable:
            stable = sorted((c for c in means if c not in adverse), key=lambda c: (means[c], c))[:3]
    selected = adverse + stable
    if len(set(selected)) != 6 or not set(selected) <= meta.keys():
        raise ValueError("Need three positive adverse sites and three disjoint stable sites, or explicit overrides")
    deep = adverse[:2]
    lock = dict(focal_arm=arm, adverse_sites=adverse, stable_sites=stable, focal_deep_sites=deep,
                seeds_by_site={c: list(range(1001, 1011 if c in deep else 1006)) for c in selected},
                corridors={c: meta[c] for c in selected}, stage1b=source, stage1b_seeds=seeds,
                arm_means_kg=scores, paired_means_kg=means, stage1b_masks=masks)
    path = args.out_root / SELECTION
    if path.exists() and _read(path) != lock:
        raise ValueError(f"Different Stage 1C selection already locked in {path}")
    _write(path, lock)


def _pairs(lock):
    for cid, seeds in lock["seeds_by_site"].items():
        for seed in seeds:
            yield cid, seed


def _trace(root, cid, seed, role):
    name = f"{cid}_seed{seed}_tls.json.gz" if role == "tls" else f"{cid}_{role}_seed{seed}.events.json.gz"
    return root / "traces" / name


def _run_file(root, cid, seed, label):
    return root / "runs" / cid / f"{label}_seed{seed}.json"


def _job(root, cid, seed, label, cfg, arm, **options):
    return dict(job_id=f"{cid}_{label}_seed{seed}", corridor_id=cid,
                cfg=dict(cfg, strategy=arm, seed=seed, out_json=str(_run_file(root, cid, seed, label)), **options))


def _manifest(path, jobs):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for job in jobs:
            print(json.dumps(job, allow_nan=False), file=f)
    print(f"{path} jobs={len(jobs)}")


def _freeze_sites(args, corridors, masks):
    frozen = {}
    for cid, meta in corridors.items():
        net = build_frozen_catchment(meta["net_xml"], meta["controlled_edges"])
        sha = net["catchment_sha256"]
        if masks.get(cid, sha) != sha:
            raise ValueError(f"Stage 1B catchment mismatch: {cid}")
        cfg = dict(sumocfg=meta["sumocfg"], net_xml=meta["net_xml"], controlled_edges=meta["controlled_edges"],
                   step_length=meta.get("step_length", .5), rerouting=meta.get("rerouting", False),
                   fleet_profile=args.fleet_profile, time_to_teleport=args.time_to_teleport, warmup_s=args.warmup_s,
                   scoring_start_s=args.scoring_start_s, scoring_end_s=args.scoring_end_s,
                   clearance_end_s=args.clearance_end_s, expected_catchment_sha256=sha)
        if args.sumo_bin:
            cfg["sumo_bin"] = args.sumo_bin
        movements = {m["movement_id"] for links in net["tls_link_movements"].values() for m in links
                     if m["from_lane"] in net["core_lanes"]}
        frozen[cid] = dict(cfg=cfg, tls=sorted(net["controlled_tls_ids"]), movements=sorted(movements))
    return frozen


def build_patient_zero(args):
    cases = [(c, a, int(s)) for c, a, s in args.case] if args.case else PATIENT_ZERO
    meta = _read(args.corridors_meta)
    frozen = _freeze_sites(args, {c: meta[c] for c, _, _ in cases}, {})
    root = args.out_root / "grg_patient_zero"
    traces = root / "traces"
    traces.mkdir(parents=True, exist_ok=True)
    jobs = {}
    for cid, arm, seed in cases:
        if arm not in (*GRG_ARMS, "pure_red_v8"):
            raise ValueError(f"Expected GRG or plain red, got {arm}")
        for strategy in ("no_eco", arm):
            label = f"patient_zero_{strategy}"
            key = cid, strategy, seed
            if key in jobs:
                continue
            job = _job(root, cid, seed, label, frozen[cid]["cfg"], strategy,
                       export_event_trace=True, export_advisory_trace=True)
            name = job["job_id"]
            if strategy == "no_eco":
                job["cfg"]["record_tls_trace"] = str(traces / f"{name}.tls.json.gz")
            else:
                # The worker reserves record_tls_trace for untreated replay sources.
                # Record the treated states at every SUMO step through its native writer.
                extra = ET.Element("additional")
                for tid in frozen[cid]["tls"]:
                    ET.SubElement(extra, "timedEvent", type="SaveTLSStates", source=tid,
                                  dest=f"{name}.{tid}.tls.xml.gz", saveDetectors="true")
                path = traces / f"{name}.add.xml"
                ET.ElementTree(extra).write(path, encoding="utf-8")
                job["cfg"]["extra_additional_files"] = [str(path.resolve())]
            jobs[key] = job
    _manifest(args.manifest_out or args.out_root / "STAGE1C_GRG_PATIENT_ZERO.jsonl", list(jobs.values()))


def _trajectory_config(root, cid, seed, cell, cfg):
    """Capture vehicle trajectories independently of the runner's crossing events."""
    source = Path(cfg["sumocfg"]).resolve()
    config = ET.parse(source)
    for key in ("net-file", "route-files", "additional-files"):
        node = config.find(".//" + key)
        if node is not None:
            node.set("value", ",".join(str(source.parent / p.strip()) for p in node.get("value").split(",")))
    output = config.find("output")
    if output is None:
        output = ET.SubElement(config.getroot(), "output")
    path = _run_file(root, cid, seed, CELLS[cell]).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    for key, value in (("fcd-output", str(path.with_suffix(".fcd.xml.gz"))),
                       ("fcd-output.attributes", "id,lane,pos,speed")):
        node = output.find(key)
        if node is None:
            node = ET.SubElement(output, key)
        node.set("value", value)
    target = path.with_suffix(".sumocfg")
    config.write(target, encoding="utf-8")
    return str(target)


def build_wave1a(args):
    root = args.out_root
    lock = _read(root / SELECTION)
    frozen = _freeze_sites(args, lock["corridors"], lock["stage1b_masks"])
    _write(root / FROZEN, frozen)
    jobs = []
    for cid, seed in _pairs(lock):
        cfg = frozen[cid]["cfg"]
        jobs.append(_job(root, cid, seed, CELLS[1], cfg, "no_eco",
                         record_tls_trace=str(_trace(root, cid, seed, "tls")),
                         export_event_trace=str(_trace(root, cid, seed, "no_eco"))))
        jobs.append(_job(root, cid, seed, CELLS[5], cfg, lock["focal_arm"],
                         sumocfg=_trajectory_config(root, cid, seed, 5, cfg),
                         export_event_trace=str(_trace(root, cid, seed, "adv"))))
    _manifest(args.manifest_out or root / "STAGE1C_WAVE1A.jsonl", jobs)


def _cell_run(root, cid, seed, cell, arm, cfg, spec=None):
    label = CELLS[cell] if isinstance(cell, int) else cell
    path = _run_file(root, cid, seed, label)
    run = _read(path)
    mode = "replay" if cell in (3, 4, 7, 8) else "native"
    storage = "virtual_downstream_reservoir" if cell in DELETIONS else "finite_storage"
    if ((run["strategy"], run["seed"]) != (arm, seed) or not _reconciled(run)
            or run["catchment_sha256"] != cfg["expected_catchment_sha256"]
            or run["signal_mode"] != mode or run["counterfactual_mode"] != storage
            or run["single_cycle_intervention"] != (spec or {})
            or (run["fixed_window"]["start_s"], run["fixed_window"]["end_s"])
            != (cfg["scoring_start_s"], cfg["scoring_end_s"])):
        raise ValueError(f"Misidentified or unreconciled Stage 1C run: {path}")
    return run


def _phase_events(base, treat, tls, start, end):
    def phases(trace):
        return sorted((p for p in trace["phases"] if p["tl_id"] in tls and p["tls_type"] == "actuated"
                       and start <= p["start_s"] < end),
                      key=lambda p: (p["start_s"], p["tl_id"], p["phase_index"]))

    reference = defaultdict(list)
    for p in phases(base):
        reference[p["tl_id"], p["phase_index"]].append(p)
    fallback, events = None, []
    for p in phases(treat):
        key = p["tl_id"], p["phase_index"]
        t0 = p["start_s"]
        target = dict(tl_id=key[0], phase_index=key[1], t0=t0)
        if fallback is None:
            fallback = dict(target, t1=t0 + p["duration_s"])
        other = min(reference[key], key=lambda r: abs(r["start_s"] - t0), default=None)
        if other is None or abs(other["start_s"] - t0) > 5:
            continue
        lost = other["duration_s"] - p["duration_s"]
        confirmed = p["termination"] == "GAP_OUT_CONFIRMED"
        when = t0 + p["duration_s"]
        # A detector label alone cannot identify lost green if the phase was as long or longer.
        if when < end and lost > 0 and confirmed:
            events.append(dict(target, t1=t0 + other["duration_s"], gap_out_t=when,
                               termination=p["termination"], seconds_lost=lost))
    return min(events, key=lambda e: e["gap_out_t"], default=None), fallback


def _slot_event(base, treat, movements, start, end, queue):
    """Locate a two-slot loss whose deficit survives through queue onset."""
    counts, cycles = defaultdict(Counter), defaultdict(Counter)
    busy = Counter({m: 0 for m in movements})
    for trace, sign in ((base, 1), (treat, -1)):
        for row in trace["crossings"]:
            t, movement = row["t_s"], row["movement_id"]
            if start <= t < end and movement in busy:
                t0 = start + 90 * ((t - start) // 90)
                counts[movement][t] += sign
                cycles[movement][t0] += sign
                if sign == 1:
                    busy[movement] += 1
    busiest = min(busy, key=lambda m: (-busy[m], m))
    events = []
    for movement, changes in counts.items():
        # Net simultaneous crossings first. Track the same movement beyond the
        # target cycle when the queue diverges in a later cycle.
        timeline = sorted(changes.items())
        for t0, deficit in cycles[movement].items():
            t1 = t0 + 90.
            if deficit < 2 or t1 > end:
                continue
            cumulative, in_cycle, loss = 0, 0, None
            for t, change in timeline:
                if t >= t1 and (queue is None or t > queue):
                    break
                cumulative += change
                if t < t0:
                    continue
                in_cycle += change
                # Local losses that merely erase an earlier treatment lead
                # do not produce a positive cumulative discharge deficit.
                if queue is not None and t <= queue and min(cumulative, in_cycle) <= 0:
                    loss = None
                if t < t1 and loss is None and in_cycle >= 2 and cumulative > 0:
                    loss = t
            if loss is not None:
                events.append(dict(t0=t0, t1=t1, movement_id=movement, slot_loss_t=loss,
                                   lost_slots=deficit, restore_by_t=min(t1, queue) if queue is not None else t1))
    return min(events, key=lambda e: (e["slot_loss_t"], e["movement_id"]), default=None), busiest


def _queue_onset(base, treat, start, end):
    def bins(rows):
        return {r["begin_s"]: r["N_halting"] for r in rows
                if start <= r["begin_s"] and r["t_s"] <= end and r["t_s"] - r["begin_s"] == 30}

    baseline, advised = bins(base), bins(treat)
    high = {t for t in baseline.keys() & advised.keys() if advised[t] - baseline[t] >= 5}
    return min((t for t in high if t + 30 in high), default=None)


def localize_pair(base, treat, base_mfd, treat_mfd, site):
    start, end = (site["cfg"][k] for k in ("scoring_start_s", "scoring_end_s"))
    gap, first = _phase_events(base, treat, site["tls"], start, end)
    queue = _queue_onset(base_mfd, treat_mfd, start, end)
    slot, busiest = _slot_event(base, treat, site["movements"], start, end, queue)
    focal = min((e for e in (gap, slot) if e), key=lambda e: e["t0"], default=None)
    if focal:
        window = dict(t0=focal["t0"], t1=focal["t1"])
    else:
        t = queue if queue is not None else start + 900.
        window = dict(t0=t, t1=t + 90., fallback_window=queue is None)
    # A static site may support a slot test despite having no actuated phases.
    call = gap or first or dict(tl_id=site["tls"][0], phase_index=-1, **window)
    specs = {kind: dict(type=kind, **window) for kind in TARGETS[:2]}
    specs[TARGETS[2]] = dict(type=TARGETS[2], tl_id=call["tl_id"], phase_index=call["phase_index"],
                             t0=call["t0"], t1=call["t1"],
                             had_native_gap_out=bool(gap and gap["termination"] == "GAP_OUT_CONFIRMED"))
    specs[TARGETS[3]] = dict(type=TARGETS[3], movement_id=slot["movement_id"] if slot else busiest,
                             t0=slot["t0"] if slot else window["t0"], t1=slot["t1"] if slot else window["t1"],
                             had_slot_loss=slot is not None)
    valid_queue = queue is not None and math.isfinite(queue)
    return dict(gap_out_event=gap, slot_loss_event=slot, queue_divergence_t=queue,
                precedence_signal_before_queue=gap is not None and valid_queue and gap["gap_out_t"] < queue,
                precedence_slot_before_queue=slot is not None and valid_queue and slot["slot_loss_t"] < queue,
                fallback_window=window.get("fallback_window", False), interventions=specs)


def _intervention_file(root, cid, seed, kind):
    return root / "interventions" / f"{cid}_seed{seed}_{kind}.json"


def _events(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def localize(root, lock, frozen):
    cycles = defaultdict(dict)
    for cid, seed in _pairs(lock):
        site = frozen[cid]
        events, mfd, outcomes = [], [], []
        for cell, role, arm in ((1, "no_eco", "no_eco"), (5, "adv", lock["focal_arm"])):
            run = _cell_run(root, cid, seed, cell, arm, site["cfg"])
            mfd.append(run["fixed_window"]["mfd_30s_series"])
            events.append(_events(_trace(root, cid, seed, role)))
            outcomes.append(_outcomes(run))
        record = localize_pair(*events, *mfd, site)
        record["queue_check"] = _queue_check(*outcomes)
        cycles[cid][str(seed)] = record
        for kind, spec in record["interventions"].items():
            _write(_intervention_file(root, cid, seed, kind), spec)
    _write(root / CYCLES, cycles)


def build_idm_config(cfg, directory):
    """Change passenger types in their defining files, avoiding duplicate SUMO type IDs."""
    directory.mkdir(parents=True, exist_ok=True)
    source = Path(cfg["sumocfg"]).resolve()
    config = ET.parse(source)
    inputs = config.find("input")
    inputs.find("net-file").set("value", str(Path(cfg["net_xml"]).resolve()))
    passenger, uses_default, defines_default = False, False, False
    for name in ("route-files", "additional-files"):
        entry = inputs.find(name)
        if entry is None:
            continue
        paths = []
        for i, filename in enumerate(entry.get("value").split(",")):
            path = (source.parent / filename.strip()).resolve()
            if not path.name.endswith((".poly.xml", ".poly.xml.gz")):
                with (gzip.open if path.suffix == ".gz" else open)(path, "rb") as f:
                    tree = ET.parse(f)
                changed = False
                for typ in tree.iter("vType"):
                    defines_default |= typ.get("id") == "DEFAULT_VEHTYPE"
                    if typ.get("vClass", "passenger") == "passenger":
                        typ.set("carFollowModel", "IDM")
                        passenger = changed = True
                uses_default |= any(e.tag in ("vehicle", "trip", "flow")
                                    and e.get("type", "DEFAULT_VEHTYPE") == "DEFAULT_VEHTYPE" for e in tree.getroot())
                if changed:
                    path = directory / f"{name}_{i}.xml"
                    tree.write(path, encoding="utf-8")
            paths.append(str(path.resolve()))
        entry.set("value", ",".join(paths))
    if uses_default and not defines_default:
        default = directory / "default.add.xml"
        default.write_text('<additional><vType id="DEFAULT_VEHTYPE" carFollowModel="IDM"/></additional>',
                           encoding="utf-8")
        entry = inputs.find("additional-files")
        if entry is None:
            entry = ET.SubElement(inputs, "additional-files")
        entry.set("value", ",".join(filter(None, (entry.get("value"), str(default.resolve())))))
    elif not passenger:
        raise ValueError(f"No passenger types for IDM in {source}")
    target = directory / "idm.sumocfg"
    config.write(target, encoding="utf-8")
    return str(target.resolve())


def _sham(cfg):
    # Exercise the windowed intervention with exactly the original advisory interval.
    return dict(type="inject_single_cycle", t0=cfg["scoring_start_s"], t1=cfg["scoring_end_s"], sham=True)


def build_wave1b(args, lock, frozen, cycles):
    root, arm = args.out_root, lock["focal_arm"]
    jobs = []
    for cid, seed in _pairs(lock):
        cfg = frozen[cid]["cfg"]
        record = cycles[cid][str(seed)]
        trace = _trace(root, cid, seed, "tls")
        if not trace.is_file():
            raise FileNotFoundError(trace)
        for cell, label in CELLS.items():
            if cell in (1, 5):
                continue
            options = {}
            if cell in DELETIONS:
                options["virtual_downstream_reservoir"] = True
            if cell in (3, 4, 7, 8):
                options["replay_tls_trace"] = str(trace)
            if cell == 13:
                options["single_cycle_intervention"] = _sham(cfg)
            elif cell >= 9:
                kind = TARGETS[cell - 9]
                path = _intervention_file(root, cid, seed, kind)
                if _read(path) != record["interventions"][kind]:
                    raise ValueError(f"Intervention differs from localization: {path}")
                options["single_cycle_intervention"] = str(path)
            if cell >= 10:
                options.update(export_event_trace=True, sumocfg=_trajectory_config(root, cid, seed, cell, cfg))
            jobs.append(_job(root, cid, seed, label, cfg, "no_eco" if cell < 5 else arm, **options))
    if args.include_idm:
        for cid in lock["corridors"]:
            cfg = frozen[cid]["cfg"].copy()
            cfg["sumocfg"] = build_idm_config(cfg, root / "idm_configs" / cid)
            for strategy in ("no_eco", arm, *GRG_ARMS):
                for seed in IDM_SEEDS:
                    options = dict(export_event_trace=True) if strategy not in GRG_ARMS else {}
                    jobs.append(_job(root, cid, seed, "idm_" + strategy, cfg, strategy, **options))
    _manifest(args.manifest_out or root / "STAGE1C_WAVE1B.jsonl", jobs)


def _outcomes(run):
    bins = run["complete_clearance"]["mfd_30s_series"]
    if not bins:
        raise ValueError("Missing complete-clearance MFD observations")
    queue = math.fsum(r["N_halting"] * (r["t_s"] - r["begin_s"]) for r in bins)
    # The system stock is cumulative inflow minus exits, including pending
    # insertions. N_running and W_uninserted are both bin means.
    stock = math.fsum((r["N_running"] + r["W_uninserted"]) * (r["t_s"] - r["begin_s"]) for r in bins)
    return dict(catchment_complete_co2_kg=_co2(run), total_travel_time_s=run["service_ledger"]["total_travel_time_s"],
                queue_veh_s=queue, cumulative_flow_veh_s=stock,
                reservoir_removals=run["advisory_telemetry"]["reservoir_removals"])


def _queue_check(base, treat):
    keys = ("queue_veh_s", "cumulative_flow_veh_s", "total_travel_time_s")
    excess = {k: treat[k] - base[k] for k in keys}
    return dict(excess=excess, positive_and_concordant=all(math.isfinite(v) and v > 0 for v in excess.values()))


COMPONENTS = ("direct_smoothing_only", "signal_feedback_marginal", "storage_spillback_marginal",
              "signal_x_storage_interaction")
FRACTIONS = ("single_cycle_injection_fraction", "remove_cycle_rescue_fraction",
             "phase_extension_rescue_fraction", "restore_slot_rescue_fraction")


def _check_identity(row):
    error = math.fsum(row[k] for k in COMPONENTS) - row["total_adverse_effect"]
    if not abs(error) <= 1e-9:
        raise ArithmeticError(f"Factorial identity residual {error}")
    return error


def _effects(y):
    total, native, finite, direct = (y[i + 4] - y[i] for i in range(1, 5))
    effects = dict(total_adverse_effect=total, direct_smoothing_only=direct,
                   signal_feedback_marginal=native - direct, storage_spillback_marginal=finite - direct,
                   signal_x_storage_interaction=math.fsum((total, -native, -finite, direct)),
                   injection=y[9] - y[1], remove=y[5] - y[10], call=y[5] - y[11], slot=y[5] - y[12])
    _check_identity(effects)
    return effects


def _mean_rows(rows):
    return {k: fmean(row[k] for row in rows) for k in rows[0]}


def _report(effects):
    result = {k: effects[k] for k in ("total_adverse_effect", *COMPONENTS)}
    result["identity_residual"] = _check_identity(effects)
    total = effects["total_adverse_effect"]
    for fraction, key in zip(FRACTIONS, ("injection", "remove", "call", "slot")):
        result[fraction] = effects[key] / total if total else None
    return result


def _robustness(deltas):
    result = {}
    for arm, models in deltas.items():
        krauss, idm = models["krauss"], models["idm"]
        result[arm] = dict(krauss_delta_kg=krauss, idm_delta_kg=idm, idm_minus_krauss_kg=idm - krauss,
                           same_sign=(krauss > 0) - (krauss < 0) == (idm > 0) - (idm < 0))
    return result


def _prefix(trace, t0):
    # Clip a phase spanning t0. Its duration and crossing totals include future information.
    phases = []
    for p in trace["phases"] + trace.get("right_censored_phases", []):
        start = p["start_s"]
        if start < t0:
            end = start + p["duration_s"] if "duration_s" in p else p["observed_until_s"]
            phases.append((p["tl_id"], start, min(t0, end), p["phase_index"], p.get("program"), p.get("state")))
    return sorted(phases), [c for c in trace["crossings"] if c["t_s"] < t0]


def _frames(stream):
    for _, step in ET.iterparse(stream):
        if step.tag == "timestep":
            yield float(step.get("time")), {v.attrib["id"]: v.attrib for v in step}
            step.clear()


def _matched_trajectories(path, other, cfg, t0):
    begin, dt = cfg["scoring_start_s"] - cfg["warmup_s"], cfg["step_length"]
    if not path.is_file() or not other.is_file():
        return False
    with gzip.open(path) as a, gzip.open(other) as b:
        left, right = _frames(a), _frames(b)
        for k in range(round((t0 - begin) / dt)):
            frame = next(left, None)
            if frame is None or frame[0] != begin + k * dt or frame != next(right, None):
                return False
    return True


def _targets(event):
    """Map each candidate to the physical event to replicate under IDM."""
    result = {}
    if event["precedence_signal_before_queue"]:
        gap = event["gap_out_event"]
        result["signal_gap_out"] = (gap, (gap["tl_id"], gap["phase_index"]))
    if event["precedence_slot_before_queue"]:
        slot = event["slot_loss_event"]
        result["discharge_slot"] = (slot, (slot["movement_id"],))
    # Removing advice must restore the event used to select that window.
    window = event["interventions"]["remove_single_cycle"]
    for target, key in list(result.values()):
        if (target["t0"], target["t1"]) == (window["t0"], window["t1"]):
            result["single_cycle_removal"] = (target, key)
            break
    return result


def _restored(target, treat, rescue, cell, stats):
    t0, t1 = target["t0"], target["t1"]
    if "gap_out_t" in target:
        if cell == 11 and stats["restored_phase_extensions"] <= 0:
            return False
        before = target["gap_out_t"] - t0
        return any(p["tl_id"] == target["tl_id"] and p["phase_index"] == target["phase_index"]
                   and p["start_s"] == t0 and p["duration_s"] > before
                   and abs(t1 - t0 - p["duration_s"]) < target["seconds_lost"]
                   for p in rescue["phases"])
    if cell == 12 and stats["restored_slot_steps"] <= 0:
        return False

    def count(events, until):
        return sum(t0 <= r["t_s"] <= until and r["movement_id"] == target["movement_id"]
                   for r in events["crossings"])
    # A late crossing cannot explain prevention of an earlier divergence.
    # Retain the whole-window gain as well, excluding a mere timing shift.
    return all(count(rescue, t) > count(treat, t) for t in (target["restore_by_t"], t1))


def _eligible_pairs(root, cid, seed, cfg, event, treat, cells, stats):
    targets = _targets(event)
    if not targets or not _queue_check(cells[1], cells[5])["positive_and_concordant"]:
        return {}
    original = _run_file(root, cid, seed, CELLS[5]).with_suffix(".fcd.xml.gz")

    def matched(cell, t0):
        path = _run_file(root, cid, seed, CELLS[cell])
        trace = _events(path.with_suffix(".events.json.gz"))
        if (_prefix(treat, t0) == _prefix(trace, t0)
                and _matched_trajectories(original, path.with_suffix(".fcd.xml.gz"), cfg, t0)):
            return trace

    q = cells[5]["queue_veh_s"]
    sham = matched(13, max(target["t0"] for target, _ in targets.values()))
    eligible = {}
    for mechanism, (target, key) in targets.items():
        cell = MECHANISMS[mechanism]
        trace = matched(cell, target["t0"])
        if trace and _restored(target, treat, trace, cell, stats[cell]):
            eligible[mechanism] = dict(corridor_id=cid, seed=seed, target=key,
                                       event_t=target.get("gap_out_t", target.get("slot_loss_t")),
                                       queue_divergence_t=event["queue_divergence_t"],
                                       saved=q - cells[cell]["queue_veh_s"], excess=q - cells[1]["queue_veh_s"],
                                       sham=q - cells[13]["queue_veh_s"], sham_matched=sham is not None)
    return eligible


def _site_data(root, lock, cid, site, cycles, grg):
    cfg = site["cfg"]
    arm = lock["focal_arm"]
    by_seed, counts = {}, Counter()
    targeted = {key: [] for key in MECHANISMS}
    for seed in lock["seeds_by_site"][cid]:
        cells, stats, mfd = {}, {}, []
        for i in CELLS:
            spec = _sham(cfg) if i == 13 else None
            if 9 <= i <= 12:
                spec = cycles[str(seed)]["interventions"][TARGETS[i - 9]]
            run = _cell_run(root, cid, seed, i, "no_eco" if i < 5 else arm, cfg, spec)
            cells[i] = _outcomes(run)
            if i in (1, 5):
                mfd.append(run["fixed_window"]["mfd_30s_series"])
            if i in MECHANISMS.values():
                stats[i] = run["advisory_telemetry"]
        by_seed[seed] = cells
        base, treat = (_events(_trace(root, cid, seed, role)) for role in ("no_eco", "adv"))
        event = localize_pair(base, treat, *mfd, site)
        if event["interventions"] != cycles[str(seed)]["interventions"]:
            raise ValueError(f"Interventions no longer match event traces: {cid}/{seed}")
        for key in ("precedence_signal_before_queue", "precedence_slot_before_queue", "fallback_window"):
            counts[key] += int(event[key])
        counts["gap_out_events"] += int(event["gap_out_event"] is not None)
        counts["confirmed_gap_outs"] += int(event["interventions"]["restore_detector_call"]["had_native_gap_out"])
        counts["slot_loss_events"] += int(event["slot_loss_event"] is not None)
        counts["queue_divergences"] += int(event["queue_divergence_t"] is not None)
        for mechanism, row in _eligible_pairs(root, cid, seed, cfg, event, treat, cells, stats).items():
            targeted[mechanism].append(row)
    effects = {}
    for metric in METRICS:
        rows = [_effects({i: y[metric] for i, y in cells.items()}) for cells in by_seed.values()]
        effects[metric] = _mean_rows(rows)

    deltas, replications = {}, defaultdict(list)
    if grg is not None:
        # Stage 1C contains no Krauss GRG cell. Keep its Stage 1B control paired.
        idm = {}
        for s in IDM_SEEDS:
            runs = [_cell_run(root, cid, s, "idm_" + a, a, cfg) for a in ("no_eco", arm, *GRG_ARMS)]
            for run in runs:
                idm[run["strategy"], s] = _co2(run)
            if _queue_check(*map(_outcomes, runs[:2]))["positive_and_concordant"]:
                traces = [_events(_run_file(root, cid, s, "idm_" + a).with_suffix(".events.json.gz"))
                          for a in ("no_eco", arm)]
                event = localize_pair(*traces, *(r["fixed_window"]["mfd_30s_series"] for r in runs[:2]), site)
                for _, key in _targets(event).values():
                    if s not in replications[key]:
                        replications[key].append(s)
        for a in (arm, *GRG_ARMS):
            krauss = fmean((grg[cid, a, s] - grg[cid, "no_eco", s] if a in GRG_ARMS else
                            by_seed[s][5][METRICS[0]] - by_seed[s][1][METRICS[0]]) for s in IDM_SEEDS)
            deltas[a] = dict(krauss=krauss, idm=fmean(idm[a, s] - idm["no_eco", s] for s in IDM_SEEDS))
    for rows in targeted.values():
        for row in rows:
            row["idm_seeds"] = replications[row["target"]]
    return dict(effects=effects, counts=counts, deltas=deltas, n_pairs=len(by_seed), targeted=targeted,
                cells={s: {CELLS[i]: y for i, y in cells.items()} for s, cells in by_seed.items()})


def _aggregate(data, cids):
    stats = {metric: _report(_mean_rows([data[c]["effects"][metric] for c in cids])) for metric in METRICS}
    counts = {k: sum(data[c]["counts"][k] for c in cids) for k in data[cids[0]]["counts"]}
    deltas = {arm: _mean_rows([data[c]["deltas"][arm] for c in cids]) for arm in data[cids[0]]["deltas"]}
    targeted = {m: [row for c in cids for row in data[c]["targeted"][m]] for m in MECHANISMS}
    return dict(n_sites=len(cids), n_pairs=sum(data[c]["n_pairs"] for c in cids), rescue_gate=_gate(targeted),
                metrics=stats, temporal_counts=counts, idm_vs_krauss=_robustness(deltas))


def _pooled(rows):
    n = len(rows)
    rho = sham = ci = None
    if n:
        excess = math.fsum(r["excess"] for r in rows)
        rho = math.fsum(r["saved"] for r in rows) / excess
        sham = math.fsum(r["sham"] for r in rows) / excess
        # Resample intact (corridor, seed) pairs, keeping their numerator and denominator together.
        paired = np.array([(r["saved"], r["excess"]) for r in rows])
        draws = np.random.default_rng(1001).integers(n, size=(5000, n))
        saved, total = paired[draws].sum(axis=1).T
        ci = np.percentile(saved / total, [2.5, 97.5]).tolist()
    precedence_ok = bool(n) and all(math.isfinite(r["queue_divergence_t"]) and
                                    r["event_t"] < r["queue_divergence_t"] for r in rows)
    sham_ok = (bool(n) and all(r["sham_matched"] for r in rows)
               and abs(sham) < .15 and abs(sham) < .25 * rho)
    idm = bool(n) and all(r["idm_seeds"] for r in rows)
    passed = bool(n) and rho >= .5 and sham_ok and precedence_ok and idm
    return dict(eligible_count=n, rho_m=rho, paired_bootstrap_ci95=ci, rho_sham=sham,
                sham_ok=sham_ok, precedence_ok=precedence_ok, idm_consistent=idm,
                passed_m=passed, eligible_pairs=rows)


def _gate(targeted):
    mechanisms = {m: _pooled(rows) for m, rows in targeted.items()}
    pairs = {(r["corridor_id"], r["seed"]) for rows in targeted.values() for r in rows}
    return dict(eligible_count=len(pairs), mechanisms=mechanisms,
                passed=bool(pairs) and all(x["passed_m"] for x in mechanisms.values() if x["eligible_count"]))


def evaluate(args, lock, frozen, cycles):
    root, cids = args.out_root, list(lock["corridors"])
    grg = None
    if args.include_idm:
        grg, masks = _stage1b_panel(lock["stage1b"], lock["corridors"], GRG_ARMS, IDM_SEEDS)
        for cid in cids:
            if masks[cid] != frozen[cid]["cfg"]["expected_catchment_sha256"]:
                raise ValueError(f"Stage 1B GRG catchment mismatch: {cid}")
    data = {c: _site_data(root, lock, c, frozen[c], cycles[c], grg) for c in cids}
    sites = {c: _aggregate(data, [c]) for c in cids}
    strata = {"adverse_3": _aggregate(data, lock["adverse_sites"]), "stable_3": _aggregate(data, lock["stable_sites"])}
    overall = _aggregate(data, cids)
    for c, site in sites.items():
        site["cells_by_seed"] = data[c]["cells"]
    idm_runs = len(cids) * (2 + len(GRG_ARMS)) * len(IDM_SEEDS) if args.include_idm else 0
    summary = dict(focal_arm=lock["focal_arm"], n_runs=overall["n_pairs"] * len(CELLS) + idm_runs,
                   estimator="Descriptive factorial contrasts average pairs within site, then sites equally. "
                             "Rescue pools saved over excess queue-time by mechanism with 5000 paired bootstrap draws.",
                   cell_labels={**{CELLS[i]: "diagnostic_deletion_sensitivity" for i in DELETIONS},
                                CELLS[11]: "phase_extension_rescue", CELLS[13]: "matched_no_op"},
                   phase_extension_rescue="SUMO setPhaseDuration extends green directly without a hardware detector pulse.",
                   diagnostic_deletion_sensitivity="Reservoir removal truncates demand, emissions and queue-time.",
                   queue_veh_s="Integral of N_halting through clearance, cross-checked against the integral of "
                               "N_running + W_uninserted and total travel time.",
                   idm_consistency="Each implicated phase or movement must recur before queue divergence with "
                                   "positive concordant excess at the same site in the paired IDM panel.",
                   rescue_gate=overall["rescue_gate"],
                   idm_seeds=IDM_SEEDS if args.include_idm else [],
                   krauss_grg_source=lock["stage1b"] if args.include_idm else None,
                   per_site=sites, per_stratum=strata, overall=overall)
    rows = []
    for level, groups in (("site", sites), ("stratum", strata), ("overall", {"overall": overall})):
        for name, group in groups.items():
            for metric, stats in group["metrics"].items():
                rows.append(dict(level=level, name=name, metric=metric, n_sites=group["n_sites"],
                                 n_pairs=group["n_pairs"], **stats, **group["temporal_counts"]))
    _csv(root / "STAGE1C_FACTORIAL_TABLE.csv", rows)
    _write(root / "STAGE1C_CAUSAL_SUMMARY.json", summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    select = commands.add_parser("select-stage1c-sites")
    first = commands.add_parser("build-stage1c-wave1a")
    forensic = commands.add_parser("build-stage1c-grg-patient-zero")
    forensic.add_argument("--corridors-meta", type=Path, required=True)
    forensic.add_argument("--case", nargs=3, action="append", metavar=("CORRIDOR", "STRATEGY", "SEED"),
                          help="Repeat for each focal triple. Defaults to the ten review cases.")
    locate = commands.add_parser("localize-focal-cycles")
    second = commands.add_parser("build-stage1c-wave1b")
    evaluation = commands.add_parser("evaluate-stage1c")
    for cmd in (select, first, forensic, locate, second, evaluation):
        cmd.add_argument("--out-root", type=Path, required=True)
    select.add_argument("--stage1b-summary", type=Path, required=True)
    select.add_argument("--corridors-meta", type=Path, required=True)
    select.add_argument("--stage1b-root", type=Path)
    select.add_argument("--stage1b-runs-csv", type=Path)
    select.add_argument("--focal-arm", choices=(*ORIGINALS, "glosa_v8"))
    select.add_argument("--adverse-sites", nargs=3, help="In rank order, with the two deep sites first")
    select.add_argument("--stable-sites", nargs=3)
    for cmd in (first, second, forensic):
        cmd.add_argument("--manifest-out", type=Path)
    for cmd in (first, forensic):
        cmd.add_argument("--sumo-bin")
        cmd.add_argument("--fleet-profile", default="berlin_2022_official")
        cmd.add_argument("--warmup-s", type=float, default=1800)
        cmd.add_argument("--scoring-start-s", type=float, default=25200)
        cmd.add_argument("--scoring-end-s", type=float, default=28800)
        cmd.add_argument("--clearance-end-s", type=float, default=30600)
        cmd.add_argument("--time-to-teleport", type=float, default=-1)
    for cmd in (second, evaluation):
        cmd.add_argument("--include-idm", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args(argv)
    root = args.out_root
    if args.command == "select-stage1c-sites":
        select_sites(args)
    elif args.command == "build-stage1c-wave1a":
        build_wave1a(args)
    elif args.command == "build-stage1c-grg-patient-zero":
        build_patient_zero(args)
    else:
        lock, frozen = _read(root / SELECTION), _read(root / FROZEN)
        if args.command == "localize-focal-cycles":
            localize(root, lock, frozen)
        else:
            action = build_wave1b if args.command == "build-stage1c-wave1b" else evaluate
            action(args, lock, frozen, _read(root / CYCLES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
