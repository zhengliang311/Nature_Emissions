#!/usr/bin/env python3
"""Stage 2A/B. Build assets, then manifests, then run disjoint [start,end) slices.

Use the same --out-root for build-chain-assets and both Stage 2A builders.
run-stage2a-shard materializes demand and detector output only in worker scratch.
Berlin uses v8_3 run-shard and retains a compressed lane measurement per run.
Pass all completed --manifests to evaluate-stage2ab. Paths are for the execution host.

Each surface block has one no-advice, unexpanded reference shared by both axes,
16 controller treatments and eight imposed expansions. Each hysteresis realization
contains both branches. Cycles denote 90 s clock bins even under actuation.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
from copy import deepcopy
from itertools import islice, product
from pathlib import Path
from statistics import mean

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
if sys.argv[1:2] == ["run-stage2a-shard"]:
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[key] = "1"

from scripts.stage11_v8_route_d import v8_2_catchment_observer_and_runner as runner
from scripts.stage11_v8_route_d import v8_3_batch_worker_and_tournament as batch

CHAINS = (3, 6, 12)
MODES = ("static", "actuated")
DEMAND = tuple(i / 100 for i in range(70, 131, 6))
PENETRATION = tuple(i / 8 for i in range(9))
EXPANSION = tuple(i / 40 for i in range(9))
BERLIN_D = (.75, .85, .95, 1., 1.05, 1.15)
BERLIN_P = (0., .2, .4, .6, .8, 1.)
FOCAL = "glidepath_ead_v8"
CYCLE = 90
X0 = .85
SAT_HEADWAY = 2.
# Saturated three-signal static throughputs at 0.5 s were 1679 and 721 veh/h
# per direction (1800 s after warmup). Nominal demands are 1428 and 612.
TAU = 1.3
UP = tuple(round(.70 + .55 * i / 29, 8) for i in range(30))
RAMP = UP + UP[::-1] + (.70,) * 30
COMMON = dict(step_length=.5, time_to_teleport=-1, fleet_profile="berlin_2022_official")
HORIZON = dict(warmup_s=360, scoring_start_s=360, scoring_end_s=2160, clearance_end_s=3060)


@contextmanager
def _atomic(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp.{os.getpid()}")
    try:
        with tmp.open("w", encoding="utf-8", newline="") as stream:
            yield stream
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _dump(obj, stream):
    json.dump(obj, stream, allow_nan=False, separators=(",", ":"))
    stream.write("\n")


def _xml(path, root):
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def _geometry(n, tmp):
    nodes, edges, links = map(ET.Element, ("nodes", "edges", "connections"))

    def node(name, x, y, kind="priority"):
        ET.SubElement(nodes, "node", id=name, x=str(x * 250), y=str(y * 250), type=kind)

    def road(name, a, b, lanes):
        ET.SubElement(edges, "edge", {"id": name, "from": a, "to": b, "numLanes": str(lanes),
                                     "speed": "13.89", "priority": str(lanes)})

    def link(a, b, lane):
        ET.SubElement(links, "connection", {"from": a, "to": b, "fromLane": str(lane), "toLane": str(lane)})

    for i in range(n + 2):
        node(f"J{i}", i, 0, "traffic_light" if 0 < i <= n else "priority")
    for i in range(n + 1):
        road(f"E{i}", f"J{i}", f"J{i+1}", 2)
        road(f"W{i}", f"J{i+1}", f"J{i}", 2)
    for i in range(1, n + 1):
        for lane in range(2):
            link(f"E{i-1}", f"E{i}", lane)
            link(f"W{i}", f"W{i-1}", lane)
        for direction, opposite, y in (("N", "S", 1), ("S", "N", -1)):
            node(f"{direction}{i}", i, y)
            road(f"{direction}{i}in", f"{opposite}{i}", f"J{i}", 1)
            road(f"{direction}{i}out", f"J{i}", f"{direction}{i}", 1)
            link(f"{direction}{i}in", f"{direction}{i}out", 0)
    for name, data in (("n", nodes), ("e", edges), ("c", links)):
        _xml(tmp / f"{name}.xml", data)
    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "-x", "c.xml",
                    "--no-turnarounds", "-o", "chain.net.xml"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
    return ET.parse(tmp / "chain.net.xml").getroot()


def _signals(net, mode):
    additional = ET.Element("additional")
    actuated = mode == "actuated"
    for logic in net.findall("tlLogic"):
        tls = logic.get("id")
        incoming = {int(c.get("linkIndex")): c.get("from") + "_" + c.get("fromLane")
                    for c in net.findall(f"connection[@tl='{tls}']")}
        main = [incoming[i][0] in "EW" for i in range(len(incoming))]
        if len(main) != 6 or sum(main) != 4:
            raise ValueError(f"Unexpected through movements at {tls}")
        logic[:] = []
        logic.set("type", mode)
        logic.set("offset", "0")
        for arterial, green in ((True, 42), (False, 36)):
            for color, duration in (("G", green), ("y", 3), ("r", 3)):
                state = "".join(color if flag == arterial else "r" for flag in main)
                bounds = dict(minDur="12", maxDur="52") if actuated and color == "G" else {}
                ET.SubElement(logic, "phase", duration=str(duration), state=state, **bounds)
        if actuated:
            ET.SubElement(logic, "param", key="max-gap", value="3.0")
            ET.SubElement(logic, "param", key="detector-gap", value="2.0")
            # SUMO binds custom E1 loops only in programs loaded after the loops.
            program = deepcopy(logic)
            program.set("programID", "loops")
            for lane in incoming.values():
                detector = f"call_{lane}"
                ET.SubElement(additional, "inductionLoop", id=detector, lane=lane,
                              pos="-27.78", period="90", file="NUL")
                ET.SubElement(program, "param", key=lane, value=detector)
            additional.append(program)
    return additional


def build_chain_assets(root, chains=CHAINS):
    root = Path(root).resolve() / "chains"
    for n in chains:
        with tempfile.TemporaryDirectory() as tmp:
            geometry = _geometry(n, Path(tmp))
        for mode in MODES:
            folder = root / f"chain{n}_{mode}"
            folder.mkdir(parents=True, exist_ok=True)
            net = deepcopy(geometry)
            _xml(folder / "signals.add.xml", _signals(net, mode))
            _xml(folder / "chain.net.xml", net)


def _assets(root, n, mode):
    folder = Path(root).resolve() / "chains" / f"chain{n}_{mode}"
    path = folder / "chain.net.xml"
    controlled = [f"E{i}" for i in range(n)] + [f"W{i+1}" for i in range(n)]
    mask = runner.build_frozen_catchment(path, controlled)
    return dict(net_xml=str(path), controlled_edges=controlled,
                expected_catchment_sha256=mask["catchment_sha256"])


def generate_routes(path, n, d, seed, duration_s, p=0., epsilon=0., ramp_profile=None):
    """Independent piecewise Poisson streams. A profile lists absolute multipliers per cycle."""
    if not (0 <= epsilon <= .20 and 0 <= p <= 1 and d > 0):
        raise ValueError("Invalid expansion, penetration or demand")
    routes = ET.Element("routes")
    for name, tau in (("passenger", TAU), ("equipped", TAU * (1 + epsilon))):
        ET.SubElement(routes, "vType", id=name, tau=str(tau), vClass="passenger",
                      length="5", minGap="2.5", speedDev="0", maxSpeed="13.89")
    streams = {"E": [f"E{i}" for i in range(n+1)], "W": [f"W{i}" for i in reversed(range(n+1))]}
    for i in range(1, n+1):
        for direction in ("N", "S"):
            name = f"{direction}{i}"
            streams[name] = [name + "in", name + "out"]
    events = []
    if ramp_profile is None:
        ramp_profile = [d] * math.ceil(duration_s / CYCLE)
    if len(ramp_profile) != math.ceil(duration_s / CYCLE) or min(ramp_profile) <= 0:
        raise ValueError("Expected a positive rate per demand cycle")
    for name, edges in streams.items():
        ET.SubElement(routes, "route", id=name, edges=" ".join(edges))
        # X0 of 2 lanes x 42 s or 1 lane x 36 s per 90 s at saturation.
        nominal = X0 * (84 if name in ("E", "W") else 36) / (CYCLE * SAT_HEADWAY)
        for k, level in enumerate(ramp_profile):
            rng = random.Random(f"{seed}:{name}:{k}")
            t, stop = k * CYCLE, min((k+1) * CYCLE, duration_s)
            j = 0
            while (t := t + rng.expovariate(nominal * level)) < stop:
                events.append((int(t * 1000), f"{name}.{k}.{j}", name))
                j += 1
    for ms, vid, name in sorted(events):
        expanded = epsilon and (p == 1 or runner._det_u01(f"eq:{seed}:{vid}") < p)
        ET.SubElement(routes, "vehicle", id=vid, type="equipped" if expanded else "passenger",
                      route=name, depart=f"{ms / 1000:.3f}", departLane="free", departSpeed="max")
    _xml(path, routes)
    return len(events)


def stage2a_jobs(root, seeds, focal=FOCAL, hysteresis=False, expansion_p=1., chains=CHAINS, modes=MODES):
    root = Path(root).resolve()
    if focal in ("grg_v8", "no_eco") or not 0 < expansion_p <= 1:
        raise ValueError("Require a distinct focal arm and 0 < expansion penetration <= 1")
    for n, mode in product(chains, modes):
        cid = f"chain{n}_{mode}"
        config = {**COMMON, **HORIZON, **_assets(root, n, mode)}
        if hysteresis:
            config.update(scoring_end_s=360 + len(RAMP)*CYCLE, clearance_end_s=1260 + len(RAMP)*CYCLE)

        def make(axis, seed, d, strategy, p, epsilon=0., initial=None):
            job_id = f"{cid}_{axis}_{strategy}_s{seed}_d{d}_p{p}_e{epsilon}"
            if initial:
                job_id += "_" + initial
            out = root / "runs" / cid / f"s{seed}" / (job_id + ".json")
            cfg = dict(config, strategy=strategy, penetration=p, seed=seed, out_json=str(out))
            return dict(job_id=job_id, corridor_id=cid, n=n, mode=mode, axis=axis, d=d, p=p,
                        epsilon=epsilon, initial=initial, cfg=cfg)

        for seed in seeds:
            if hysteresis:
                for initial, arm in product(("free", "pre_congested"), ("no_eco", focal, "grg_v8")):
                    yield make("hysteresis", seed, .70, arm, float(arm != "no_eco"), initial=initial)
                continue
            for d in DEMAND:
                yield make("baseline", seed, d, "no_eco", 0.)
                for p, arm in product(PENETRATION[1:], (focal, "grg_v8")):
                    yield make("penetration", seed, d, arm, p)
                for eps in EXPANSION[1:]:
                    yield make("epsilon", seed, d, "no_eco", expansion_p, eps)


def _manifest(path, jobs):
    count = 0
    with _atomic(path) as stream:
        for job in jobs:
            _dump(job, stream)
            count += 1
    print(f"{path} jobs={count}")


def _lanes(net):
    incoming = set()
    receiving = set()
    for move in net["movement_map"].values():
        incoming.add(move["from_lane"])
        receiving.update(m["to_lane"] for m in (move, *move.get("alternatives", [])))
    return incoming, receiving


def _measurements(folder, net, cfg, ramp=False):
    folder.mkdir(parents=True, exist_ok=True)
    root = ET.Element("additional")
    start, end = cfg["scoring_start_s"], cfg["scoring_end_s"]
    period = CYCLE if ramp else math.gcd(cfg["warmup_s"], end - start)
    for lane in sorted(set.union(*_lanes(net))):
        ET.SubElement(root, "laneAreaDetector", id="s2_" + lane, lane=lane, pos="0",
                      endPos=str(net["lane_lengths"][lane]), period=str(period), file="storage.xml.gz")
    if ramp:
        ET.SubElement(root, "edgeData", id="cycle_co2", type="emissions", withInternal="true",
                      begin=str(start), end=str(end), period=str(CYCLE), file="cycles.xml",
                      edges=" ".join(sorted(net["catchment_2c_edges"])))
    path = folder / "observe.add.xml"
    _xml(path, root)
    return str(path)


def _observations(folder, net, run):
    window = run["fixed_window"]
    start, end = window["start_s"], window["end_s"]
    incoming, receiving = _lanes(net)
    peak, arrivals = defaultdict(int), Counter()
    covered = Counter()
    with gzip.open(folder / "storage.xml.gz", "rb") as f:
        for _, item in ET.iterparse(f):
            if item.tag != "interval":
                continue
            begin, stop = float(item.get("begin")), float(item.get("end"))
            if begin >= start and stop <= end:
                lane = item.get("id")[3:]
                peak[lane] = max(peak[lane], int(item.get("maxVehicleNumber")))
                arrivals[lane] += int(item.get("nVehEntered"))
                covered[lane] += stop - begin
            item.clear()
    if any(covered[lane] != end - start for lane in incoming | receiving):
        raise ValueError("Incomplete E2 coverage of the scoring window")

    def occupancy(lanes):
        return max(peak[lane] / net["lane_storage_slots"][lane] for lane in lanes)

    # Count an approach lane once even when several turns have green.
    core = net["core_lanes"] & incoming
    links = defaultdict(lambda: defaultdict(set))
    for lane, tid, index in net["movement_map"]:
        if lane in core:
            links[tid][lane].add(index)
    green = nominal = 0.
    phases = run["detector_telemetry"]
    actuated = False
    plans = {}
    for phase in (*phases["phases"], *phases["right_censored_phases"]):
        dt = min(end, phase.get("end_s", end)) - max(start, phase["start_s"])
        if dt <= 0:
            continue
        actuated |= phase["tls_type"] == "actuated"
        tid = phase["tl_id"]
        def served(state):
            return sum(any(state[i] in "Gg" for i in indices) for indices in links[tid].values())

        green += dt * served(phase["state"])
        # Nominal lane-green share of the fixed plan at the same junction.
        # The chain's additional "loops" program has the same nominal plan as "0".
        key = (tid, phase["program"])
        if key not in plans:
            programs = net["tls_programs"][tid]
            program = programs["0" if phase["program"] == "loops" else phase["program"]]
            plan = program["phases"]
            plans[key] = (sum(p["duration"] * served(p["state"]) for p in plan)
                          / sum(p["duration"] for p in plan))
        nominal += dt * plans[key]
    if not actuated:
        nominal = green
    return dict(Pi_2=occupancy(incoming), Pi_3=occupancy(receiving), actuated=actuated,
                A_observed=sum(arrivals[lane] for lane in core), green_service=green / SAT_HEADWAY,
                S_H=nominal / SAT_HEADWAY, Pi_4=1-green/nominal if actuated else 0.)


def _cycle_data(folder, window):
    bins = window["mfd_30s_series"]
    intervals = ET.parse(folder / "cycles.xml").findall("interval")
    if len(bins) != 3 * len(RAMP) or len(intervals) != len(RAMP):
        raise ValueError("Incomplete ramp")
    cycles = []
    for k, (d, interval) in enumerate(zip(RAMP, intervals)):
        begin = window["start_s"] + k*CYCLE
        rows = bins[3*k:3*k+3]
        if (float(interval.get("begin")) != begin or float(interval.get("end")) != begin+CYCLE
                or [r["t_s"] for r in rows] != [begin+30, begin+60, begin+90]):
            raise ValueError("Misaligned MFD and emissions clocks")
        cycles.append(dict(cycle=k+1, d=d, branch="up" if k < 30 else "down" if k < 60 else "recovery",
                           queue=mean(r["N_halting"] + r["W_uninserted"] for r in rows),
                           co2_kg=sum(float(e.get("CO2_abs")) for e in interval) * 1e-6))
    return cycles


def run_chain(job):
    """Run one V8 realization, retaining only the measurements used by Stage 2."""
    cfg = job["cfg"].copy()
    cfg.pop("out_json")
    ramp = job["axis"] == "hysteresis"
    profile = None
    if ramp:
        preload = .70 if job["initial"] == "free" else 1.60
        profile = (preload,) * (cfg["warmup_s"] // CYCLE) + RAMP
    net = runner.build_frozen_catchment(cfg["net_xml"], cfg["controlled_edges"])
    with tempfile.TemporaryDirectory(prefix="stage2_") as tmp:
        folder = Path(tmp)
        generate_routes(folder / "cars.rou.xml", job["n"], job["d"], cfg["seed"], cfg["scoring_end_s"],
                        job["p"], job["epsilon"], profile)
        settings = ET.Element("configuration")
        inputs = ET.SubElement(settings, "input")
        ET.SubElement(inputs, "net-file", value=cfg["net_xml"])
        ET.SubElement(inputs, "route-files", value="cars.rou.xml")
        ET.SubElement(inputs, "additional-files", value=str(Path(cfg["net_xml"]).with_name("signals.add.xml")))
        _xml(folder / "case.sumocfg", settings)
        cfg.update(sumocfg=str(folder / "case.sumocfg"),
                   extra_additional_files=[_measurements(folder, net, cfg, ramp)])
        run = runner.run_v8_simulation(cfg)
        obs = _observations(folder, net, run)
        phases = run.pop("detector_telemetry")["phases"]
        if job["mode"] == "actuated" and not all(
                phase["program"] == "loops" and phase["detector_source"] == "native_inductloop"
                for phase in phases):
            raise ValueError("Custom actuated loops were not active")
        if ramp:
            run["cycles"] = _cycle_data(folder, run["fixed_window"])
    for name in runner.WINDOWS:
        w = run[name]
        keep = ("start_s", "end_s", "service_ledger", "emissions_live", "mfd_anomalies_count")
        compact = {key: w[key] for key in keep}
        compact["reconciliation"] = {"within_0_2_percent": w["reconciliation"]["within_0_2_percent"]}
        if name == "fixed_window" and ramp:
            compact["mfd_30s_series"] = w["mfd_30s_series"]
        run[name] = compact
    return dict(run, observations=obs, job=job)


def _execute(job):
    start = time.monotonic()
    out = Path(job["cfg"]["out_json"])
    try:
        try:
            run = batch._read(out)
        except (FileNotFoundError, json.JSONDecodeError):
            run = None
        if isinstance(run, dict) and batch.RESULT_KEYS <= run.keys():
            if run.get("job") != job:
                raise ValueError(f"Existing result belongs to a different job: {out}")
            if "observations" in run and (job["axis"] != "hysteresis" or len(run.get("cycles", [])) == len(RAMP)):
                return batch._progress(job, "skipped_existing", time.monotonic()-start, run)
        run = run_chain(job)
        with _atomic(out) as f:
            _dump(run, f)
        return batch._progress(job, "ok", time.monotonic()-start, run)
    except Exception as exc:
        return batch._progress(job, "failed", time.monotonic()-start, error=f"{type(exc).__name__}: {exc}")


def run_stage2a_shard(args):
    batch._single_thread()
    if not 0 <= args.start <= args.end or args.workers < 1:
        raise ValueError("Expected 0 <= start <= end and at least one worker")
    with args.manifest.open(encoding="utf-8") as f:
        jobs = [json.loads(line) for line in islice(f, args.start, args.end)]
    counts = Counter()
    progress = args.progress_jsonl or args.manifest.with_suffix(f".{args.start}-{args.end}.progress.jsonl")
    progress.parent.mkdir(parents=True, exist_ok=True)
    with progress.open("a", encoding="utf-8") as log:
        def record(row):
            counts[row["status"]] += 1
            _dump(row, log)
            log.flush()
            if row["error"]:
                print(row["job_id"], row["error"], file=sys.stderr, flush=True)

        if args.workers == 1:
            for job in jobs:
                record(_execute(job))
        else:
            with ProcessPoolExecutor(max_workers=args.workers) as pool:
                pending = {pool.submit(_execute, job): job for job in jobs}
                for future in as_completed(pending):
                    try:
                        row = future.result()
                    except Exception as exc:
                        row = batch._progress(pending[future], "failed", None, error=str(exc))
                    record(row)
    print(f"SHARD_DONE total={len(jobs)} ok={counts['ok']} skipped={counts['skipped_existing']} "
          f"failed={counts['failed']}")
    return int(counts["failed"] > 0)


def _cohort(source, begin, end):
    """Read the Berlin warmup and scored schedule once. Retain type, route and flow definitions."""
    definitions, scheduled = [], []
    with (gzip.open if source.suffix == ".gz" else open)(source, "rb") as f:
        events = ET.iterparse(f, events=("start", "end"))
        _, root = next(events)
        depth = 0
        for event, item in events:
            if event == "start":
                depth += 1
                continue
            depth -= 1
            if depth:
                continue
            if item.tag in ("vehicle", "trip", "person", "container"):
                if begin <= float(item.get("depart")) < end:
                    scheduled.append(item)
            elif item.tag == "flow":
                scheduled.append(item)
            else:
                definitions.append(item)
            root.clear()
    return definitions, scheduled


def _departure(item):
    return float(item.get("begin", "0") if item.tag == "flow" else item.get("depart"))


def scale_passengers(cohort, passenger_types, d, seed, begin, end):
    """Use nested, exact-size samples. Keep public transport and other classes unchanged."""
    definitions, scheduled = cohort
    passenger = [v for v in scheduled if v.tag in ("vehicle", "trip")
                 and v.get("type", "DEFAULT_VEHTYPE") in passenger_types]
    rng = random.Random(seed)
    rng.shuffle(passenger)
    delta = round(d * len(passenger)) - len(passenger)
    remove = set(passenger[:-delta]) if delta < 0 else set()
    rows = [item for item in scheduled if item not in remove]
    for original in passenger[:max(0, delta)]:
        clone = deepcopy(original)
        t = _departure(original)
        offset = rng.uniform(.5, 2)
        if t + offset >= end or (t - offset >= begin and rng.random() < .5):
            offset *= -1
        clone.set("depart", f"{t + offset:.3f}")
        clone.set("id", original.get("id") + ".stage2clone")
        rows.append(clone)
    root = ET.Element("routes")
    root.extend(definitions)
    root.extend(sorted(rows, key=_departure))
    return root


def berlin_jobs(root, sumocfg, net_xml, controlled_edges, seeds, horizon, focal=FOCAL,
                corridor_id="berlin_mitte"):
    root, source = Path(root).resolve(), Path(sumocfg).resolve()
    config = ET.parse(source).getroot()
    net_file = config.find(".//net-file")
    path = Path(net_xml).resolve() if net_xml else (source.parent / net_file.get("value")).resolve()
    net_file.set("value", str(path))
    output = config.find("output")
    if output is not None:
        config.remove(output)
    more = config.find(".//additional-files")
    if more is not None:
        more.set("value", ",".join(str((source.parent / s.strip()).resolve()) for s in more.get("value").split(",")))
    routes = config.find(".//route-files")
    start = horizon["scoring_start_s"] - horizon["warmup_s"]
    end = horizon["scoring_end_s"]
    if not 0 <= start <= horizon["scoring_start_s"] < end <= horizon["clearance_end_s"]:
        raise ValueError("Invalid Berlin schedule")
    cohorts = [_cohort(source.parent / s.strip(), start, end) for s in routes.get("value").split(",")]
    passenger = {"DEFAULT_VEHTYPE"} | {item.get("id") for definitions, _ in cohorts for item in definitions
                                       if item.tag == "vType" and item.get("vClass", "passenger") == "passenger"}
    if not any(v.tag in ("vehicle", "trip") and v.get("type", "DEFAULT_VEHTYPE") in passenger
               for _, scheduled in cohorts for v in scheduled):
        raise ValueError("No scheduled passengers in the specified Berlin horizon")
    net = runner.build_frozen_catchment(path, controlled_edges)
    mode = "actuated" if any(logic["type"] == "actuated" for programs in net["tls_programs"].values()
                             for logic in programs.values()) else "static"
    for d, seed in product(BERLIN_D, seeds):
        cohort_dir = root / "berlin" / corridor_id / f"d{d}_s{seed}"
        cohort_dir.mkdir(parents=True, exist_ok=True)
        names = []
        for i, cohort in enumerate(cohorts):
            scaled = scale_passengers(cohort, passenger, d, seed, start, end)
            names.append(f"schedule{i}.rou.xml.gz")
            with gzip.GzipFile(cohort_dir / names[-1], "wb", compresslevel=2, mtime=0) as f:
                _xml(f, scaled)
        routes.set("value", ",".join(names))
        cfg_path = cohort_dir / "case.sumocfg"
        _xml(cfg_path, config)
        for p in BERLIN_P:
            folder = cohort_dir / f"p{p}"
            cfg = dict(COMMON, **horizon, sumocfg=str(cfg_path), net_xml=str(path),
                       controlled_edges=controlled_edges, expected_catchment_sha256=net["catchment_sha256"],
                       strategy=focal if p else "no_eco", penetration=p, seed=seed,
                       out_json=str(folder / "result.json"))
            cfg["extra_additional_files"] = [_measurements(folder, net, cfg)]
            yield dict(job_id=f"{corridor_id}_d{d}_p{p}_s{seed}", corridor_id=corridor_id, mode=mode,
                       axis="berlin", d=d, p=p, epsilon=0., cfg=cfg)


def _platoon_responses(path):
    """Typical within-platoon headway change. The median limits the influence of inter-green gaps."""
    from statistics import median
    by_arm = defaultdict(list)
    for case in batch._read(path)["cases"]:
        if case["demand"] > 1 and case["passed"]:
            by_arm[case["strategy"]].extend(case["discharge_headways_s"])
    h0 = median(by_arm["no_eco"])
    return {arm: median(values) / h0 - 1 for arm, values in by_arm.items()}


def observables(A, S_H, S_logic, Pi_2, Pi_3, mode):
    if min(S_H, S_logic) <= 0:
        raise ValueError("Positive service opportunities required")
    pi1 = A / S_H
    pi4 = 0. if mode == "static" else (S_H - S_logic) / S_H
    load = pi1 / (1 - pi4)
    return dict(A=A, S_H=S_H, S_logic=S_H if mode == "static" else S_logic, Pi_1=pi1,
                Pi_2=Pi_2, Pi_3=Pi_3, Pi_4=pi4, X_eff=load, R=max(load, Pi_2, Pi_3))


def _read_runs(manifests):
    seen = set()
    berlin_net = None
    for manifest in manifests:
        with Path(manifest).open(encoding="utf-8") as stream:
            for line in stream:
                job = json.loads(line)
                cfg = job["cfg"]
                key = job["job_id"]
                if key in seen:
                    raise ValueError(f"Duplicate job: {key}")
                seen.add(key)
                out = Path(cfg["out_json"])
                run = batch._read(out)
                if (run["seed"] != cfg["seed"] or run["strategy"] != cfg["strategy"]
                        or run["penetration"] != job["p"]
                        or run["catchment_sha256"] != cfg["expected_catchment_sha256"]
                        or run["fixed_window"]["start_s"] != cfg["scoring_start_s"]
                        or run["fixed_window"]["end_s"] != cfg["scoring_end_s"]):
                    raise ValueError(f"Mismatched result: {key}")
                if job["axis"] == "berlin":
                    if berlin_net is None or berlin_net["catchment_sha256"] != run["catchment_sha256"]:
                        berlin_net = runner.build_frozen_catchment(cfg["net_xml"], cfg["controlled_edges"])
                    obs = _observations(out.parent, berlin_net, run)
                else:
                    if run["job"] != job:
                        raise ValueError(f"Mismatched Stage 2A input: {key}")
                    obs = run["observations"]
                service = run["service_ledger"]
                collapse = (service["completed_demand_ratio"] < .9 or
                            service["unfinished_running_end"] + service["uninserted_waiting_end"]
                            > .1 * service["cohort_due_count"])
                reconciled = all(run[w]["reconciliation"]["within_0_2_percent"] is True
                                 and not run[w]["mfd_anomalies_count"] for w in runner.WINDOWS)
                yield dict(corridor_id=job["corridor_id"], axis=job["axis"], mode=job["mode"],
                           seed=cfg["seed"], strategy=cfg["strategy"], p=job["p"], d=job["d"],
                           epsilon=job["epsilon"], obs=obs, initial=job.get("initial"),
                           mask=run["catchment_sha256"], cycles=run.get("cycles"),
                           co2_kg=run["complete_clearance"]["emissions_live"]["catchment_total"]["co2_kg"],
                           completed=service["completed_demand_ratio"], collapse=collapse, reconciled=reconciled,
                           collisions=service["collisions_total"], teleports=service["teleports_total"])


def _pair_key(row):
    return row["corridor_id"], row["mode"], row["seed"], row["d"]


def _surface_row(row, base, responses):
    if row["mask"] != base["mask"]:
        raise ValueError("Unpaired catchment masks")
    ref, obs = base["obs"], row["obs"]
    # The analytical surface uses only reference signal exposure and storage.
    # Observed treatment feedback and peaks are separate diagnostics.
    d, p = row["d"], row["p"]
    epsilon = row["epsilon"] if row["axis"] == "epsilon" else responses[row["strategy"]]
    sh = ref["S_H"]
    arrivals = sh * X0 * d if row["axis"] != "berlin" else ref["A_observed"]
    factor = 1 + p*epsilon
    mode = "actuated" if ref["actuated"] else "static"
    groups = observables(arrivals, sh/factor, ref["green_service"]/factor, ref["Pi_2"], ref["Pi_3"], mode)
    measured = observables(arrivals, sh/factor, obs["green_service"]/factor, obs["Pi_2"], obs["Pi_3"], mode)
    x0 = arrivals / sh / d
    valid = all(r["reconciled"] and not r["collisions"] and not r["teleports"] for r in (row, base))
    return dict(corridor_id=row["corridor_id"], mode=mode, axis=row["axis"], strategy=row["strategy"],
                d=d, p=p, epsilon=row["epsilon"], seed=row["seed"], headway_change=epsilon, X0=x0,
                **groups, d_crit_service=(1-groups["Pi_4"])/(x0*factor) if x0 else None,
                observed_Pi_2=obs["Pi_2"], observed_Pi_3=obs["Pi_3"], observed_Pi_4=measured["Pi_4"],
                observed_R=measured["R"], A_observed=obs["A_observed"], collapse=row["collapse"],
                completed=row["completed"], collisions=row["collisions"], teleports=row["teleports"],
                reconciled=row["reconciled"], valid_pair=valid, co2_kg=row["co2_kg"],
                delta_co2_kg=row["co2_kg"]-base["co2_kg"])


def _crossing(ds, values, reversal=False):
    """First upward crossing, or first genuine sign reversal. Never extrapolate."""
    for i, (a, b) in enumerate(zip(values, values[1:])):
        if a < 0 <= b or (reversal and a > 0 >= b):
            if reversal and b == 0:
                after = next((x for x in values[i+2:] if x), 0)
                if after*a >= 0:
                    continue
            return ds[i] - a*(ds[i+1]-ds[i])/(b-a)
    return None


def _grid_position(ds, x):
    for i, high in enumerate(ds[1:]):
        if x <= high:
            return i + (x - ds[i]) / (high - ds[i])
    raise ValueError("Outside the grid")


def boundary_gate(grid):
    slices = defaultdict(lambda: defaultdict(list))
    for row in grid:
        key = tuple(row[k] for k in ("corridor_id", "mode", "axis", "strategy", "p", "epsilon"))
        slices[key][row["d"]].append(row)
    results = []
    for key, cells in sorted(slices.items()):
        ds = sorted(cells)
        panel = [sorted(r["seed"] for r in cells[d]) for d in ds]
        if any(s != panel[0] or len(s) != len(set(s)) for s in panel):
            raise ValueError(f"Unbalanced seed panel: {key}")
        valid = all(r["valid_pair"] for rows in cells.values() for r in rows)
        loads = [mean(r["R"] for r in cells[d]) for d in ds]
        probabilities = [mean(r["collapse"] for r in cells[d]) for d in ds]
        carbon = [mean(r["delta_co2_kg"] for r in cells[d]) for d in ds]
        analytic = _crossing(ds, [r-1 for r in loads]) if loads[0] < 1 else None
        emp = next((d for d, prob in zip(ds, probabilities) if prob >= .5), None) if probabilities[0] < .5 else None
        zero = _crossing(ds, carbon, True)
        reason = None
        if ds != list(BERLIN_D if key[2] == "berlin" else DEMAND):
            reason = "incomplete_demand_grid"
        elif not valid:
            reason = "invalid_pair"
        elif probabilities[0] >= .5:
            reason = "collapse_at_lower_limit"
        elif emp is None:
            reason = "no_observed_onset"
        # An unbracketed prediction cannot remove an observed onset from the denominator.
        error = (abs(_grid_position(ds, analytic)-_grid_position(ds, emp))
                 if analytic is not None and emp is not None else None)
        cid, mode, axis, strategy, p, epsilon = key
        results.append(dict(corridor_id=cid, mode=mode, axis=axis, strategy=strategy, p=p, epsilon=epsilon,
                            seeds=len(panel[0]), demand=ds, R=loads, collapse_probability=probabilities,
                            delta_co2_kg=carbon, d_crit_anal=analytic, d_crit_emp=emp, d_zero_CO2=zero,
                            supported=reason is None, unsupported_reason=reason, error_grid_steps=error,
                            within_one_step=reason is None and error is not None and error <= 1+1e-10))
    supported = sum(x["supported"] for x in results)
    hits = sum(x["within_one_step"] for x in results)
    return dict(slices=results, supported=supported, total=len(results), hits=hits, threshold=.8,
                fraction=hits/supported if supported else None,
                passed=bool(supported and hits/supported >= .8))


def _loop(row, free):
    cycles = row["cycles"]
    if [c["d"] for c in cycles] != list(RAMP):
        raise ValueError("Missing or unmatched ramp levels")
    up, down = cycles[:30], cycles[30:60][::-1]
    # Compare recovery at continued low demand against a matched free-start
    # low-load envelope, never against empty-network clearance.
    limit = max(c["queue"] for c in free["cycles"][:3])
    tail = mean(c["queue"] for c in cycles[-3:])
    summary = {k: row[k] for k in ("corridor_id", "mode", "strategy", "initial", "seed")}
    summary.update(recovery_limit=limit, final_queue=tail, recovered=tail <= limit,
                   valid=all(r["reconciled"] and not r["collisions"] and not r["teleports"]
                             for r in (row, free)))
    for metric in ("queue", "co2_kg"):
        delta = [b[metric] - a[metric] for a, b in zip(up, down)]
        summary[metric+"_difference"] = mean(delta[1:-1])
        summary[metric+"_area"] = sum((b-a)*(l+r)/2 for a, b, l, r in zip(UP, UP[1:], delta, delta[1:]))
    return summary


def _paired_test(values):
    """Two-sided signed ranks and a paired bootstrap interval over independent seeds."""
    import numpy as np
    from scipy.stats import wilcoxon, PermutationMethod

    values = np.asarray(values, dtype=float)
    nonzero = values[values != 0]
    p = 1.
    if nonzero.size > 1:
        method = PermutationMethod(n_resamples=np.inf) if nonzero.size <= 12 else "auto"
        p = float(wilcoxon(nonzero, method=method).pvalue)
    draws = np.random.default_rng(502).choice(values, size=(2000, len(values))).mean(axis=1)
    return dict(mean=float(values.mean()), p=p, ci95=np.quantile(draws, [.025, .975]).tolist())


def hysteresis_test(loops):
    by_seed = defaultdict(list)
    for row in loops:
        by_seed[row["seed"]].append(row)
    stats = {}
    persistent = False
    rate = None
    if loops:
        for metric in ("queue", "co2_kg"):
            stats[metric] = _paired_test([mean(r[metric+"_difference"] for r in rows)
                                          for rows in by_seed.values()])
        rate = mean(r["recovered"] for r in loops)
        persistent = (all(r["valid"] for r in loops) and rate < .5 and stats["queue"]["mean"] > 0
                      and stats["queue"]["p"] < .05 and stats["co2_kg"]["p"] < .05)
    return dict(seeds=len(by_seed), runs=len(loops), recovery_fraction=rate, **stats,
                terminology_recommendation="metastable_hysteresis" if persistent
                else "finite_network_nonlinear_crossover")


def _hysteresis(ramps):
    paired = {}
    for row in ramps:
        key = (row["corridor_id"], row["mode"], row["strategy"], row["seed"])
        paired.setdefault(key, {})[row["initial"]] = row
    groups = defaultdict(list)
    records = []
    for key, pair in sorted(paired.items()):
        if set(pair) != {"free", "pre_congested"}:
            raise ValueError(f"Missing initialization for {key}")
        for initial, row in pair.items():
            loop = _loop(row, pair["free"])
            groups[(*key[:3], initial)].append(loop)
            records.extend(dict(loop, **cycle) for cycle in row["cycles"])
    if len({tuple(r["seed"] for r in group) for group in groups.values()}) > 1:
        raise ValueError("Unbalanced hysteresis seeds")
    pooled = hysteresis_test([loop for group in groups.values() for loop in group])
    pooled["by_initialization"] = [
        dict(corridor_id=cid, mode=mode, strategy=arm, initial=initial, **hysteresis_test(group))
        for (cid, mode, arm, initial), group in groups.items()]
    return pooled, records


def _csv(path, rows, fields):
    with _atomic(path) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else fields)
        writer.writeheader()
        writer.writerows(rows)


def evaluate_stage2ab(root, manifests, platoon_json):
    root = Path(root)
    runs = list(_read_runs(manifests))
    if not runs:
        raise ValueError("Empty evaluation")
    surfaces = [r for r in runs if r["axis"] != "hysteresis"]
    responses = _platoon_responses(platoon_json) if surfaces else {}
    baselines = {_pair_key(r): r for r in surfaces if r["p"] == 0}
    grid = [_surface_row(r, baselines[_pair_key(r)], responses) for r in surfaces]
    gate = boundary_gate(grid)
    hysteresis, cycles = _hysteresis([r for r in runs if r["axis"] == "hysteresis"])
    summary = dict(boundary_gate=gate, hysteresis=hysteresis, surface_runs=len(grid),
                   terminology_recommendation=hysteresis["terminology_recommendation"],
                   headway_changes=responses,
                   methods=dict(
                       analytical="Untreated green opportunity and E2 peaks, nominal chain demand or Berlin "
                                  "untreated entries, imposed tau expansion or median V8.1 platoon headway change",
                       observed="Treated green opportunity and E2 peaks reported separately",
                       collapse="First grid point with at least half of seeds in V8.3 persistent collapse",
                       carbon="First sign reversal of paired mean clearance catchment CO2, linearly interpolated",
                       hysteresis="Down minus up over 28 interior levels, paired signed ranks on seed means",
                       recovery="Final three-cycle mean queue at d=0.70 within first three free-start cycle maximum"))
    _csv(root / "STAGE2A_SURFACE_GRID.csv", grid, ["corridor_id", "d", "p", "epsilon", "seed"])
    _csv(root / "STAGE2A_HYSTERESIS.csv", cycles, ["corridor_id", "initial", "seed", "cycle", "d"])
    with _atomic(root / "STAGE2AB_PHASE_SUMMARY.json") as stream:
        _dump(summary, stream)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    assets = commands.add_parser("build-chain-assets")
    surfaces = commands.add_parser("build-stage2a-surfaces")
    ramps = commands.add_parser("build-stage2a-hysteresis")
    berlin = commands.add_parser("build-stage2b-berlin-slice")
    worker = commands.add_parser("run-stage2a-shard")
    evaluate = commands.add_parser("evaluate-stage2ab")
    for cmd in (assets, surfaces, ramps, berlin, evaluate):
        cmd.add_argument("--out-root", required=True, type=Path)
    for cmd in (assets, surfaces, ramps):
        cmd.add_argument("--chains", type=int, nargs="+", choices=CHAINS, default=CHAINS)
    for cmd in (surfaces, ramps, berlin):
        cmd.add_argument("--manifest-out", required=True, type=Path)
        cmd.add_argument("--n-seeds", type=int, default=5 if cmd is berlin else 8)
        cmd.add_argument("--first-seed", type=int, default=1001)
        cmd.add_argument("--focal-adverse-arm", default=FOCAL, choices=batch.V8_STRATEGIES[1:])
    surfaces.add_argument("--expansion-p", type=float, default=1.)
    berlin.add_argument("--sumocfg", type=Path, required=True)
    berlin.add_argument("--net-xml", type=Path)
    berlin.add_argument("--controlled-edges", default="ALL_SIGNALIZED", help="Space- or comma-separated edge IDs")
    berlin.add_argument("--corridor-id", default="berlin_mitte")
    for name, default in zip(HORIZON, (1800, 25200, 28800, 30600)):
        berlin.add_argument("--" + name.replace("_", "-"), type=int, default=default)
    worker.add_argument("--manifest", type=Path, required=True)
    for name in ("start", "end", "workers"):
        worker.add_argument("--" + name, type=int, required=True)
    worker.add_argument("--progress-jsonl", type=Path)
    evaluate.add_argument("--manifests", type=Path, nargs="+", required=True)
    evaluate.add_argument("--platoon-json", type=Path, default=Path(__file__).resolve().parents[2] /
                          "05_experiment_runs/stage11_v8_route_d/stage1a_qualification/V8_1_QUALIFICATION_648.json")
    argv = list(sys.argv[1:] if argv is None else argv)
    # Berlin's negative edge IDs include '#', so argparse sees them as switches.
    if "--controlled-edges" in argv:
        i = argv.index("--controlled-edges")
        j = i+1
        while j < len(argv) and not argv[j].startswith("--"):
            j += 1
        argv[i:j] = ["--controlled-edges=" + ",".join(argv[i+1:j])]
    args = parser.parse_args(argv)
    if args.command == "run-stage2a-shard":
        return run_stage2a_shard(args)
    if args.command == "build-chain-assets":
        build_chain_assets(args.out_root, args.chains)
    elif args.command == "evaluate-stage2ab":
        evaluate_stage2ab(args.out_root, args.manifests, args.platoon_json)
    else:
        if args.n_seeds < 1:
            parser.error("Expected at least one seed")
        seeds = range(args.first_seed, args.first_seed + args.n_seeds)
        if args.command == "build-stage2b-berlin-slice":
            edges = args.controlled_edges.replace(",", " ").split()
            jobs = berlin_jobs(args.out_root, args.sumocfg, args.net_xml,
                               "ALL_SIGNALIZED" if edges == ["ALL_SIGNALIZED"] else edges, seeds,
                               {k: getattr(args, k) for k in HORIZON}, args.focal_adverse_arm, args.corridor_id)
        else:
            jobs = stage2a_jobs(args.out_root, seeds, args.focal_adverse_arm,
                                args.command == "build-stage2a-hysteresis", getattr(args, "expansion_p", 1.),
                                args.chains)
        _manifest(args.manifest_out, jobs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
