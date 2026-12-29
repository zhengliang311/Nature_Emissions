#!/usr/bin/env python3
"""Stage 2C, one city per lock. Only writes inputs for v8_3 run-shard.

Use the same --out-root for both manifests. Point --baseline-runs-root at
<out-root>/runs before adding treatments. Keep metadata outside this directory.
Run files follow v8_3's runs/<corridor>/<strategy>_seed<seed>.json.
Each job has a private measurement directory beside its JSON.
Pass the same prediction commit to build-treatment-manifest and evaluate-stage2c
via --git-commit-sha.

Berlin inputs are V2 runner results for the 13 development sites, with v8_5
observations (including untreated shadow) or the corresponding detector files.
--berlin-summary accepts {"city":"berlin","runs":[...]} with corridor_id on
each result, or a v8_3 summary alongside runs/. Aggregate contrasts alone do
not identify the lane flows. No command launches SUMO or contacts GitHub.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import random
import re
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path
from statistics import mean, stdev

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import t

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.stage11_v8_route_d import v8_2_catchment_observer_and_runner as runner
from scripts.stage11_v8_route_d import v8_3_batch_worker_and_tournament as batch
from scripts.stage11_v8_route_d import v8_5_stage2_phase_diagram as phase

CITIES = {"munich": 24, "bologna": 12}
CERTIFICATION_ARMS = ("grg_v8", "grg_h_v8")
ARMS = ("glidepath_ead_v8", "pure_red_v8", *CERTIFICATION_ARMS)
BASE = "no_eco"
SEEDS = list(range(2001, 2006))
BERLIN = [f"berlin_{area}_c{i:02d}" for area, n in (("mitte", 7), ("sat", 6)) for i in range(1, n+1)]
RANDOM_SEED = 202612
LIMIT = 1.0
PIS = ("Pi_1", "Pi_2", "Pi_3", "Pi_4")
FEATURES = (*PIS, "R")
CYCLE90_CONSERVED = "cycle90_conserved"
LEGACY_INSTANTANEOUS = "legacy_instantaneous"
TARGETS = {"catchment_complete": "catchment_total", "system_complete": "system_total"}
POLICIES = {"unconditional_all": None, "certified_simultaneous": "certified",
            "random_withheld_simultaneous": "random_withheld",
            "scalar_certified_simultaneous": "scalar_coverage_matched"}


def _digest(payload):
    raw = json.dumps(payload, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _write(path, payload, seal=None):
    if seal:
        payload[seal] = _digest(payload)
    with phase._atomic(path) as out:
        json.dump(payload, out, allow_nan=False, indent=2)
        out.write("\n")
    return payload


def _verified(path, seal):
    data = batch._read(path)
    value = data.pop(seal, None)
    if value != _digest(data):
        raise ValueError(f"{seal} mismatch in {path}")
    data[seal] = value
    return data


def _candidates(path, city, seed, sumocfg):
    """Stratify through approaches by signal type, lane count and directed degree."""
    from sumolib.net.lane import get_allowed

    with (gzip.open if path.suffix == ".gz" else open)(path, "rb") as stream:
        root = ET.parse(stream).getroot()
    signals = defaultdict(set)
    widths = {}
    for edge in root.findall("edge"):
        if edge.get("function", "normal") == "normal" and not edge.get("id").startswith(":"):
            n = sum("passenger" in get_allowed(l.get("allow"), l.get("disallow"))
                    for l in edge.findall("lane"))
            if n:
                widths[edge.get("id")] = n
    before, after, straight = defaultdict(set), defaultdict(set), defaultdict(set)
    for move in root.findall("connection"):
        u, v = move.get("from"), move.get("to")
        if u not in widths:
            continue
        if move.get("tl"):
            signals[u].add(move.get("tl"))
        if v in widths:
            before[v].add(u)
            after[u].add(v)
            if move.get("dir", "s") == "s":
                straight[u].add(v)
    # Apply the same program-ID overrides to eligibility, strata and recorded signal types.
    additional = phase.load_additional_tls_programs(sumocfg, {tid for ids in signals.values() for tid in ids})
    programs = defaultdict(set)
    for plan in root.findall("tlLogic"):
        tid = plan.get("id")
        if plan.get("programID", "0") not in additional.get(tid, {}):
            programs[tid].add(plan.get("type", "static"))
    for tid, plans in additional.items():
        programs[tid].update(p["type"] for p in plans.values())
    allowed = {"static"} if city == "bologna" else set(phase.MODES)
    eligible = {u for u, tls in signals.items() if all(programs[x] and programs[x] <= allowed for x in tls)}
    strata = defaultdict(list)
    for u in sorted(eligible):
        # Follow the widest straight continuation to the next signal.
        v, visited, edges = u, {u}, [u]
        while straight[v] - visited:
            v = min(straight[v] - visited, key=lambda e: (-widths[e], e))
            visited.add(v)
            if v in signals:
                if v in eligible and signals[v].isdisjoint(signals[u]):
                    edges.append(v)
                break
        degree = len(before[u]) + len(after[u])
        kind = tuple(sorted(set().union(*(programs[tid] for tid in signals[u]))))
        strata[kind, min(3, widths[u]), min(4, degree)].append((u, sorted(edges), degree))
    rng = random.Random(seed)
    buckets = [strata[key] for key in sorted(strata)]
    rng.shuffle(buckets)
    for bucket in buckets:
        rng.shuffle(bucket)
    # Prefer different anchor controllers before reusing a shared junction.
    anchors, seen, extra = set(), set(), []
    while buckets:
        for bucket in buckets:
            u, edges, degree = bucket.pop()
            if tuple(edges) in seen:
                continue
            seen.add(tuple(edges))
            kinds = sorted({kind for edge in edges for tid in signals[edge] for kind in programs[tid]})
            item = edges, degree, widths[u], kinds
            if signals[u] & anchors:
                extra.append(item)
            else:
                anchors.update(signals[u])
                yield item
        buckets = [b for b in buckets if b]
    yield from extra


def select_catchments(args):
    if args.n_catchments != CITIES[args.city]:
        raise ValueError(f"{args.city} requires {CITIES[args.city]} catchments")
    config = ET.parse(args.sumocfg)

    def setting(key, default):
        element = config.find(".//" + key)
        return float(element.get("value")) if element is not None else default

    start = args.scoring_start_s
    if start is None:
        start = int(setting("begin", 0)) + args.warmup_s
    end = args.scoring_end_s
    if end is None:
        end = int(setting("end", start + 3600))
        if end < 0:
            end = start + 3600
    cap = args.clearance_end_s if args.clearance_end_s is not None else end + 1800
    if not 0 <= args.warmup_s <= start < end <= cap:
        raise ValueError("Invalid scoring or clearance horizon")
    sites, lanes = [], []
    for edges, degree, width, kinds in _candidates(args.net_xml, args.city, args.seed, args.sumocfg):
        net = runner.build_frozen_catchment(args.net_xml, edges)
        sites.append(dict(corridor_id=f"{args.city}_c{len(sites)+1:02d}", controlled_edges=edges,
                          controlled_tls_ids=sorted(net["controlled_tls_ids"]), tls_types=kinds,
                          connectivity=degree, approach_lanes_n=width, core_lanes_n=len(net["core_lanes"]),
                          catchment_2c_lanes_n=len(net["catchment_2c_lanes"]),
                          truncated_boundary_2c=net["truncated_boundary_2c"],
                          catchment_sha256=net["catchment_sha256"]))
        lanes.append(net["catchment_2c_lanes"])
        if len(sites) == args.n_catchments:
            break
    if len(sites) != args.n_catchments:
        raise ValueError("Insufficient distinct signalized corridors")
    matrix = [[len(a & b) / len(a | b) for b in lanes] for a in lanes]
    return _write(args.out_json, dict(city=args.city, selection_seed=args.seed, catchments=sites,
                  overlap_matrix=matrix, net_xml=str(args.net_xml.resolve()), sumocfg=str(args.sumocfg.resolve()),
                  horizon=dict(warmup_s=args.warmup_s, scoring_start_s=start, scoring_end_s=end,
                               clearance_end_s=cap, step_length=setting("step-length", 1.))))


def _metadata(path):
    meta = batch._read(path)
    sites = meta["catchments"]
    n = CITIES[meta["city"]]
    if (len(sites) != n or len({s["corridor_id"] for s in sites}) != n
            or len({s["catchment_sha256"] for s in sites}) != n
            or np.shape(meta["overlap_matrix"]) != (n, n)):
        raise ValueError("Incomplete or duplicated catchment panel")
    for site in sites:
        if not site["tls_types"] or set(site["tls_types"]) - set(phase.MODES):
            raise ValueError("Unsupported signal program")
        if meta["city"] == "bologna" and site["tls_types"] != ["static"]:
            raise ValueError("Bologna requires static signals")
    return meta


def _network(meta, site):
    net = runner.build_frozen_catchment(meta["net_xml"], site["controlled_edges"])
    if net["catchment_sha256"] != site["catchment_sha256"]:
        raise ValueError(f"Catchment mismatch for {site['corridor_id']}")
    phase.merge_additional_tls_programs(net, meta.get("sumocfg"))
    return net


def _job(root, meta, site, arm, seed, fleet, net=None, provenance=None):
    cid = site["corridor_id"]
    out = batch._run_path(root.resolve(), cid, arm, seed)
    cfg = dict(meta["horizon"], net_xml=meta["net_xml"], sumocfg=meta["sumocfg"],
               controlled_edges=site["controlled_edges"], expected_catchment_sha256=site["catchment_sha256"],
               strategy=arm, seed=seed, penetration=float(arm != BASE), fleet_profile=fleet,
               time_to_teleport=-1, out_json=str(out))
    if net is not None:
        folder = out.with_suffix("")
        add = phase._measurements(folder, net, cfg)
        if arm == BASE:
            # Measure distance on each eligible approach once for coverage of overlapping unions.
            xml = ET.parse(add)
            ET.SubElement(xml.getroot(), "edgeData", id="stage2c_vkt", file="vkt.xml.gz",
                          edges=" ".join(site["controlled_edges"]), begin=str(cfg["scoring_start_s"]),
                          end=str(cfg["scoring_end_s"]))
            phase._xml(add, xml.getroot())
            cfg["export_event_trace"] = True
        cfg["extra_additional_files"] = [add]
    job = dict(job_id=f"{cid}_{arm}_seed{seed}", corridor_id=cid, cfg=cfg)
    if provenance is not None:
        cfg["prospective_provenance"] = provenance
        job["metadata"] = dict(git_commit_sha=provenance["git_commit_sha"],
                               locked_predictions_sha256=provenance["prediction_lock_sha256"])
    return job


def build_baseline_manifest(args):
    meta = _metadata(args.catchments_meta)

    def jobs():
        for site in meta["catchments"]:
            net = _network(meta, site)
            for seed in SEEDS:
                yield _job(args.out_root, meta, site, BASE, seed, args.fleet_profile, net)

    phase._manifest(args.manifest_out, jobs())


def _audit(run, site, arm, seed, city, fleet=None, horizon=None, exact_substep_count=None):
    if (run["strategy"] != arm or run["seed"] != seed or run.get("city", city) != city
            or run.get("corridor_id", site["corridor_id"]) != site["corridor_id"]
            or run["catchment_sha256"] != site["catchment_sha256"]
            or run.get("catchment_sha256_match", True) is not True
            or sorted(run["controlled_edges"]) != sorted(site["controlled_edges"])):
        raise ValueError("Run identity or catchment mismatch")
    if fleet is not None and run["fleet_profile"] != fleet:
        raise ValueError("Fleet mismatch")
    # Stage 1C also produces no_eco rows under replay and reservoir interventions.
    if (run.get("signal_mode", "native") != "native" or run.get("single_cycle_intervention")
            or run.get("counterfactual_mode", "finite_storage") != "finite_storage"):
        raise ValueError("Diagnostic intervention in a natural traffic comparison")
    start, end = run["fixed_window"]["start_s"], run["fixed_window"]["end_s"]
    if not start < end:
        raise ValueError("Scoring window must have positive duration")
    if arm != BASE:
        # v8_2 emits the configured bounds. Its vehicle command counts can legitimately be zero.
        telemetry = run.get("advisory_telemetry", {})
        steps = telemetry.get("advisory_window_active_steps")
        if (run.get("advisory_start_s") != start or run.get("advisory_end_s") != end
                or telemetry.get("advisory_window_active", True) is not True
                or (steps is not None and not math.isclose(steps * run["step_length"], end - start))):
            raise ValueError("Advisory window must cover the full scoring window")
    if horizon is not None:
        if (start != horizon["scoring_start_s"] or end != horizon["scoring_end_s"]
                or run["begin_s"] != horizon["scoring_start_s"] - horizon["warmup_s"]
                or run["clearance_end_s"] != horizon["clearance_end_s"] or run["step_length"] != horizon["step_length"]
                or run["time_to_teleport"] != -1 or run["penetration"] != float(arm != BASE)
                or run["compliance"] != 1 or run["rerouting"] or run["speed_noise_mps"] != 0):
            raise ValueError("Run timing or participation differs from the prospective protocol")
    due = run["service_ledger"]["cohort_due_count"]
    if type(due) is not int or due < 0:
        raise ValueError("Invalid cohort_due_count")
    checks = batch._accounting_checks(run, site["catchment_sha256"], exact_substep_count)
    for name in runner.WINDOWS:
        window = run[name]
        if window["service_ledger"]["cohort_due_count"] != due:
            raise ValueError(f"Inconsistent {name} cohort_due_count")
        if (window["reconciliation"]["accounting_version"] != runner.ACCOUNTING_VERSION
                or not checks[f"{name}_cohort_conservation_ok"]):
            raise ValueError(f"Failed {name} ACCOUNTING_V2 or cohort conservation")
    if (not checks["accounting_integrity_ok"] or run["accounting_version"] != runner.ACCOUNTING_VERSION
            or run.get("cohort_conservation_ok", True) is not True
            or run.get("within_0_2_percent", True) is not True
            or run.get("tripinfo_conservation", {}).get("within_0_2_percent", True) is not True):
        raise ValueError("Failed run accounting or conservation")
    return dict(cohort_due_count=due, scoring_start_s=start, scoring_end_s=end,
                clearance_end_s=run["clearance_end_s"], seed=run["seed"], catchment_sha256=run["catchment_sha256"])


def _check_pair(baseline, treatment):
    for key, expected in baseline.items():
        if treatment[key] != expected:
            raise ValueError(f"Paired {key} mismatch: no_eco={expected}, treatment={treatment[key]}")


class _MeasurementFiles:
    """Resolve v8_5 detector names and the v8_3 worker's True event-trace path."""
    def __init__(self, path):
        self.path = path

    def __truediv__(self, name):
        if name == "crossings.json.gz":
            return self.path.with_suffix(".events.json.gz")
        return self.path.with_suffix("") / name


def _observations(run, path, net, baseline):
    if "observations" in run:
        return run["observations"]
    if path is None or net is None:
        raise ValueError("Missing v8_5 observations or detector files")
    folder = path.parent if path.name == "result.json" else _MeasurementFiles(path)
    return phase._observations(folder, net, run, baseline=baseline)


def _collapse(run, obs):
    return phase._collapse(run["service_ledger"], obs["sustained"])


def _co2(run, zone):
    value = run["complete_clearance"]["emissions_live"][zone]["co2_kg"]
    if not math.isfinite(value):
        raise ValueError("Nonfinite CO2")
    return value


def _responses(path):
    qualification = batch._read(path)
    cases = qualification.get("cases", [])
    expected = set(product(batch.V8_STRATEGIES, phase.MODES, range(0, 90, 5)))
    identities = {(c.get("strategy"), c.get("mode"), c.get("offset_s")) for c in cases}
    if (qualification.get("passed") is not True or qualification.get("cases_run") != 684
            or qualification.get("cases_passed") != 684 or len(cases) != 684 or identities != expected
            or any(c.get("passed") is not True or c.get("demand") != (8 if c["mode"] == "actuated" else 1)
                   for c in cases)):
        raise ValueError("Require the complete V8_1_QUALIFICATION_684 panel")
    values = phase._platoon_responses(path)
    if any(arm not in values or not math.isfinite(values[arm]) or values[arm] <= -1 for arm in ARMS):
        raise ValueError("Missing qualified headway response")
    return {arm: values[arm] for arm in ARMS}


def _supported(ref):
    shadow = ref.get("shadow") or {}
    return (ref.get("physical_measurements_supported", True) is True
            and ref.get("S_H", 0) > 0 and ref.get("A_observed", -1) >= 0
            and isinstance(ref.get("actuated"), bool)
            and all(shadow.get(k) for k in ("cycles", "rings", "K_u", "K_d")))


def _feature_basis(ref):
    if "Pi_2_cycle90" in ref and "Pi_3_cycle90" in ref:
        return CYCLE90_CONSERVED
    return LEGACY_INSTANTANEOUS


def _shadow(ref, response):
    factor = 1. + response
    sh = ref["S_H"]
    if _feature_basis(ref) == CYCLE90_CONSERVED:
        arrivals = ref.get("A_conserved", ref["A_observed"])
        baseline = phase._shadow_service_cycle90(ref, 1.)
        _, base2, base3 = baseline
        service, p2, p3 = baseline if factor == 1. else phase._shadow_service_cycle90(ref, factor)
        # The shadow supplies only the change from the untreated cycle means.
        p2 = max(0., ref["Pi_2_cycle90"] + (p2 - base2))
        p3 = max(0., ref["Pi_3_cycle90"] + (p3 - base3))
    else:
        arrivals = ref["A_observed"]
        service, p2, p3 = phase._shadow_service(ref, factor)
    groups = phase.observables(arrivals, sh, min(sh, max(.01*sh, service)), p2, p3,
                               "actuated" if ref["actuated"] else "static", factor)
    # Stage 2C uses max of the four groups, not the effective-load surface in 2A.
    row = {key: groups[key] for key in PIS}
    if not all(math.isfinite(x) for x in row.values()):
        raise ValueError("Nonfinite shadow observable")
    return dict(row, R=max(row.values()))


def _average(rows):
    return [mean(row[key] for row in rows) for key in FEATURES]


def _development_inputs(args):
    """Group by corridor before reading large worker results from disk."""
    groups = defaultdict(list)
    root, masks = args.berlin_runs_root, {}
    if args.berlin_summary:
        summary = batch._read(args.berlin_summary)
        if summary.get("city", "berlin") != "berlin":
            raise ValueError("Expected Berlin development data")
        masks = summary.get("catchment_sha256_by_corridor", {})
        if "runs" in summary:
            for run in summary["runs"]:
                if run["strategy"] in (BASE, *ARMS):
                    groups[run["corridor_id"]].append((None, run))
        else:
            root = args.berlin_summary.parent
    if root:
        folder = root / "runs" if (root / "runs").is_dir() else root
        for path in sorted(folder.glob("*/*_seed*.json")):
            cid = path.parent.name
            if cid not in BERLIN:
                raise ValueError(f"Non-development corridor {cid}")
            if path.stem.split("_seed")[0] in (BASE, *ARMS):
                groups[cid].append((path, None))
    if set(groups) != set(BERLIN) or (masks and set(masks) != set(BERLIN)):
        raise ValueError("Need the 13 Berlin development corridors with paired runs and baseline shadow inputs")
    dev_path = (Path(__file__).resolve().parents[2] / "workflow/03_diagnosis" /
                "batch_002_stage0b_open_data_and_stage1a_grg_rebuild" / "berlin13_dev_corridors_meta.json")
    dev = batch._read(dev_path) if dev_path.is_file() else {}
    substeps = {}
    for cid in BERLIN:
        panel, identities, net = {}, {}, None
        site = None
        cfg = dev.get(cid, {}).get("sumocfg")
        has_routes = cfg and Path(cfg).is_file()
        for path, raw in groups[cid]:
            run = raw if raw is not None else batch._read(path)
            arm, seed = run["strategy"], run["seed"]
            if path is not None and path.name != f"{arm}_seed{seed}.json":
                raise ValueError(f"Misidentified Berlin run {path}")
            if arm not in (BASE, *ARMS) or (arm, seed) in panel:
                raise ValueError(f"Unexpected or duplicate Berlin run {cid}, {arm}, {seed}")
            if site is None:
                site = dict(corridor_id=cid, controlled_edges=run["controlled_edges"],
                            catchment_sha256=masks.get(cid, run["catchment_sha256"]))
            exact = batch._legacy_substep_count(run, dev[cid], substeps) if has_routes else None
            identities[arm, seed] = _audit(run, site, arm, seed, "berlin", exact_substep_count=exact)
            if "observations" not in run and net is None:
                if path is None or not (path.with_suffix("") / "storage.xml.gz").is_file():
                    raise ValueError(f"{cid} requires v8_5 observations or storage measurements")
                net = _network(dev[cid], site)
            obs = _observations(run, path, net, arm == BASE)
            panel[arm, seed] = (obs if arm == BASE else _collapse(run, obs),
                                {k: _co2(run, zone) for k, zone in TARGETS.items()})
        seeds = sorted({s for a, s in panel})
        if not seeds or set(panel) != set(product((BASE, *ARMS), seeds)):
            raise ValueError(f"Unpaired Berlin development runs for {cid}")
        for arm, seed in product(ARMS, seeds):
            _check_pair(identities[BASE, seed], identities[arm, seed])
        yield cid, seeds, panel


def _fit(x, y, logistic=False):
    """Unit ridge penalty on standardized slopes. Never regularize the intercept."""
    center, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-10] = 1.
    z = (x - center) / scale
    if logistic:
        def loss(w):
            score = w[0] + z @ w[1:]
            err = expit(score) - y
            return (np.sum(np.logaddexp(0., score) - y * score) + .5 * w[1:] @ w[1:],
                    np.r_[err.sum(), z.T @ err + w[1:]])
        result = minimize(loss, np.zeros(z.shape[1]+1), jac=True, method="BFGS")
        if not result.success:
            raise ValueError(result.message)
        intercept, slopes = result.x[0], result.x[1:]
    else:
        intercept = y.mean()
        slopes = np.linalg.solve(z.T @ z + np.eye(z.shape[1]), z.T @ (y - intercept))
    coef = slopes / scale
    return dict(intercept=float(intercept - center @ coef), coefficients=coef.tolist())


def _point(model, x):
    return float(model["intercept"] + np.dot(model["coefficients"], x))


def _regression(x, y):
    model = _fit(x, y)
    residuals = []
    for i in range(len(x)):
        other = np.arange(len(x)) != i
        residuals.append(y[i] - _point(_fit(x[other], y[other]), x[i]))
    model["sigma_loco"] = float(np.sqrt(np.mean(np.square(residuals))))
    return model


def fit_dev_model(args):
    responses = _responses(args.qualification_json)
    data = defaultdict(list)
    dev_seeds = {}
    basis = None
    for cid, seeds, panel in _development_inputs(args):
        dev_seeds[cid] = seeds
        refs = [panel[BASE, seed][0] for seed in seeds]
        if not all(_supported(r) for r in refs):
            raise ValueError(f"Unsupported Berlin shadow inputs for {cid}")
        if basis is None:
            basis = _feature_basis(refs[0])
        if any(_feature_basis(r) != basis for r in refs):
            raise ValueError(f"Mixed feature bases in Berlin development baselines at {cid}")
        scalar = mean(r.get("A_conserved", r["A_observed"]) / r["S_H"] for r in refs)
        for arm in ARMS:
            features = _average([_shadow(r, responses[arm]) for r in refs])
            effects = {k: mean(panel[arm, s][1][k] - panel[BASE, s][1][k] for s in seeds) for k in TARGETS}
            collapses = sum(panel[arm, s][0] for s in seeds)
            data[arm].append((features, [scalar], effects, collapses))
    models = {}
    for arm, rows in data.items():
        physical, scalar, effects, collapse = zip(*rows)
        x, xs = np.array(physical), np.array(scalar)
        # Equal-corridor binomial likelihood. A single collapse still contributes.
        fractions = np.array([n/len(dev_seeds[cid]) for cid, n in zip(BERLIN, collapse)])
        logit = _fit(x, fractions, True) if 0 < fractions.mean() < 1 else None
        models[arm] = dict(collapse_logistic=logit, n_collapse=sum(collapse))
        for target in TARGETS:
            y = np.array([e[target] for e in effects])
            models[arm][target] = dict(physical=_regression(x, y), scalar=_regression(xs, y),
                                       zero=dict(intercept=0., coefficients=[], sigma_loco=float(np.sqrt(y @ y/len(y)))))
    return _write(args.out_json, dict(city="berlin", corridors=BERLIN, seeds=dev_seeds, responses=responses,
                  feature_basis=basis, physical_features=list(FEATURES), scalar_features=["Pi_1_0"], R_star=LIMIT,
                  collapse_rule="v8_5 per seed, equal-corridor binomial fractions", models=models), "model_sha256")


def _baseline_index(root, sites, meta):
    """Check every result before executing any shadow calculation, including extra runs."""
    paths, fleet = {}, None
    for path in sorted(root.rglob("*.json")):
        run = batch._read(path)
        if run.get("strategy") != BASE:
            raise ValueError(f"Expected only strategy=no_eco under baseline root: {path}")
        try:
            cid = run.get("corridor_id", path.parent.name)
            seed = run["seed"]
            if (cid, seed) in paths or seed not in SEEDS:
                raise ValueError(f"Duplicate or unexpected baseline {path}")
            _audit(run, sites[cid], BASE, seed, meta["city"], fleet, meta["horizon"])
            fleet = run["fleet_profile"]
            paths[cid, seed] = path
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Invalid baseline {path}: {exc}") from exc
    if set(paths) != set(product(sites, SEEDS)):
        raise ValueError("Require one untreated run per catchment and seed 2001..2005")
    return paths, fleet


def upper95(values):
    if any(v is None for v in values):
        return None
    return float(mean(values) + t.ppf(.95, len(values)-1) * stdev(values) / math.sqrt(len(values)))


def certify(upper, cdrs, supported):
    return bool(supported and upper is not None and upper < LIMIT and min(cdrs) >= .99)


def _prediction(model, x):
    if x is None:
        return None
    point = _point(model, x)
    half = float(t.ppf(.975, len(BERLIN)-1)) * model["sigma_loco"]
    return dict(point_kg=point, pi95_kg=[point-half, point+half])


def _forecast(model, rows):
    supported = all(r["supported"] for r in rows)
    scalar = [r["Pi_1_0"] for r in rows]
    xs = [mean(scalar)] if None not in scalar else None
    x = _average(rows) if supported else None
    u_r, u_s = upper95([r.get("R") for r in rows]), upper95(scalar)
    cdrs = [r["cdr"] for r in rows]
    logit = model["collapse_logistic"]
    probability = float(expit(_point(logit, x))) if logit and supported else None
    result = dict(seeds=rows, supported=supported, baseline_clears=min(cdrs) >= .99, R_upper95=u_r,
                  scalar_upper95=u_s, certified=certify(u_r, cdrs, supported),
                  scalar_analytical_0_85=u_s is not None and u_s < .85,
                  collapse_probability=probability, collapse_score=probability if logit else u_r)
    for target in TARGETS:
        models = model[target]
        result[target] = dict(physical=_prediction(models["physical"], x),
                              scalar=_prediction(models["scalar"], xs), zero=_prediction(models["zero"], []))
    return result


def _draws(ids, k, count):
    rng = random.Random(RANDOM_SEED)
    return [sorted(rng.sample(ids, k)) for _ in range(count)]


def _assign(predictions):
    ids = sorted(predictions)
    k = sum(p["certified"] for p in predictions.values())
    ranked = sorted((p["scalar_upper95"], cid) for cid, p in predictions.items() if p["scalar_upper95"] is not None)
    scalar = {cid for _, cid in ranked[:k]}
    random_ids, *draws = _draws(ids, k, 101)
    for cid, p in predictions.items():
        p.update(scalar_coverage_matched=cid in scalar, random_withheld=cid in random_ids)
    return dict(K_cert=k, prediction_coverage=mean(p["supported"] for p in predictions.values()),
                deployed_coverage=k/len(ids), scalar_cutoff=ranked[k-1][0] if k else None,
                scalar_tie_break="corridor_id ascending", random_seed=RANDOM_SEED, permutation_draws=draws,
                predictions=predictions)


def _validate_arms(arms):
    selected = set(arms)
    if (not selected <= set(ARMS) or not selected.intersection(CERTIFICATION_ARMS)
            or len(arms) != len(selected)):
        raise ValueError("Expected distinct known treatment arms including at least one certification arm")


def freeze_predictions(args):
    _validate_arms(args.focal_arms)
    meta = _metadata(args.catchments_meta)
    sites = {s["corridor_id"]: s for s in meta["catchments"]}
    paths, fleet = _baseline_index(args.baseline_runs_root, sites, meta)
    model = _verified(args.dev_model, "model_sha256")
    expected_basis = model.get("feature_basis", LEGACY_INSTANTANEOUS)
    if (model["city"] != "berlin" or model["corridors"] != BERLIN or model["R_star"] != LIMIT
            or model["responses"] != _responses(args.qualification_json)):
        raise ValueError("Berlin model or qualification mismatch")
    forecasts = {a: {} for a in args.focal_arms}
    for cid, site in sites.items():
        samples = defaultdict(list)
        net = None
        for seed in SEEDS:
            path = paths[cid, seed]
            run = batch._read(path)
            if run["strategy"] != BASE:
                raise ValueError("Expected no_eco")
            if "observations" not in run and net is None:
                net = _network(meta, site)
            try:
                ref = _observations(run, path, net, True)
            except (FileNotFoundError, ValueError, ZeroDivisionError, KeyError) as exc:
                ref = dict(unsupported_reason=str(exc))
            supported = _supported(ref)
            if supported and _feature_basis(ref) != expected_basis:
                raise ValueError("Feature basis mismatch between dev model and prospective baselines")
            if site["tls_types"] == ["static"] and ref.get("actuated"):
                raise ValueError("Actuated observations on a static catchment")
            scalar = (ref.get("A_conserved", ref["A_observed"]) / ref["S_H"]
                      if ref.get("S_H", 0) > 0 and "A_observed" in ref else None)
            for arm in forecasts:
                row = dict(seed=seed, cdr=run["service_ledger"]["completed_demand_ratio"],
                           supported=supported, Pi_1_0=scalar)
                if supported:
                    try:
                        row.update(_shadow(ref, model["responses"][arm]))
                    except (KeyError, ValueError, ZeroDivisionError) as exc:
                        row.update(supported=False, unsupported_reason=str(exc))
                if row["supported"]:
                    if site["tls_types"] == ["static"] and row["Pi_4"] != 0.:
                        raise ValueError("Nonzero static Pi_4")
                elif "unsupported_reason" not in row:
                    row["unsupported_reason"] = ref.get("unsupported_reason", "Unsupported baseline measurements")
                samples[arm].append(row)
        for arm in forecasts:
            forecasts[arm][cid] = _forecast(model["models"][arm], samples[arm])
    payload = dict(city=meta["city"], catchments_meta=meta, model_sha256=model["model_sha256"],
                  fleet_profile=fleet, seeds=SEEDS, R_star=LIMIT, upper_bound="one-sided Student t 95%",
                  collapse_rule=model["collapse_rule"], prediction_interval="two-sided t(12) times LOCO RMSE",
                  focal_arms=list(args.focal_arms), arms={arm: _assign(rows) for arm, rows in forecasts.items()})
    return _write(args.out_json, payload, "predictions_sha256")


def _locked(args):
    if not re.fullmatch("[0-9a-f]{40}", getattr(args, "git_commit_sha", None) or ""):
        raise ValueError("An explicit 40-character lowercase --git-commit-sha is required")
    lock = _verified(args.locked_predictions, "predictions_sha256")
    meta = _metadata(args.catchments_meta)
    ids = {s["corridor_id"] for s in meta["catchments"]}
    if (meta != lock.get("catchments_meta") or lock.get("city") != meta["city"]
            or lock.get("seeds") != SEEDS or lock.get("R_star") != LIMIT):
        raise ValueError("Locked panel differs from the catchment metadata or protocol")
    arms = lock.get("arms")
    if not isinstance(arms, dict):
        raise ValueError("Missing locked treatment arms")
    _validate_arms(arms)
    difference = set(lock.get("focal_arms", arms)).symmetric_difference(arms)
    if difference:
        raise ValueError(f"Locked treatment arms differ from the declared selection: {sorted(difference)}")
    for arm, info in arms.items():
        predictions = info.get("predictions") if isinstance(info, dict) else None
        if not isinstance(predictions, dict) or set(predictions) != ids:
            raise ValueError(f"Incomplete locked catchment panel for {arm}")
        try:
            for cid, p in predictions.items():
                samples = p["seeds"]
                supported = all(r["supported"] for r in samples)
                if ([r["seed"] for r in samples] != SEEDS or p["supported"] is not supported
                        or p["certified"] is not certify(p["R_upper95"], [r["cdr"] for r in samples], supported)):
                    raise ValueError(f"Invalid locked prediction for {arm}, {cid}")
                for target, model in product(TARGETS, ("physical", "scalar", "zero")):
                    point = p[target][model]
                    if point is None and not supported and model != "zero":
                        continue
                    if not math.isfinite(point["point_kg"]):
                        raise ValueError(f"Invalid {target} prediction for {arm}, {cid}")
            # Reconstruct matched assignments without modifying the sealed predictions.
            if _assign({cid: p.copy() for cid, p in predictions.items()}) != info:
                raise ValueError(f"Invalid locked certification comparison for {arm}")
        except (KeyError, TypeError, IndexError) as exc:
            raise ValueError(f"Incomplete locked predictions for {arm}: {exc}") from exc
    return lock, meta


def _simultaneous(meta, lock):
    """Generate each physical mask from the deployed union, including shared edges once."""
    masks = {}
    sites = meta["catchments"]
    all_ids = {s["corridor_id"] for s in sites}

    def trial(name, arm, ids):
        edges = sorted({e for s in sites if s["corridor_id"] in ids for e in s["controlled_edges"]})
        if edges and tuple(edges) not in masks:
            masks[tuple(edges)] = runner.build_frozen_catchment(meta["net_xml"], edges)["catchment_sha256"]
        return dict(corridor_id=f"simultaneous/{arm}/{name}", policy=name, strategy=arm,
                    deployed=sorted(ids) if arm != BASE else [], controlled_edges=edges,
                    catchment_sha256=masks.get(tuple(edges)))

    city = trial(BASE, BASE, all_ids)
    yield city
    # A subset changes the runner's physical mask. Share no_eco only across identical unions.
    baselines = {tuple(city["controlled_edges"]): city["corridor_id"]}
    for arm in sorted(lock["arms"]):
        info = lock["arms"][arm]
        for name, key in POLICIES.items():
            deployed = {cid for cid, p in info["predictions"].items() if not key or p[key]}
            item = trial(name, arm, deployed)
            edges = tuple(item["controlled_edges"])
            if edges and edges not in baselines:
                baselines[edges] = item["corridor_id"]
                yield dict(item, strategy=BASE, policy=BASE, deployed=[])
            yield dict(item, baseline_id=baselines.get(edges, city["corridor_id"]))


def build_treatment_manifest(args):
    lock, meta = _locked(args)
    provenance = dict(git_commit_sha=args.git_commit_sha, prediction_lock_sha256=lock["predictions_sha256"],
                      prediction_lock_file=str(args.locked_predictions.resolve()))

    def jobs():
        for site in meta["catchments"]:
            net = _network(meta, site)
            for arm, seed in product(lock["arms"], SEEDS):
                yield _job(args.out_root, meta, site, arm, seed, lock["fleet_profile"], net, provenance)
        if args.include_simultaneous:
            for trial in _simultaneous(meta, lock):
                # An empty decision is precisely the paired city no-advice run.
                if trial["controlled_edges"]:
                    for seed in SEEDS:
                        yield dict(_job(args.out_root, meta, trial, trial["strategy"], seed, lock["fleet_profile"],
                                        provenance=provenance), policy=trial["policy"], deployed=trial["deployed"])

    phase._manifest(args.manifest_out, jobs())


def _edge_vkt(path, run):
    if "edge_vkt_km" in run:
        return run["edge_vkt_km"]
    with gzip.open(path.with_suffix("") / "vkt.xml.gz", "rb") as stream:
        doc = ET.parse(stream)
    return {e.get("id"): float(e.get("sampledSeconds")) * float(e.get("speed", 0.)) / 1000
            for e in doc.iter("edge")}


def _panel(args, lock, meta):
    """Reduce full runner JSON immediately. Do not score a partial panel."""
    missing, failed, results, trials = [], [], {}, []
    baselines = {}
    city, root = meta["city"], args.runs_root
    has_city = (root / "runs" / "simultaneous").is_dir()
    if has_city:
        trials = list(_simultaneous(meta, lock))
    gaps = 0
    for site in [*meta["catchments"], *trials]:
        cid = site["corridor_id"]
        simultaneous = "policy" in site
        if not site["controlled_edges"]:
            continue
        arms = (site["strategy"],) if simultaneous else (BASE, *lock["arms"])
        net = None
        for arm, seed in product(arms, SEEDS):
            path = batch._run_path(root, cid, arm, seed)
            source = path
            try:
                if not path.exists() and path.with_suffix(".json.gz").is_file():
                    source = path.with_suffix(".json.gz")
                    with gzip.open(source, "rt", encoding="utf-8") as stream:
                        run = json.load(stream)
                else:
                    run = batch._read(path)
                if arm != BASE:
                    provenance = run.get("prospective_provenance")
                    if (not isinstance(provenance, dict)
                            or provenance.get("prediction_lock_sha256") != lock["predictions_sha256"]
                            or provenance.get("git_commit_sha") != args.git_commit_sha):
                        raise ValueError("Missing or mismatched prospective_provenance for treatment")
                identity = _audit(run, site, arm, seed, city, lock["fleet_profile"], meta["horizon"])
                pair = (site.get("baseline_id", cid), seed)
                if arm == BASE:
                    baselines[pair] = identity
                elif pair in baselines:
                    _check_pair(baselines[pair], identity)
                if city == "bologna":
                    trace = run["detector_telemetry"]
                    phases = trace["phases"] + trace["right_censored_phases"]
                    gaps += sum(p["termination"] == "GAP_OUT_CONFIRMED" for p in trace["phases"])
                    if not phases or any(p["tls_type"] != "static" for p in phases):
                        raise ValueError("Missing or nonstatic Bologna signal history")
                service = run["service_ledger"]
                traffic = dict(cdr=service["completed_demand_ratio"], time=service["total_travel_time_s"])
                if not 0 <= traffic["cdr"] <= 1 or not math.isfinite(traffic["time"]) or traffic["time"] <= 0:
                    raise ValueError("Invalid service measurements")
                co2 = {k: _co2(run, v) for k, v in TARGETS.items()}
                if not simultaneous:
                    co2["outside"] = _co2(run, "outside")
                    if arm == BASE:
                        vkt = _edge_vkt(path, run)
                        if any(not math.isfinite(vkt[e]) or vkt[e] < 0 for e in site["controlled_edges"]):
                            raise ValueError("Invalid baseline approach VKT")
                        traffic["vkt"] = vkt
                        if any(traffic["cdr"] != info["predictions"][cid]["seeds"][SEEDS.index(seed)]["cdr"]
                               for info in lock["arms"].values()):
                            raise ValueError("Baseline CDR differs from prediction lock")
                    else:
                        if "observations" not in run and net is None:
                            net = _network(meta, site)
                        traffic["collapse"] = _collapse(run, _observations(run, path, net, False))
                results[cid, arm, seed] = dict(traffic, **co2)
            except FileNotFoundError as exc:
                missing.append(str(exc.filename or path))
            except (ValueError, TypeError, KeyError, ZeroDivisionError, ET.ParseError,
                    OSError, EOFError, zlib.error) as exc:
                failed.append(dict(path=str(source), reason=f"{type(exc).__name__}: {exc}"))
    return results, trials, missing, failed, gaps


def _components(matrix):
    unseen = set(range(len(matrix)))
    groups = []
    while unseen:
        group = [min(unseen)]
        unseen.remove(group[0])
        for i in group:
            linked = sorted(j for j in unseen if matrix[i][j] > 0)
            group.extend(linked)
            unseen.difference_update(linked)
        groups.append(group)
    return groups


def _weights(groups, n, draws):
    """Rows are multiplicities. All seeds of a selected catchment travel together."""
    if len(groups) == 1:
        return np.empty((0, n))
    membership = np.zeros((len(groups), n))
    for k, group in enumerate(groups):
        membership[k, group] = 1
    rng = np.random.default_rng(RANDOM_SEED)
    counts = rng.multinomial(len(groups), np.full(len(groups), 1/len(groups)), size=draws)
    return counts @ membership


def _ci(values):
    finite = values[np.isfinite(values)]
    return np.percentile(finite, [2.5, 97.5]).tolist() if len(finite) else [None, None]


def _weighted_stats(w, y, predicted, scalar, events, scores):
    """Weighted midranks give the same ties as expanding a bootstrap sample."""
    n = w.sum(axis=1)

    def avg(x):
        return (w @ x) / n

    def ranks(x):
        return w @ ((x[:, None] < x[None, :]) + .5 * (x[:, None] == x[None, :])) - .5*n[:, None]

    a, b = ranks(y), ranks(predicted)
    den = np.sqrt((w*a*a).sum(axis=1) * (w*b*b).sum(axis=1))
    rho = np.divide((w*a*b).sum(axis=1), den, out=np.full(len(w), np.nan), where=den > 0)
    mae, zero, simple = avg(abs(y-predicted)), avg(abs(y)), avg(abs(y-scalar))

    def gain(other):
        return 100*(1 - np.divide(mae, other, out=np.full(len(w), np.nan), where=other > 0))

    stats = dict(spearman=rho, mae_kg=mae, mae_zero_kg=zero, mae_scalar_kg=simple,
                 mae_gain_vs_zero_pct=gain(zero), mae_gain_vs_scalar_pct=gain(simple))
    non_events = len(SEEDS) - events
    if events.sum() >= 3 and non_events.sum() >= 3:
        diff = scores[:, None] - scores[None, :]
        wins = (diff > 0) + .5*(diff == 0)
        pos, neg = w * events, w * non_events
        pairs = pos.sum(axis=1) * neg.sum(axis=1)
        stats["collapse_auroc"] = np.divide(((pos @ wins)*neg).sum(axis=1), pairs,
                                            out=np.full(len(w), np.nan), where=pairs > 0)
    return stats


def _gate(info, rows, target, weights, groups):
    keep = [i for i, row in enumerate(rows) if row["supported"]]
    n = len(keep)
    counts = sum(rows[i]["collapse_events"] for i in keep)
    result = dict(n_supported=n, n_collapse=counts, n_non_collapse=n*len(SEEDS)-counts,
                  n_corridors_with_collapse=sum(rows[i]["collapse_events"] > 0 for i in keep),
                  prediction_coverage=info["prediction_coverage"], deployed_coverage=info["deployed_coverage"],
                  collapse_auroc="insufficient_events_not_identified", passed=False)
    if not keep:
        return result
    data = [np.array([rows[i][field] for i in keep]) for field in
            (target, f"{target}_physical", f"{target}_scalar", "collapse_events", "collapse_score")]
    block_count = sum(bool(set(g).intersection(keep)) for g in groups)
    for name, w in weights.items():
        panel = w[:, keep]
        panel = panel[panel.sum(axis=1) > 0]
        metrics = _weighted_stats(np.vstack([np.ones(n), panel]), *data)
        result[name] = dict(prediction_coverage_ci95=_ci(w[:, keep].sum(axis=1) / w.sum(axis=1)))
        for key, values in metrics.items():
            result[key] = float(values[0]) if np.isfinite(values[0]) else None
            interval = _ci(values[1:]) if (n if name == "catchment_bootstrap" else block_count) > 1 else [None, None]
            result[name][key + "_ci95"] = interval
    low, high = result["overlap_cluster_bootstrap"]["spearman_ci95"]
    auc = result["collapse_auroc"]
    result.update(spearman_ci95_low=low, spearman_ci95_high=high, supported_clusters=block_count,
                  spearman_gate=low is not None and low > 0,
                  coverage_gate=result["prediction_coverage"] >= .8,
                  collapse_gate=None if isinstance(auc, str) else auc >= .85,
                  mae_gate=all(result[k] is not None and result[k] >= 35 for k in
                               ("mae_gain_vs_zero_pct", "mae_gain_vs_scalar_pct")))
    result["passed"] = (result["spearman_gate"] and result["coverage_gate"]
                        and result["mae_gate"] and result["collapse_gate"] is not False)
    return result


def _isolated(meta, lock, results):
    rows = {}
    for arm, info in lock["arms"].items():
        predictions = info["predictions"]
        for site in meta["catchments"]:
            cid = site["corridor_id"]
            base = [results[cid, BASE, s] for s in SEEDS]
            treat = [results[cid, arm, s] for s in SEEDS]
            p = predictions[cid]
            row = dict(city=meta["city"], corridor_id=cid, strategy=arm, supported=p["supported"],
                       collapse_score=p.get("collapse_score"), collapse_events=sum(r["collapse"] for r in treat),
                       baseline_cdr=mean(r["cdr"] for r in base), cdr=mean(r["cdr"] for r in treat),
                       travel_time_ratio=mean(a["time"]/b["time"] for a, b in zip(treat, base)))
            for key in ("certified", "random_withheld", "scalar_analytical_0_85", "scalar_coverage_matched",
                        "R_upper95", "scalar_upper95", "collapse_probability"):
                row[key] = p[key]
            for key in (*TARGETS, "outside"):
                deltas = [a[key]-b[key] for a, b in zip(treat, base)]
                row[key] = mean(deltas)
                if key == "catchment_complete":
                    row["adverse_tails_gt_150kg"] = sum(d > 150 for d in deltas)
                if key in TARGETS:
                    for model in ("physical", "scalar", "zero"):
                        pred = p[key][model]
                        row[f"{key}_{model}"] = pred["point_kg"] if pred else None
            rows[arm, cid] = row
    return rows


def _permutation(rows, info, target):
    """One-sided, lower CO2 is better. Also enumerate every size-K subset exactly."""
    values = {r["corridor_id"]: r[target] for r in rows}
    ids = sorted(values)
    k = info["K_cert"]
    observed = math.fsum(r[target] for r in rows if r["certified"])
    tol = 1e-12 * max(1., math.fsum(map(abs, values.values())))
    draws = _draws(ids, k, 1001)[1:]
    if draws[:100] != info["permutation_draws"]:
        raise ValueError("Withholding assignments differ from the lock")
    count = sum(math.fsum(values[c] for c in draw) <= observed + tol for draw in draws)
    # Meet in the middle: at most 2**12 sums per half for a city.
    left, right = ids[:len(ids)//2], ids[len(ids)//2:]
    exact = 0
    for j in range(max(0, k-len(right)), min(k, len(left))+1):
        a = np.array([math.fsum(values[c] for c in s) for s in combinations(left, j)])
        b = sorted(math.fsum(values[c] for c in s) for s in combinations(right, k-j))
        exact += int(np.searchsorted(b, observed + tol - a, side="right").sum())
    total = math.comb(len(ids), k)
    return dict(exact_p=exact/total, n_assignments=total, monte_carlo_p=(count+1)/1001, n_random=1000)


def _exposure(sites, results):
    """Each approach contributes its mean untreated distance once, even in a shared corridor."""
    owners = defaultdict(list)
    for i, site in enumerate(sites):
        for edge in site["controlled_edges"]:
            owners[edge].append(i)
    km = []
    membership = np.zeros((len(sites), len(owners)))
    for j, (edge, indices) in enumerate(owners.items()):
        km.append(mean(results[sites[i]["corridor_id"], BASE, s]["vkt"][edge] for i in indices for s in SEEDS))
        membership[indices, j] = 1
    # Apportion shared edges across their owners for resampling, preserving union totals.
    return membership * (np.array(km) / membership.sum(axis=0))


def _policy(rows, key, exposure, weights):
    n = len(rows)
    active = np.array([key is None or (key != "off" and r[key]) for r in rows])
    covered = exposure[:, exposure[active].sum(axis=0) > 0].sum()
    total = exposure.sum()
    values = dict(deployed_coverage=active.astype(float),
                  mean_cdr=np.array([r["cdr"] if flag else r["baseline_cdr"] for r, flag in zip(rows, active)]),
                  mean_travel_time_ratio=np.array([r["travel_time_ratio"] if flag else 1.
                                                   for r, flag in zip(rows, active)]))
    for zone, column in zip(("catchment", "outside", "system"), ("catchment_complete", "outside", "system_complete")):
        values[f"{zone}_co2_delta_kg"] = np.array([r[column] if flag else 0. for r, flag in zip(rows, active)])
    avoided = np.array([r["adverse_tails_gt_150kg"] if key != "off" and not flag else 0
                        for r, flag in zip(rows, active)])
    out = dict(n_eligible=n, n_deployed=int(active.sum()), avoided_adverse_tails_gt_150kg=int(avoided.sum()),
               covered_vkt_share=float(covered/total) if total else None,
               covered_vkt_km=float(covered))
    for field, vec in values.items():
        out[field] = float(vec.mean())
    for name, w in weights.items():
        sizes = w.sum(axis=1)
        out[name] = {k+"_ci95": _ci(w @ v / sizes) for k, v in values.items()}
        # Count a shared edge only when a deployed owner occurs in this draw.
        sampled = w @ exposure
        deployed = w[:, active] @ exposure[active] > 0
        distance = sampled.sum(axis=1)
        covered_km = (sampled * deployed).sum(axis=1)
        out[name].update(avoided_adverse_tails_gt_150kg_ci95=_ci(n * (w @ avoided) / sizes),
                         covered_vkt_share_ci95=_ci(np.divide(covered_km, distance,
                                                            out=np.full(len(w), np.nan), where=distance > 0)))
    return out


def _policies(meta, lock, rows, results, weights):
    sites = meta["catchments"]
    exposure = _exposure(sites, results)
    policies = {}
    for arm in lock["arms"]:
        panel = [rows[arm, site["corridor_id"]] for site in sites]
        if BASE not in policies:
            policies[BASE] = _policy(panel, "off", exposure, weights)
        policies[arm+"_everywhere"] = _policy(panel, None, exposure, weights)
        if arm not in CERTIFICATION_ARMS:
            continue
        for label, key in (("certified", "certified"), ("random_withheld", "random_withheld"),
                           ("scalar_certified", "scalar_coverage_matched"), ("scalar_analytical_0_85", "scalar_analytical_0_85")):
            policy = _policy(panel, key, exposure, weights)
            if key == "certified":
                policy["permutation"] = {target: _permutation(panel, lock["arms"][arm], target) for target in TARGETS}
                policy["permutation_p_value"] = policy["permutation"]["catchment_complete"]["exact_p"]
            policies[f"{label}_{arm}"] = policy
    return policies


def _city_trials(results, trials):
    if not trials:
        return {}
    out = {}
    city = trials[0]["corridor_id"]
    draws = np.random.default_rng(RANDOM_SEED).integers(0, len(SEEDS), (2000, len(SEEDS)))
    for trial in trials:
        arm, name = trial["strategy"], trial["policy"]
        if arm == BASE and trial["corridor_id"] != city:
            continue  # Matched subset baselines are used only by their paired treatments.
        panel = []
        for seed in SEEDS:
            base = results[trial.get("baseline_id", city), BASE, seed]
            run = results[trial["corridor_id"], arm, seed] if trial["controlled_edges"] else base
            delta = run["system_complete"] - base["system_complete"]
            isolated = sum(results[c, arm, seed]["system_complete"] - results[c, BASE, seed]["system_complete"]
                           for c in trial["deployed"])
            panel.append(dict(system_co2_kg=run["system_complete"], system_co2_delta_kg=delta,
                              cdr=run["cdr"], travel_time_s=run["time"], travel_time_ratio=run["time"]/base["time"],
                              sum_isolated_deltas_kg=isolated, non_additivity_gap_kg=delta-isolated))
        values = {key: np.array([r[key] for r in panel]) for key in panel[0]}
        item = {k: float(v.mean()) for k, v in values.items()}
        item.update(n_deployed=len(trial["deployed"]),
                    paired_seed_ci95={k: _ci(v[draws].mean(axis=1)) for k, v in values.items()})
        if arm == BASE:
            out[BASE] = item
        else:
            out.setdefault(arm, {})[name] = item
    return out


def _evaluate(args, summary):
    lock, meta = _locked(args)
    summary.update(city=meta["city"], locked_predictions_sha256=lock["predictions_sha256"],
                   git_commit_sha=args.git_commit_sha, focal_arms=list(lock["arms"]))
    results, trials, missing, failed, gaps = _panel(args, lock, meta)
    summary.update(n_runs=len(results), missing_runs=missing, integrity_failures=failed)
    if meta["city"] == "bologna":
        values = [r["Pi_4"] for info in lock["arms"].values() for p in info["predictions"].values()
                  for r in p["seeds"] if r["supported"]]
        summary["static_negative_control"] = dict(max_predicted_pi4=max(values, default=None),
                actuated_gap_out_events=gaps, passed=bool(values) and not any(values) and gaps == 0 and not missing and not failed)
        if any(values) or gaps:
            failed.append(dict(reason="Bologna static signal negative control failed"))
    table = []
    if failed or missing:
        summary["verdict"] = "INTEGRITY_HOLD" if failed else "INCOMPLETE_EVIDENCE"
    else:
        ids = [s["corridor_id"] for s in meta["catchments"]]
        groups = _components(meta["overlap_matrix"])
        weights = dict(catchment_bootstrap=_weights([[i] for i in range(len(ids))], len(ids), 2000),
                       overlap_cluster_bootstrap=_weights(groups, len(ids), 2000))
        rows = _isolated(meta, lock, results)
        table = list(rows.values())
        gates = {}
        for arm, info in lock["arms"].items():
            panel = [rows[arm, cid] for cid in ids]
            gates[arm] = {target: _gate(info, panel, target, weights, groups) for target in TARGETS}
        policies = _policies(meta, lock, rows, results, weights)
        for arm in CERTIFICATION_ARMS:
            if arm not in lock["arms"]:
                continue
            comparison = policies.get("certified_" + arm, {})
            if (comparison.get("n_deployed") != lock["arms"][arm]["K_cert"]
                    or set(comparison.get("permutation", {})) != set(TARGETS)):
                raise ValueError(f"Missing or inconsistent certification comparison for {arm}")
        passed = all(gate["passed"] for by_target in gates.values() for gate in by_target.values())
        summary.update(verdict="PREDICTION_GATES_PASS" if passed else "PREDICTION_GATES_NOT_MET",
                       prediction_gates=gates, n_bootstrap=2000, bootstrap_seed=RANDOM_SEED,
                       collapse_rule=lock["collapse_rule"],
                       overlap_clusters=[[ids[i] for i in group] for group in groups],
                       policy_estimand="Equal catchment mean of paired seed effects, zero for abstentions",
                       vkt_basis="Untreated scoring-window VKT over the union of eligible approach edges",
                       policies=policies,
                       simultaneous=_city_trials(results, trials))
    return table


def evaluate_stage2c(args):
    summary = dict(n_runs=0, missing_runs=[], integrity_failures=[])
    try:
        table = _evaluate(args, summary)
    except (ValueError, TypeError, KeyError, ET.ParseError, OSError, EOFError, zlib.error) as exc:
        table = []
        summary["verdict"] = "INTEGRITY_HOLD"
        summary["integrity_failures"].append(dict(reason=f"{type(exc).__name__}: {exc}"))
    with phase._atomic(args.out_table_csv) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table[0]) if table else ["city", "corridor_id", "strategy"])
        writer.writeheader()
        writer.writerows(table)
    return _write(args.out_summary, summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, func, *paths):
        cmd = commands.add_parser(name)
        cmd.set_defaults(func=func)
        for key in paths:
            cmd.add_argument("--"+key, type=Path, required=True)
        return cmd

    select = command("select-catchments", select_catchments, "net-xml", "sumocfg", "out-json")
    select.add_argument("--city", choices=CITIES, required=True)
    select.add_argument("--n-catchments", type=int, required=True)
    select.add_argument("--seed", type=int, default=RANDOM_SEED)
    select.add_argument("--warmup-s", type=int, default=0)
    for key in ("scoring-start-s", "scoring-end-s", "clearance-end-s"):
        select.add_argument("--"+key, type=int)
    base = command("build-baseline-manifest", build_baseline_manifest, "catchments-meta", "out-root", "manifest-out")
    base.add_argument("--fleet-profile", default="default", choices=runner.FLEET_PROFILES)
    fit = command("fit-dev-model", fit_dev_model, "qualification-json")
    source = fit.add_mutually_exclusive_group(required=True)
    source.add_argument("--berlin-summary", type=Path)
    source.add_argument("--berlin-runs-root", type=Path)
    fit.add_argument("--out-json", type=Path, default=Path("STAGE2C_DEV_MODEL.json"))
    freeze = command("freeze-predictions", freeze_predictions, "dev-model", "catchments-meta", "baseline-runs-root",
                     "qualification-json", "out-json")
    freeze.add_argument("--focal-arms", nargs="+", choices=ARMS, default=ARMS)
    jobs = command("build-treatment-manifest", build_treatment_manifest, "locked-predictions", "catchments-meta",
                   "out-root", "manifest-out")
    jobs.add_argument("--git-commit-sha", required=True)
    jobs.add_argument("--include-simultaneous", action="store_true")
    evaluate = command("evaluate-stage2c", evaluate_stage2c, "locked-predictions", "catchments-meta", "runs-root",
                       "out-summary", "out-table-csv")
    evaluate.add_argument("--git-commit-sha", required=True)
    args = parser.parse_args(argv)
    result = args.func(args)
    if args.command == "evaluate-stage2c":
        print(result["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
