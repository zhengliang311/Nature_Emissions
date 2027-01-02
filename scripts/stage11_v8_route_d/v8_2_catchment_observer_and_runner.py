"""Stage 1A corridor runner. Clocks are SUMO seconds, warmup is a duration.

Example: python v8_2_catchment_observer_and_runner.py --sumocfg case.sumocfg
  --net-xml case.net.xml --controlled-edges in0 in1 --scoring-start-s 1800
  --warmup-s 1800 --scoring-end-s 5400 --out-json baseline.json

Alternatively supply --config-json job.json with run_v8_simulation keys.
Explicit CLI flags override JSON values. Use --all-signalized for a citywide run.
SUMO's emissionsDrivingCycle evaluates parking and collision entries and the
independent arrival tick. Emergency-stop rates use SUMO's native emission output.

Treatment and diagnostic jobs supply expected_catchment_sha256 from no_eco. A controller
takes one DecisionContext and returns (speed_mps or None, abstention reason).
A single-cycle JSON object has type, t0, t1, and, for restoration, tl_id and
phase_index or movement_id (from_lane|tl_id|link_index|to_lane).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib
import json
import math
import random
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from bisect import bisect_right
from collections import Counter, defaultdict, deque
from contextlib import nullcontext
from dataclasses import dataclass
from functools import cache
from heapq import merge
from itertools import chain
from pathlib import Path
from typing import Any, Callable

PM10_NOTE = "SUMO HBEFA4 PMx_abs (PM10 exhaust + non-exhaust)"
WINDOWS = ("fixed_window", "complete_clearance")
ACCOUNTING_VERSION = "ACCOUNTING_V2"

# Same class order, shares and deterministic draws as v7_2_complete_mfd_runner.
PASSENGER_CLASSES = tuple(f"HBEFA4/PC_{fuel}_Euro-{standard}"
                          for fuel in ("petrol", "diesel") for standard in ("4", "5", "6ab", "6d")) + ("HBEFA4/PC_BEV",)
FLEET_PROFILES = {
    "default": (),
    "berlin_2022_official": (.2872, .1436, .2000, .1398, .0498, .0601, .0618, .0412, .0165),
    "berlin_2030_bev25": (.2191, .1095, .1525, .1066, .0380, .0458, .0471, .0314, .2500),
    "berlin_2035_bev50": (.1460, .0730, .1017, .0711, .0253, .0306, .0314, .0209, .5000),
    "berlin_2040_bev75": (.0730, .0365, .0509, .0355, .0127, .0153, .0157, .0104, .7500),
    "bev_only": (0.,) * 8 + (1.,),
}
OTHER_CLASSES = {"bus": "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C",
                 "delivery": "HBEFA4/LCV_diesel_N1-III_Euro-6ab",
                 "truck": "HBEFA4/RT_gt14-20t_Euro-VI_A-C",
                 "trailer": "HBEFA4/RT_gt14-20t_Euro-VI_A-C"}


def _det_u01(key):
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big") / (1 << 64)


def _emission_class(vid, kind, profile):
    if profile == "default":
        return None
    if kind != "passenger":
        return OTHER_CLASSES.get(kind)
    draw, cumulative = _det_u01(f"fleet_v1:{vid}"), 0.
    for share, name in zip(FLEET_PROFILES[profile], PASSENGER_CLASSES):
        cumulative += share
        if draw < cumulative:
            return name
    return PASSENGER_CLASSES[-1]


def _program(logic):
    phases = []
    for p in logic.findall("phase"):
        dur = float(p.attrib["duration"])
        phases.append(dict(state=p.get("state"), duration=dur,
                           minDur=float(p.get("minDur", dur)), maxDur=float(p.get("maxDur", dur))))
    return dict(type=logic.get("type", "static"), phases=phases,
                params={p.get("key"): p.get("value") for p in logic.findall("param")})


def _detector_topology(tls, signal_rows, outgoing, parent, lanes, permissions, junctions):
    """Index native TLS links separately from the corridor's discharge movements."""
    topology = {}
    for tid in tls:
        links, onward = defaultdict(set), defaultdict(set)
        single, nonturn = set(), set()
        for u, v, index, turn in signal_rows[tid]:
            links[u].add(index)
            if not turn:
                nonturn.add(index)
                onward[u].add(v)
            if sum(bool(permissions[l] - {"pedestrian", "bicycle"}) for l in lanes[parent[u]]) == 1:
                single.add(index)
        topology[tid] = dict(links=dict(links), onward=onward, single=single,
                             nonturn=nonturn, foes=defaultdict(set))
    # Junction request indices are local, unlike the link indices of a joined TLS.
    vulnerable = {"pedestrian", "bicycle", "wheelchair", "scooter"}
    for junction in junctions:
        turns = [row for lane in junction.get("incLanes", "").split() for row in outgoing.get(lane, ())]
        for request in junction.findall("request"):
            local = int(request.get("index"))
            if local >= len(turns):
                continue
            u, _, _, tid, index = turns[local]
            if tid not in tls:
                continue
            for bit, (a, b, via, light, i) in zip(request.get("foes", "")[::-1], turns):
                if bit != "1" or light != tid or i == index or parent[a] == parent[u]:
                    continue
                if (permissions[a] & permissions[b] & permissions[via or b]) - vulnerable:
                    topology[tid]["foes"][index].add(i)
    return topology


def build_frozen_catchment(net_xml: Path, controlled_edges: set[str] | list[str] | str, cycle_s: float = 90.0,
                           wave_speed_mps: float = 4.0, jam_spacing_m: float = 7.5) -> dict[str, Any]:
    """Follow directed connections. Measure upstream from the entrance to each approach."""
    from sumolib.net.lane import get_allowed

    if controlled_edges != "ALL_SIGNALIZED" and (not controlled_edges or isinstance(controlled_edges, str)
                                                or "ALL_SIGNALIZED" in controlled_edges):
        raise ValueError("Expected a nonempty corridor edge set or ALL_SIGNALIZED")
    if min(cycle_s, wave_speed_mps, jam_spacing_m) <= 0:
        raise ValueError("Cycle, wave speed and jam spacing must be positive")
    with (gzip.open if Path(net_xml).suffix == ".gz" else open)(net_xml, "rb") as source:
        root = ET.parse(source).getroot()
    lanes, by_index, lengths, speeds, parent, junction, internals = {}, {}, {}, {}, {}, {}, set()
    permissions = {}
    allowed = cache(get_allowed)
    for e in root.findall("edge"):
        edge = e.attrib["id"]
        if edge.startswith(":") or e.get("function") == "internal":
            internals.add(edge)
        junction[edge] = e.get("to")
        lanes[edge] = set()
        for i, l in enumerate(e.findall("lane")):
            lane = l.attrib["id"]
            # Connections use lane order, even on internal edges with repeated index="0".
            by_index[edge, str(i)] = lane
            parent[lane] = edge
            permissions[lane] = allowed(l.get("allow"), l.get("disallow"))
            lanes[edge].add(lane)
            lengths[lane], speeds[lane] = float(l.attrib["length"]), float(l.attrib["speed"])
    controlled = ({c.attrib["from"] for c in root.iter("connection") if c.get("tl")} - internals
                  if controlled_edges == "ALL_SIGNALIZED" else set(controlled_edges))
    invalid = (controlled - lanes.keys()) | (controlled & internals)
    if invalid:
        raise ValueError(f"Unknown or internal approach edges: {invalid}")
    core = {lane for edge in controlled for lane in lanes[edge]}
    capacity = {l: max(1, math.floor(v / jam_spacing_m)) for l, v in lengths.items()}
    incoming, outgoing, via_next = defaultdict(list), defaultdict(list), defaultdict(list)
    successors = defaultdict(set)
    signal_rows = defaultdict(list)
    via_targets = []
    for c in root.findall("connection"):
        a, b = c.attrib["from"], c.attrib["to"]
        u, v = by_index[a, c.get("fromLane", "0")], by_index[b, c.get("toLane", "0")]
        via = c.get("via")
        if c.get("tl"):
            signal_rows[c.get("tl")].append((u, v, int(c.get("linkIndex", "-1")), c.get("dir") in ("t", "T")))
        successors[u].add(via or v)
        if via:
            via_targets.append((via, v))
        if a in internals:
            if via:
                via_next[u, v].append(via)
            continue
        row = (u, v, via, c.get("tl"), int(c.get("linkIndex", "-1")))
        outgoing[u].append(row)
        incoming[v].append(row)
    # A via without a further internal connection ends at the declared toLane.
    for via, dest in via_targets:
        if (via, dest) not in via_next:
            successors[via].add(dest)
    del via_targets, by_index

    tls = {r[3] for lane in core for r in outgoing[lane] if r[3]}
    if not tls:
        raise ValueError("No controlled signal on the specified approaches")
    programs = defaultdict(dict)
    for logic in root.findall("tlLogic"):
        if logic.get("id") in tls:
            programs[logic.get("id")][logic.get("programID", "0")] = _program(logic)
    regulated = [r for rows in outgoing.values() for r in rows if r[3] in tls]
    cross = {r[0] for r in regulated} - core
    seeds = core | cross
    nodes = {junction[parent[r[0]]] for r in regulated} - {None}
    nodes.update(tls)
    internal = {lane for e in internals if e[1:].rsplit("_", 1)[0] in nodes for lane in lanes[e]}
    junctions = [j for j in root.iter("junction") if j.get("id") in nodes]
    for j in junctions:
        internal.update(l for l in j.get("intLanes", "").split() if l in parent)
    detector_topology = _detector_topology(tls, signal_rows, outgoing, parent, lanes, permissions, junctions)
    del root, junctions, signal_rows, permissions

    def connectors(row):
        pending, seen = [row[2]] if row[2] else [], set()
        while pending:
            lane = pending.pop()
            if lane not in seen:
                seen.add(lane)
                pending.extend(via_next.get((lane, row[1]), ()))
        return seen

    core_int, movements = set(), {}
    tls_link_movements = defaultdict(list)
    for lane in seeds:
        for row in outgoing[lane]:
            u, v, via, tid, index = row
            path = connectors(row)
            internal.update(path)
            if lane in core:
                core_int.update(path)
            if tid not in tls:
                continue
            key = (u, tid, index)
            move = dict(from_lane=u, to_lane=v, via_lane=via, to_edge=parent[v], via_lanes=path,
                        receiving_cap_veh=capacity[v], upstream_cap_veh=capacity[u],
                        movement_id=f"{u}|{tid}|{index}|{v}")
            tls_link_movements[tid, index].append(move)
            if key in movements:
                movements[key].setdefault("alternatives", []).append(move)
            else:
                movements[key] = move

    def upstream(limit):
        # Preserve the first-signal condition separately on converging branches.
        queue = deque((lane, 0., False) for lane in sorted(seeds))
        best, result, truncated = {}, set(), False
        while queue:
            lane, dist, crossed = queue.popleft()
            if dist >= best.get((lane, crossed), math.inf):
                continue
            best[lane, crossed] = dist
            if dist >= limit and crossed:
                continue
            if not incoming[lane] and dist < limit:
                truncated = True
            for row in incoming[lane]:
                pred = row[0]
                if pred in seeds:
                    continue
                path = connectors(row)
                result.add(pred)
                result.update(path)
                distance = dist + lengths[pred] + sum(lengths[l] for l in path)
                queue.append((pred, distance, crossed or bool(row[3])))
        return result - internal, truncated

    # Distinguish dead ends from chains of short links feeding another signal.
    reachable = {lane for lane, rows in outgoing.items() if any(r[3] for r in rows)}
    frontier = deque(reachable)
    while frontier:
        for row in incoming[frontier.popleft()]:
            if row[0] not in reachable:
                reachable.add(row[0])
                frontier.append(row[0])
    first = {r[1] for r in regulated}
    receiving, exits = first.copy(), set()
    frontier, visited = deque(first), set()
    while frontier:
        lane = frontier.popleft()
        if lane in visited:
            continue
        visited.add(lane)
        for row in outgoing[lane]:
            dest, signal = row[1], row[3]
            if signal:
                # Include the junction connectors. Only an external lane reached
                # after the downstream signal can be a reservoir exit.
                receiving.update(connectors(row))
                exits.add(dest)
            elif dest in reachable:
                receiving.update(connectors(row))
                receiving.add(dest)
                frontier.append(dest)

    masks = {}

    def mask(name, lane_ids, suffix=""):
        masks[name + "_lanes" + suffix] = frozenset(lane_ids)
        masks[name + "_edges" + suffix] = frozenset(parent[l] for l in lane_ids)

    mask("core", core)
    mask("cross_street", cross)
    mask("internal", internal)
    mask("core_internal", core_int)
    mask("downstream_receiving", receiving)
    mask("reservoir_exit", {l for l in exits - seeds - receiving if parent[l] not in internals})
    truncated = False
    for k in (1, 2, 3):
        up, cut = upstream(k * cycle_s * wave_speed_mps)
        if k == 2:
            truncated = cut
        mask("upstream", up, f"_{k}c")
        mask(f"catchment_{k}c", seeds | internal | up | receiving)
    # A lane can be reconnected within the same set of corridor lanes.
    local = masks["catchment_3c_lanes"] | masks["reservoir_exit_lanes"]
    physical = {k: sorted(v) for k, v in masks.items()}
    physical["connections"] = sorted((u, v) for u in local for v in successors.get(u, ()) if v in local)
    identity = json.dumps(physical, sort_keys=True, separators=(",", ":"), allow_nan=False)
    primary = masks["catchment_2c_lanes"]
    zones = (core | core_int, masks["catchment_1c_lanes"], primary, masks["catchment_3c_lanes"])
    split = frozenset(e for e, ls in lanes.items() if len(ls) > 1 and
                      any(not ls.isdisjoint(zone) and not ls.issubset(zone) for zone in zones))
    return dict(**masks, controlled_tls_ids=frozenset(tls), truncated_boundary_2c=truncated,
                catchment_ring_lanes=primary - core - core_int, outside_lanes=frozenset(parent) - primary,
                catchment_sha256=hashlib.sha256(identity.encode()).hexdigest(),
                lane_storage_slots=capacity, lane_lengths=lengths, lane_speeds=speeds,
                lane_edges=parent, movement_map=movements, tls_programs=dict(programs),
                tls_link_movements=dict(tls_link_movements), detector_topology=detector_topology,
                lane_successors={l: tuple(sorted(dest)) for l, dest in successors.items()},
                lane_predecessors={l: tuple(sorted({row[0] for row in incoming[l]})) for l in seeds},
                edge_lanes={e: sorted(ls) for e, ls in lanes.items()}, split_edges=split)


@dataclass(slots=True)
class Vehicle:
    lane: str
    pos: float
    speed: float
    allowed: float = 0.
    length: float = 5.
    slope: float = 0.
    missing_reminder: bool = False
    teleport_reminder: str | None = None


def _lane_distances(net, previous, current, dt, hint_lane=None):
    """Resolve up to six directed hops, including successive internal lanes."""
    start, end = previous.lane, current.lane
    end_edge = net["lane_edges"][end]
    # SUMO records longitudinal movement in laneData before changing lanes.
    if net["lane_edges"][start] == end_edge:
        return [(start, max(0., current.pos - previous.pos))]
    hints = (hint_lane,) if isinstance(hint_lane, str) else hint_lane or ()
    hints = {h for h in hints if h in net["lane_edges"]}
    end_edge_hints = {h for h in hints if net["lane_edges"][h] == end_edge}
    lengths = net["lane_lengths"]
    target = current.speed * dt
    remaining = max(0., lengths[start] - previous.pos)
    queue = deque([((start,), remaining)])
    best = None
    tolerance = max(2., .25 * target)
    while queue:
        path, distance = queue.popleft()
        for lane in net["lane_successors"].get(path[-1], ()):
            if net["lane_edges"][lane] == end_edge:
                error = abs(distance + current.pos - target)
                # A shared short predecessor is evidence for every branch. Count
                # distinct matches before distinguishing a lateral move from a tie.
                hits = len(hints.intersection(path[1:] + (lane,)))
                candidate = (error > tolerance, -hits, lane not in end_edge_hints,
                             lane != end, error, len(path), lane, path)
                if best is None or candidate < best:
                    best = candidate
            elif len(path) < 6 and lane not in path:
                distance_to_exit = distance + lengths[lane]
                if best is None or best[0] or distance_to_exit + current.pos <= target + tolerance:
                    queue.append((path + (lane,), distance_to_exit))
    if best is None:
        return []
    receiving, path = best[-2:]
    return ([(start, remaining)] + [(lane, lengths[lane]) for lane in path[1:]]
            + [(receiving, current.pos)])


def _lane_times(distances, current, dt):
    """Prorate the observed interval, leaving the floating-point remainder on the last lane."""
    if not distances:
        return [(current.lane, dt)]
    total = sum(d for _, d in distances)
    if total <= 0:
        return [(distances[-1][0], dt)]
    parts = []
    elapsed = 0.
    for lane, distance in distances[:-1]:
        part = min(dt - elapsed, dt * distance / total)
        parts.append((lane, part))
        elapsed += part
    return [*parts, (distances[-1][0], dt - elapsed)]


def classify_termination(tls_type: str, duration: float, min_dur: float, max_dur: float,
                         detectors=(), extended=False) -> str:
    if extended:
        return "INTERVENTION_EXTENDED"
    if tls_type == "replay":
        return "REPLAY"
    if tls_type == "static":
        return "STATIC_SWITCH"
    if duration <= min_dur + .5:
        return "MIN_OUT"
    if duration >= max_dur - .5:
        return "MAX_OUT"
    if detectors and all(d["detector_source"] == "native_inductloop"
                         and d["time_since_detection_s"] is not None
                         and d["time_since_detection_s"] >= d["max_gap_s"] for d in detectors):
        return "GAP_OUT_CONFIRMED"
    return "INTERMEDIATE_DURATION"


def _detector_lanes(topology, program, state, covered):
    """MSActuatedTrafficLightLogic::init, including permissive greens and joined signals."""
    links = topology["links"]
    green = {i for i, color in enumerate(state) if color in "Gg"}
    major = {i for i in green if state[i] == "G"}
    qualified = major.copy()
    for i in green - major:
        never_major = all(p["state"][i] != "G" for p in program["phases"])
        shares_major = any(i in indices and indices & major for indices in links.values())
        if (i in topology["single"] or not topology["foes"].get(i, set()) & green
                or ((never_major or i not in topology["nonturn"]) and shares_major)):
            qualified.add(i)
    params = program["params"]
    eligible = set()
    for lane, indices in links.items():
        if params.get(lane) == "NO_DETECTOR":
            continue
        jam = float(params.get("jam-threshold:" + lane, params.get("jam-threshold", -1)))
        if jam > 0:
            if indices & green:
                eligible.add(lane)
        elif indices <= qualified and all(links[n] <= qualified for n in topology["onward"].get(lane, ())
                                          if n in covered):
            eligible.add(lane)
    return eligible


class TrueSignalDischargeObserver:
    """Call step(t, ...) after advancing from t to t+dt. SUMO switches before motion."""

    def __init__(self, conn, catchment, sim_dt=.5, export_event_trace=False,
                 scoring_start_s=0., scoring_end_s=math.inf):
        self.conn, self.net, self.dt = conn, catchment, sim_dt
        self.tls = sorted(catchment["controlled_tls_ids"])
        self.approaches = catchment["core_lanes"] | catchment["cross_street_lanes"]
        self.previous, self.slow, self.queued = {}, {}, set()
        self.start, self.end = scoring_start_s, scoring_end_s
        self.discharges = {name: Counter() for name in WINDOWS}
        self.phases, self.crossings, self.queued_counts = [], [], Counter()
        self.history = defaultdict(list)
        self.export = export_event_trace
        self.current, self.readings, self.zones, self.last_call = {}, {}, {}, {}
        self.programs = catchment["tls_programs"]
        self.targets = defaultdict(list)
        links = self.links = {tid: catchment["detector_topology"][tid]["links"] for tid in self.tls}
        for (lane, tid, i), m in catchment["movement_map"].items():
            for turn in [m, *m.get("alternatives", [])]:
                for dest in turn["via_lanes"] | {turn["to_lane"]}:
                    self.targets[lane, dest].append((tid, i, turn))
        loops = conn.inductionloop
        loop_lanes = {d: loops.getLaneID(d) for d in loops.getIDList()}
        loops_by_lane = defaultdict(list)
        for d, lane in loop_lanes.items():
            loops_by_lane[lane].append(d)
        self.native, self.loop_info, self.covered = {}, {}, {}
        self.eligible = {}
        lights = conn.trafficlight
        for tid in self.tls:
            pid = lights.getProgram(tid)
            program = self.programs[tid][pid]
            params = program["params"]
            # Short approaches can have their native loops on upstream lanes.
            approach = {}
            edge_index, last_edge = -1, None
            for lane in sorted(links[tid], key=lambda l: min(links[tid][l])):
                indices = links[tid][lane]
                if not (lane in params or params.get("build-all-detectors") == "true" or any(
                        p["maxDur"] > p["minDur"] and any(p["state"][i] in "Gg" for i in indices)
                        for p in program["phases"])):
                    continue
                edge = catchment["lane_edges"][lane]
                if edge != last_edge:
                    last_edge, edge_index, lane_index = edge, edge_index + 1, 0
                d = params.get(lane, f"{tid}_{pid}_D{edge_index}.{lane_index}")
                lane_index += 1
                if d in loop_lanes:
                    approach[d] = lane
            for lane in links[tid].keys() - approach.values() - params.keys():
                for d in loops_by_lane.get(lane, ()):
                    approach.setdefault(d, lane)
            self.native[tid] = sorted(approach)
            covered = self.covered[tid] = set(approach.values())
            for d in self.native[tid]:
                lane = loop_lanes[d]
                self.loop_info[d] = dict(lane_id=lane, approach_lane=approach[d],
                                         position_m=loops.getPosition(d),
                                         detector_source="native_inductloop")
            self.zones[tid] = {}
            for lane, indices in links[tid].items():
                if lane not in covered:
                    mins = [p["minDur"] for p in program["phases"] if p["maxDur"] > p["minDur"]
                            and any(p["state"][i] in "Gg" for i in indices)]
                    gap = float(params.get("detector-gap", 2.))
                    passing = float(params.get("passing-time", 2.))
                    offset = min(gap * catchment["lane_speeds"][lane],
                                 7.5 * (min(mins, default=math.inf) / passing + .5))
                    pos = max(0., catchment["lane_lengths"][lane] - offset)
                    width = float(params.get("detector-length:" + lane, params.get("detector-length", 0)))
                    self.zones[tid][lane] = (pos, width)
            self.readings[tid] = self._read(tid, conn.simulation.getTime(), {})

    def _read(self, tid, now, vehicles):
        loops = self.conn.inductionloop
        result = {d: dict(self.loop_info[d], time_since_detection_s=loops.getTimeSinceDetection(d),
                          occupancy_pct=loops.getLastStepOccupancy(d)) for d in self.native[tid]}
        for lane, (pos, width) in self.zones[tid].items():
            occupied = 0.
            for vid, v in vehicles.get(lane, ()):
                old = self.previous.get(vid)
                start = old.pos if old and old.lane == lane else v.pos
                if start <= pos + width + v.length and v.pos >= pos:
                    if v.pos > start:
                        overlap = min(v.pos, pos + width + v.length) - max(start, pos)
                        occupied += max(0., overlap / (v.pos - start))
                    else:
                        occupied += 1.
            key = (tid, lane)
            if occupied:
                self.last_call[key] = now
            result[lane] = dict(lane_id=lane, detector_source="tls_virtual_zone",
                                position_m=pos, occupancy_pct=min(100., 100. * occupied),
                                time_since_detection_s=now - self.last_call[key] if key in self.last_call else None)
        program = self.current[tid]["program"] if tid in self.current else self.conn.trafficlight.getProgram(tid)
        params = self.programs[tid][program]["params"]
        for row in result.values():
            lane = row.get("approach_lane", row["lane_id"])
            row["max_gap_s"] = float(params.get("max-gap:" + lane, params.get("max-gap", 3.)))
        return result

    def _switch(self, tid, t, state, replay=None, extended=False):
        lights = self.conn.trafficlight
        pid, idx = ((replay["program_id"], replay["phase"]) if replay else
                    (lights.getProgram(tid), lights.getPhase(tid)))
        old = self.current.get(tid)
        if old and extended:
            old["intervention_extended"] = True
        if old and (old["program"], old["phase_index"], old["state"]) == (pid, idx, state):
            return
        if old:
            duration = t - old["start_s"]
            key = (tid, old["program"], old["phase_index"], old["state"])
            if key not in self.eligible:
                program = self.programs[tid][old["program"]]
                self.eligible[key] = _detector_lanes(
                    self.net["detector_topology"][tid], program, old["state"], self.covered[tid]
                ) if old["maxDur"] > old["minDur"] else set()
            eligible_lanes = self.eligible[key]
            evidence = {d: r for d, r in self.readings[tid].items()
                        if r.get("approach_lane", r["lane_id"]) in eligible_lanes}
            termination = classify_termination(old["tls_type"], duration, old["minDur"], old["maxDur"],
                                               evidence.values(), old["intervention_extended"])
            old["termination_evidence"] = {
                d: dict(time_since_last_detection=r["time_since_detection_s"], max_gap_s=r["max_gap_s"])
                for d, r in evidence.items()}
            old.update(end_s=t, duration_s=duration, termination=termination, detectors=self.readings[tid])
            self.phases.append(old)
        start = t
        program = self.programs[tid][pid]
        phase = program["phases"][idx]
        kind = "replay" if replay else program["type"]
        if not old:
            start = t + self.dt - (replay["elapsed"] if replay else lights.getSpentDuration(tid))
        self.current[tid] = dict(tl_id=tid, program=pid, phase_index=idx, state=state,
                                 start_s=start, tls_type=kind, minDur=phase["minDur"], maxDur=phase["maxDur"],
                                 intervention_extended=extended and not old,
                                 detector_source="native_inductloop" if self.native[tid] else "tls_virtual_zone",
                                 Q_x=Counter())
        self.history[tid].append(self.current[tid])

    def crossings_in_step(self, vid, t, parts, queued, terminal=False):
        elapsed = 0.
        for k, (lane, duration) in enumerate(parts[:-1]):
            elapsed += duration
            matches = self.targets.get((lane, parts[k + 1][0]), ())
            if len(matches) > 1:
                destinations = {l for l, _ in parts[k + 1:]}
                matches = [m for m in matches if m[2]["to_lane"] in destinations]
            if len(matches) != 1:
                continue
            tid, idx, move = matches[0]
            phase = self.current[tid]
            if terminal:
                history = self.history[tid]
                phase = history[bisect_right(history, t, key=lambda p: p["start_s"]) - 1]
            movement = move["movement_id"]
            if t + elapsed >= self.start:
                self.discharges["complete_clearance"][movement] += 1
                if t + elapsed < self.end:
                    self.discharges["fixed_window"][movement] += 1
            phase["Q_x"][movement] += 1
            if queued:
                self.queued_counts[movement] += 1
            if self.export:
                self.crossings.append(dict(vehicle_id=vid, t_s=t + elapsed, tl_id=tid,
                                           phase_index=phase["phase_index"], movement_id=movement,
                                           to_lane=move["to_lane"], signal_state_at_crossing=phase["state"][idx],
                                           previously_queued=queued))
            queued = False
            self.slow.pop(vid, None)
            self.queued.discard(vid)

    def step(self, t: float, vehicles: dict[str, Vehicle], states: dict[str, str],
             transitions=None, replay=None, extended_tid=None):
        for tid in self.tls:
            self._switch(tid, t, states[tid], replay[tid] if replay else None, tid == extended_tid)
        by_lane = defaultdict(list)
        for vid, v in vehicles.items():
            prev = self.previous.get(vid)
            if prev and prev.lane != v.lane:
                if transitions is None:
                    parts = _lane_times(_lane_distances(self.net, prev, v, self.dt), v, self.dt)
                else:
                    # Same-step reinsertion changes lanes without a road crossing.
                    parts = transitions.get(vid, ())
                self.crossings_in_step(vid, t, parts, vid in self.queued)
                self.slow.pop(vid, None)
                self.queued.discard(vid)
            if v.lane in self.approaches:
                by_lane[v.lane].append((vid, v))
                self.slow[vid] = self.slow.get(vid, 0.) + self.dt if 0 <= v.speed < .5 else 0.
                if self.slow[vid] >= 2.:
                    self.queued.add(vid)
        for vid in self.slow.keys() - vehicles.keys():
            self.slow.pop(vid)
            self.queued.discard(vid)
        for tid in self.tls:
            self.readings[tid] = self._read(tid, t + self.dt, by_lane)
        self.previous = vehicles

    def summarize(self, end):
        counts = Counter()
        for p in [*self.phases, *self.current.values()]:
            counts.update(p["Q_x"])
        return dict(Q_x=counts, queued_Q_x=self.queued_counts, phases=self.phases, right_censored_phases=[
            dict(p, observed_until_s=end) for p in self.current.values()])


FIELDS = ("co2_kg", "nox_g", "pm10_g", "co_g", "net_elec_kwh", "gross_elec_kwh", "regen_elec_kwh")
XML_FIELDS = ("CO2_abs", "NOx_abs", "PMx_abs", "CO_abs", "electricity_abs")


class SpatialAccountant:
    """Accumulate mg and signed Wh. Regen is a positive magnitude, net = gross - regen."""

    def __init__(self, catchment, track_edges=False):
        self.core = catchment["core_lanes"] | catchment["core_internal_lanes"]
        self.ring = catchment["catchment_ring_lanes"]
        self.small = catchment["catchment_1c_lanes"]
        self.large = catchment["catchment_3c_lanes"]
        self.parent = catchment["lane_edges"]
        self.by_edge = defaultdict(lambda: [0.] * 5) if track_edges else None
        self.by_split_lane = {lane: [0.] * 7 for edge in catchment["split_edges"]
                              for lane in catchment["edge_lanes"][edge]} if track_edges else None
        self.rows = {k: [0.] * 7 for k in ("core", "catchment_ring", "outside", "catchment_1c", "catchment_3c")}

    def add(self, lane, co2, nox, pmx, co, electricity, dt=1.):
        zone = "core" if lane in self.core else "catchment_ring" if lane in self.ring else "outside"
        dest = [self.rows[zone]]
        if lane in self.small:
            dest.append(self.rows["catchment_1c"])
        if lane in self.large:
            dest.append(self.rows["catchment_3c"])
        if self.by_edge is not None:
            edge = self.by_edge[self.parent[lane]]
            split = self.by_split_lane.get(lane)
            for i, rate in enumerate((co2, nox, pmx, co, electricity)):
                edge[i] += rate * dt
                if split is not None:
                    split[i] += rate * dt
        wh = electricity * dt
        if self.by_edge is not None and split is not None:
            split[6 if wh < 0 else 5] += abs(wh)
        for row in dest:
            row[0] += co2 * dt
            row[1] += nox * dt
            row[2] += pmx * dt
            row[3] += co * dt
            row[4] += wh
            if wh < 0:
                row[6] -= wh
            else:
                row[5] += wh

    def totals(self):
        result = {name: {k: v * (1e-6 if k == "co2_kg" else 1e-3) for k, v in zip(FIELDS, row)}
                  for name, row in self.rows.items()}
        for key, a, b in (("catchment_total", "core", "catchment_ring"),
                          ("system_total", "catchment_total", "outside")):
            result[key] = {k: result[a][k] + result[b][k] for k in FIELDS}
        return result


def read_edge_emissions(xml_path, catchment, edge_totals=None, split_lane_totals=None):
    """Use laneData only for edges spanning masks. Keep edgeData independent for reconciliation."""
    account = SpatialAccountant(catchment)
    split = catchment["split_edges"]
    needs_lanes = False
    for _, el in ET.iterparse(xml_path):
        if el.tag == "edge":
            edge = el.attrib["id"]
            values = [float(el.attrib[k]) for k in XML_FIELDS]
            if edge_totals is not None:
                edge_totals[edge] = values
            if edge in split:
                needs_lanes = True
            else:
                account.add(catchment["edge_lanes"][edge][0], *values)
        el.clear()
    if needs_lanes:
        for _, el in ET.iterparse(Path(xml_path).with_suffix(".lanes.xml")):
            if el.tag == "lane" and catchment["lane_edges"][el.attrib["id"]] in split:
                lane = el.attrib["id"]
                values = [float(el.attrib[k]) for k in XML_FIELDS]
                account.add(lane, *values)
                if split_lane_totals is not None:
                    split_lane_totals[lane] = values
            el.clear()
    return account.totals()


def _lane_error(rows, i, *, v2):
    loss = sum(abs(x[i] - y[i]) for x, y in rows)
    reference = sum(abs(y[i]) for _, y in rows)
    scale = max(1e-4 if i == 4 else 1e-3, reference)  # Wh or mg
    if v2 and i == 4:
        # XML reports signed net only. Measure cancellation against live throughput.
        flow = sum(x[5] + x[6] for x, _ in rows if len(x) >= 7)
        scale = max(scale, flow)
        # A complete transfer has disjoint nonzero lane sets. Preserve its
        # signed-net L1 test even if traction and regeneration nearly cancel.
        if (reference >= 1e-4 and sum(abs(x[i]) for x, _ in rows) >= 1e-4
                and not any(x[i] and y[i] for x, y in rows)):
            return loss / reference
    return loss / scale


def _errors(live, xml, live_edges, xml_edges, live_split_lanes, xml_split_lanes, *, v2):
    a, b = live["system_total"], xml["system_total"]
    zones = ("core", "catchment_ring", "outside")
    zone_errors = {zone: {k: abs(live[zone][k] - xml[zone][k]) / max(abs(b[k]), 1e-6)
                          for k in FIELDS[:5]} for zone in (zones + ("catchment_total",) if v2 else zones)}
    zone_self = {}
    for zone in (*zones, "catchment_total"):
        zone_self[zone] = {}
        for field in FIELDS[:5]:
            x, y = live[zone][field], xml[zone][field]
            # Convert the individual edge floors (mg, Wh) to kg, g and kWh.
            floor = 1e-9 if field == "co2_kg" else 1e-7 if field == "net_elec_kwh" else 1e-6
            if v2 and field == "net_elec_kwh":
                flow = live[zone]["gross_elec_kwh"] + live[zone]["regen_elec_kwh"]
                zone_self[zone][field] = abs(x - y) / max(floor, abs(y), flow)
            else:
                zone_self[zone][field] = 0. if max(abs(x), abs(y)) <= floor else abs(x - y) / max(abs(y), floor)
    # The XML rows are in mg and Wh. Use the same scale for both L1 errors.
    reference = xml_edges if xml_edges is not None else xml_split_lanes or {}
    scales = [max(sum(abs(row[i]) for row in reference.values()), 1. if i == 0 else .001) for i in range(5)]

    def discrepancy(observed, expected):
        if observed is None and expected is None:
            return {}
        observed, expected = observed or {}, expected or {}
        keys = observed.keys() | expected.keys()
        zero = [0.] * 5
        return {field: sum(abs(observed.get(e, zero)[i] - expected.get(e, zero)[i]) for e in keys) / scales[i]
                for i, field in enumerate(FIELDS[:5])}

    grouped = discrepancy(live_edges, xml_edges)
    split = discrepancy(live_split_lanes, xml_split_lanes)
    # A busy network can hide a complete transfer between lanes of a quiet edge.
    # SUMO lane IDs end in _<index>, including those on internal edges.
    observed, expected = live_split_lanes or {}, xml_split_lanes or {}
    by_edge = defaultdict(list)
    zero = [0.] * 5
    for lane in observed.keys() | expected.keys():
        by_edge[lane.rsplit("_", 1)[0]].append((observed.get(lane, zero), expected.get(lane, zero)))
    split_self = dict.fromkeys(FIELDS[:5], 0.)
    worst = []
    for edge, rows in by_edge.items():
        errors = {}
        for i, field in enumerate(FIELDS[:5]):
            errors[field] = _lane_error(rows, i, v2=v2)
            split_self[field] = max(split_self[field], errors[field])
        if max(errors.values()) > .001:
            worst.append(dict(edge=edge, max_rel_error=max(errors.values()), relative_error=errors))
    if xml_edges is not None:
        b = dict(co2_kg=sum(row[0] for row in xml_edges.values()) * 1e-6,
                 net_elec_kwh=sum(row[4] for row in xml_edges.values()) * 1e-3)
    co2 = abs(a["co2_kg"] - b["co2_kg"]) / max(b["co2_kg"], 1e-6)
    elec = abs(a["net_elec_kwh"] - b["net_elec_kwh"]) / max(abs(b["net_elec_kwh"]), 1e-6)
    worst_zone = max(max(row.values()) for row in zone_errors.values())
    if v2:
        worst_zone = max(worst_zone, *(max(row.values()) for row in zone_self.values()))
    return dict(co2_rel_error=co2, net_elec_rel_error=elec, lane_grouped_edge_rel_error=grouped,
                split_lane_rel_error=split, split_edge_self_rel_error=split_self, zone_rel_error=zone_errors,
                zone_self_rel_error=zone_self,
                worst_split_edges=sorted(worst, key=lambda r: (-r["max_rel_error"], r["edge"]))[:3],
                within_0_2_percent=max(co2, elec, worst_zone, *grouped.values(), *split.values(),
                                       *split_self.values()) <= .002)


def _add_xml_rows(raw, delta):
    if raw is None:
        return None
    rows = raw.copy()
    for key, changes in delta.items():
        if any(changes[:5]):
            rows[key] = [x + y for x, y in zip(rows.get(key, [0.] * 5), changes[:5])]
    return rows


def reconcile(live, xml, live_edges=None, xml_edges=None, live_split_lanes=None, xml_split_lanes=None,
              *, tripinfo_conservation=None, estop_xml_drop=None, estop_entry_delta=None,
              emergency_stop_meandata_audit=None, short_exit_drop=None, zero_entry_drop=None,
              teleport_lane_delta=None):
    """Retain the raw V1 guard. V2 checks corrected and uncorrected lanes separately."""
    raw = _errors(live, xml, live_edges, xml_edges, live_split_lanes, xml_split_lanes, v2=False)
    audit = dict(emergency_stop_meandata_audit or dict(vehicles=0, ticks=0, lanes=0, affected_edges=[]))
    trip_ok = tripinfo_conservation is None or tripinfo_conservation["within_0_2_percent"] is True
    affected_edges, affected_lanes = set(), set()
    for key, correction in (("dropped", estop_xml_drop), ("upstream_entry_delta", estop_entry_delta),
                            ("submillisecond_lane_exits", short_exit_drop),
                            ("zero_time_lane_entries", zero_entry_drop),
                            ("teleport_lane_delta", teleport_lane_delta)):
        if correction is None or not correction.by_edge:
            continue
        if tripinfo_conservation is None or not trip_ok:
            continue
        affected_edges.update(correction.by_edge)
        affected_lanes.update(k for k, row in correction.by_split_lane.items() if any(row[:5]))
        delta = correction.totals()
        if correction is teleport_lane_delta:
            # A sibling transfer sums to zero. Retain the signed lane amounts in XML units.
            raw[key] = {lane: dict(zip(XML_FIELDS, row)) for lane, row in correction.by_split_lane.items()
                        if any(row[:5])}
        else:
            target = audit if correction is estop_xml_drop or correction is estop_entry_delta else raw
            target[key] = {field: delta["system_total"][field] for field in FIELDS[:5]}
        xml = {zone: {k: v + delta[zone][k] for k, v in row.items()} for zone, row in xml.items()}
        xml_edges = _add_xml_rows(xml_edges, correction.by_edge)
        xml_split_lanes = _add_xml_rows(xml_split_lanes, correction.by_split_lane)
    adjusted = _errors(live, xml, live_edges, xml_edges, live_split_lanes, xml_split_lanes, v2=True)
    # Test the exact recorded correction locally, even on a lane with a much
    # busier sibling. Never fit the correction to the observed discrepancy.
    stop_error = 0.
    zero = [0.] * 5
    # Edge rows hold only the five signed fields. Recover throughput from
    # their own split lanes so the parent check uses the same energy scale.
    edge_flow = Counter()
    if affected_edges:
        for lane, row in (live_split_lanes or {}).items():
            if len(row) >= 7:
                edge_flow[lane.rsplit("_", 1)[0]] += row[5] + row[6]
    for keys, physical, corrected in ((affected_edges, live_edges, xml_edges),
                                      (affected_lanes, live_split_lanes, xml_split_lanes)):
        for k in keys:
            x, y = physical.get(k, zero), corrected.get(k, zero)
            flow = x[5] + x[6] if len(x) >= 7 else edge_flow[k]
            stop_error = max(stop_error, abs(x[4] - y[4]) / max(1e-4, abs(y[4]), flow),
                             *(abs(x[i] - y[i]) / max(abs(x[i]), 1e-3) for i in range(4)))
    audit["max_corrected_rel_error"] = stop_error
    # A large stop correction must not dilute a transfer between other lanes on that edge.
    uncorrected_split_error = 0.
    if affected_lanes:
        affected_split_edges = {lane.rsplit("_", 1)[0] for lane in affected_lanes}
        siblings = defaultdict(list)
        for lane in (live_split_lanes.keys() | xml_split_lanes.keys()) - affected_lanes:
            edge = lane.rsplit("_", 1)[0]
            if edge in affected_split_edges:
                siblings[edge].append((live_split_lanes.get(lane, zero), xml_split_lanes.get(lane, zero)))
        for rows in siblings.values():
            for i in range(5):
                uncorrected_split_error = max(uncorrected_split_error, _lane_error(rows, i, v2=True))
    audit["max_uncorrected_sibling_rel_error"] = uncorrected_split_error
    adjusted["within_0_2_percent"] &= trip_ok and stop_error <= .002 and uncorrected_split_error <= .002
    raw["within_0_2_percent_v1"] = raw["within_0_2_percent"]
    raw["worst_split_edges_v1"] = raw["worst_split_edges"]
    raw.update({k + "_v2": v for k, v in adjusted.items()})
    raw.update(accounting_version=ACCOUNTING_VERSION, emergency_stop_meandata_audit=audit,
               tripinfo_conservation=tripinfo_conservation, worst_split_edges=adjusted["worst_split_edges"],
               within_0_2_percent=adjusted["within_0_2_percent"])
    return raw


class MFD:
    def __init__(self, start_s, dt=.5):
        self.start, self.dt = start_s, dt
        self.rows = []
        self.mfd_anomalies_count = 0
        self.steps = self.running = self.halted = self.arrived = self.waiting_sum = 0
        self.distance = 0.

    def step(self, speeds, arrived, waiting):
        self.steps += 1
        self.arrived += arrived
        for speed in speeds:
            if not 0 <= speed < 100:
                self.mfd_anomalies_count += 1
                continue
            self.running += 1
            self.halted += speed < .1
            self.distance += speed * self.dt
        self.waiting_sum += waiting
        if self.steps * self.dt >= 30:
            self.flush()

    def flush(self):
        if not self.steps:
            return
        duration = self.steps * self.dt
        row = dict(begin_s=self.start, t_s=self.start + duration, N_running=self.running / self.steps,
                   N_halting=self.halted / self.steps, P_veh_km_h=self.distance * 3.6 / duration,
                   G_outflow_veh_h=self.arrived * 3600 / duration, W_uninserted=self.waiting_sum / self.steps)
        assert all(math.isfinite(v) for v in row.values())
        assert row["N_running"] >= 0 and row["P_veh_km_h"] >= 0
        self.rows.append(row)
        self.start += duration
        self.steps = self.running = self.halted = self.arrived = self.waiting_sum = 0
        self.distance = 0.


def _write_json(path, data):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with (gzip.open if path.suffix == ".gz" else open)(path, "wt", encoding="utf-8") as f:
        json.dump(data, f, allow_nan=False, separators=(",", ":"))


class SignalTrace:
    """Row k is the signal observed after motion k and available for decision k+1."""

    def __init__(self, tls_ids, record=None, replay=None):
        if record and replay:
            raise ValueError("Choose either recording or replay")
        self.ids, self.record, self.replay = sorted(tls_ids), record, replay
        self.rows, self.current = {}, {}
        if replay:
            with (gzip.open if Path(replay).suffix == ".gz" else open)(replay, "rt", encoding="utf-8") as f:
                self.rows = json.load(f)

    def apply(self, lights, step):
        if self.replay:
            self.current = self.rows.get(str(step))
            if self.current is None or self.current.keys() != set(self.ids):
                raise ValueError(f"Missing or mismatched signal replay at step {step}")
            for tid, signal in self.current.items():
                lights.setRedYellowGreenState(tid, signal["state"])

    def observe(self, lights, step):
        states = {tid: lights.getRedYellowGreenState(tid) for tid in self.ids}
        if self.record:
            self.rows[str(step)] = {
                tid: dict(state=state, phase=lights.getPhase(tid), elapsed=lights.getSpentDuration(tid),
                          next_switch=lights.getNextSwitch(tid), program_id=lights.getProgram(tid))
                for tid, state in states.items()}
        if self.replay and any(self.current[tid]["state"] != state for tid, state in states.items()):
            raise RuntimeError(f"Signal replay diverged at step {step}")
        return states


class Intervention:
    def __init__(self, spec=None):
        if isinstance(spec, (str, Path)):
            spec = json.loads(Path(spec).read_text(encoding="utf-8"))
        self.spec = spec or {}
        self.kind = self.spec.get("type")
        if spec and (self.kind not in {"inject_single_cycle", "remove_single_cycle",
                                       "restore_detector_call", "restore_discharge_slot"}
                     or spec["t0"] >= spec["t1"]):
            raise ValueError("Invalid single-cycle intervention")

    def active(self, t):
        return bool(self.spec) and self.spec["t0"] <= t < self.spec["t1"]

    def advisory(self, t, start, end):
        if not start <= t < end:
            return False
        if self.kind == "inject_single_cycle":
            return self.active(t)
        return self.kind != "remove_single_cycle" or not self.active(t)

    def restore_call(self, lights, t):
        if self.kind == "restore_detector_call" and self.active(t):
            tid = self.spec["tl_id"]
            if (lights.getPhase(tid) == self.spec["phase_index"] and
                    lights.getNextSwitch(tid) < self.spec["t1"]):
                lights.setPhaseDuration(tid, self.spec["t1"] - t)
                return True
        return False

    def restore_slot(self, t, movement_id):
        return (self.kind == "restore_discharge_slot" and self.active(t)
                and movement_id == self.spec["movement_id"])


@dataclass(slots=True)
class DecisionContext:
    strategy: str
    conn: Any
    now: float
    dt: float
    vehicle_id: str
    vehicle: Vehicle
    movement: dict
    signal: tuple
    lanes: dict
    topology: dict
    detectors: dict


def _controller(cfg, supplied):
    if cfg["strategy"] == "no_eco":
        return None
    if supplied is not None:
        return supplied
    name = "v8_1_controllers_and_qualification"
    return importlib.import_module("." + name if __package__ else name, __package__)


def _queue_and_follower(ordered):
    """Ascending positions. Each queued vehicle leaves the suffix exactly once."""
    queued = sum(v.speed < 2 for _, v in ordered)
    first = 0
    follower = None
    for i, (vid, v) in enumerate(ordered):
        while first < len(ordered) and ordered[first][1].pos <= v.pos + 1:
            queued -= int(ordered[first][1].speed < 2)
            first += 1
        if i and ordered[i - 1][1].pos < v.pos:
            follower = ordered[i - 1][1]
        yield vid, (queued, follower)


def _traffic_index(vehicles, net, legacy):
    lanes = defaultdict(list)
    groups = defaultdict(list)
    for vid, v in vehicles.items():
        lanes[v.lane].append(v)
        if v.lane in net["core_lanes"]:
            groups[v.lane].append((vid, v))
    local, pooled = {}, {}
    for group in groups.values():
        group.sort(key=lambda p: p[1].pos)
        local.update(_queue_and_follower(group))
    if legacy:
        for edge in {net["lane_edges"][lane] for lane in groups}:
            ls = net["edge_lanes"][edge]
            ordered = list(merge(*(groups.get(l, ()) for l in ls), key=lambda p: p[1].pos))
            occ = min(1., 6.5 * len(ordered) / max(15., net["lane_lengths"][ls[0]] * len(ls)))
            pooled.update((vid, (occ, q)) for vid, (q, _) in _queue_and_follower(ordered))
    return lanes, local, pooled


def _approach(module, ctx, phase, elapsed, program, remaining, latency, uncertainty, local, pooled, queued=None):
    v, m, net = ctx.vehicle, ctx.movement, ctx.topology
    tid, link, distance, state = ctx.signal
    act = program["type"] != "static"
    timing = module.compute_movement_phase_windows(program["phases"], phase, elapsed, link, act, remaining)
    stop_lane = m.get("from_lane", v.lane)
    peers = ctx.lanes[stop_lane]
    ahead, follower = local[ctx.vehicle_id]
    if v.lane != stop_lane:
        if queued is None:
            queued = {}
        if stop_lane not in queued:
            queued[stop_lane] = sum(p.speed < 2 for p in peers)
        ahead += queued[stop_lane]
    leader = ctx.conn.vehicle.getLeader(ctx.vehicle_id, 120.)
    if leader and not leader[0]:
        leader = None
    params = program["params"]
    gap = float(params.get("max-gap:" + stop_lane, params.get("max-gap", 3.)))
    sensors = []
    for r in ctx.detectors[tid].values():
        if r.get("approach_lane", r["lane_id"]) != stop_lane:
            continue
        if r["lane_id"] == v.lane:
            offset = r["position_m"] - v.pos
        elif r["lane_id"] == stop_lane:
            offset = distance - (net["lane_lengths"][stop_lane] - r["position_m"])
        else:
            continue
        sensors.append((offset, r["time_since_detection_s"], r.get("max_gap_s", gap)))
    det_distance, since, gap = sensors[0] if sensors else (None, None, gap)
    legacy_occ, legacy_queue = pooled.get(ctx.vehicle_id, (None, None))
    forecast = {}
    if ctx.strategy == "grg_h_v8":
        horizon = max(0., timing.earliest_green_s) if timing.timing_valid else 0.
        lengths, receiving = net["lane_lengths"], m["to_lane"]
        approaching = sum(p is not v and lengths[lane] - p.pos <= max(p.allowed, p.speed) * horizon
                          for lane in net["lane_predecessors"].get(stop_lane, ())
                          for p in ctx.lanes.get(lane, ()))
        exiting = sum(p.speed > 2. and (lengths[receiving] - p.pos) / p.speed <= horizon
                      for p in ctx.lanes[receiving])
        up, downstream = module.forecast_storage_peaks(
            timing, len(peers), len(ctx.lanes[receiving]), approaching, exiting, on_stop_lane=v.lane == stop_lane)
        forecast = dict(forecast_upstream_peak_veh=up, forecast_receiving_peak_veh=downstream)
    return module.ApproachState(
        veh_id=ctx.vehicle_id, now_s=ctx.now, sim_dt=ctx.dt, speed_mps=v.speed,
        speed_limit_mps=v.allowed, dist_to_stopline_m=distance, lane_id=v.lane, edge_id=net["lane_edges"][v.lane],
        movement_id=m["movement_id"], tl_id=tid, tl_link_index=link, signal_state=state,
        is_actuated=act, timing=timing, phase_index=phase, queue_veh_ahead_same_lane=ahead,
        upstream_lane_occ_veh=len(peers), upstream_lane_cap_veh=m["upstream_cap_veh"],
        receiving_lane_occ_veh=len(ctx.lanes[m["to_lane"]]), receiving_lane_cap_veh=m["receiving_cap_veh"],
        leader_gap_m=leader[1] if leader else None, leader_speed_mps=ctx.conn.vehicle.getSpeed(leader[0]) if leader else None,
        follower_gap_m=v.pos - follower.pos if follower else None, follower_speed_mps=follower.speed if follower else None,
        detector_max_gap_s=gap, detector_time_since_last_veh_s=since, detector_distance_m=det_distance,
        secondary_detectors=tuple(sensors[1:]), cmd_latency_s=latency, headway_uncertainty_s=uncertainty,
        phase_remaining_s=remaining,
        legacy_approach_occ=legacy_occ, legacy_queue_veh_ahead=legacy_queue, **forecast)


class Commands:
    """Reconsider every issued speed each step, including when the last approach empties."""

    def __init__(self, cfg, net, controller, intervention, trace, advisory_stream=None):
        self.net, self.decide, self.intervention = net, controller, intervention
        self.strategy = cfg["strategy"]
        self.start, self.end = cfg["advisory_start_s"], cfg["advisory_end_s"]
        self.dt = cfg["step_length"]
        self.trace = trace
        self.advisory_stream = advisory_stream
        self.trace_separator = ""
        self.latency = cfg.get("cmd_latency_s", 0.)
        self.uncertainty = cfg.get("headway_uncertainty_s", .25)
        self.extended_tid = None
        self.suite = None
        if hasattr(controller, "V8ControllerSuite"):
            self.suite = controller.V8ControllerSuite(
                self.strategy, seed=cfg["seed"], b_c=cfg.get("b_c", 1.5), cmd_latency_s=self.latency,
                headway_uncertainty_s=self.uncertainty, withhold_keep_prob=cfg.get("withhold_keep_prob", .5))
        self.reservoir = cfg.get("virtual_downstream_reservoir", False)
        self.received = set()
        self.noise = cfg.get("speed_noise_mps", 0.)
        if self.noise:
            self.rng = random.Random(cfg["seed"] + 777)
        self.active = set()
        self.stats = dict(eligible_vehicle_steps=0, eligible_red_steps=0, commanded_steps=0,
                          commanded_red_steps=0, empirical_advisory_rate=0., abstentions_per_guard=Counter(),
                          restored_phase_extensions=0, restored_slot_steps=0, reservoir_removals=0)
        spec = intervention.spec
        if intervention.kind == "restore_detector_call" and spec["tl_id"] not in net["controlled_tls_ids"]:
            raise ValueError("Target light is outside the catchment")
        if intervention.kind == "restore_discharge_slot" and not any(
                m["movement_id"] == spec["movement_id"] for base in net["movement_map"].values()
                for m in (base, *base.get("alternatives", ()))):
            raise ValueError("Unknown target movement")

    def _timing(self, lights, tid, t):
        if self.trace.replay:
            signal = self.trace.current[tid]
            program = self.net["tls_programs"][tid][signal["program_id"]]
            idx, elapsed = signal["phase"], signal["elapsed"]
            remaining = signal["next_switch"] - t
        else:
            program = self.net["tls_programs"][tid][lights.getProgram(tid)]
            idx, elapsed = lights.getPhase(tid), lights.getSpentDuration(tid)
            remaining = lights.getNextSwitch(tid) - t
        return idx, elapsed, program, max(0., remaining)

    def _movement(self, api, vid, lane, signal):
        direct = self.net["movement_map"].get((lane, *signal[:2]))
        if direct:
            if "alternatives" not in direct:
                return direct
            links = api.getNextLinks(vid)
            return next((m for m in (direct, *direct["alternatives"])
                         if links and m["to_lane"] == links[0][0]), None)

        # Mid-block lanes share a downstream signal link. Read the route only
        # when several stop-line movements actually share its index.
        candidates = self.net["tls_link_movements"].get(signal[:2], ())
        if len(candidates) <= 1:
            return candidates[0] if candidates else None
        route = api.getRoute(vid)[api.getRouteIndex(vid):]
        for i, (edge, target) in enumerate(zip(route, route[1:])):
            matches = [m for m in candidates if self.net["lane_edges"][m["from_lane"]] == edge
                       and m["to_edge"] == target]
            if not matches:
                continue
            if len(matches) == 1:
                return matches[0]
            links = api.getNextLinks(vid)
            return next((m for m in matches if i < len(links) and m["to_lane"] == links[i][0]
                         and (not i or m["from_lane"] == links[i - 1][0])), None)
        return None

    def step(self, conn, t, vehicles, passengers, detectors, step, transitions=None):
        stats, intervention = self.stats, self.intervention
        extended = intervention.restore_call(conn.trafficlight, t)
        self.extended_tid = intervention.spec["tl_id"] if extended else None
        stats["restored_phase_extensions"] += int(extended)
        enabled = intervention.advisory(t, self.start, self.end)
        restoring = intervention.kind == "restore_discharge_slot" and intervention.active(t)
        commands, states, timing, red = {}, [], {}, set()
        tracing = self.advisory_stream is not None
        if tracing:
            observations, reasons = {}, {}
        hysteresis = self.strategy == "grg_h_v8" and self.suite is not None
        if self.suite and (enabled or restoring or hysteresis):
            lanes, local, pooled = _traffic_index(vehicles, self.net, self.strategy.endswith("_v7"))
            queued = {}
        elif (enabled or restoring) and (self.decide or tracing):
            lanes = defaultdict(list)
            for v in vehicles.values():
                lanes[v.lane].append(v)
        if enabled or restoring:
            for vid, v in vehicles.items():
                eligible = enabled and vid in passengers and v.lane in self.net["core_lanes"]
                if not eligible and not (restoring and (v.lane in self.net["core_lanes"] or
                                                        v.lane in self.net["cross_street_lanes"])):
                    continue
                signals = conn.vehicle.getNextTLS(vid)
                signal = signals[0] if signals else None
                if not signal or signal[0] not in self.net["controlled_tls_ids"]:
                    if eligible:
                        stats["eligible_vehicle_steps"] += 1
                        stats["abstentions_per_guard"]["no_controlled_tls"] += 1
                        if tracing:
                            observations[vid] = (None, signal)
                            reasons[vid] = "no_controlled_tls"
                    continue
                move = self._movement(conn.vehicle, vid, v.lane, signal)
                if tracing:
                    observations[vid] = (move, signal)
                if (move and v.lane == move["from_lane"] and signal[3] in ("g", "G")
                        and intervention.restore_slot(t, move["movement_id"])
                        and self._timing(conn.trafficlight, signal[0], t)[3] > 0):
                    commands[vid] = v.allowed
                    stats["restored_slot_steps"] += 1
                elif eligible:
                    stats["eligible_vehicle_steps"] += 1
                    if not move:
                        stats["abstentions_per_guard"]["unresolved_movement"] += 1
                        if tracing:
                            reasons[vid] = "unresolved_movement"
                        continue
                    if signal[3] in ("r", "R"):
                        red.add(vid)
                    if self.decide is None:
                        if tracing:
                            reasons[vid] = "no_eco"
                        continue
                    ctx = DecisionContext(self.strategy, conn, t, self.dt, vid, v, move, signal, lanes, self.net, detectors)
                    if self.suite:
                        tid = signal[0]
                        if tid not in timing:
                            timing[tid] = self._timing(conn.trafficlight, tid, t)
                        states.append(_approach(self.decide, ctx, *timing[tid], self.latency,
                                                self.uncertainty, local, pooled, queued))
                        continue
                    speed, reason = self.decide(ctx)
                    if speed is None:
                        stats["abstentions_per_guard"][reason or "native"] += 1
                        if tracing:
                            reasons[vid] = reason or "native"
                    else:
                        commands[vid] = speed
                        stats["commanded_steps"] += 1
        if self.suite:
            def issue(vid, speed):
                if speed >= 0:
                    commands[vid] = speed
                    stats["commanded_steps"] += 1

            options = {"abstentions": reasons} if tracing else {}
            if hysteresis:
                colours = {tid: conn.trafficlight.getRedYellowGreenState(tid)
                           for tid in self.net["controlled_tls_ids"]}
                options["movement_signals"] = {
                    m["movement_id"]: (colours[tid][index],
                                       len(lanes[m["from_lane"]]), m["upstream_cap_veh"],
                                       len(lanes[m["to_lane"]]), m["receiving_cap_veh"])
                    for (tid, index), movements in self.net["tls_link_movements"].items() for m in movements}
            self.suite.step(states, step, issue, **options)
            if hysteresis:
                for key in ("hysteresis_latch_activations", "hysteresis_latch_clears"):
                    stats[key] = self.suite.telemetry.get(key, 0)
            for key, count in self.suite.telemetry.items():
                if key.startswith("abstain_"):
                    stats["abstentions_per_guard"][key.removeprefix("abstain_")] = count
        stats["eligible_red_steps"] += len(red)
        stats["commanded_red_steps"] += len(red.intersection(commands))
        stats["empirical_advisory_rate"] = stats["commanded_red_steps"] / max(1, stats["eligible_red_steps"])
        # A missing subscription is not an arrival. Keep the release pending until visible.
        for vid in self.active.difference(commands).intersection(vehicles):
            conn.vehicle.setSpeed(vid, -1.)
            self.active.remove(vid)
        # Keep draw order independent of the TraCI subscription order.
        for vid in sorted(commands) if self.noise else commands:
            speed = commands[vid]
            if self.noise and speed >= 0:
                v = vehicles[vid]
                limit = v.allowed
                if (vid in red and self.strategy.endswith("_v8")
                        and self.strategy not in getattr(self.decide, "ORIGINALS", ())):
                    limit = min(limit, v.speed)
                speed = min(limit, max(0., speed + self.rng.gauss(0., self.noise)))
                commands[vid] = speed
            conn.vehicle.setSpeed(vid, speed)
            self.active.add(vid)
        if tracing:
            for vid, (move, signal) in observations.items():
                movement = move["movement_id"] if move else None
                row = dict(t_s=t, veh_id=vid, movement_id=movement, signal_state=signal[3] if signal else None,
                           speed_mps=vehicles[vid].speed, cmd_speed_mps=commands.get(vid),
                           abstention_reason=None if vid in commands else reasons.get(vid, "native"),
                           upstream_occ=len(lanes[move["from_lane"]]) if move else None,
                           receiving_occ=len(lanes[move["to_lane"]]) if move else None,
                           latch_state=self.suite._latches[movement].latched if hysteresis and move else False)
                self.advisory_stream.write(self.trace_separator + json.dumps(row, allow_nan=False, separators=(",", ":")))
                self.trace_separator = ","
        removed = set()
        if self.reservoir:
            receiving = self.net["downstream_receiving_lanes"]
            for vid, parts in (transitions or {}).items():
                if any(lane in receiving for lane, _ in parts):
                    self.received.add(vid)
            for vid, v in vehicles.items():
                if v.lane in receiving:
                    self.received.add(vid)
                elif (vid in self.received and v.lane in self.net["reservoir_exit_lanes"]
                      and 0 <= v.speed < .5 and not conn.vehicle.isStopped(vid)):
                    conn.vehicle.unsubscribe(vid)
                    conn.vehicle.remove(vid)
                    self.received.discard(vid)
                    self.active.discard(vid)
                    removed.add(vid)
                    stats["reservoir_removals"] += 1
        return removed


def _stats(sim):
    def value(key):
        return int(sim.getParameter("", "stats." + key))

    return dict(loaded=value("vehicles.loaded"), inserted=value("vehicles.inserted"),
                running_end=value("vehicles.running"), waiting_end=value("vehicles.waiting"),
                collisions_total=value("safety.collisions"), teleports_total=value("teleports.total"))


@dataclass(slots=True)
class _StopStay:
    previous: Vehicle
    prior_path: tuple | list
    distance: float
    speed_without_traci: float
    accel: float
    slope: float
    parts: tuple | list
    rates: tuple
    held: list


class LiveLedger:
    """A departure is inserted at step end. Only movement intervals have emissions.

    SUMO removes arrivals before post-step getters. Retain pre-arrival integrals
    from departure (including warmup) to isolate the last movement from tripinfo.
    The independent edgeData totals are never used to adjust a live sample.
    """

    def __init__(self, cfg, net, tc):
        self.net, self.dt, self.tc = net, cfg["step_length"], tc
        self.start, self.end = cfg["scoring_start_s"], cfg["scoring_end_s"]
        self.rates = (tc.VAR_CO2EMISSION, tc.VAR_NOXEMISSION, tc.VAR_PMXEMISSION,
                      tc.VAR_COEMISSION, tc.VAR_ELECTRICITYCONSUMPTION)
        self.variables = (*self.rates, tc.VAR_LANE_ID, tc.VAR_SPEED, tc.VAR_LANEPOSITION,
                          tc.VAR_ALLOWED_SPEED, tc.VAR_LENGTH, tc.VAR_TIMELOSS, tc.VAR_STOPSTATE, tc.VAR_SLOPE)
        self.live = {name: SpatialAccountant(net, track_edges=True) for name in WINDOWS}
        self.short_exit_drop = {name: SpatialAccountant(net, track_edges=True) for name in WINDOWS}
        self.zero_entry_drop = {name: SpatialAccountant(net, track_edges=True) for name in WINDOWS}
        self.active_stops = {}
        self.stop_candidates = {}
        self.estop_xml_drop = {name: SpatialAccountant(net, track_edges=True) for name in WINDOWS}
        self.estop_entry_delta = {name: SpatialAccountant(net, track_edges=True) for name in WINDOWS}
        self.estop_audit = {name: dict(vehicles=set(), lanes=set(), ticks=0, entry_ticks=0, entry_deltas=[],
                                       affected_edges=set(), entry_upstream_edges=set()) for name in WINDOWS}
        self.tripinfo_conservation = None
        self.cycle_models, self.type_params = {}, {}
        self.mfd = {name: MFD(self.start, self.dt) for name in WINDOWS}
        self.service = {name: Counter() for name in WINDOWS}
        self.passengers, self.buses = set(), set()
        self.profile = cfg.get("fleet_profile", "default")
        self.penetration, self.compliance = cfg.get("penetration", 1.), cfg.get("compliance", 1.)
        self.seed = cfg.get("seed", 1001)
        self.previous_loss, self.lifetime = {}, {}
        self.sumo_bin_dir = Path(cfg["sumo_bin"]).parent if cfg.get("sumo_bin") else None
        self.offroad_entries = defaultdict(list)
        self.parked_lanes = {}
        self.teleporting, self.teleport_arrivals = set(), set()
        self.teleport_entries = {}
        self.teleport_lane_delta = defaultdict(lambda: SpatialAccountant(net, track_edges=True))
        self.teleported_vehicle_ticks = 0
        self.incomplete_teleports = set()
        self.arrivals, self.arrived_before, self.arrived = {}, 0, 0
        self.removed_before = 0
        self.transitions = {}
        self.previous = {}
        self.planned_next_lane = {}
        self.planned_links = {}
        self.invalid = self.unobserved_arrivals = 0
        self.unresolved_transitions = 0
        self.incomplete = set()
        self.terminal = {name: SpatialAccountant(net) for name in WINDOWS}

    def windows(self, t):
        if t < self.start:
            return ()
        return WINDOWS if t < self.end else WINDOWS[1:]

    def _segments(self, previous, current, duration=None, hint_lane=None):
        dt = self.dt if duration is None else duration
        if not previous or previous.lane == current.lane:
            return [(current.lane, dt)]
        distances = _lane_distances(self.net, previous, current, dt, hint_lane)
        if not distances:
            self.unresolved_transitions += 1
        return _lane_times(distances, current, dt)

    def _record_movement(self, names, parts, rates, speed, *, is_bus: bool = False):
        for lane, dt in parts:
            for name in names:
                self.live[name].add(lane, *rates, dt=dt)

    def _record_interval(self, vid, names, parts, rates, speed, previous):
        self._record_movement(names, parts, rates, speed, is_bus=vid in self.buses)
        # A discarded reminder stays absent until the next lane entry.
        # Only the first segment belongs to that lane, including on arrival.
        if previous and previous.missing_reminder:
            lane, dt = parts[0]
            for name in names:
                self.zero_entry_drop[name].add(lane, *rates, dt=dt)
            parts = parts[1:]  # Never also count this exit as submillisecond.
        elif previous and previous.teleport_reminder is not None and parts[0][0] == previous.lane:
            self._transfer_teleport(names, parts, rates, speed, previous.teleport_reminder)
        # MSMeanData::notifyMove zeroes frontOnLane below NUMERICAL_EPS
        # on exit only. A clipped stop has its own warning-based treatment.
        if len(parts) > 1 and speed > 0:
            for lane, dt in parts[:-1]:
                if 0. < dt < .001:
                    for name in names:
                        self.short_exit_drop[name].add(lane, *rates, dt=dt)

    def _transfer_teleport(self, names, parts, rates, speed, reminder):
        # Movement precedes a lateral change. Only the first segment can
        # still use the virtual lane's reminder. A short exit sampled zero.
        lane, dt = parts[0]
        if len(parts) > 1 and speed > 0. and dt < .001:
            return
        for name in names:
            if not reminder:
                self.zero_entry_drop[name].add(lane, *rates, dt=dt)
                continue
            delta = self.teleport_lane_delta[name]
            delta.add(lane, *rates, dt=dt)
            delta.add(reminder, *rates, dt=-dt)

    def _track_teleports(self, conn, t, arriving):
        sim = conn.simulation
        starting = set(sim.getStartingTeleportIDList())
        ending = set(sim.getEndingTeleportIDList())
        self.teleporting.update(starting)
        self.teleported_vehicle_ticks += len(self.teleporting)
        self.teleport_arrivals.update(arriving & self.teleporting)
        self.teleporting.difference_update(ending, arriving)
        if starting:
            # A same-step reinsert may already expose a different speed and lane.
            # The collision record describes the last on-road move before removal.
            collisions = {c.collider: c for c in sim.getCollisions()}
            for vid in starting:
                crash, previous = collisions.get(vid), self.previous.get(vid)
                if not crash or not previous or crash.lane not in self.net["lane_edges"]:
                    self.invalid += 1
                    self.incomplete_teleports.add(vid)
                    self.incomplete.add(vid)
                    continue
                speed = crash.colliderSpeed
                impact = Vehicle(crash.lane, crash.pos, speed)
                parts = self._segments(previous, impact, hint_lane=self.planned_links.get(vid))
                self.offroad_entries[self.cycle_models[vid]].append(
                    (vid, t, parts, self.lifetime[vid], previous,
                     speed, (speed - previous.speed) / self.dt, previous.slope))
        # During a blocked teleport the route index advances on each virtual
        # edge entry, even though getLaneID is empty.
        for vid in self.teleporting - self.incomplete_teleports:
            index = conn.vehicle.getRouteIndex(vid)
            entry = self.teleport_entries.get(vid)
            if entry is None or entry[0] != index:
                self.teleport_entries[vid] = (index, t, entry is not None)
        return ending

    def _teleport_reminder(self, conn, vid, lane, t):
        # SUMO 1.25 MSVehicleTransfer::add enters lane 0 virtually. A later
        # virtual edge uses the first permitted lane. enterLaneAtInsertion
        # skips registration for TELEPORT, even if freeInsertion chose a sibling.
        _, entered, continued = self.teleport_entries.pop(vid, (None, t, False))
        edge = self.net["lane_edges"][lane]
        if t < self.start:
            return None
        if entered < self.start:
            return ""  # Detector started while off road, so neither lane sampled.
        if edge not in self.net["split_edges"]:
            return None
        lanes = self.net["edge_lanes"][edge]
        reminder = lanes[0]
        if continued:
            kind = conn.vehicle.getVehicleClass(vid)
            reminder = next(l for l in sorted(lanes, key=lambda l: int(l.rsplit("_", 1)[1]))
                            if kind not in conn.lane.getDisallowed(l))
        return reminder if reminder != lane else None

    def step(self, conn, t, removed, queued=()):
        sim, api, tc = conn.simulation, conn.vehicle, self.tc
        prior_transitions = self.transitions
        self.transitions = {}
        departing = set(sim.getDepartedIDList())
        arriving = self.arriving = set(sim.getArrivedIDList()) - removed
        for vid in departing - arriving:
            kind = api.getVehicleClass(vid)
            # HBEFA4 coasting depends on mass and frontal area. Cache the
            # original type before setEmissionClass creates a vehicle-specific ID.
            vtype = api.getTypeID(vid)
            if vtype not in self.type_params:
                area = conn.vehicletype.getParameter(vtype, "frontSurfaceArea")
                self.type_params[vtype] = (api.getMass(vid), float(area) if area else
                                           api.getWidth(vid) * api.getHeight(vid) * math.pi / 4)
            emission = _emission_class(vid, kind, self.profile)
            if emission:
                api.setEmissionClass(vid, emission)
            self.cycle_models[vid] = (emission or api.getEmissionClass(vid), *self.type_params[vtype])
            if kind == "passenger":
                if ((self.penetration == 1 or _det_u01(f"eq:{self.seed}:{vid}") < self.penetration)
                        and (self.compliance == 1 or _det_u01(f"cmp:{self.seed}:{vid}") < self.compliance)):
                    self.passengers.add(vid)
            elif kind == "bus":
                self.buses.add(vid)
            api.subscribe(vid, self.variables)
            self.lifetime[vid] = [0.] * 5
        names = self.windows(t)
        reinserted = self._track_teleports(conn, t, arriving)
        self.arrived += len(arriving)
        if not names:
            self.arrived_before = self.arrived
            self.removed_before += len(removed)
        for vid in arriving:
            self.arrivals[vid] = (t, self.lifetime.pop(vid, [0.] * 5), self.previous.get(vid), vid in queued,
                                  self.planned_links.get(vid))
        self.passengers.difference_update(arriving, removed)
        for vid in removed:
            self.lifetime.pop(vid, None)
        for vid in arriving | removed:
            self.active_stops.pop(vid, None)
            self.teleport_entries.pop(vid, None)

        vehicles = {}
        speeds = []
        parked = 0
        for vid, r in api.getAllSubscriptionResults().items():
            if vid in arriving or vid in removed:
                continue
            lane, speed = r[tc.VAR_LANE_ID], r[tc.VAR_SPEED]
            previous = self.previous.get(vid)
            if vid in self.teleporting:
                self.active_stops.pop(vid, None)
                continue
            if vid in self.active_stops and (speed != 0. or vid in reinserted or r[tc.VAR_STOPSTATE] & 2
                                             or not previous or r[tc.VAR_LANEPOSITION] != previous.pos):
                del self.active_stops[vid]
            if not lane and r[tc.VAR_STOPSTATE] & 2:
                parked += 1
                # Only the first off-road snapshot follows a movement. SUMO has
                # already zeroed its rates, but still exposes the entry kinematics.
                if previous:
                    self.parked_lanes[vid] = previous.lane
                    self.offroad_entries[self.cycle_models[vid]].append(
                        (vid, t, [(previous.lane, self.dt)], self.lifetime[vid], previous, speed,
                         api.getAcceleration(vid), api.getSlope(vid)))
                    continue
                # After scheduled dwell the engine can idle while traffic blocks
                # re-entry. SUMO assigns these measured rates to the bay lane.
                lane = self.parked_lanes.get(vid)
                if not lane:
                    continue
            else:
                speeds.append(speed if lane else math.nan)
                if not lane:
                    self.invalid += 1
                    self.incomplete.add(vid)
                    continue
                current = Vehicle(lane, r[tc.VAR_LANEPOSITION], speed, r[tc.VAR_ALLOWED_SPEED], r[tc.VAR_LENGTH],
                                  r[tc.VAR_SLOPE])
                if 0 <= speed < 100:
                    vehicles[vid] = current
                else:
                    self.invalid += 1
                # Reinsertion, like departure, exposes an idle rate before any road movement.
                if self.parked_lanes.pop(vid, None) or vid in departing or vid in reinserted:
                    if vid in reinserted:
                        current.teleport_reminder = self._teleport_reminder(conn, vid, lane, t)
                    continue
                if previous and previous.lane != current.lane:
                    parts = self._segments(previous, current, hint_lane=self.planned_links.get(vid))
                    self.transitions[vid] = parts
                    # SUMO 1.25 reconstructs oldPos from the final position and Euler
                    # displacement. If passingTime rounds to the full step, notifyMove
                    # returns false and SUMO erases the new lane's MeanData reminder.
                    # A lateral change or a later detector start installs a fresh one.
                    if names and len(parts) > 1 and parts[-1][0] == lane and speed > 0.:
                        old_pos = current.pos - speed * self.dt
                        current.missing_reminder = old_pos < 0. <= current.pos and -old_pos / speed >= self.dt
                elif previous:
                    current.missing_reminder = previous.missing_reminder
                    current.teleport_reminder = previous.teleport_reminder
            rates = tuple(r[k] for k in self.rates)
            if not all(math.isfinite(x) and x != tc.INVALID_DOUBLE_VALUE for x in rates):
                self.invalid += 1
                self.incomplete.add(vid)
                rates = tuple(x if math.isfinite(x) and x != tc.INVALID_DOUBLE_VALUE else 0. for x in rates)
            total = self.lifetime[vid]
            for i, value in enumerate(rates):
                total[i] += value * self.dt
            if vid in self.buses:
                loss = r[tc.VAR_TIMELOSS]
                delay = loss - self.previous_loss.get(vid, 0.)
                self.previous_loss[vid] = loss
            if names:
                parts = self.transitions.get(vid, ((lane, self.dt),))
                self._record_interval(vid, names, parts, rates, speed, previous)
                if speed == 0. and previous and not (r[tc.VAR_STOPSTATE] & 2):
                    self._track_stop(api, vid, t, previous, current, prior_transitions, parts, rates)
            if vid in self.buses:
                for name in names:
                    self.service[name]["bus_co2_kg"] += rates[0] * self.dt * 1e-6
                    self.service[name]["bus_delay_s"] += delay
        self.previous = vehicles
        # Snapshot the next longitudinal connection (external to_lane and internal via_lane) after lane changes.
        self.planned_next_lane.clear()
        self.planned_links.clear()
        for vid, v in vehicles.items():
            if self.net["lane_lengths"][v.lane] - v.pos <= max(v.allowed, v.speed) * self.dt + 10.:
                links = api.getNextLinks(vid)[:4]
                if links:
                    self.planned_next_lane[vid] = links[0][0]
                    self.planned_links[vid] = tuple(link[i] for link in links for i in (0, 4)
                                                    if len(link) > i and link[i])
        if names:
            waiting = len(sim.getPendingVehicles())
            running_veh_s = (len(speeds) + parked + len(self.teleporting)) * self.dt
            waiting_veh_s = waiting * self.dt
            for name in names:
                self.mfd[name].step(speeds, len(arriving), waiting)
                service = self.service[name]
                service["arrived"] += len(arriving)
                service["reservoir_removed"] += len(removed)
                service["running_vehicle_time_s"] += running_veh_s
                service["waiting_vehicle_time_s"] += waiting_veh_s
                service["total_travel_time_s"] += running_veh_s + waiting_veh_s
        return vehicles

    def _track_stop(self, api, vid, t, previous, current, prior_transitions, parts, rates):
        stay = self.active_stops.get(vid)
        if stay:
            # Held ticks spend the full step on one lane. Compress identical
            # consecutive rates, splitting runs at the fixed-window boundary.
            if stay.held and stay.held[-1][1] == rates and t != self.end:
                stay.held[-1][2] += 1
            else:
                stay.held.append([t, rates, 1])
            # Longitudinal sampling precedes the lateral move. The last
            # stationary interval still belongs to the unsampled old lane.
            if current.lane != previous.lane:
                del self.active_stops[vid]
            return
        # SUMO warns during longitudinal motion, before any lateral change.
        lane = parts[-1][0]
        lengths = self.net["lane_lengths"]
        if lengths[lane] >= 5. and lengths[lane] - current.pos > 1. and current.pos > .05:
            return
        distance = lengths[previous.lane] - previous.pos + sum(lengths[s] for s, _ in parts[1:])
        stay = _StopStay(previous, prior_transitions.get(vid, ()), distance, api.getSpeedWithoutTraCI(vid),
                         api.getAcceleration(vid), current.slope, parts, rates, [])
        self.stop_candidates[vid, lane, t] = stay
        if current.lane == lane:  # Changing lanes immediately restores sampling.
            self.active_stops[vid] = stay

    def _model_rates(self, tmp, by_class):
        """Evaluate observed kinematics with the native vehicle's coasting parameters."""
        from sumolib import checkBinary

        tool = checkBinary("emissionsDrivingCycle", self.sumo_bin_dir)
        timeline, output = tmp / "cycle.txt", tmp / "cycle.csv"
        vtype = tmp / "cycle.add.xml"
        for (emission, mass, area), entries in by_class.items():
            vtype.write_text(f'<additional><vType id="cycle" mass="{mass}">'
                             f'<param key="frontSurfaceArea" value="{area}"/></vType></additional>')
            with timeline.open("w") as stream:
                for i, (*_, speed, accel, slope) in enumerate(entries):
                    stream.write(f"{i};{speed};{accel};{slope}\n")
            subprocess.run([tool, "-t", str(timeline), "--have-slope", "-e", emission,
                            "--additional-files", str(vtype), "-o", str(output)],
                           check=True, stdout=subprocess.DEVNULL)
            with output.open() as stream:
                for entry, row in zip(entries, stream, strict=True):
                    # Timeline columns: t, v, a, slope, CO, CO2, HC, PMx, NOx, fuel, electricity.
                    values = row.split(";")
                    yield entry, tuple(float(values[i]) for i in (5, 8, 7, 4, 10))

    def _finish_offroad_entries(self, tmp):
        # A rounded impact also biases the final trip increment when the
        # vehicle arrives before leaving the reinsertion lane.
        precise, regular = [], defaultdict(list)
        for model, entries in self.offroad_entries.items():
            for entry in entries:
                vid, _, _, _, previous, *_ = entry
                arrival = self.arrivals.get(vid)
                last = arrival and arrival[2]
                if previous.teleport_reminder is not None or (last and last.teleport_reminder is not None):
                    precise.append(entry)
                else:
                    regular[model].append(entry)
        samples = chain(self._model_rates(tmp, regular), self._teleport_rates(tmp, precise))
        for (vid, t, parts, lifetime, previous, speed, *_), rates in samples:
            # The arrival record retains this same list, including warmup.
            for i, rate in enumerate(rates):
                lifetime[i] += rate * self.dt
            self._record_interval(vid, self.windows(t), parts, rates, speed, previous)
            for name in self.windows(t):
                if vid in self.buses:
                    self.service[name]["bus_co2_kg"] += rates[0] * self.dt * 1e-6
        self.offroad_entries.clear()

    def _stop_upstream(self, previous, path, offset):
        # Only junction crossings retain reminders. A prior lateral move cleared them.
        if not path or path[-1][0] != previous.lane:
            return None
        # SUMO clips the front but retains the unclipped displacement, so the
        # reminder sees oldPos = previous.pos - offset. Walk back across vias
        # only as far as the reminders still active under the vehicle's rear.
        back = previous.pos
        for lane, _ in reversed(path[:-1]):
            if back > previous.length:
                break
            back += self.net["lane_lengths"][lane]
            if offset <= back:
                return lane
        return None

    def _rate_inputs(self, tmp, entries):
        """One isolated lane per native rate sample, outside the traffic run."""
        net, routes = ET.Element("net", version="1.20"), ET.Element("routes")
        for i, (vid, *_, speed, accel, slope) in enumerate(entries):
            key = str(i)
            edge = ET.SubElement(net, "edge", {"id": key, "from": "a"+key, "to": "b"+key})
            rise = 1000 * math.tan(math.radians(slope))
            ET.SubElement(edge, "lane", id=key+"_0", index="0", speed="100", length="1000",
                          shape=f"0,0,0 1000,0,{rise}")
            emission, mass, area = self.cycle_models[vid]
            vehicle_type = ET.SubElement(routes, "vType", id=key, emissionClass=emission, mass=str(mass),
                                         maxSpeed="100", speedFactor="1")
            ET.SubElement(vehicle_type, "param", key="frontSurfaceArea", value=str(area))
            vehicle = ET.SubElement(routes, "vehicle", id=key, type=key, depart="0", departSpeed=str(speed))
            ET.SubElement(vehicle, "route", edges=key)
        for edge in list(net):
            for node, x, incoming in (("from", "0", ""), ("to", "1000", edge[0].get("id"))):
                ET.SubElement(net, "junction", id=edge.get(node), type="dead_end", x=x, y="0",
                              incLanes=incoming, intLanes="")
        ET.ElementTree(net).write(tmp / "rates.net.xml")
        ET.ElementTree(routes).write(tmp / "rates.rou.xml")

    def _teleport_rates(self, tmp, entries):
        """Query saved kinematics at native precision before any movement."""
        if not entries:
            return
        import traci
        from sumolib import checkBinary

        self._rate_inputs(tmp, entries)
        traci.start([checkBinary("sumo", self.sumo_bin_dir), "-n", str(tmp / "rates.net.xml"),
                     "-r", str(tmp / "rates.rou.xml"), "--end", "1", "--no-step-log"])
        try:
            traci.simulationStep()
            for i, entry in enumerate(entries):
                key = str(i)
                speed, accel, _ = entry[-3:]
                traci.vehicle.setPreviousSpeed(key, speed, accel)
                traci.vehicle.subscribe(key, self.rates)
                row = traci.vehicle.getSubscriptionResults(key)
                yield entry, tuple(row[k] for k in self.rates)
        finally:
            traci.close()

    def _stop_rates(self, tmp, entries):
        """Evaluate zero-acceleration MeanData samples without driving-cycle CSV rounding."""
        from sumolib import checkBinary

        for vid, *_, accel, slope in entries:
            if accel != 0.:
                raise ValueError(f"Nonzero acceleration after emergency clipping for {vid}")
        self._rate_inputs(tmp, entries)
        subprocess.run([checkBinary("sumo", self.sumo_bin_dir), "-n", "rates.net.xml", "-r", "rates.rou.xml",
                        "--end", "1", "--no-step-log", "--emission-output", "rates.xml",
                        "--emission-output.precision", "12"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
        samples = {int(row.get("id")): row for row in ET.parse(tmp / "rates.xml").iter("vehicle")}
        for i, entry in enumerate(entries):
            yield entry, tuple(float(samples[i].attrib[k.removesuffix("_abs")]) for k in XML_FIELDS)

    def _finish_stop_entries(self, tmp):
        # SUMO 1.25 MSVehicle emits a variable reason followed by mandatory
        # decel, offset and time. Emergency braking is a different warning.
        pattern = re.compile(r"Vehicle '(.+?)' performs emergency stop at the end of lane '(.+?)'.*?"
                             r"\(decel=[^,]+, offset=([-\d.]+)\), time=(\d+(?:\.\d+)?)")
        entries = []
        warnings = tmp / "warnings.log"
        if warnings.exists():
            with warnings.open(encoding="utf-8") as stream:
                for line in stream:
                    if match := pattern.search(line):
                        vid, lane, offset, t = match.groups()
                        key = vid, lane, float(t)
                        stay = self.stop_candidates.pop(key, None)
                        if stay:
                            self._audit_stop(*key, stay, float(offset), entries)
        self.active_stops.clear()
        self.stop_candidates.clear()
        if not entries:
            return
        for (vid, t, lane, rates, duration, native, reminder, mean, *_), mean_rates in self._stop_rates(tmp, entries):
            if reminder:
                self._transfer_teleport(self.windows(t), [(lane, self.dt)], mean_rates, mean, reminder)
            delta = [r * duration - old * self.dt for r, old in zip(rates, mean_rates)]
            for name in self.windows(t):
                self.estop_entry_delta[name].add(lane, *delta)
                self.estop_audit[name]["entry_deltas"].append(
                    dict(veh_id=vid, t_s=t, lane_id=lane, duration_s=duration, speed_without_traci_mps=native,
                         preclip_speed_mps=2 * mean, delta=dict(zip(XML_FIELDS, delta))))

    def _audit_stop(self, vid, lane, t, stay, offset, entries):
        # MeanData reconstructs oldPos from the clipped front and the full
        # displacement. Even on a crossing this can put it before a short via.
        if offset > stay.previous.pos:
            upstream = self._stop_upstream(stay.previous, stay.prior_path, offset)
            duration = 0.
        elif len(stay.parts) > 1:
            upstream, duration = stay.parts[0]
        else:
            return  # Same lane, no apparent re-entry. Sampling continues.
        # A previously discarded reminder cannot produce an upstream sample.
        # Its movement and any wait on that lane are already in zero_entry_drop.
        reminder = stay.previous.teleport_reminder
        missing = stay.previous.lane if stay.previous.missing_reminder or reminder == "" else None
        if upstream == missing:
            upstream = None
        if reminder:
            # Undo the provisional physical share. Only the actual upstream
            # reminder can transfer the full mean-speed sample on a clipped tick.
            self._transfer_teleport(self.windows(t), stay.parts, [-r for r in stay.rates], 0., reminder)
            if upstream != stay.previous.lane:
                reminder = None
        edges = self.net["lane_edges"]
        for name in self.windows(t):
            audit = self.estop_audit[name]
            audit["vehicles"].add(vid)
            audit["lanes"].add(lane)
            audit["ticks"] += 1
            if upstream:
                audit["entry_ticks"] += 1
                audit["entry_upstream_edges"].add(edges[upstream])
                audit["affected_edges"].add(edges[upstream])
            for segment, dt in stay.parts:
                if segment != upstream and segment != missing:
                    audit["affected_edges"].add(edges[segment])
                    self.estop_xml_drop[name].add(segment, *stay.rates, dt=dt)
        for tick, rates, count in stay.held:
            for name in self.windows(tick):
                self.estop_audit[name]["ticks"] += count
                if lane != missing:
                    self.estop_xml_drop[name].add(lane, *rates, dt=count * self.dt)
        if upstream:
            # MeanData assigns the whole tick upstream at the mean of the
            # pre-clip and stopped speeds. The warning includes commanded motion
            # that getSpeedWithoutTraCI can omit.
            speed = (stay.distance + offset) / self.dt
            entries.append((vid, t, upstream, stay.rates, duration, stay.speed_without_traci, reminder,
                            speed / 2., stay.accel, stay.slope))

    def finish_trips(self, path, observer):
        tmp = Path(path).parent
        if self.offroad_entries:
            self._finish_offroad_entries(tmp)
        if self.stop_candidates:
            self._finish_stop_entries(tmp)
        # Removed vehicles have already left both maps. Never count an uninserted
        # tripinfo record as an observed vehicle, even when SUMO writes one.
        remaining = self.lifetime.keys() | self.arrivals.keys()
        tracked = len(remaining)
        xml_total = [0.] * 5
        live_total = [sum(row[i] for row in self.lifetime.values()) for i in range(5)]
        last_ticks = defaultdict(list)
        terminal_transfers = []
        n_checked = n_failed = n_cutoff = 0
        max_vehicle_error = 0.

        def vehicle_error(observed, expected):
            return max(abs(x - y) / max(abs(y), 1e-4 if i == 4 else 1e-2)
                       for i, (x, y) in enumerate(zip(observed, expected)))

        def check_vehicle(observed, expected):
            nonlocal n_checked, n_failed, max_vehicle_error
            error = vehicle_error(observed, expected)
            n_checked += 1
            n_failed += int(error > .002)
            max_vehicle_error = max(max_vehicle_error, error)

        for _, trip in ET.iterparse(path):
            if trip.tag != "tripinfo":
                continue
            vid = trip.attrib["id"]
            emissions = trip.find("emissions")
            if vid not in remaining or emissions is None:
                trip.clear()
                continue
            remaining.remove(vid)
            expected = tuple(float(emissions.attrib[k]) for k in XML_FIELDS)
            for i, value in enumerate(expected):
                xml_total[i] += value
            if vid in self.lifetime:
                check_vehicle(self.lifetime[vid], expected)
            else:
                t, prior, previous, queued, hint_lane = self.arrivals.pop(vid)
                for i, value in enumerate(prior):
                    live_total[i] += value
                lane = trip.attrib["arrivalLane"]
                if vid in self.teleport_arrivals and vid not in self.incomplete:
                    # Beyond the last edge there is no separate arrival movement.
                    check_vehicle(prior, expected)
                elif lane not in self.net["lane_edges"] or not previous or vid in self.incomplete:
                    self.unobserved_arrivals += 1
                    check_vehicle(prior, expected)
                else:
                    # The tripinfo emissions device accounts for a whole Euler tick.
                    speed = float(trip.attrib["arrivalSpeed"])
                    # Always evaluate the nominal movement, even when the device
                    # shows no increment. Only the spatial split uses its residual.
                    model = self.cycle_models[vid]
                    last_ticks[model].append((prior, expected, model, previous.speed, speed,
                                              (speed - previous.speed) / self.dt, previous.slope))
                    pos = float(trip.attrib["arrivalPos"])
                    current = Vehicle(lane, pos, speed)
                    distances = _lane_distances(self.net, previous, current, self.dt, hint_lane)
                    if not distances:
                        self.unobserved_arrivals += 1
                        trip.clear()
                        continue
                    # Tripinfo reports the target even on overshoot or early arrival
                    # within POSITION_EPS. MSMeanData counts the front's Euler motion
                    # up to the lane end. Preserve the distance on every prior lane.
                    last = distances[-1][0]
                    upstream = sum(d for _, d in distances[:-1])
                    start_pos = previous.pos if len(distances) == 1 else 0.
                    remaining_lane = self.net["lane_lengths"][last] - start_pos
                    on_last = max(0., min(speed * self.dt - upstream, remaining_lane))
                    distances[-1] = (last, on_last)
                    dt = min(self.dt, (upstream + on_last) / speed) if speed > 0 else self.dt
                    parts = _lane_times(distances, current, dt)
                    if len(parts) > 1:
                        observer.crossings_in_step(vid, t, parts, queued, terminal=True)
                    rates = [(x - value) / self.dt for x, value in zip(expected, prior)]
                    if vid in self.buses:
                        delay = float(trip.attrib["timeLoss"]) - self.previous_loss.get(vid, 0.)
                    # A direct arrival can exit the lane without a second segment.
                    # Below NUMERICAL_EPS there is no sample to take from a sibling.
                    if (len(parts) == 1 and speed * self.dt > remaining_lane and 0. < dt < .001
                            and not previous.missing_reminder):
                        for name in self.windows(t):
                            self.short_exit_drop[name].add(last, *rates, dt=dt)
                        previous = None
                    elif previous.teleport_reminder is not None:
                        # Keep the trip increment in the physical ledger, but
                        # evaluate the transfer independently from kinematics.
                        terminal_transfers.append((vid, t, parts, previous.teleport_reminder, speed,
                                                   (speed - previous.speed) / self.dt, previous.slope))
                        previous = None
                    self._record_interval(vid, self.windows(t), parts, rates, speed, previous)
                    for name in self.windows(t):
                        for segment, part in parts:
                            self.terminal[name].add(segment, *rates, dt=part)
                        if vid in self.buses:
                            self.service[name]["bus_co2_kg"] += rates[0] * dt * 1e-6
                            self.service[name]["bus_delay_s"] += delay
            trip.clear()
        self.unobserved_arrivals += len(self.arrivals)
        for (_, t, parts, reminder, speed, *_), rates in self._teleport_rates(tmp, terminal_transfers):
            self._transfer_teleport(self.windows(t), parts, rates, speed, reminder)

        def record_last(prior, expected, rates):
            check_vehicle([x + rate * self.dt for x, rate in zip(prior, rates)], expected)
            for i, rate in enumerate(rates):
                live_total[i] += rate * self.dt

        brackets = defaultdict(list)
        for (prior, expected, model, prev, speed, _, slope), rates in self._model_rates(tmp, last_ticks):
            nominal = [x + rate * self.dt for x, rate in zip(prior, rates)]
            if (speed < prev and model[0].startswith("HBEFA4/") and vehicle_error(nominal, expected) > .002):
                for v in (speed - 1e-5, speed + 1e-5):
                    brackets[model].append((prior, expected, rates, v, (v - prev) / self.dt, slope))
            else:
                record_last(prior, expected, rates)
        # One paired probe per failed deceleration. A continuous change in
        # model rates cannot authorize a correction, nor can mixing pollutants.
        if brackets:
            probes = iter(self._model_rates(tmp, brackets))
            for (prior, expected, nominal, *_), low in probes:
                _, high = next(probes)
                selected = nominal
                if not any(low) and high[0] > 0:
                    for endpoint in (low, high):
                        observed = [x + rate * self.dt for x, rate in zip(prior, endpoint)]
                        if vehicle_error(observed, expected) <= .002:
                            selected = endpoint
                            n_cutoff += 1
                            break
                record_last(prior, expected, selected)
        errors = {field: abs(x - y) / max(abs(y), 1e-4 if i == 4 else .001)
                  for i, (field, x, y) in enumerate(zip(FIELDS, live_total, xml_total))}
        self.tripinfo_conservation = dict(
            tracked_vehicles=tracked, unfinished_vehicles=len(self.lifetime), missing_tripinfo=len(remaining),
            incomplete_teleported_vehicles=len(self.incomplete_teleports),
            live_lifetime=dict(zip(XML_FIELDS, live_total)), tripinfo_total=dict(zip(XML_FIELDS, xml_total)),
            relative_error=errors, max_rel_error=max(errors.values()),
            n_vehicles_checked=n_checked, n_vehicles_failed=n_failed, max_vehicle_rel_error=max_vehicle_error,
            fuel_cutoff_bracket_matches=n_cutoff,
            within_0_2_percent=not self.incomplete and not remaining and not n_failed and max(errors.values()) <= .002)

    def window(self, name, initial, final, actual_end, xml_path, cohort_due_count, fixed_window_due_count=None):
        service = self.service[name]
        for key in ("collisions_total", "teleports_total"):
            service[key] = final[key] - initial[key]
        # Only warmup vehicles still outstanding at scoring start belong to this window.
        excluded = self.arrived_before + self.removed_before
        due = cohort_due_count - excluded
        window_due = due
        if name == "fixed_window" and fixed_window_due_count is not None:
            window_due = fixed_window_due_count - excluded
        # SUMO can pre-read explicit vehicles before their first eligible insertion
        # tick. Keep that raw loaded count separate from the scheduled balance.
        loaded = final["loaded"] - excluded
        residual = window_due - (service["arrived"] + final["running_end"] + final["waiting_end"]
                                 + service["reservoir_removed"])
        details = dict(service, loaded=loaded, running_start=initial["running_end"],
                       inserted=final["inserted"] - excluded,
                       running_end=final["running_end"], waiting_end=final["waiting_end"],
                       unfinished_running_end=final["running_end"], uninserted_waiting_end=final["waiting_end"],
                       reservoir_removed_in_window=service["reservoir_removed"],
                       cohort_conservation_residual=residual,
                       cohort_conservation_ok=residual == 0 and window_due <= loaded <= due,
                       cohort_due_count=due, cohort_arrived=service["arrived"],
                       completed_demand_ratio=service["arrived"] / max(due, 1),
                       bus_delay_s=service["bus_delay_s"], bus_co2_kg=service["bus_co2_kg"])
        if name == "fixed_window":
            details.update(fixed_window_due_count=window_due, deferred_substep_departures=due - window_due)
        bins = self.mfd[name]
        bins.flush()
        edge_totals, split_totals = {}, {}
        xml = read_edge_emissions(xml_path, self.net, edge_totals, split_totals)
        account = self.live[name]
        live = account.totals()
        audit = self.estop_audit[name]
        stop_info = dict(vehicles=len(audit["vehicles"]), ticks=audit["ticks"], lanes=len(audit["lanes"]),
                         lane_ids=sorted(audit["lanes"]), entry_ticks=audit["entry_ticks"],
                         entry_deltas=audit["entry_deltas"],
                         affected_edges=sorted(audit["affected_edges"]),
                         entry_upstream_edges=sorted(audit["entry_upstream_edges"]))
        return dict(start_s=self.start, end_s=actual_end, emissions_xml=xml, emissions_live=live,
                    arrival_interval_from_tripinfo=self.terminal[name].totals()["system_total"],
                    reconciliation=reconcile(live, xml, account.by_edge, edge_totals,
                                             account.by_split_lane, split_totals,
                                             tripinfo_conservation=self.tripinfo_conservation,
                                             estop_xml_drop=self.estop_xml_drop[name],
                                             estop_entry_delta=self.estop_entry_delta[name],
                                             short_exit_drop=self.short_exit_drop[name],
                                             zero_entry_drop=self.zero_entry_drop[name],
                                             teleport_lane_delta=self.teleport_lane_delta.get(name),
                                             emergency_stop_meandata_audit=stop_info), service_ledger=details,
                    mfd_30s_series=bins.rows, mfd_anomalies_count=bins.mfd_anomalies_count)


def _freeze_routes(source, target, begin, end, dt):
    """Count departures and last-tick eligibility in [begin, end), optionally writing the frozen routes."""
    def ms(seconds):
        return int(seconds * 1000 + .5)

    last_tick = ms(end) - ms(dt)
    due = fixed_due = 0
    output = target.open("wb") if target is not None else nullcontext()
    with output as dst, (gzip.open if source.suffix == ".gz" else open)(source, "rb") as src:
        events = ET.iterparse(src, events=("start", "end"))
        _, root = next(events)
        if dst is not None:
            dst.write(b"<routes>\n")
        depth = 0
        for event, item in events:
            if event == "start":
                depth += 1
                continue
            depth -= 1
            if depth != 0:
                continue
            root.clear()
            if item.tag in ("vehicle", "trip", "person", "container"):
                depart = float(item.attrib["depart"])
                if not begin <= depart < end:
                    continue
                if item.tag in ("vehicle", "trip"):
                    due += 1
                    fixed_due += ms(depart) <= last_tick
            elif item.tag == "flow":
                # Berlin buses are periodic. Preserve their original clock when warmup
                # starts partway through a flow, including SUMO's native ID numbering.
                if "period" not in item.attrib or "number" in item.attrib:
                    raise ValueError("Frozen clearance requires scheduled vehicles or fixed-period flows")
                first = ms(float(item.get("begin", 0.)))
                period = ms(float(item.attrib["period"]))
                stop = min(end, float(item.get("end", end)))
                first += max(0, (ms(begin) - first + period - 1) // period) * period
                count = (ms(stop) - 1 - first) // period + 1
                if count <= 0:
                    continue
                due += count
                fixed_due += min(count, max(0, (last_tick - first) // period + 1))
                item.set("end", str(stop))
            if dst is not None:
                dst.write(ET.tostring(item, encoding="utf-8"))
        if dst is not None:
            dst.write(b"</routes>\n")
    return due, fixed_due


def count_deferred_substep_departures(sumocfg, scoring_end_s, step_length):
    """Count scheduled departures after the final insertion tick and strictly before scoring ends."""
    config = Path(sumocfg).resolve()
    routes = ET.parse(config).find(".//route-files")
    deferred = 0
    if routes is not None:
        for path in routes.attrib["value"].split(","):
            due, eligible = _freeze_routes(config.parent / path.strip(), None, scoring_end_s - step_length,
                                           scoring_end_s, step_length)
            deferred += due - eligible
    return deferred


def _start(cfg, tmp, split_edges):
    import traci.constants as tc
    # libsumo runs its own embedded engine and ignores the binary path.
    if cfg.get("sumo_bin"):
        import traci as engine
    else:
        try:
            import libsumo as engine
        except ImportError:
            import traci as engine

    config = Path(cfg["sumocfg"]).resolve()
    settings = ET.parse(config)
    freeze = cfg.get("freeze_cohort_at_scoring_end", True)
    if not freeze and cfg["clearance_end_s"] > cfg["scoring_end_s"]:
        raise ValueError("Extended clearance requires freeze_cohort_at_scoring_end")
    routes = settings.find(".//route-files")
    frozen = []
    cfg["_cohort_due_count"] = cfg["_fixed_window_due_count"] = 0
    if routes is not None:
        for path in routes.attrib["value"].split(","):
            target = tmp / f"cohort_{len(frozen)}.rou.xml"
            due, fixed_due = _freeze_routes(config.parent / path.strip(), target, cfg["begin_s"],
                                            cfg["scoring_end_s"], cfg["step_length"])
            cfg["_cohort_due_count"] += due
            cfg["_fixed_window_due_count"] += fixed_due
            frozen.append(str(target))
    additional = settings.find(".//additional-files")
    files = [] if additional is None else [
        str((config.parent / p.strip()).resolve()) for p in additional.attrib["value"].split(",")
        if p.strip() and not p.strip().lower().endswith((".poly.xml", ".poly.xml.gz"))]
    files.extend(map(str, cfg.get("extra_additional_files", ())))
    definitions = ET.Element("additional")
    for name, end in zip(WINDOWS, (cfg["scoring_end_s"], cfg["clearance_end_s"])):
        ET.SubElement(definitions, "edgeData", id=name, type="emissions", withInternal="true",
                      begin=str(cfg["scoring_start_s"]), end=str(end), excludeEmpty="true",
                      file=str(tmp / (name + ".xml")))
        if split_edges:
            ET.SubElement(definitions, "laneData", id=name + "_split", type="emissions", withInternal="true",
                          edges=" ".join(sorted(split_edges)), begin=str(cfg["scoring_start_s"]),
                          end=str(end), excludeEmpty="true", file=str(tmp / (name + ".lanes.xml")))
    extra = tmp / "measures.add.xml"
    ET.ElementTree(definitions).write(extra, encoding="utf-8")
    files.append(str(extra))
    cmd = [str(cfg.get("sumo_bin") or "sumo"), "-c", str(config), "--net-file", str(Path(cfg["net_xml"]).resolve()),
           "--additional-files", ",".join(files), "--step-length", str(cfg["step_length"]),
           "--begin", str(cfg["begin_s"]), "--end", str(cfg["clearance_end_s"]), "--seed", str(cfg["seed"]),
           "--precision", "10", "--no-step-log", "true", "--device.emissions.probability", "1",
           "--tripinfo-output", str(tmp / "trips.xml"), "--tripinfo-output.write-unfinished", "true",
           "--statistic-output", str(tmp / "stats.xml"), "--summary-output", str(tmp / "summary.xml"),
           "--error-log", str(tmp / "warnings.log")]
    if freeze and frozen:
        cmd.extend(["--route-files", ",".join(frozen)])
    if cfg.get("time_to_teleport") is not None:
        cmd.extend(["--time-to-teleport", str(cfg["time_to_teleport"])])
    if cfg.get("rerouting"):
        cmd.extend(["--device.rerouting.probability", "1.0", "--device.rerouting.period", "120"])
    engine.start(cmd)
    return engine, tc


def _run_steps(conn, tc, cfg, net, controller, intervention, trace, advisory_stream=None):
    sim, lights = conn.simulation, conn.trafficlight
    start, end, cap = cfg["scoring_start_s"], cfg["scoring_end_s"], cfg["clearance_end_s"]
    # Additional files can replace network programs, including their type and duration bounds.
    for tid in trace.ids:
        for logic in lights.getAllProgramLogics(tid):
            phases = [dict(state=p.state, duration=p.duration, next=tuple(p.next),
                           minDur=p.duration if p.minDur < 0 else p.minDur,
                           maxDur=p.duration if p.maxDur < 0 else p.maxDur) for p in logic.phases]
            net["tls_programs"].setdefault(tid, {})[logic.programID] = dict(
                type="static" if logic.type == tc.TRAFFICLIGHT_TYPE_STATIC else "actuated",
                phases=phases, params=dict(logic.subParameter))
    obs = TrueSignalDischargeObserver(conn, net, cfg["step_length"], bool(cfg.get("export_event_trace")), start, end)
    ledger = LiveLedger(cfg, net, tc)
    commands = Commands(cfg, net, controller, intervention, trace, advisory_stream)
    vehicles = {}
    step = 0
    now = sim.getTime()
    while now < cap:
        if now == start:
            initial = _stats(sim)
        removed = commands.step(conn, now, vehicles, ledger.passengers, obs.readings, step, ledger.transitions)
        # Decide on the same pre-step observations as native control before applying the next state.
        trace.apply(lights, step)
        conn.simulationStep()
        states = trace.observe(lights, step)
        vehicles = ledger.step(conn, now, removed, obs.queued)
        commands.active.difference_update(ledger.arriving)
        commands.received.difference_update(ledger.arriving)
        obs.step(now, vehicles, states, ledger.transitions, trace.current, commands.extended_tid)
        step += 1
        now = sim.getTime()
        if now == end:
            fixed = _stats(sim)
        if now >= end and sim.getMinExpectedNumber() == 0:
            break
    final = _stats(sim)
    # A paired treatment may clear later. Extend only the signal recording on an empty network.
    if trace.record:
        while sim.getTime() < cap:
            conn.simulationStep()
            trace.observe(lights, step)
            step += 1
    return ledger, obs, commands.stats, initial, fixed, final, now


def run_v8_simulation(cfg: dict[str, Any], controller: Callable | None = None) -> dict[str, Any]:
    """Run one matched arm. Supply the baseline mask digest for any treatment."""
    cfg = dict(cfg)
    for flag in ("export_event_trace", "export_advisory_trace"):
        if cfg.get(flag) is True and not cfg.get("out_json"):
            raise ValueError(f"{flag}=True requires out_json or an explicit file path")
    advisory = cfg.get("export_advisory_trace")
    if advisory is True:
        advisory = str(cfg["out_json"]) + ".advisory.json.gz"
    cfg.setdefault("strategy", "no_eco")
    cfg.setdefault("seed", 1001)
    cfg.setdefault("step_length", .5)
    if cfg.setdefault("fleet_profile", "default") not in FLEET_PROFILES:
        raise ValueError("Unknown fleet_profile")
    for key in ("penetration", "compliance"):
        if not 0 <= cfg.setdefault(key, 1.) <= 1:
            raise ValueError(f"{key} must be between 0 and 1")
    if not math.isfinite(cfg.setdefault("speed_noise_mps", 0.)) or cfg["speed_noise_mps"] < 0:
        raise ValueError("speed_noise_mps must be finite and nonnegative")
    dt = cfg["step_length"]
    start, end = cfg["scoring_start_s"], cfg["scoring_end_s"]
    begin = cfg["begin_s"] = start - cfg.get("warmup_s", 0.)
    cap = cfg.setdefault("clearance_end_s", end + 1800.)
    on = cfg.setdefault("advisory_start_s", start)
    off = cfg.setdefault("advisory_end_s", end)
    if not (0 <= begin <= start < end <= cap and begin <= on <= off <= cap):
        raise ValueError("Invalid simulation or advisory window")
    if dt <= 0 or any(not math.isclose(t / dt, round(t / dt)) for t in (begin, start, end, cap, on, off, 30)):
        raise ValueError("Window and MFD boundaries must align with the simulation step")
    net = build_frozen_catchment(cfg["net_xml"], cfg["controlled_edges"], cfg.get("cycle_s", 90.),
                                 cfg.get("wave_speed_mps", 4.), cfg.get("jam_spacing_m", 7.5))
    intervention = Intervention(cfg.get("single_cycle_intervention"))
    paired = (cfg["strategy"] != "no_eco" or intervention.kind or cfg.get("virtual_downstream_reservoir")
              or cfg.get("replay_tls_trace"))
    expected = cfg.get("expected_catchment_sha256") or cfg.get("baseline_catchment_sha256")
    if paired and not expected:
        raise ValueError("Treatment and diagnostic arms require expected_catchment_sha256")
    if expected and net["catchment_sha256"] != expected:
        raise AssertionError("Treatment and baseline catchment masks differ")
    if cfg.get("record_tls_trace") and paired:
        raise ValueError("Record untreated signals without diagnostic interventions")
    if intervention.kind == "restore_detector_call" and cfg.get("replay_tls_trace"):
        raise ValueError("A phase extension conflicts with exact state replay")
    trace = SignalTrace(net["controlled_tls_ids"], cfg.get("record_tls_trace"), cfg.get("replay_tls_trace"))
    decide = _controller(cfg, controller)
    if advisory:
        Path(advisory).parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v8_sumo_") as tmpdir:
        tmp = Path(tmpdir)
        conn, tc = _start(cfg, tmp, net["split_edges"])
        try:
            with gzip.open(advisory, "wt", encoding="utf-8") if advisory else nullcontext() as stream:
                if stream:
                    stream.write("[")
                ledger, obs, telemetry, initial, fixed, final, actual = _run_steps(
                    conn, tc, cfg, net, decide, intervention, trace, stream)
                if stream:
                    stream.write("]")
        finally:
            conn.close()
        ledger.finish_trips(tmp / "trips.xml", obs)
        due = cfg["_cohort_due_count"]
        windows = {name: ledger.window(name, initial, snap, stop, tmp / (name + ".xml"), due,
                                      cfg["_fixed_window_due_count"])
                   for name, snap, stop in zip(WINDOWS, (fixed, final), (end, actual))}
        for name in WINDOWS:
            windows[name]["Q_x"] = obs.discharges[name]
        stats = ET.parse(tmp / "stats.xml").getroot()
        service = dict(windows["complete_clearance"]["service_ledger"],
                       warmup_arrived_before_scoring=ledger.arrived_before,
                       warmup_reservoir_removed_before_scoring=ledger.removed_before,
                       warmup_collisions_total=initial["collisions_total"],
                       warmup_teleports_total=initial["teleports_total"],
                       sumo_stats_total_travel_time_s=float(stats.find("vehicleTripStatistics").attrib["totalTravelTime"]))
    detector = obs.summarize(actual)
    if trace.record:
        _write_json(trace.record, trace.rows)
    events = cfg.get("export_event_trace")
    if events:
        if events is True:
            events = Path(cfg["out_json"]).with_suffix(".events.json.gz")
        _write_json(events, dict(crossings=sorted(obs.crossings, key=lambda c: c["t_s"]), **detector))
    result = dict(strategy=cfg["strategy"], seed=cfg["seed"], engine=conn.__name__, pm10_note=PM10_NOTE,
                  fleet_profile=cfg["fleet_profile"], penetration=cfg["penetration"], compliance=cfg["compliance"],
                  speed_noise_mps=cfg["speed_noise_mps"], time_to_teleport=cfg.get("time_to_teleport"),
                  rerouting=cfg.get("rerouting", False),
                  controlled_edges=sorted(net["core_edges"]), controlled_tls_ids=trace.ids,
                  catchment_sha256=net["catchment_sha256"], truncated_boundary_2c=net["truncated_boundary_2c"],
                  accounting_version=ACCOUNTING_VERSION, tripinfo_conservation=ledger.tripinfo_conservation,
                  split_membership_edges=sorted(net["split_edges"]),
                  xml_spatial_basis="laneData for split edges, edgeData for all other edges and system cross-check",
                  electricity_split_basis={"live": "vehicle step", "xml": "edge or lane interval net signs, lower bounds on gross and regen"},
                  begin_s=begin, advisory_start_s=on, advisory_end_s=off, step_length=dt, clearance_end_s=cap,
                  clearance_actual_end_s=actual, service_ledger=service, advisory_telemetry=telemetry,
                  invalid_live_samples=ledger.invalid, missing_arrival_intervals=ledger.unobserved_arrivals,
                  teleported_vehicle_ticks=ledger.teleported_vehicle_ticks,
                  incomplete_teleported_vehicles=len(ledger.incomplete_teleports),
                  unresolved_lane_transitions=ledger.unresolved_transitions,
                  detector_telemetry=detector, single_cycle_intervention=intervention.spec,
                  signal_mode="replay" if trace.replay else "native",
                  counterfactual_mode="virtual_downstream_reservoir" if cfg.get("virtual_downstream_reservoir")
                  else "finite_storage", **windows)
    if cfg.get("out_json"):
        _write_json(cfg["out_json"], result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, argument_default=argparse.SUPPRESS)
    parser.add_argument("--config-json", type=Path)
    for key in ("sumocfg", "net-xml", "out-json"):
        parser.add_argument("--" + key, type=Path)
    corridor = parser.add_mutually_exclusive_group()
    corridor.add_argument("--all-signalized", action="store_const", dest="controlled_edges", const="ALL_SIGNALIZED")
    corridor.add_argument("--controlled-edges", nargs="+")
    corridor.add_argument("--controlled-edges-csv")
    corridor.add_argument("--controlled-edges-file", type=Path)
    parser.add_argument("--strategy")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--fleet-profile", choices=FLEET_PROFILES)
    parser.add_argument("--time-to-teleport")
    parser.add_argument("--rerouting", action=argparse.BooleanOptionalAction)
    parser.add_argument("--sumo-bin", help="Run the specified SUMO executable via TraCI")
    parser.add_argument("--expected-catchment-sha256", "--baseline-catchment-sha256")
    parser.add_argument("--freeze-cohort-at-scoring-end", action=argparse.BooleanOptionalAction,
                        help="Restrict demand to departures before scoring end. Required for extended clearance.")
    for key in ("warmup-s", "scoring-start-s", "scoring-end-s", "step-length",
                "penetration", "compliance", "speed-noise-mps",
                "clearance-end-s", "advisory-start-s", "advisory-end-s", "cycle-s", "wave-speed-mps",
                "jam-spacing-m", "b-c", "cmd-latency-s", "withhold-keep-prob", "headway-uncertainty-s"):
        parser.add_argument("--" + key, type=float)
    for key in ("record-tls-trace", "replay-tls-trace", "single-cycle-intervention"):
        parser.add_argument("--" + key, type=Path)
    parser.add_argument("--export-event-trace", nargs="?", const=True, type=Path)
    parser.add_argument("--export-advisory-trace", action="store_true")
    parser.add_argument("--virtual-downstream-reservoir", action="store_true")
    argv = list(sys.argv[1:] if argv is None else argv)
    # A leading minus and a SUMO '#fragment' otherwise look like an option to argparse.
    if "--controlled-edges" in argv:
        i = argv.index("--controlled-edges")
        j = i + 1
        while j < len(argv) and not argv[j].startswith("--"):
            j += 1
        argv[i:j] = ["--controlled-edges=" + ",".join(argv[i + 1:j])]
    if "--controlled-edges-csv" in argv:
        i = argv.index("--controlled-edges-csv")
        if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            argv[i:i + 2] = ["--controlled-edges-csv=" + argv[i + 1]]
    flags = vars(parser.parse_args(argv))
    config = flags.pop("config_json", None)
    cfg = json.loads(config.read_text(encoding="utf-8")) if config else {}
    path = flags.pop("controlled_edges_file", None)
    csv_edges = flags.pop("controlled_edges_csv", None)
    cfg.update(flags)
    cfg.setdefault("freeze_cohort_at_scoring_end", True)
    for key in ("sumocfg", "net_xml", "scoring_start_s", "scoring_end_s"):
        if cfg.get(key) is None:
            parser.error(f"Missing {key} in arguments or config")
    value = csv_edges or cfg.get("controlled_edges")
    if path:
        value = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            value = json.loads(value)
    if value == "ALL_SIGNALIZED" or value == ["ALL_SIGNALIZED"]:
        cfg["controlled_edges"] = "ALL_SIGNALIZED"
    else:
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            parser.error("Expected a list of SUMO edge IDs or --all-signalized")
        cfg["controlled_edges"] = [edge for v in value for edge in v.replace(",", " ").split()]
    result = run_v8_simulation(cfg)
    if not cfg.get("out_json"):
        print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
