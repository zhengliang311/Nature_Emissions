#!/usr/bin/env python3
"""Stage 2A/B. Build assets, then manifests, then run disjoint [start,end) slices.

Use the same --out-root for build-chain-assets and both Stage 2A builders.
run-stage2a-shard materializes demand and detector output only in worker scratch.
Berlin uses v8_3 run-shard and retains a compressed lane measurement per run.
Pass all completed --manifests to evaluate-stage2ab. Paths are for the execution host.
Use the builder's --focal-adverse-arm and pass its --guarded-arms as --expected-guarded-arms.

Each surface block has one no-advice, unexpanded reference shared by both axes,
eight penetrations per controller and eight imposed expansions. Each hysteresis realization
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
from bisect import bisect_left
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
GUARDED_ARMS = ("grg_v8", "grg_h_v8")
CYCLE = 90
FLOW_BIN = 1
LOOP_VEHICLE_LENGTH = 5.
LOOP_MIN_SPEED = .5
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


def _treatments(focal, guarded_arms):
    arms = (focal, *guarded_arms)
    if not guarded_arms or len(set(arms)) != len(arms) or not set(arms) <= set(batch.V8_STRATEGIES[1:]):
        raise ValueError("Require distinct focal and guarded controller arms")
    return arms


def stage2a_jobs(root, seeds, focal=FOCAL, hysteresis=False, expansion_p=1., chains=CHAINS, modes=MODES,
                 guarded_arms=GUARDED_ARMS):
    root = Path(root).resolve()
    arms = _treatments(focal, guarded_arms)
    if not 0 < expansion_p <= 1:
        raise ValueError("Require 0 < expansion penetration <= 1")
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
                for initial, arm in product(("free", "pre_congested"), ("no_eco", *arms)):
                    yield make("hysteresis", seed, .70, arm, float(arm != "no_eco"), initial=initial)
                continue
            for d in DEMAND:
                yield make("baseline", seed, d, "no_eco", 0.)
                for p, arm in product(PENETRATION[1:], arms):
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


def _additional_paths(sumocfg_path, files):
    for entry in files.get("value", "").split(","):
        path = sumocfg_path.parent / entry.strip()
        if path.is_file():  # Keep a comma-delimited path containing spaces intact.
            yield path
        else:
            for name in entry.split():
                yield sumocfg_path.parent / name


def load_additional_tls_programs(sumocfg_path: Path, tls_ids: set[str]) -> dict[str, dict[str, dict]]:
    """Read the selected signals' additional programs in SUMO configuration order."""
    programs = {}
    for files in ET.parse(sumocfg_path).iter("additional-files"):
        for path in _additional_paths(sumocfg_path, files):
            if not path.is_file():
                continue
            with (gzip.open if path.suffix == ".gz" else open)(path, "rb") as stream:
                for logic in ET.parse(stream).iter("tlLogic"):
                    tid = logic.get("id")
                    if tid in tls_ids:
                        programs.setdefault(tid, {})[logic.get("programID", "0")] = runner._program(logic)
    return programs


def merge_additional_tls_programs(net, sumocfg):
    if sumocfg and Path(sumocfg).is_file():
        extra = load_additional_tls_programs(Path(sumocfg), net["controlled_tls_ids"])
        for tid, plans in extra.items():
            net["tls_programs"].setdefault(tid, {}).update(plans)


def _lanes(net):
    incoming = set()
    receiving = set()
    for move in net["movement_map"].values():
        if move["from_lane"] not in net["core_lanes"]:
            continue
        incoming.add(move["from_lane"])
        receiving.update(m["to_lane"] for m in (move, *move.get("alternatives", [])))
    return incoming, receiving


def _cross_movements(net, receiving):
    return {m["movement_id"]: m["to_lane"] for links in net["tls_link_movements"].values() for m in links
            if m["to_lane"] in receiving and m["from_lane"] not in net["core_lanes"]}


def _measurements(folder, net, cfg, ramp=False):
    folder.mkdir(parents=True, exist_ok=True)
    root = ET.Element("additional")
    start, end = cfg["scoring_start_s"], cfg["scoring_end_s"]
    baseline = not ramp and cfg["penetration"] == 0
    period = math.gcd(FLOW_BIN if baseline else CYCLE, cfg["warmup_s"], end - start)
    incoming, receiving = _lanes(net)
    for lane in sorted(incoming | receiving):
        ET.SubElement(root, "laneAreaDetector", id="s2_" + lane, lane=lane, pos="0",
                      endPos=str(net["lane_lengths"][lane]), period=str(period), file="storage.xml.gz")
    # Passive arrival timestamps, independent of the E1 devices controlling the signal.
    if baseline:
        if _cross_movements(net, receiving):
            cfg["export_event_trace"] = str(folder / "crossings.json.gz")
        for tid, programs in net["tls_programs"].items():
            plan = next((p for p in programs.values() if p["type"] == "actuated"), None)
            if not plan:
                continue
            params = plan["params"]
            for lane, indices in net["detector_topology"][tid]["links"].items():
                mins = [p["minDur"] for p in plan["phases"] if p["minDur"] < p["maxDur"]
                        and any(p["state"][i] in "Gg" for i in indices)]
                if not mins:
                    continue
                offset = min(net["lane_lengths"][lane], net["lane_speeds"][lane] *
                             float(params.get("detector-gap", 2.)),
                             7.5 * (min(mins) / float(params.get("passing-time", 2.)) + .5))
                ET.SubElement(root, "instantInductionLoop", id="s2_" + lane, lane=lane,
                              pos=str(-offset), file="arrivals.xml.gz")
    if ramp:
        ET.SubElement(root, "edgeData", id="cycle_co2", type="emissions", withInternal="true",
                      begin=str(start), end=str(end), period=str(CYCLE), file="cycles.xml",
                      edges=" ".join(sorted(net["catchment_2c_edges"])))
    path = folder / "observe.add.xml"
    _xml(path, root)
    return str(path)


def _cycle_storage(stocks, start, end, slots, incoming, receiving):
    """Peak lane means over complete scoring cycles, or the entire shorter window."""
    duration = min(CYCLE, end - start)
    bins = [t for t in sorted(stocks) if t + duration <= end]
    storage = {lane: [stocks[t][lane] / (duration * slots[lane]) for t in bins]
               for lane in incoming | receiving}
    return storage, max(max(storage[u]) for u in incoming), max(max(storage[v]) for v in receiving)


def _persistent(storage):
    """Three full cycles on the same physical approach or connected receiving lane."""
    for fractions in storage.values():
        streak = 0
        for fraction in fractions:
            streak = streak + 1 if fraction >= .85 else 0
            if streak >= 3:
                return True
    return False


def _collapse(service, sustained):
    backlog = service["unfinished_running_end"] + service["uninserted_waiting_end"]
    return sustained or (service["completed_demand_ratio"] < .95 and backlog > 0)


def _arrival_calls(folder):
    calls = defaultdict(list)
    with gzip.open(folder / "arrivals.xml.gz", "rb") as stream:
        for _, event in ET.iterparse(stream):
            if event.get("state") == "enter":
                calls[event.get("id")[3:]].append((float(event.get("time")), float(event.get("speed"))))
            event.clear()
    for series in calls.values():
        series.sort()
    return calls


def _phase_inputs(first, program, topology, served):
    """Initialize from the phase in force at scoring start. Keep the entire ring."""
    phases = []
    params = program["params"]
    for phase in program["phases"]:
        low = high = phase["duration"]
        gaps = {}
        if program["type"] == "actuated" and phase["maxDur"] > phase["minDur"]:
            low, high = phase["minDur"], phase["maxDur"]
            eligible = runner._detector_lanes(topology, program, phase["state"], set(topology["links"]))
            gaps = {lane: float(params.get("max-gap:" + lane, params.get("max-gap", 3.)))
                    for lane in sorted(eligible)}
        phases.append(dict(minDur=low, maxDur=high, lanes=served(phase["state"]), detector_gaps=gaps))
    return dict(start_s=first["start_s"], phase_index=first["phase_index"], phases=phases)


def _cross_inflow(folder, movements, start, end):
    inflow = defaultdict(Counter)
    if movements:
        with gzip.open(folder / "crossings.json.gz", "rt", encoding="utf-8") as stream:
            for event in json.load(stream)["crossings"]:
                t, move = event["t_s"], event["movement_id"]
                if start <= t < end and move in movements:
                    inflow[start + (t-start)//FLOW_BIN*FLOW_BIN][movements[move]] += 1
    return inflow


def _flow_scales(incoming, receiving, q_x, other, entered, left):
    """Remove lateral approach exits and match terminal flows on their common volume."""
    qx_from, modeled = Counter(), Counter()
    for mid, count in q_x.items():
        u = mid.split("|", 1)[0]
        if u in incoming:
            qx_from[u] += count
            modeled[mid.rsplit("|", 1)[-1]] += count
    for cross in other.values():
        modeled.update(cross)
    phi_u = {u: max(0., (entered[u] - max(0, left[u] - qx_from[u])) / entered[u])
             if entered[u] else 1. for u in incoming}
    psi_v, out_scale_v = {}, {}
    for v in receiving - incoming:
        common = min(modeled[v], entered[v])
        psi_v[v] = common / modeled[v] if modeled[v] else 1.
        out_scale_v[v] = common / entered[v] if entered[v] else 1.
    return dict(phi_u=phi_u, psi_v=psi_v, out_scale_v=out_scale_v)


def _storage_inputs(net, window, incoming, receiving, initial, intervals, rings, calls, other):
    # Use untreated turning shares for corridor discharge. Without any
    # observed turns, divide across legal exits.
    counts = defaultdict(Counter)
    for move in net["movement_map"].values():
        for m in (move, *move.get("alternatives", [])):
            u, v = m["from_lane"], m["to_lane"]
            if u in incoming:
                counts[u][v] += window["Q_x"].get(m["movement_id"], 0)
    turns = {}
    for u, dest in counts.items():
        n = sum(dest.values())
        turns[u] = {v: k/n if n else 1/len(dest) for v, k in dest.items()}
    cycles = []
    for begin, (entered, left) in sorted(intervals.items()):
        cycles.append(dict(begin_s=begin, end_s=min(begin+FLOW_BIN, window["end_s"]),
                           arrivals={u: n for u, n in entered.items() if u in incoming},
                           other_inflow=other.get(begin, {}),
                           downstream_service={v: n for v, n in left.items() if v in receiving}))
    slots = net["lane_storage_slots"]
    return dict(K_u={u: slots[u] for u in incoming}, K_d={v: slots[v] for v in receiving},
                initial={lane: initial[lane] for lane in incoming | receiving},
                travel_s={u: math.ceil(net["lane_lengths"][u] / net["lane_speeds"][u]) for u in incoming},
                turns=turns, rings=rings, calls=calls, cycles=cycles)


def _observations(folder, net, run, baseline=False):
    window = run["fixed_window"]
    start, end = window["start_s"], window["end_s"]
    incoming, receiving = _lanes(net)
    peak, arrivals, departures, initial = defaultdict(int), Counter(), Counter(), {}
    intervals = defaultdict(lambda: (Counter(), Counter()))
    stocks = defaultdict(Counter)
    covered = Counter()
    with gzip.open(folder / "storage.xml.gz", "rb") as f:
        for _, item in ET.iterparse(f):
            if item.tag != "interval":
                continue
            begin, stop = float(item.get("begin")), float(item.get("end"))
            if begin >= start and stop <= end:
                lane = item.get("id")[3:]
                peak[lane] = max(peak[lane], int(item.get("maxVehicleNumber")))
                n = int(item.get("nVehEntered"))
                if begin == start:
                    initial[lane] = int(item.get("nVehSeen")) - n
                arrivals[lane] += n
                if stop-begin > (FLOW_BIN if baseline else CYCLE):
                    raise ValueError("E2 output lacks the required flow or occupancy resolution")
                if baseline:
                    entered, left = intervals[start + (begin-start)//FLOW_BIN*FLOW_BIN]
                    if n:
                        entered[lane] += n
                    if exits := int(item.get("nVehLeft")):
                        left[lane] += exits
                        departures[lane] += exits
                cycle = start + (begin-start)//CYCLE*CYCLE
                stocks[cycle][lane] += float(item.get("meanVehicleNumber")) * (stop-begin)
                covered[lane] += stop - begin
            item.clear()
    if any(covered[lane] != end - start for lane in incoming | receiving):
        raise ValueError("Incomplete E2 coverage of the scoring window")

    def occupancy(lanes):
        return max(peak[lane] / net["lane_storage_slots"][lane] for lane in lanes)

    # Count an approach lane once even when several turns have green.
    links = defaultdict(lambda: defaultdict(set))
    for lane, tid, index in net["movement_map"]:
        if lane in incoming:
            links[tid][lane].add(index)
    green = nominal = 0.
    phases = run["detector_telemetry"]
    actuated = False
    plans, rings = {}, {}
    calls = _arrival_calls(folder) if baseline and (folder / "arrivals.xml.gz").exists() else None
    for phase in (*phases["phases"], *phases["right_censored_phases"]):
        dt = min(end, phase.get("end_s", end)) - max(start, phase["start_s"])
        if dt <= 0:
            continue
        actuated |= phase["tls_type"] == "actuated"
        tid = phase["tl_id"]
        def served(state):
            return sorted(lane for lane, indices in links[tid].items() if any(state[i] in "Gg" for i in indices))

        lanes = served(phase["state"])
        green += dt * len(lanes)
        # Nominal lane-green share of the fixed plan at the same junction.
        # The chain's additional "loops" program has the same nominal plan as "0".
        key = (tid, phase["program"])
        programs = net["tls_programs"][tid]
        program = programs["0" if phase["program"] == "loops" else phase["program"]]
        if key not in plans:
            plan = program["phases"]
            plans[key] = (sum(p["duration"] * len(served(p["state"])) for p in plan)
                          / sum(p["duration"] for p in plan))
        nominal += dt * plans[key]
        if baseline and tid not in rings:
            rings[tid] = _phase_inputs(phase, program, net["detector_topology"][tid], served)
            if calls is None and any(p["detector_gaps"] for p in rings[tid]["phases"]):
                raise ValueError("Missing baseline actuated arrival measurements")
    if not actuated:
        nominal = green
    storage, pi2, pi3 = _cycle_storage(stocks, start, end, net["lane_storage_slots"], incoming, receiving)
    result = dict(Pi_2=occupancy(incoming), Pi_3=occupancy(receiving), actuated=actuated,
                  Pi_2_cycle90=pi2, Pi_3_cycle90=pi3,
                  A_observed=sum(arrivals[lane] for lane in incoming), green_service=green / SAT_HEADWAY,
                  S_H=nominal / SAT_HEADWAY, Pi_4=1-green/nominal if actuated else 0.,
                  sustained=_persistent(storage))
    if baseline:
        other = _cross_inflow(folder, _cross_movements(net, receiving), start, end)
        result["shadow"] = _storage_inputs(net, window, incoming, receiving, initial, intervals, rings,
                                           calls or {}, other)
        scales = _flow_scales(incoming, receiving, window["Q_x"], other, arrivals, departures)
        result["shadow"].update(scales)
        result["A_conserved"] = float(sum(arrivals[u] * scales["phi_u"][u] for u in incoming))
    return result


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
        obs = _observations(folder, net, run, baseline=job["axis"] == "baseline")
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
                obs = run["observations"]
                if "sustained" not in obs or (job["axis"] == "baseline" and "travel_s" not in obs.get("shadow", {})):
                    raise ValueError(f"Existing result lacks cycle measurements: {out}")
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
                corridor_id="berlin_mitte", guarded_arms=GUARDED_ARMS):
    arms = _treatments(focal, guarded_arms)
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
        more.set("value", ",".join(str(path.resolve()) for path in _additional_paths(source, more)))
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
    merge_additional_tls_programs(net, source)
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
        for p, arm in [(0., "no_eco"), *product(BERLIN_P[1:], arms)]:
            folder = cohort_dir / f"p{p}" / arm
            cfg = dict(COMMON, **horizon, sumocfg=str(cfg_path), net_xml=str(path),
                       controlled_edges=controlled_edges, expected_catchment_sha256=net["catchment_sha256"],
                       strategy=arm, penetration=p, seed=seed,
                       out_json=str(folder / "result.json"))
            cfg["extra_additional_files"] = [_measurements(folder, net, cfg)]
            yield dict(job_id=f"{corridor_id}_{arm}_d{d}_p{p}_s{seed}", corridor_id=corridor_id, mode=mode,
                       axis="berlin", d=d, p=p, epsilon=0., cfg=cfg)


def _platoon_responses(path):
    """Typical within-platoon headway change. The median limits the influence of inter-green gaps."""
    from statistics import median
    by_arm = defaultdict(list)
    if not Path(path).is_file():
        raise FileNotFoundError(f"Missing qualification JSON {path}. Supply --platoon-json with the focal arm.")
    for case in batch._read(path)["cases"]:
        if case["demand"] > 1 and case["passed"]:
            by_arm[case["strategy"]].extend(case["discharge_headways_s"])
    if not by_arm["no_eco"]:
        raise ValueError(f"No qualified no_eco headways in {path}")
    h0 = median(by_arm["no_eco"])
    return {arm: median(values) / h0 - 1 for arm, values in by_arm.items() if values}


def observables(A, S_H, S_logic, Pi_2, Pi_3, mode, factor=1.):
    if min(S_H, S_logic) <= 0:
        raise ValueError("Positive service opportunities required")
    pi1 = A * factor / S_H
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
                        merge_additional_tls_programs(berlin_net, cfg["sumocfg"])
                    obs = _observations(out.parent, berlin_net, run, baseline=job["p"] == 0)
                else:
                    if run["job"] != job:
                        raise ValueError(f"Mismatched Stage 2A input: {key}")
                    obs = run["observations"]
                service = run["service_ledger"]
                collapse = _collapse(service, obs["sustained"])
                reconciled = batch._cohort_checks(run)["cohort_conservation_ok"] and all(
                    run[w]["reconciliation"]["within_0_2_percent"] is True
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


def _loop_occupancy(calls, start, factor):
    """Dilate headways from scoring start and scale loop speeds inversely."""
    intervals = {}
    for lane, series in calls.items():
        intervals[lane] = []
        for t, speed in series:
            if t >= start:
                t = start + factor * (t - start)
                speed /= factor
            intervals[lane].append((t, t + LOOP_VEHICLE_LENGTH / max(speed, LOOP_MIN_SPEED)))
    return intervals


def _shadow_green(phase, start, occupancy, scoring_start):
    """Find the first time all eligible loops are clear for their full gap."""
    limit = start + phase["maxDur"]
    expiry = max(scoring_start, start + phase["minDur"])
    if expiry >= limit:
        return limit
    events = []
    for lane, gap in phase["detector_gaps"].items():
        expiry = max(expiry, start + gap)
        series = occupancy.get(lane, ())
        # Include vehicles whose front crossed before green, but whose rear has not cleared.
        first = bisect_left(series, (start - LOOP_VEHICLE_LENGTH / LOOP_MIN_SPEED,))
        last = bisect_left(series, (limit,))
        events.extend((entry, exit_s + gap) for entry, exit_s in series[first:last] if exit_s >= start)
    for entry, clear in sorted(events):
        if entry > expiry:
            break
        # An entry exactly at the prospective switch occupies the loop at that instant.
        expiry = max(expiry, clear)
    return min(limit, expiry)


def _shadow_phases(ring, start, end, occupancy):
    """Carry every switch (including cross-street green and clearance) into the next phase."""
    phases = ring["phases"]
    index = ring["phase_index"]
    current_t = ring["start_s"]
    while current_t < end:
        phase = phases[index]
        switch = _shadow_green(phase, current_t, occupancy, start)
        if switch > start:
            yield max(current_t, start), min(switch, end), phase["lanes"]
        current_t = switch
        index = (index + 1) % len(phases)


def _shadow_schedule(shadow, factor):
    """Integrate the signal rings into the same service opportunities for both storage models."""
    cycles = shadow["cycles"]
    start, end = cycles[0]["begin_s"], cycles[-1]["end_s"]
    if any(row["end_s"] - row["begin_s"] > 1. for row in cycles):
        raise ValueError("Shadow storage requires one-second baseline lane flows")
    occupancy = _loop_occupancy(shadow["calls"], start, factor)
    service = [Counter() for _ in cycles]
    for ring in shadow["rings"].values():
        for begin, stop, lanes in _shadow_phases(ring, start, end, occupancy):
            for k in range(math.floor(begin-start), math.ceil(stop-start)):
                dt = min(stop, cycles[k]["end_s"]) - max(begin, cycles[k]["begin_s"])
                for lane in lanes:
                    service[k][lane] += dt / SAT_HEADWAY
    return sum(sum(s.values()) for s in service), service


def _shadow_steps(shadow, factor, service, *, conserved):
    """Route only discharge that reached the stop line."""
    upstream, receiving = shadow["K_u"], shadow["K_d"]
    phi_u = shadow.get("phi_u", {}) if conserved else {}
    psi_v = shadow.get("psi_v", {}) if conserved else {}
    out_scale_v = shadow.get("out_scale_v", {}) if conserved else {}
    stock = shadow["initial"].copy()
    # Initial positions are unknown. New inflows occupy storage immediately but
    # cannot reach the stop line before the lane's free-flow traversal time.
    ready = Counter({u: stock[u] for u in upstream})
    releases = defaultdict(Counter)

    for k, (cycle, opportunities) in enumerate(zip(shadow["cycles"], service)):
        ready.update(releases.pop(k, {}))
        inflow = Counter(cycle["other_inflow"])
        # Interior E2 counts remain observations. Their endogenous inflow is
        # supplied once by the upstream shadow discharge, never replayed.
        for u, n in cycle["arrivals"].items():
            if u not in receiving:
                inflow[u] += n
        for u, capacity in opportunities.items():
            discharge = min(ready[u], capacity/factor)
            ready[u] -= discharge
            stock[u] -= discharge
            for v, share in shadow["turns"][u].items():
                inflow[v] += discharge * share
        for lane, n in inflow.items():
            # Apply approach retention once, including routed and cross-street
            # arrivals on interior lanes that can lose vehicles laterally.
            n *= phi_u.get(lane, 1) if lane in upstream else psi_v.get(lane, 1)
            stock[lane] += n
            if n and lane in upstream:
                releases[k + shadow["travel_s"][lane]][lane] += n
        for lane, n in cycle["downstream_service"].items():
            if lane not in upstream:
                # In the perturbation model an early exit must offset a later arrival.
                stock[lane] -= n * out_scale_v.get(lane, 1)
                if not conserved:
                    stock[lane] = max(0., stock[lane])
        yield cycle, stock


def _shadow_service(ref, factor):
    """Stage 2A/B uses instantaneous peaks, including the initial stock."""
    shadow = ref["shadow"]
    upstream, receiving = shadow["K_u"], shadow["K_d"]
    total, service = _shadow_schedule(shadow, factor)

    def fraction(stock, capacity):
        return max(stock[lane] / slots for lane, slots in capacity.items())

    pi2 = fraction(shadow["initial"], upstream)
    pi3 = fraction(shadow["initial"], receiving)
    for _, stock in _shadow_steps(shadow, factor, service, conserved=False):
        pi2 = max(pi2, fraction(stock, upstream))
        pi3 = max(pi3, fraction(stock, receiving))
    return total, pi2, pi3


def _shadow_service_cycle90(ref, factor):
    """Stage 2C reads nonnegative occupancy without resetting signed terminal balances."""
    shadow = ref["shadow"]
    start, end = shadow["cycles"][0]["begin_s"], shadow["cycles"][-1]["end_s"]
    upstream, receiving = shadow["K_u"], shadow["K_d"]
    stocks = defaultdict(Counter)
    total, service = _shadow_schedule(shadow, factor)
    for row, stock in _shadow_steps(shadow, factor, service, conserved=True):
        begin = row["begin_s"]
        cycle = stocks[start + (begin-start)//CYCLE*CYCLE]
        for lane, n in stock.items():
            cycle[lane] += max(0., n) * (row["end_s"] - begin)
    _, pi2, pi3 = _cycle_storage(stocks, start, end, upstream | receiving, upstream, receiving)
    return total, pi2, pi3


def _surface_row(row, base, responses):
    if base["p"] or base["epsilon"] or base["strategy"] != "no_eco":
        raise ValueError("Expected an untreated baseline")
    if row["mask"] != base["mask"] or _pair_key(row) != _pair_key(base):
        raise ValueError("Unpaired catchment masks or scenarios")
    ref, obs = base["obs"], row["obs"]
    d, p = row["d"], row["p"]
    if p and row["axis"] != "epsilon" and row["strategy"] not in responses:
        raise ValueError(f"No qualified response for {row['strategy']} in --platoon-json. "
                         "Supply a qualification JSON including this arm, e.g. V8_1_QUALIFICATION_684.json.")
    epsilon = row["epsilon"] if row["axis"] == "epsilon" or not p else responses[row["strategy"]]
    sh, arrivals = ref["S_H"], ref["A_observed"]
    factor = 1 + p*epsilon
    mode = "actuated" if ref["actuated"] else "static"
    logic, pi2, pi3 = _shadow_service(ref, factor)
    # Direct headway expansion affects load once. Signal loss is relative to fixed nominal green.
    groups = observables(arrivals, sh, min(sh, max(.01*sh, logic)), pi2, pi3, mode, factor)
    groups["S_logic"] = logic
    measured = observables(obs["A_observed"], sh, obs["green_service"], obs["Pi_2"], obs["Pi_3"], mode, factor)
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
    coverage = supported/len(results) if results else 0.
    fraction = hits/supported if supported else None
    return dict(slices=results, supported=supported, total=len(results), hits=hits, threshold=.8,
                coverage=coverage, coverage_threshold=.8, fraction=fraction,
                passed=coverage >= .8 and fraction >= .8)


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
    loops = [loop for group in groups.values() for loop in group]
    pooled = hysteresis_test(loops)
    pooled["by_strategy"] = {
        arm: hysteresis_test([r for r in loops if r["strategy"] == arm])
        for arm in sorted({r["strategy"] for r in loops})}
    pooled["by_initialization"] = [
        dict(corridor_id=cid, mode=mode, strategy=arm, initial=initial, **hysteresis_test(group))
        for (cid, mode, arm, initial), group in groups.items()]
    return pooled, records


def _csv(path, rows, fields):
    with _atomic(path) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else fields)
        writer.writeheader()
        writer.writerows(rows)


def _check_controller_panels(runs, focal, guarded_arms):
    treatments = set(_treatments(focal, guarded_arms))
    panels = defaultdict(lambda: defaultdict(set))
    penetrations = defaultdict(set)
    for row in runs:
        axis = row["axis"]
        if axis == "hysteresis":
            key = (axis, row["corridor_id"], row["mode"], row["seed"])
            panels[key][row["initial"]].add(row["strategy"])
        else:
            key = ("berlin" if axis == "berlin" else "surface", *_pair_key(row))
            panel = panels[key]
            if axis != "epsilon":  # Imposed expansion has no controller treatments.
                panel[row["p"]].add(row["strategy"])
                if row["p"]:
                    penetrations[key[:3]].add(row["p"])

    for key, panel in panels.items():
        if key[0] == "hysteresis":
            expected = {initial: treatments | {"no_eco"} for initial in ("free", "pre_congested")}
        else:
            expected = {p: treatments for p in penetrations[key[:3]]}
            if not expected:
                raise ValueError(f"Missing controller arms {sorted(treatments)} for {key}")
            expected[0.] = {"no_eco"}
        for level, arms in expected.items():
            if panel[level] != arms:
                raise ValueError(f"Controller arms for {key} at {level}: "
                                 f"missing {sorted(arms - panel[level])}, unexpected {sorted(panel[level] - arms)}")


def evaluate_stage2ab(root, manifests, platoon_json, expected_guarded_arms=GUARDED_ARMS, focal=FOCAL):
    root = Path(root)
    runs = list(_read_runs(manifests))
    if not runs:
        raise ValueError("Empty evaluation")
    _check_controller_panels(runs, focal, expected_guarded_arms)
    surfaces = [r for r in runs if r["axis"] != "hysteresis"]
    responses = _platoon_responses(platoon_json) if surfaces else {}
    baselines = {_pair_key(r): r for r in surfaces if r["p"] == 0}
    grid = [_surface_row(r, baselines[_pair_key(r)], responses) for r in surfaces]
    gate = boundary_gate(grid)
    hysteresis, cycles = _hysteresis([r for r in runs if r["axis"] == "hysteresis"])
    summary = dict(boundary_gate=gate, hysteresis=hysteresis, surface_runs=len(grid),
                   terminology_recommendation=hysteresis["terminology_recommendation"],
                   headway_changes=responses, focal_adverse_arm=focal,
                   expected_guarded_arms=list(expected_guarded_arms),
                   methods=dict(
                       analytical="Continuous phase rings initialized at scoring start, with minimum and maximum "
                                  "green and gaps since E1 clearance. Scale untreated entry times from scoring start "
                                  "by the headway factor and loop speeds inversely (5 m vehicles, 0.5 m/s floor). "
                                  "Uncapped 1 s lane stocks use E2 boundary flows and timed cross-street crossings. "
                                  "Initial stock is available immediately. New inflows traverse the approach at "
                                  "free-flow speed before service. Interior inflow follows shadow discharge with "
                                  "untreated turn shares (equal among legal exits if no turns observed).",
                       observed="Treated green opportunity and E2 peaks reported separately",
                       collapse="First grid point with at least half of seeds at >=85% mean storage for "
                                "three consecutive 90 s cycles on one connected lane or <95% demand "
                                "completed with a remaining backlog at the end of clearance",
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
        cmd.add_argument("--guarded-arms", nargs="+", choices=batch.V8_STRATEGIES[1:], default=list(GUARDED_ARMS))
    for cmd in (surfaces, ramps, berlin, evaluate):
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
    evaluate.add_argument("--expected-guarded-arms", nargs="+", choices=batch.V8_STRATEGIES[1:], default=GUARDED_ARMS)
    evaluate.add_argument("--platoon-json", type=Path, default=Path(__file__).resolve().parents[2] /
                          "05_experiment_runs/stage11_v8_route_d/stage1a_qualification/V8_1_QUALIFICATION_684.json")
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
        evaluate_stage2ab(args.out_root, args.manifests, args.platoon_json,
                          expected_guarded_arms=args.expected_guarded_arms, focal=args.focal_adverse_arm)
    else:
        if args.n_seeds < 1:
            parser.error("Expected at least one seed")
        seeds = range(args.first_seed, args.first_seed + args.n_seeds)
        if args.command == "build-stage2b-berlin-slice":
            edges = args.controlled_edges.replace(",", " ").split()
            jobs = berlin_jobs(args.out_root, args.sumocfg, args.net_xml,
                               "ALL_SIGNALIZED" if edges == ["ALL_SIGNALIZED"] else edges, seeds,
                               {k: getattr(args, k) for k in HORIZON}, args.focal_adverse_arm, args.corridor_id,
                               guarded_arms=args.guarded_arms)
        else:
            jobs = stage2a_jobs(args.out_root, seeds, args.focal_adverse_arm,
                                args.command == "build-stage2a-hysteresis", getattr(args, "expansion_p", 1.),
                                args.chains, guarded_arms=args.guarded_arms)
        _manifest(args.manifest_out, jobs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
