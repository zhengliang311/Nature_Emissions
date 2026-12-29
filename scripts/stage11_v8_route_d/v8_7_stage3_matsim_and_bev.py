#!/usr/bin/env python3
"""Berlin 10% cordon coupling and V8 fleet and compliance sensitivity.

Build the map, then run no_eco in two_way_closed_loop and
feedback_disabled_ablation for each behavior. Run tvn_id1_sham once per
behavior and each locked strategy in both modes and one_way_ablation. Each
run-cordon-arm invocation is a serial worker inside an allocated lease.
The identity sham uses the paired no-advice micro realization and an
independent metropolitan seed. The disabled arm has a pure macro baseline.
Supply matched isolated effects to evaluate-stage3a as a CSV with columns
strategy,seed,bin_15m,delta_i_kg. Include all four peak bins per pair.
Omitted off-peak bins mean zero isolated activity. Effects are arm minus
no_eco. Stage 3B JSONL rows are executed by v8_3 run-shard.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import itertools
import json
import math
import os
import statistics
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if not __package__:
    sys.path.insert(0, str(ROOT))
if sys.argv[1:2] == ["run-cordon-arm"]:
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[key] = "1"

from scripts.real_road_mapping import run_open_berlin_b123_primary_correction as berlin
from scripts.stage11_v8_route_d import v8_2_catchment_observer_and_runner as runner
from scripts.stage11_v8_route_d import v8_3_batch_worker_and_tournament as batch
from scripts.stage11_v8_route_d import v8_5_stage2_phase_diagram as phase

SEEDS = (1001, 1002, 1003)
BEHAVIORS = {"F": "R0D0M0", "R": "R1D0M0", "A": "R1D1M1"}
TREATMENTS = ("glidepath_ead_v8", "pure_red_v8", "grg_v8", "grg_h_v8")
CLOSED, ONE_WAY, DISABLED, SHAM = ("two_way_closed_loop", "one_way_ablation",
                                   "feedback_disabled_ablation", "tvn_id1_sham")
START, END = 25200, 28800
PEAK = range(28, 32)
BINS = range(144)
TIMES = [25199., 25201., 28799., 28801., 32400.]
ENERGY = ("co2_kg", "net_elec_kwh", "gross_elec_kwh", "regen_elec_kwh")
FLEET = "berlin_2022_official"
MATSIM_SCALE = 10.0  # Open Berlin 10% sample
JAVA_SOURCE = Path(__file__).with_name("java") / "CoupledV8CordonScenario.java"
MAP_NAME = "STAGE3A_BERLIN_MITTE_CORDON_MAP.json"
_read = batch._read


def _write(path, data):
    with phase._atomic(path) as f:
        phase._dump(data, f)


def _horizons(clearance_end_s):
    if not END <= clearance_end_s <= 36 * 3600 or clearance_end_s % 900:
        raise ValueError("Clearance must end on a 15-minute MATSim boundary between 08:00 and 36:00")
    return dict(peak=PEAK, peak_complete_clearance=range(START // 900, int(clearance_end_s // 900)),
                day_24h=range(96), post_midnight=range(96, 144), full_day_fixed_window=BINS, full_day=BINS)


def _csv(path, rows):
    with phase._atomic(path) as f:
        if rows:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def _xml_stream(path):
    return (gzip.open if Path(path).suffix == ".gz" else open)(path, "rb")


def _matsim_net_sha256(path):
    """Hash the network XML, ignoring gzip headers, offline DTD location and line endings."""
    digest = hashlib.sha256()
    with io.TextIOWrapper(_xml_stream(path), encoding="utf-8") as stream:
        for line in stream:
            start = line.find("<network")
            if start >= 0:
                digest.update(line[start:].encode())
                break
        else:
            raise ValueError(f"Missing MATSim network in {path}")
        for chunk in iter(lambda: stream.read(1 << 20), ""):
            digest.update(chunk.encode())
    return digest.hexdigest()


def _map_sha(data):
    payload = {k: v for k, v in data.items() if k not in ("cordon_map_sha256", "sumo_net_xml", "matsim_net_xml_gz")}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def _lane_segments(path, mask):
    from pyproj import Transformer
    from shapely.geometry import LineString
    from sumolib.net.lane import get_allowed

    to_utm = Transformer.from_crs(4326, 25832, always_xy=True)
    core = mask["core_lanes"] | mask["core_internal_lanes"]
    with _xml_stream(path) as stream:
        for _, el in ET.iterparse(stream):
            if el.tag == "location":
                dx, dy = map(float, el.attrib["netOffset"].split(","))
                to_lonlat = Transformer.from_crs(el.attrib["projParameter"], 4326, always_xy=True)
            elif el.tag == "lane" and el.get("id") in mask["catchment_2c_lanes"]:
                if "passenger" not in get_allowed(el.get("allow"), el.get("disallow")):
                    continue
                lane = el.attrib["id"]
                zone = "core" if lane in core else "catchment_ring"
                points = []
                for xyz in el.attrib["shape"].split():
                    x, y = map(float, xyz.split(",")[:2])
                    lonlat = to_lonlat.transform(x - dx, y - dy, errcheck=True)
                    points.append(to_utm.transform(*lonlat, errcheck=True))
                for a, b in itertools.pairwise(points):
                    if a != b:
                        yield LineString((a, b)), lane, zone
            el.clear()


def _car_links(path):
    nodes = {}
    with _xml_stream(path) as stream:
        for _, el in ET.iterparse(stream):
            tag = el.tag.split("}")[-1]
            a = el.attrib
            if tag == "node":
                nodes[a["id"]] = float(a["x"]), float(a["y"])
            elif tag == "links" and a.get("capperiod", "01:00:00") not in ("01:00:00", "1:00:00", "3600", "3600.0"):
                raise ValueError("Open Berlin requires hourly network capacities")
            elif tag == "link" and "car" in a.get("modes", "car").replace(" ", "").split(","):
                yield a, nodes[a["from"]], nodes[a["to"]]
            el.clear()


def build_cordon_map(sumo_net_xml, controlled_edges, matsim_net_xml_gz):
    """Match each directed car link once, using actual lane polyline segments."""
    from shapely.geometry import LineString
    from shapely.strtree import STRtree

    if not controlled_edges or "ALL_SIGNALIZED" in controlled_edges:
        raise ValueError("Supply explicit Berlin-Mitte approaches, not ALL_SIGNALIZED")
    mask = runner.build_frozen_catchment(sumo_net_xml, controlled_edges)
    segments = list(_lane_segments(sumo_net_xml, mask))
    if not segments:
        raise ValueError("No passenger lane geometry in the frozen cordon")
    tree = STRtree([s for s, _, _ in segments])
    edge_zone = {mask["lane_edges"][lane]: zone for _, lane, zone in segments}
    matched, links = set(), {}
    for a, start, end in _car_links(matsim_net_xml_gz):
        if start == end:
            continue
        line = LineString((start, end))
        ux, uy = ((b - c) / line.length for b, c in zip(end, start))
        candidates = []
        for idx in tree.query(line, predicate="dwithin", distance=35.):
            geom, lane, zone = segments[idx]
            (x, y), (xx, yy) = geom.coords
            vx, vy = xx - x, yy - y
            dot = ux * vx + uy * vy
            angle = math.degrees(math.atan2(abs(ux * vy - uy * vx), dot))
            if angle > 40.:
                continue
            # Adjacent collinear links touch at a node but share no road section.
            along = (x - start[0]) * ux + (y - start[1]) * uy
            overlap = min(along + dot, line.length) - max(along, 0.)
            if overlap > 0:
                candidates.append((line.distance(geom), angle, -overlap, lane, zone))
        if not candidates:
            continue
        dist, angle, _, lane, zone = min(candidates)
        edge = mask["lane_edges"][lane]
        matched.add(edge)
        links[a["id"]] = dict(zone=zone, sumo_edge=edge, sumo_lane=lane, distance_m=dist,
                              bearing_diff_deg=angle, capacity=float(a["capacity"]),
                              freespeed=float(a["freespeed"]), length_m=float(a["length"]))
    if not links:
        raise ValueError("No aligned MATSim car links within 35 m")
    coverage = {}
    for zone in ("core", "catchment_ring", "total"):
        edges = {e for e, z in edge_zone.items() if zone in (z, "total")}
        rows = [r for r in links.values() if zone in (r["zone"], "total")]
        length = math.fsum(max(mask["lane_lengths"][l] for l in mask["edge_lanes"][e]) for e in edges)
        mapped = math.fsum(r["length_m"] for r in rows)
        coverage[zone] = dict(sumo_edges=len(edges), matched_edges=len(edges & matched),
                              unmatched_edges=sorted(edges - matched), matsim_links=len(rows),
                              edge_coverage=len(edges & matched) / len(edges) if edges else None,
                              sumo_length_m=length, matsim_length_m=mapped,
                              length_ratio_matsim_over_sumo=mapped / length if length else None)
    data = dict(crs="EPSG:25832", sumo_net_xml=str(Path(sumo_net_xml).resolve()),
                matsim_net_xml_gz=str(Path(matsim_net_xml_gz).resolve()),
                matsim_net_sha256=_matsim_net_sha256(matsim_net_xml_gz),
                controlled_edges=sorted(mask["core_edges"]), catchment_sha256=mask["catchment_sha256"],
                links=dict(sorted(links.items())), coverage=coverage)
    data["cordon_map_sha256"] = _map_sha(data)
    return data


def _build_map(args):
    edges = args.controlled_edges
    if args.corridors_meta:
        meta = _read(args.corridors_meta)
        if "corridors" in meta:
            meta = {r["corridor_id"]: r for r in meta["corridors"]}
        mitte = [cid for cid in meta if cid == "berlin_mitte" or cid.startswith("berlin_mitte_c")]
        ids = args.corridors or mitte or list(meta)
        groups = [meta[c].get("controlled_edges", meta[c].get("edges", [])) for c in ids]
        if any(not isinstance(group, list) or not group for group in groups):
            raise ValueError("Each corridor needs an explicit list of Berlin-Mitte approaches")
        edges = sorted(set(itertools.chain.from_iterable(groups)))
    data = build_cordon_map(args.sumo_net_xml, edges, args.matsim_net_xml_gz)
    _write(args.out_root / MAP_NAME, data)
    return dict(status="PASS", coverage=data["coverage"], cordon_map_sha256=data["cordon_map_sha256"])


def write_v8_network_change_events(out_path, links, fc=1., fv=1., mode=CLOSED, schema_uri=None):
    """Write absolute veh/h and m/s. Java converts capacity to SI on installation."""
    if mode == SHAM:
        fc = fv = 1.
    if not links or not all(math.isfinite(x) and x > 0 for x in (fc, fv)):
        raise ValueError("Invalid cordon or transfer factors")
    ns = "http://www.matsim.org/files/dtd"
    xsd = schema_uri or f"{ns}/networkChangeEvents.xsd"
    root = ET.Element("networkChangeEvents", xmlns=ns, **{
        "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
        "xsi:schemaLocation": f"{ns} {xsd}"})
    expected = {}
    for time, active in (("07:00:00", True), ("08:00:00", False)):
        for lid, link in sorted(links.items()):
            cap, speed = float(link["capacity"]), float(link["freespeed"])
            if not all(math.isfinite(x) and x > 0 for x in (cap, speed)):
                raise ValueError(f"Invalid base for {lid}")
            expected[lid] = dict(capacity=cap, freespeed=speed, fc=fc, fv=fv)
            event = ET.SubElement(root, "networkChangeEvent", startTime=time)
            ET.SubElement(event, "link", refId=lid)
            ET.SubElement(event, "flowCapacity", type="absolute", value=str(cap * fc if active else cap))
            ET.SubElement(event, "freespeed", type="absolute", value=str(speed * fv if active else speed))
    phase._xml(out_path, root)
    return expected


def verify_nce_readback(readback_json, expected_changes, tol=1e-5):
    data = readback_json if isinstance(readback_json, dict) else _read(readback_json)
    try:
        if (data["times_s"] != TIMES or data["exact_0800_restoration_ok"] is not True
                or data["active_0700_0800_applied_ok"] is not True):
            raise ValueError("Incorrect NCE window, activation or restoration")
        rows = data["links"]
        if (not isinstance(rows, dict) or not expected_changes.keys() <= rows.keys()
                or any(row["modified"] is not (lid in expected_changes) for lid, row in rows.items())):
            raise ValueError("NCE link coverage mismatch")
        if "time_variant_network" in data and data["time_variant_network"] is not bool(expected_changes):
            raise ValueError("Wrong time-variant network mode")
        if not rows:
            if data.get("time_variant_network") is not False:
                raise ValueError("Empty NCE readback without explicit disabled network")
        elif len(rows) == len(expected_changes) and data.get("network_link_count") != len(rows):
            raise ValueError("Missing unmodified NCE control link")
        for lid, row in rows.items():
            for name, base, factor in (("capacity_veh_h", "capacity", "fc"), ("freespeed_mps", "freespeed", "fv")):
                values = row[name]
                expected = expected_changes.get(lid)
                before = expected[base] if expected else values[0]
                active = before * expected[factor] if expected else before
                if len(values) != 5 or not all(math.isfinite(v) for v in values):
                    raise ValueError(f"Incomplete NCE samples for {lid}")
                for i, target in enumerate((before, active, active, before, before)):
                    if (abs(values[i] - target) > abs(target) * tol or
                            i >= 3 and abs(values[i] - values[0]) > abs(values[0]) * 1e-6):
                        raise ValueError(f"NCE mismatch {lid} {name} at {TIMES[i]}")
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("Incomplete NCE readback") from exc
    return True


class HBEFA42:
    """Stage 2 cruise/stop-go state mixture with signed power split before averaging."""

    def __init__(self, path, profile=FLEET):
        import numpy as np

        classes = _read(path)["classes"]
        self.v = np.arange(0., 37., 2.)
        rates = np.zeros((5, len(ENERGY), len(self.v)))
        for weight, name in zip(runner.FLEET_PROFILES[profile], runner.PASSENGER_CLASSES):
            if not weight:
                continue
            grid = classes[name]["grid"]
            for i, accel in enumerate((0., .5, -.5, 1.5, -1.5)):
                for j, speed in enumerate(self.v):
                    cell = grid[f"{speed:.1f},{accel:.1f}"]
                    co2, wh = cell["CO2"] * 1e-6, cell["electricity"] * 1e-3
                    rates[i, :, j] += weight * np.array([co2, wh, max(wh, 0.), max(-wh, 0.)])
        if not np.isfinite(rates).all():
            raise ValueError("Invalid HBEFA4.2 grid")
        self.idle = rates[0, :, 0]
        self.cruise = .85 * rates[0] + .075 * (rates[1] + rates[2])
        self.dynamic = .30 * (rates[3] + rates[4])

    def emissions(self, frame):
        import numpy as np

        seconds = frame.sum_tt_s.to_numpy()
        v = np.clip(frame["count"].to_numpy() * frame.length_m.to_numpy() / seconds, .5, 36.)
        free = np.maximum(v, np.minimum(36., frame.freespeed_mps.to_numpy()))
        congestion = 1 - v / np.maximum(1., free)
        stop = np.minimum(.75, .15 + .65 * congestion)
        moving = np.minimum(free, v / (1 - .45 * congestion))
        dynamic = np.maximum(2., .55 * moving)
        for i in range(len(ENERGY)):
            rate = ((1 - stop) * np.interp(moving, self.v, self.cruise[i])
                    + stop * (.4 * self.idle[i] + np.interp(dynamic, self.v, self.dynamic[i])))
            yield MATSIM_SCALE * seconds * rate


def _link_frames(path, column, n_bins, expected_rows):
    """Track occupied bins per link across chunks, including non-adjacent duplicates."""
    import numpy as np
    import pandas as pd

    seen = {}
    count = 0
    for df in pd.read_csv(path, dtype={"link_id": str, column: int}, keep_default_na=False, chunksize=250000):
        if (not df[column].between(0, n_bins - 1).all() or (df["count"] <= 0).any()
                or (df.sum_tt_s <= 0).any() or not np.isfinite(df[["count", "sum_tt_s"]]).all().all()):
            raise ValueError(f"Invalid traversal or {column}")
        for lid, b in zip(df.link_id, df[column]):
            bit = 1 << b
            prior = seen.get(lid, 0)
            if prior & bit:
                raise ValueError(f"Duplicate link {lid} {column} {b}")
            seen[lid] = prior | bit
        count += len(df)
        yield df
    if not count or count != expected_rows:
        raise ValueError(f"Incomplete MATSim {column} records")


def macro_totals(folder, links, accountant):
    """Keep spatial partitions for every movement bin. Only peak demand drives feedback."""
    import numpy as np

    service = _read(folder / "final_system_metrics.json")
    zones = {lid: r["zone"] for lid, r in links.items()}
    demand = dict.fromkeys(sorted(set(zones.values())), 0.)
    totals = np.zeros((3, len(ENERGY), 144))
    for df in _link_frames(folder / "final_link_15min_car.csv.gz", "bin_15m", 144,
                           service["n_link_15min_records"]):
        b = df.bin_15m.to_numpy()
        zone = df.link_id.map(zones)
        inside = zone.notna().to_numpy()
        peak = df.bin_15m.isin(PEAK)
        for z in demand:
            demand[z] += MATSIM_SCALE * float(df.loc[peak & (zone == z), "count"].sum())
        for i, v in enumerate(accountant.emissions(df)):
            totals[0, i] += np.bincount(b, weights=v, minlength=144)
            totals[1, i] += np.bincount(b[inside], weights=v[inside], minlength=144)
            totals[2, i] += np.bincount(b[~inside], weights=v[~inside], minlength=144)
    if not np.isfinite(totals).all():
        raise ValueError("Incomplete MATSim final link metrics")
    if "n_link_hour_records" in service:
        for _ in _link_frames(folder / "final_link_hourly_car.csv.gz", "hour", 36, service["n_link_hour_records"]):
            pass
    if len(service["pt_pkm_15min"]) != len(BINS):
        raise ValueError("Incomplete PT ledger")
    data = {k: dict(zip(ENERGY, v.tolist())) for k, v in zip(("all", "cordon", "outside"), totals)}
    return dict(data, demand=demand, service=service, pt_pkm=[MATSIM_SCALE * p for p in service["pt_pkm_15min"]])


def substitute(macro_all, macro_cordon, micro_cordon, outside):
    coupled = macro_all - macro_cordon + micro_cordon
    residual = abs(coupled - (outside + micro_cordon))
    if not residual < 1e-6:
        raise ValueError(f"Cross-scale substitution residual {residual}")
    return dict(macro_all=macro_all, macro_cordon=macro_cordon, macro_outside=outside,
                micro_cordon=micro_cordon, coupled=coupled, residual=residual)


def account_cordon(macro, micro, clearance_end_s=None):
    """Replace the same car movement bins on both sides, including any empty clearance tail."""
    if clearance_end_s is None:
        clearance_end_s = (micro or {}).get("clearance_end_s", 30600)
    horizons = _horizons(clearance_end_s)
    clearance = horizons["peak_complete_clearance"]
    if micro:
        if micro.get("clearance_end_s", clearance_end_s) != clearance_end_s:
            raise ValueError("Inconsistent SUMO clearance window")
        for values in (*micro["bins"].values(), micro["bus_bins_kg"]):
            if len(values) != len(BINS) or any(values[i] != 0 for i in BINS if i not in clearance):
                raise ValueError("Invalid bins or SUMO movement outside the substituted window")

    def window(indices, replacement):
        out = {}
        replace = [i for i in indices if i in replacement] if micro else []
        for k in ENERGY:
            total = math.fsum(macro["all"][k][i] for i in indices)
            removed = math.fsum(macro["cordon"][k][i] for i in replace)
            added = math.fsum(micro["bins"][k][i] for i in replace)
            outside = math.fsum(macro["outside" if i in replace else "all"][k][i] for i in indices)
            out[k] = substitute(total, removed, added, outside)
        out["cordon_car_co2_kg"] = out["co2_kg"]["micro_cordon"]
        out["cordon_bus_co2_kg"] = math.fsum(micro["bus_bins_kg"][i] for i in replace)
        out["pt_pkm"] = math.fsum(macro["pt_pkm"][i] for i in indices)
        out["pt_co2_uba_longrun_kg"] = .065 * out["pt_pkm"]
        out["co2_pt0_kg"] = out["co2_kg"]["coupled"]
        out["co2_pt65_kg"] = out["co2_pt0_kg"] + out["pt_co2_uba_longrun_kg"]
        return out

    return {name: window(indices, PEAK if name == "full_day_fixed_window" else clearance)
            for name, indices in horizons.items()} | {"bins": [window([i], clearance) for i in BINS]}


def scaled_schedule(cfg, alpha, folder, bus_types=None):
    """Nested passenger sampling with fixed service clocks and shared matched draws."""
    from copy import deepcopy

    source = Path(cfg["sumocfg"]).resolve()
    config = ET.parse(source).getroot()
    routes = config.find(".//route-files")
    start = START - cfg["warmup_s"]
    cohorts = [phase._cohort(source.parent / p.strip(), start, END) for p in routes.get("value").split(",")]
    types = {"DEFAULT_VEHTYPE"} | {e.get("id") for defs, _ in cohorts for e in defs
                                   if e.tag == "vType" and e.get("vClass", "passenger") == "passenger"}
    if bus_types is not None:
        bus_types.update(e.attrib["id"] for defs, _ in cohorts for e in defs
                         if e.tag == "vType" and e.get("vClass") == "bus")
    paths = []
    n = 0
    for idx, (defs, rows) in enumerate(cohorts):
        cars = [r for r in rows if r.tag in ("vehicle", "trip") and r.get("type", "DEFAULT_VEHTYPE") in types]
        n += len(cars)
        # v8_5 draws at most one clone per passenger. Whole extra copies take
        # care of ratios above two without replicating buses or other traffic.
        extra = max(0, math.ceil(alpha) - 2)
        scaled = phase.scale_passengers((defs, rows), types, alpha - extra, cfg["seed"], start, END)
        for j in range(extra):
            for car in cars:
                clone = deepcopy(car)
                clone.set("id", f"{car.get('id')}.extra{j}")
                scaled.append(clone)
        if extra:
            scaled[:] = defs + sorted(list(scaled)[len(defs):], key=phase._departure)
        paths.append(f"scaled{idx}.rou.xml")
        phase._xml(folder / paths[-1], scaled)
    if n == 0 or alpha <= 0:
        raise ValueError("No positive passenger demand for SUMO transfer")
    routes.set("value", ",".join(paths))
    config.find(".//net-file").set("value", str(Path(cfg["net_xml"]).resolve()))
    more = config.find(".//additional-files")
    if more is not None:
        more.set("value", ",".join(str(source.parent / p.strip()) for p in more.get("value").split(",")))
    if config.find("output") is not None:
        config.remove(config.find("output"))
    path = folder / "scaled.sumocfg"
    phase._xml(path, config)
    return str(path)


def _live_bins(cfg):
    """Attach a time index to V8's existing live ledger in this serial worker.

    windows(t) is also called on the original movement clock when trailing
    parking and tripinfo intervals are posted after engine shutdown.
    """
    bins = {k: [0.] * len(BINS) for k in ENERGY}
    cordon_bus_bins_kg = [0.] * len(BINS)
    system_bus_bins_kg = [0.] * len(BINS)

    class TimedLedger(runner.LiveLedger):
        def __init__(self, config, net, tc):
            super().__init__(config, net, tc)
            live = self.live["complete_clearance"]
            post = live.add

            def add(lane, co2, nox, pmx, co, electricity, dt=1.):
                post(lane, co2, nox, pmx, co, electricity, dt)
                if lane in live.core or lane in live.ring:
                    b = self.bin_15m
                    bins["co2_kg"][b] += co2 * dt * 1e-6
                    kwh = electricity * dt * .001
                    bins["net_elec_kwh"][b] += kwh
                    bins["gross_elec_kwh" if kwh > 0 else "regen_elec_kwh"][b] += abs(kwh)

            live.add = add

        def windows(self, t):
            self.bin_15m = int(t // 900)
            return super().windows(t)

        def _record_movement(self, names, parts, rates, speed, is_bus=False):
            super()._record_movement(names, parts, rates, speed, is_bus=is_bus)
            if is_bus and "complete_clearance" in names:
                live = self.live["complete_clearance"]
                for lane, dt in parts:
                    kg = rates[0] * dt * 1e-6
                    system_bus_bins_kg[self.bin_15m] += kg
                    if lane in live.core or lane in live.ring:
                        cordon_bus_bins_kg[self.bin_15m] += kg

    # Give the observer its own module namespace. The runner imported by v8_3
    # and any concurrent callers retains its original ledger throughout.
    name = runner.__package__ + "._cordon_worker"
    spec = importlib.util.spec_from_file_location(name, runner.__file__)
    worker = importlib.util.module_from_spec(spec)
    sys.modules[name] = worker
    try:
        spec.loader.exec_module(worker)
        worker.LiveLedger = TimedLedger
        run = worker.run_v8_simulation(cfg)
    finally:
        del sys.modules[name]
    audit_v8_run(run, cfg)
    for window, indices in zip(runner.WINDOWS, (PEAK, BINS)):
        totals = run[window]["emissions_live"]["catchment_total"]
        for k in ENERGY:
            if not abs(math.fsum(bins[k][i] for i in indices) - totals[k]) < 1e-6:
                raise ValueError(f"SUMO time series mismatch {window} {k}")
    _subtract_cordon_bus_co2(run, bins, system_bus_bins_kg, cordon_bus_bins_kg)
    return run, bins, cordon_bus_bins_kg


def _subtract_cordon_bus_co2(run, bins, system_bus_bins_kg, cordon_bus_bins_kg):
    """Check both system integrals before excluding the in-cordon bus share."""
    for window, indices in zip(runner.WINDOWS, (PEAK, BINS)):
        system_kg = math.fsum(system_bus_bins_kg[i] for i in indices)
        if not abs(system_kg - run[window]["service_ledger"]["bus_co2_kg"]) <= 1e-6:
            raise ValueError(f"Bus CO2 disagrees with {window} service ledger")
    for i, mass in enumerate(cordon_bus_bins_kg):
        car = bins["co2_kg"][i] - mass
        if not (math.isfinite(mass) and mass >= 0 and math.isfinite(car) and car >= -1e-6):
            raise ValueError(f"Invalid cordon bus CO2 at bin {i}")
        bins["co2_kg"][i] = max(0., car)


def _cordon_bus_bins(path, mask, run, bins):
    """Read an existing bus lane XML fixture independently of the live simulation."""
    buses = [0.] * len(BINS)
    system = [0.] * len(BINS)
    if path.exists():
        for interval in ET.parse(path).iter("interval"):
            b = int(float(interval.attrib["begin"]) // 900)
            for lane in interval.iter("lane"):
                kg = float(lane.attrib["CO2_abs"]) * 1e-6
                system[b] += kg
                if lane.attrib["id"] in mask["catchment_2c_lanes"]:
                    buses[b] += kg
    _subtract_cordon_bus_co2(run, bins, system, buses)
    return buses


def run_micro(cfg, mask, alpha):
    with tempfile.TemporaryDirectory(prefix="v8_cordon_") as directory:
        folder = Path(directory)
        schedule = scaled_schedule(cfg, alpha, folder)
        devices = ET.Element("additional")
        traffic = folder / "lane.xml"
        ET.SubElement(devices, "laneData", id="cordon", file=str(traffic), begin=str(START), end=str(END),
                      edges=" ".join(sorted(mask["catchment_2c_edges"])), withInternal="true", excludeEmpty="true")
        extra = folder / "lane.add.xml"
        phase._xml(extra, devices)
        run, bins, buses = _live_bins(dict(cfg, sumocfg=schedule, extra_additional_files=[str(extra)]))
        groups = defaultdict(lambda: dict(seconds=0., distance_m=0., flow=0))
        for lane in ET.parse(traffic).iter("lane"):
            lid = lane.attrib["id"]
            if lid not in mask["catchment_2c_lanes"]:
                continue
            z = "catchment_ring" if lid in mask["catchment_ring_lanes"] else "core"
            group = groups[z]
            dt = float(lane.attrib["sampledSeconds"])
            group["distance_m"] += float(lane.attrib["speed"]) * dt
            group["seconds"] += dt
            # Link exits include destinations, excluding within-edge lane changes.
            group["flow"] += int(lane.attrib["left"]) + int(lane.attrib["arrived"])
    for g in groups.values():
        if g["distance_m"] <= 0:
            raise ValueError("Undefined group travel time without distance")
        g["tt_s_per_km"] = 1000 * g["seconds"] / g["distance_m"]
    seconds = math.fsum(g["seconds"] for g in groups.values())
    distance = math.fsum(g["distance_m"] for g in groups.values())
    flow = sum(run["fixed_window"]["Q_x"].values())
    if min(seconds, distance, flow) <= 0:
        raise ValueError("Cordon transfer undefined for zero travel or discharge")
    return dict(bins=bins, bus_bins_kg=buses, groups=dict(groups), flow=flow, speed=distance / seconds,
                tt=seconds, alpha=alpha, clearance_end_s=cfg["clearance_end_s"],
                cleared=run["service_ledger"]["cohort_arrived"] == run["service_ledger"]["cohort_due_count"],
                service=run["service_ledger"], clearance_actual_end_s=run["clearance_actual_end_s"],
                accounting_version=run["accounting_version"])


class MicroCache:
    """Cache scope is a single cordon, fleet and horizon, shared across pairs."""

    def __init__(self, cfg, folder=None):
        self.cfg = cfg
        self.folder = folder
        self.mask = None
        self.cache = {}

    def __call__(self, strategy, alpha, seed):
        key = strategy, round(alpha, 4), seed
        if key not in self.cache:
            path = self.folder / f"{strategy}_{key[1]:.4f}_{seed}.json" if self.folder else None
            config = dict(self.cfg, strategy=strategy, seed=seed)
            if path and path.exists():
                prior = _read(path)
                if (prior["config"] != config or prior["result"]["alpha"] != key[1]
                        or not {"bus_bins_kg", "groups"} <= prior["result"].keys()):
                    raise ValueError(f"Unmatched micro cache {path}")
                self.cache[key] = prior["result"]
                return self.cache[key]
            if self.mask is None:
                self.mask = runner.build_frozen_catchment(self.cfg["net_xml"], self.cfg["controlled_edges"])
                if self.mask["catchment_sha256"] != self.cfg["expected_catchment_sha256"]:
                    raise ValueError("SUMO catchment changed since mapping")
            self.cache[key] = run_micro(config, self.mask, key[1])
            if path:
                _write(path, dict(config=config, result=self.cache[key]))
        return self.cache[key]


RESIDUALS = ("res_demand_agg", "res_demand_zone", "res_tt", "res_cap")


def _raw_residuals(current, previous):
    zones = current["alpha_raw_z"].keys()
    residuals = [abs(current["alpha_raw"] - previous["alpha_raw"])]
    for field in ("alpha_raw_z", "tt_ratio_raw_z", "fc_raw_z"):
        a, b = current[field], previous[field]
        if not zones or a.keys() != zones or b.keys() != zones:
            raise ValueError("Incomplete raw link-group coverage")
        changes = [abs(a[z] - b[z]) for z in zones]
        if not all(math.isfinite(d) for d in changes):
            raise ValueError(f"Non-finite {field} residual")
        residuals.append(max(changes))
    if not all(math.isfinite(d) for d in residuals):
        raise ValueError("Non-finite convergence residual")
    return dict(zip(RESIDUALS, residuals))


def strict_convergence(trace):
    return (3 <= len(trace) <= 8
            and all(p["nce_readback_ok"] is True and p.get("sumo_cleared") is True for p in trace)
            and all(math.isfinite(p[key]) and p[key] >= 0
                    for i, p in enumerate(trace) for key in RESIDUALS if i or key in p)
            and all(p["res_demand_agg"] < .01 and max(p["res_demand_zone"], p["res_tt"], p["res_cap"]) < .02
                    for p in trace[-2:]))


def _ratio(value, reference):
    if not (math.isfinite(value) and value >= 0 and math.isfinite(reference) and reference > 0):
        raise ValueError("Invalid measurement or zero reference for cordon transfer")
    return value / reference


def couple(behavior, strategy, mode, seed, baseline_demand, micro, macro, clearance_end_s=None):
    """D(k) drives the next matched SUMO pair. Only the NCE update is relaxed."""
    closed = mode == CLOSED and behavior != "F" and strategy != "no_eco"
    if closed and (not baseline_demand or min(baseline_demand.values()) <= 0):
        raise ValueError("Each zone needs positive untreated peak traversal demand")
    alpha = fc_prev = fv_prev = 1.
    trace = []
    for k in range(8 if closed else 1):
        fc = fv = tt = 1.
        sim = None
        if mode != DISABLED:
            base = micro("no_eco", alpha, seed)
            sim = micro("no_eco" if mode == SHAM else strategy, alpha, seed)
            if sim["service"]["cohort_due_count"] != base["service"]["cohort_due_count"]:
                raise ValueError("Unequal treatment and untreated SUMO demand at the same alpha")
            fc, fv, tt = (_ratio(sim[key], base[key]) for key in ("flow", "speed", "tt"))
        # The first transfer is also the one-way ablation.
        fc_used = fc if not k else (fc_prev + fc) / 2
        fv_used = fv if not k else (fv_prev + fv) / 2
        city = macro(k, fc_used, fv_used)
        if city["nce_readback_ok"] is not True:
            raise ValueError("NCE readback failed")
        demand = city["demand"]
        d0 = baseline_demand or demand
        if not d0 or d0.keys() != demand.keys() or min(d0.values()) <= 0:
            raise ValueError("Missing or zero reference demand")
        raw = _ratio(sum(demand.values()), sum(d0.values()))
        raw_z = {z: _ratio(demand[z], d0[z]) for z in d0}
        fc_z, tt_z = {}, {}
        cleared = None
        if sim:
            cleared = all(r["cleared"] is True and r["service"]["cohort_due_count"] == r["service"]["cohort_arrived"]
                          for r in (base, sim))
            for z in d0:
                if z not in sim["groups"] or z not in base["groups"]:
                    raise ValueError(f"No SUMO support for mapped zone {z}")
                a, b = sim["groups"][z], base["groups"][z]
                fc_z[z] = _ratio(a["flow"], b["flow"])
                tt_z[z] = _ratio(a["tt_s_per_km"], b["tt_s_per_km"])
        point = dict(pass_number=k + 1, alpha_prev=alpha, alpha_raw=raw, alpha_raw_z=raw_z,
                     alpha_sumo=round(alpha, 4) if sim else None, sumo_cleared=cleared,
                     sumo_discharge_pair=[base["flow"], sim["flow"]] if sim else None,
                     sumo_speed_pair_mps=[base["speed"], sim["speed"]] if sim else None,
                     sumo_travel_pair_veh_s=[base["tt"], sim["tt"]] if sim else None,
                     fc_raw_z=fc_z, tt_ratio_raw_z=tt_z, fc_raw=fc, fv_raw=fv, tt_ratio_raw=tt,
                     fc_applied=fc_used, fv_applied=fv_used, nce_readback_ok=True)
        if trace:
            point.update(_raw_residuals(point, trace[-1]))
        trace.append(point)
        if cleared is False or (closed and strict_convergence(trace)):
            break
        alpha, fc_prev, fv_prev = raw, fc_used, fv_used
    return dict(behavior=behavior, strategy=strategy, coupling_mode=mode, seed=seed, demand=demand,
                convergence_required=closed, converged_strict=closed and strict_convergence(trace),
                trace=trace, nce_readback_ok=True, system_metrics=city["service"],
                micro_metrics={key: val for key, val in sim.items() if key not in ("bins", "bus_bins_kg")} if sim else None,
                accounting=account_cordon(city, sim, clearance_end_s))


def compile_cordon(java, jar, classes):
    compiler = Path(java).with_name("javac.exe" if os.name == "nt" else "javac")
    classes.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(compiler), "-proc:none", "-cp", str(jar), "-sourcepath",
                    str(ROOT / "scripts/real_road_mapping/java"), "-d", str(classes), str(JAVA_SOURCE)],
                   check=True)


def _berlin_inputs(args, cordon):
    """Prepare or reuse one offline 10% input set bound to the mapped network."""
    def verify(offline):
        inputs = offline["inputs"]
        if (Path(offline["source_config"]).name != "berlin-v6.4.output_config.xml"
                or "network.inputNetworkFile" not in inputs
                or not all(Path(p).is_file() for p in (offline["source_config"], *inputs.values()))):
            raise ValueError("Incomplete Open Berlin 6.4 10% offline inputs")
        if offline.get("scale_factor") != MATSIM_SCALE:
            raise ValueError("Expected a Berlin 10% manifest with scale_factor=10")
        if (offline.get("matsim_net_sha256") != cordon.get("matsim_net_sha256")
                or _matsim_net_sha256(inputs["network.inputNetworkFile"]) != offline.get("matsim_net_sha256")):
            raise ValueError("Offline MATSim network does not match the cordon map")
        return offline

    cache = args.out_root / "offline_10pct"
    manifest = args.matsim_inputs or cache / "offline_inputs_manifest.json"
    if not args.matsim_inputs and not manifest.exists():
        source = berlin.REPO.parent / "v6p4_10pct"
        files = {"plans.inputPlansFile": "berlin-v6.4.output_plans.xml.gz",
                 "facilities.inputFacilitiesFile": "berlin-v6.4.output_facilities.xml.gz",
                 "counts.inputCountsFile": "berlin-v6.4-counts-vmz.xml.gz",
                 "transit.transitScheduleFile": "berlin-v6.4.output_transitSchedule.xml.gz",
                 "transit.vehiclesFile": "berlin-v6.4.output_transitVehicles.xml.gz",
                 "vehicles.vehiclesFile": "berlin-v6.4.output_vehicles.xml.gz"}
        net = source / "berlin-v6.4.output_network.xml.gz"
        if net.resolve() != Path(cordon["matsim_net_xml_gz"]).resolve():
            raise ValueError("Map the 10% Berlin network or provide its offline input manifest")
        cache.mkdir(parents=True, exist_ok=True)
        with (cache / ".prep.lock").open("a") as lock:
            if os.name == "posix":  # F/R/A workers share offline inputs on the cluster.
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX)
            if not manifest.exists():
                inputs = berlin.local_inputs_with_offline_vehicle_definitions(
                    net, cache, {k: source / v for k, v in files.items()})
                offline = dict(source_config=str(source / "berlin-v6.4.output_config.xml"),
                               scale_factor=MATSIM_SCALE, matsim_net_sha256=cordon["matsim_net_sha256"],
                               inputs={k: str(v) for k, v in inputs.items()})
                _write(manifest, verify(offline))
                return offline
    return verify(_read(manifest))


def _macro_pass(args, offline, classes, links, accountant, directory, seed, fc, fv):
    directory.mkdir(parents=True, exist_ok=False)
    out = directory / "simulation"
    combo = BEHAVIORS[args.behavior]
    iterations = 0 if args.behavior == "F" else args.iterations
    overrides = dict(offline["inputs"])
    overrides.update({"global.randomSeed": seed, "global.numberOfThreads": args.threads,
                      "qsim.numberOfThreads": min(12, args.threads), "controller.writeEventsInterval": 0,
                      "controller.writePlansInterval": 0, "controller.dumpDataAtEnd": "false",
                      "vspExperimental.vspDefaultsCheckingLevel": "warn",
                      "network.timeVariantNetwork": "false"})
    expected = {}
    if args.coupling_mode != DISABLED:
        path = directory / "networkChangeEvents.xml"
        local_xsd = Path(offline["inputs"]["network.inputNetworkFile"]).parent / "dtd/networkChangeEvents.xsd"
        schema_uri = local_xsd.as_uri() if local_xsd.is_file() else None
        expected = write_v8_network_change_events(path, links, fc, fv, args.coupling_mode, schema_uri=schema_uri)
        overrides.update({"network.timeVariantNetwork": "true", "network.inputChangeEventsFile": path})
    cmd = [str(args.java_bin), f"-Xmx{args.xmx_gb}g", "-Djava.awt.headless=true",
           "-cp", os.pathsep.join((str(classes), str(args.matsim_jar))), "CoupledV8CordonScenario",
           "--behavior-combination", combo, "--config", offline["source_config"], "--iterations", str(iterations),
           "--output", str(out), "--post-processing", "disabled",
           *(f"--config:{k}={v}" for k, v in overrides.items()), "run"]
    with (directory / "matsim.log").open("w", encoding="utf-8") as log:
        subprocess.run(cmd, cwd=args.matsim_jar.parent, stdout=log, stderr=subprocess.STDOUT, check=True)
    verify_nce_readback(out / "nce_readback_verification.json", expected)
    city = macro_totals(out, links, accountant)
    metrics = city["service"]
    if (metrics["iteration"] != iterations or metrics["behavior_combination"] != combo
            or "n_link_hour_records" not in metrics):
        raise ValueError("Incomplete or misidentified MATSim iteration")
    return dict(city, nce_readback_ok=True)


def _arm_path(root, behavior, mode, strategy, seed):
    return root / "arms" / behavior / mode / strategy / str(seed) / "arm.json"


def run_cordon_arm(args):
    batch._single_thread()
    args.out_root = args.out_root.resolve()
    args.matsim_jar = args.matsim_jar.resolve()
    if args.strategy == SHAM:
        args.coupling_mode = SHAM
    mode = args.coupling_mode
    strategy = SHAM if mode == SHAM else args.strategy
    if len(set(args.seeds)) != len(args.seeds) or min(args.iterations, args.threads, args.xmx_gb) <= 0:
        raise ValueError("Use distinct paired seeds and positive worker resources")
    _horizons(args.clearance_end_s)
    if not 0 <= args.warmup_s <= START:
        raise ValueError("SUMO clock must fit the 36-hour accounting horizon")
    cordon = _read(args.cordon_map)
    if cordon["cordon_map_sha256"] != _map_sha(cordon):
        raise ValueError("Cordon map identity mismatch")
    offline = _berlin_inputs(args, cordon)
    accountant = HBEFA42(args.hbefa_map)
    micro_cfg = dict(net_xml=cordon["sumo_net_xml"], controlled_edges=cordon["controlled_edges"],
                     expected_catchment_sha256=cordon["catchment_sha256"], sumocfg=str(args.sumocfg.resolve()),
                     scoring_start_s=START, scoring_end_s=END, warmup_s=args.warmup_s,
                     clearance_end_s=args.clearance_end_s, fleet_profile=FLEET, cmd_latency_s=.5,
                     time_to_teleport=-1, step_length=.5, sumo_bin=args.sumo_bin)
    micro = MicroCache(micro_cfg, args.out_root / "micro")
    identity = dict(cordon_map_sha256=cordon["cordon_map_sha256"], micro_cfg=micro_cfg,
                    iterations=args.iterations, hbefa_map=str(args.hbefa_map.resolve()), inputs=offline)
    outputs = []
    with tempfile.TemporaryDirectory(prefix="v8_classes_") as tmp:
        classes = Path(tmp)
        compile_cordon(args.java_bin, args.matsim_jar, classes)
        for seed in args.seeds:
            target = _arm_path(args.out_root, args.behavior, mode, strategy, seed)
            metro_seed = seed + 1000000 if mode == SHAM else seed
            baseline = {}
            if strategy != "no_eco" and mode != DISABLED:
                ref = _read(_arm_path(args.out_root, args.behavior, CLOSED, "no_eco", seed))
                if (ref["identity"] != identity or ref["seed"] != seed or ref["metro_seed"] != seed
                        or ref["strategy"] != "no_eco" or ref["behavior"] != args.behavior
                        or ref["coupling_mode"] != CLOSED or ref["nce_readback_ok"] is not True):
                    raise ValueError("Unmatched no_eco reference")
                baseline = ref["demand"]

            def macro(k, fc, fv):
                return _macro_pass(args, offline, classes, cordon["links"], accountant,
                                   target.parent / f"pass_{k + 1}", metro_seed, fc, fv)

            if target.exists():
                raise FileExistsError(f"Completed arm already present at {target}")
            result = couple(args.behavior, strategy, mode, seed, baseline, micro, macro, args.clearance_end_s)
            _write(target, dict(result, identity=identity, metro_seed=metro_seed))
            outputs.append(dict(path=str(target), passes=len(result["trace"]),
                                sumo_cleared=result["trace"][-1]["sumo_cleared"],
                                convergence_required=result["convergence_required"],
                                converged_strict=result["converged_strict"]))
    failed = any(r["sumo_cleared"] is False or r["convergence_required"] and not r["converged_strict"] for r in outputs)
    return dict(status="NONCONVERGED" if failed else "COMPLETE", arms=outputs)


def decompose(delta_i, delta_f, delta_r, delta_a):
    parts = (delta_i, delta_f - delta_i, delta_r - delta_f, delta_a - delta_r)
    residual = abs(math.fsum(parts) - delta_a)
    if not residual < 1e-6:
        raise ValueError("Additive decomposition failed")
    return dict(delta_i_kg=delta_i, delta_f_kg=delta_f, delta_r_kg=delta_r, delta_a_kg=delta_a,
                network_kg=parts[1], rerouting_kg=parts[2], departure_mode_kg=parts[3],
                residual_kg=residual, AMF=delta_a / delta_i if delta_i else None)


def sham_envelope(shams):
    from scipy.stats import t

    if len(shams) < 3 or not all(math.isfinite(x) for x in shams):
        raise ValueError("A 95% sham envelope requires at least three finite paired seeds")
    center = statistics.fmean(shams)
    half = float(t.ppf(.975, len(shams) - 1)) * statistics.stdev(shams) / math.sqrt(len(shams))
    largest = max(map(abs, shams))
    return dict(max_abs_sham_kg=largest, sham_mean_low95_kg=center - half, sham_mean_high95_kg=center + half,
                sham_limit_kg=max(largest, abs(center) + half))


def _isolated_series(path, strategies, seeds):
    series = defaultdict(dict)
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            pair = row["strategy"], int(row["seed"])
            b, delta = int(row["bin_15m"]), float(row["delta_i_kg"])
            if b not in BINS or b in series[pair] or not math.isfinite(delta):
                raise ValueError(f"Invalid isolated bin {pair} {b}")
            series[pair][b] = delta
    for pair in itertools.product(strategies, seeds):
        if not set(PEAK) <= series[pair].keys():
            raise ValueError(f"Incomplete exposure-matched isolated peak for {pair}")
    return series


def _verify_horizons(accounting, horizons):
    bins = accounting["bins"]
    if len(bins) != len(BINS):
        raise ValueError("Incomplete 15-minute trajectory")

    for name, indices in horizons.items():
        fixed = name == "full_day_fixed_window"
        stored = accounting[name]
        # The published trajectory uses clearance substitution. Reconstruct the fixed-window
        # alternative by retaining all macro movement outside the peak.
        selected = PEAK if fixed else indices
        retained = [i for i in indices if i not in PEAK] if fixed else []

        def check(key, value, total):
            if not abs(value - total) <= 1e-3:
                raise ValueError(f"{name} {key} differs from trajectory")

        for k in ENERGY:
            tail = math.fsum(bins[i][k]["macro_all"] for i in retained)
            for part in ("macro_all", "macro_cordon", "macro_outside", "micro_cordon", "coupled"):
                total = math.fsum(bins[i][k][part] for i in selected)
                if part in ("macro_all", "macro_outside", "coupled"):
                    total += tail
                check(f"{k}.{part}", stored[k][part], total)
        for key in ("pt_pkm", "pt_co2_uba_longrun_kg"):
            check(key, stored[key], math.fsum(bins[i][key] for i in indices))
        for key in ("cordon_car_co2_kg", "cordon_bus_co2_kg"):
            check(key, stored[key], math.fsum(bins[i][key] for i in selected))
        for pt in (0, 65):
            key = f"co2_pt{pt}_kg"
            tail = math.fsum(bins[i]["co2_kg"]["macro_all"] + pt * .001 * bins[i]["pt_pkm"] for i in retained)
            check(key, stored[key], math.fsum(bins[i][key] for i in selected) + tail)


def _panel(args):
    cases = [(CLOSED, "no_eco"), (SHAM, SHAM), (DISABLED, "no_eco")]
    cases.extend(itertools.product((CLOSED, ONE_WAY, DISABLED), args.strategies))
    if len(args.seeds) < 3:
        raise ValueError("At least three paired sham seeds are required")
    if (len(set(cases)) != len(cases) or len(set(args.seeds)) != len(args.seeds)
            or set(args.seeds) & {s + 1000000 for s in args.seeds}):
        raise ValueError("Duplicate strategies or paired seeds")
    data = {}
    identity = None
    failures = []
    for (mode, arm), beh, seed in itertools.product(cases, BEHAVIORS, args.seeds):
        path = _arm_path(args.out_root, beh, mode, arm, seed)
        item = _read(path)
        if identity is None:
            identity = item["identity"]
            horizons = _horizons(identity["micro_cfg"]["clearance_end_s"])
        trace = item["trace"]
        needs_loop = mode == CLOSED and beh != "F" and arm != "no_eco"
        if ((item["coupling_mode"], item["strategy"], item["behavior"], item["seed"]) != (mode, arm, beh, seed)
                or item["identity"] != identity or item["metro_seed"] != seed + (1000000 if mode == SHAM else 0)
                or item["nce_readback_ok"] is not True or not all(p["nce_readback_ok"] is True for p in trace)
                or item["convergence_required"] is not needs_loop
                or item["converged_strict"] is not (needs_loop and strict_convergence(trace))
                or (not needs_loop and len(trace) != 1)
                or (needs_loop and (len(trace) > 8 or len(trace) < 3
                                    or not item["converged_strict"] and len(trace) < 8))):
            raise ValueError(f"Incomplete or mismatched arm {path}")
        if mode != DISABLED and not all(p["sumo_cleared"] is True for p in trace):
            raise ValueError(f"Uncleared SUMO demand in {path}")
        for previous, current in itertools.pairwise(trace):
            if any(current[k] != v for k, v in _raw_residuals(current, previous).items()):
                raise ValueError(f"Incorrect undamped residuals in {path}")
        _verify_horizons(item["accounting"], horizons)
        if needs_loop and not item["converged_strict"]:
            failures.append(dict(strategy=arm, behavior=beh, seed=seed))
        data[mode, arm, beh, seed] = item
    return cases, data, failures, horizons


def _stage3a_tables(args):
    cases, panel, failures, horizons = _panel(args)
    isolated = _isolated_series(args.isolated_deltas, args.strategies, args.seeds)
    summary = dict(status="NONCONVERGED" if failures else "COMPLETE", nonconverged=failures,
                   fixed_window_bins=list(PEAK), clearance_bins=list(horizons["peak_complete_clearance"]),
                   seeds=args.seeds, strategies=args.strategies,
                   sham_rule="Larger of maximum absolute sham and absolute endpoints of the 95% t interval",
                   paired_arms=len(panel), horizons=[], service=[])
    for (mode, arm, beh, seed), item in panel.items():
        service = item["system_metrics"]
        summary["service"].append(dict(coupling_mode=mode, strategy=arm, behavior=beh, seed=seed,
                                       passes=len(item["trace"]), converged_strict=item["converged_strict"],
                                       convergence_required=item["convergence_required"],
                                       sumo_cleared=item["trace"][-1]["sumo_cleared"],
                                       sumo_service=(item["micro_metrics"] or {}).get("service"),
                                       **{k: service[k] for k in ("stuck_car_events", "stuck_events_total",
                                                                  "uncompleted_legs", "mode_legs", "pt_completed_legs",
                                                                  "pt_total_travel_s")}))
    series = []
    for h in (*horizons, *BINS):
        def accounts(mode, arm, beh, seed):
            a = panel[mode, arm, beh, seed]["accounting"]
            return a[h] if h in horizons else a["bins"][h]

        indices = PEAK if h == "full_day_fixed_window" else horizons.get(h, [h])
        for pt in (0, 65):
            metric = f"co2_pt{pt}_kg"

            def delta(mode, arm, beh, seed):
                ref = DISABLED if mode == DISABLED else CLOSED
                return accounts(mode, arm, beh, seed)[metric] - accounts(ref, "no_eco", beh, seed)[metric]

            noise = {b: sham_envelope([delta(SHAM, SHAM, b, s) for s in args.seeds]) for b in BEHAVIORS}
            for (mode, arm), seed in itertools.product(cases, args.seeds):
                di = (math.fsum(isolated[arm, seed].get(i, 0.) for i in indices)
                      if arm in args.strategies else 0.)
                deltas = {b: delta(mode, arm, b, seed) for b in BEHAVIORS}
                parts = decompose(di, deltas["F"], deltas["R"], deltas["A"])
                for b, effect in deltas.items():
                    account = accounts(mode, arm, b, seed)
                    baseline = accounts(DISABLED if mode == DISABLED else CLOSED, "no_eco", b, seed)
                    gap = effect - delta(CLOSED, arm, b, seed) if mode in (ONE_WAY, DISABLED) else None
                    within = abs(effect) <= noise[b]["sham_limit_kg"]
                    qualified = b == "F" or panel[mode, arm, b, seed]["converged_strict"] is True
                    converged = (not any(f["strategy"] == arm and f["seed"] == seed for f in failures)
                                 if arm in args.strategies else None)
                    row = dict(strategy=arm, coupling_mode=mode, behavior=b, seed=seed,
                               horizon=h if h in horizons else "15min", bin_15m=None if h in horizons else h,
                               pt_g_pkm=pt, pt_pkm=account["pt_pkm"], co2_kg=account[metric], delta_kg=effect,
                               cordon_car_co2_kg=account["cordon_car_co2_kg"],
                               cordon_bus_co2_kg=account["cordon_bus_co2_kg"],
                               pt_co2_uba_longrun_kg=account["pt_co2_uba_longrun_kg"],
                               **{k: account[k]["coupled"] for k in ENERGY[1:]}, **parts, **noise[b],
                               **{"delta_" + k: account[k]["coupled"] - baseline[k]["coupled"] for k in ENERGY[1:]},
                               exceeds_sham_noise=qualified and not within, ablation_minus_two_way_kg=gap,
                               paired_loop_converged=converged)
                    (summary["horizons"] if h in horizons else series).append(row)
    return summary, series


def evaluate_stage3a(args):
    try:
        summary, series = _stage3a_tables(args)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        summary, series = dict(status="INTEGRITY_HOLD", reason=str(exc)), []
    _csv(args.out_root / "STAGE3A_CROSS_SCALE_DECOMPOSITION.csv", summary.get("horizons", []))
    _csv(args.out_root / "STAGE3A_15MIN_TRAJECTORIES.csv", series)
    _write(args.out_root / "STAGE3A_CORDON_MATSIM_SUMMARY.json", summary)
    return summary


# Stage 3B

# The official passenger mix at full compliance belongs to both axes.
_FLEET_SHARES = {k: v[-1] for k, v in runner.FLEET_PROFILES.items() if v}
_TRACKING_REFERENCE = (1., .5, 0.)
_TRACKING_GRID = tuple(itertools.product((1., .75, .5), (.5, 1.5), (0., .5)))
_FLEET_METRICS = (*ENERGY, "pm10_g", "nox_g")
_SERVICE_METRICS = ("completed_demand_ratio", "total_travel_time_s")


def _stage3b_design(include_ice):
    profiles = dict(_FLEET_SHARES, default=0.) if include_ice else _FLEET_SHARES
    for profile, share in profiles.items():
        for tracking in (_TRACKING_GRID if profile == FLEET else (_TRACKING_REFERENCE,)):
            axes = ["electrification"] if tracking == _TRACKING_REFERENCE else []
            if profile == FLEET:
                axes.append("compliance")
            yield (profile, *tracking), (share, axes)


def _ice_schedule(cfg, folder):
    """Encode the official mix conditional on ICE in SUMO types for v8_2's default profile."""
    from copy import deepcopy

    source = Path(cfg["sumocfg"]).resolve()
    config = ET.parse(source).getroot()
    routes = config.find(".//route-files")
    cohorts = [phase._cohort(source.parent / name.strip(), cfg["scoring_start_s"] - cfg["warmup_s"],
                             cfg["scoring_end_s"]) for name in routes.get("value").split(",")]
    types = {"DEFAULT_VEHTYPE": ET.Element("vType", id="DEFAULT_VEHTYPE")}
    types.update({node.get("id"): node for defs, _ in cohorts for node in defs if node.tag == "vType"})
    limits = tuple(itertools.accumulate(runner.FLEET_PROFILES[FLEET][:-1]))
    variants = {}
    for _, schedule in cohorts:
        for vehicle in schedule:
            if vehicle.tag not in ("vehicle", "flow", "trip"):
                continue
            original = vehicle.get("type", "DEFAULT_VEHTYPE")
            if original not in types:
                raise ValueError(f"ICE schedule requires explicit vehicle type definitions for {original}")
            node = types[original]
            kind = node.get("vClass", "passenger")
            if kind != "passenger":
                if kind in runner.OTHER_CLASSES:
                    node.set("emissionClass", runner.OTHER_CLASSES[kind])
                continue
            draw = runner._det_u01("fleet_v1:" + vehicle.get("id")) * limits[-1]
            group = next(i for i, upper in enumerate(limits) if draw < upper)
            label = f"{original}.ice{group}"
            if label not in variants:
                variant = variants[label] = deepcopy(node)
                variant.set("id", label)
                variant.set("emissionClass", runner.PASSENGER_CLASSES[group])
            vehicle.set("type", label)
    if not variants:
        raise ValueError("No scheduled passenger demand for the ICE sensitivity")
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, (defs, schedule) in enumerate(cohorts):
        xml = ET.Element("routes")
        if i == 0:
            xml.extend(variants.values())
        xml.extend(defs)
        xml.extend(schedule)
        paths.append(f"schedule{i}.rou.xml.gz")
        with gzip.GzipFile(folder / paths[-1], "wb", mtime=0) as dst:
            phase._xml(dst, xml)
    routes.set("value", ",".join(paths))
    additional = config.find(".//additional-files")
    if additional is not None:
        additional.set("value", ",".join(str(source.parent / s.strip()) for s in additional.get("value").split(",")))
    net_file = config.find(".//net-file")
    if net_file is not None:
        net_file.set("value", str(Path(cfg["net_xml"]).resolve()))
    if config.find("output") is not None:
        config.remove(config.find("output"))
    phase._xml(folder / "ice.sumocfg", config)
    return str(folder / "ice.sumocfg")


def build_stage3b_manifest(args):
    sites = _read(args.corridors_meta)
    registry = _read(args.frozen_catchments) if args.frozen_catchments else {}
    for path in args.prospective_meta:
        meta = _read(path)
        for site in meta["catchments"]:
            cid = site["corridor_id"]
            if cid in sites:
                raise ValueError(f"Duplicate corridor {cid}")
            sites[cid] = dict(site, sumocfg=meta["sumocfg"], net_xml=meta["net_xml"], **meta["horizon"])
    ids = args.corridors or sorted(sites)
    arms = list(dict.fromkeys(["no_eco", *args.strategies]))
    if (not ids or set(ids) - sites.keys() or len(ids) != len(set(ids))
            or len(arms) < 2 or len(set(args.seeds)) != len(args.seeds)):
        raise ValueError("Select distinct known corridors, seeds and at least one treatment")
    cal = _read(args.calibration_json) if args.calibration_json else {}
    jobs, ice = [], {}
    for cid in ids:
        site = sites[cid]
        frozen = site.get("expected_catchment_sha256") or site.get("catchment_sha256")
        mask = registry.get(cid, {}).get("catchment_sha256") or frozen
        if not mask:
            if args.frozen_catchments:
                raise ValueError(f"Missing frozen catchment for {cid}")
            mask = batch._freeze(site)["catchment_sha256"]
        if frozen and frozen != mask:
            raise ValueError(f"Frozen catchment mismatch for {cid}")
        common = dict(sumocfg=site["sumocfg"], net_xml=site["net_xml"], controlled_edges=site["controlled_edges"],
                      expected_catchment_sha256=mask, accounting_version=runner.ACCOUNTING_VERSION,
                      rerouting=site.get("rerouting", False), step_length=site.get("step_length", .5),
                      warmup_s=site.get("warmup_s", 1800), scoring_start_s=site.get("scoring_start_s", START),
                      scoring_end_s=site.get("scoring_end_s", END),
                      clearance_end_s=site.get("clearance_end_s", END + 1800), time_to_teleport=-1)
        if args.sumo_bin:
            common["sumo_bin"] = args.sumo_bin
        if batch.WITHHOLDING in arms:
            if cal.get("per_corridor", {}).get(cid, {}).get("catchment_sha256") != mask:
                raise ValueError(f"Withholding requires matching --calibration-json for {cid}")
            keep = cal["per_corridor_keep_prob"][cid]
            if not 0 < keep <= 1:
                raise ValueError(f"Invalid withholding probability for {cid}")
        for (profile, c, latency, noise), (share, axes) in _stage3b_design(args.include_ice):
            condition = f"{'ice_only' if profile == 'default' else profile}_c{c}_l{latency}_n{noise}"
            if profile == "default":
                key = tuple(common[k] for k in ("sumocfg", "net_xml", "warmup_s", "scoring_start_s", "scoring_end_s"))
                if key not in ice:
                    ice[key] = _ice_schedule(common, args.out_root.resolve() / "ice" / cid)
            for arm, seed in itertools.product(arms, args.seeds):
                path = args.out_root.resolve() / "runs" / cid / condition / f"{arm}_seed{seed}.json"
                cfg = dict(common, fleet_profile=profile, strategy=arm, seed=seed, compliance=c,
                           penetration=float(arm != "no_eco"), cmd_latency_s=latency, speed_noise_mps=noise,
                           out_json=str(path))
                if profile == "default":
                    cfg["sumocfg"] = ice[key]
                if arm == batch.WITHHOLDING:
                    cfg["withhold_keep_prob"] = keep
                jobs.append(dict(job_id=f"{cid}_{condition}_{arm}_seed{seed}", corridor_id=cid, axes=axes,
                                 bev_share=share, speed_noise_std=noise, cfg=cfg))
    phase._manifest(args.manifest_out, jobs)
    return dict(status="PASS", n_jobs=len(jobs))


def _audit_service(ledger, name):
    counts = ("cohort_due_count", "cohort_arrived", "unfinished_running_end",
              "uninserted_waiting_end", "reservoir_removed")
    due, arrived, running, waiting, removed = (ledger[k] for k in counts)
    # SUMO can load departures before their first eligible insertion tick.
    if name == "fixed_window" and "fixed_window_due_count" in ledger:
        window_due = ledger["fixed_window_due_count"]
        deferred = ledger.get("deferred_substep_departures")
        loaded = ledger.get("loaded")
    else:
        window_due = due
        deferred = ledger.get("deferred_substep_departures", 0)
        loaded = ledger.get("loaded", due)
    tt = ledger["total_travel_time_s"]
    ratio = ledger["completed_demand_ratio"]
    if (any(type(n) is not int or n < 0 for n in (due, arrived, running, waiting, removed, window_due, deferred, loaded))
            or window_due + deferred != due or not window_due <= loaded <= due
            or arrived > window_due or arrived + running + waiting + removed != window_due
            or removed != ledger["reservoir_removed_in_window"]
            or ledger["cohort_conservation_ok"] is not True or ledger["cohort_conservation_residual"] != 0
            or type(ratio) not in (int, float) or not math.isclose(ratio, arrived / max(due, 1))
            or type(tt) not in (int, float) or not math.isfinite(tt) or tt < 0):
        raise ValueError(f"Failed {name} cohort conservation or travel time")
    for key in ("collisions_total", "teleports_total"):
        if type(ledger[key]) is not int or ledger[key] != 0:
            raise ValueError(f"Invalid or unsafe {name} {key}={ledger[key]}")


def _audit_errors(errors, name):
    if any(type(x) not in (int, float) or not 0 <= x <= .002 for x in errors):
        raise ValueError(f"Invalid or excessive {name} relative error")


def audit_v8_run(run, cfg):
    """Check both observation windows, including the unserved stock at the clearance cap."""
    for field, expected in (("strategy", cfg["strategy"]), ("seed", cfg["seed"]),
                            ("fleet_profile", cfg.get("fleet_profile", "default")),
                            ("catchment_sha256", cfg["expected_catchment_sha256"]),
                            ("compliance", cfg.get("compliance", 1.)), ("speed_noise_mps", cfg.get("speed_noise_mps", 0.)),
                            ("accounting_version", runner.ACCOUNTING_VERSION)):
        if run[field] != expected:
            raise ValueError(f"Run identity mismatch in {field}")
    service = run["service_ledger"]
    _audit_service(service, "system")
    trip = run["tripinfo_conservation"]
    if (any(run[k] != 0 for k in batch.DIAGNOSTICS) or trip["within_0_2_percent"] is not True
            or trip["missing_tripinfo"] != 0 or trip["n_vehicles_failed"] != 0):
        raise ValueError("Failed live vehicle accounting")
    _audit_errors([trip["max_rel_error"], trip["max_vehicle_rel_error"],
                   *(trip["relative_error"][k] for k in runner.FIELDS[:5])], "tripinfo")
    for key in ("warmup_collisions_total", "warmup_teleports_total"):
        if type(service[key]) is not int or service[key] != 0:
            raise ValueError(f"Invalid or unsafe {key}={service[key]}")
    for name in runner.WINDOWS:
        window = run[name]
        rec, ledger = window["reconciliation"], window["service_ledger"]
        if (window["start_s"] != cfg["scoring_start_s"]
                or (name == "fixed_window" and window["end_s"] != cfg["scoring_end_s"])
                or not cfg["scoring_end_s"] <= window["end_s"] <= cfg["clearance_end_s"]):
            raise ValueError(f"Incorrect timing in {name}")
        if (rec["accounting_version"] != runner.ACCOUNTING_VERSION or rec["within_0_2_percent"] is not True
                or rec["within_0_2_percent_v2"] is not True or rec["tripinfo_conservation"] != trip):
            raise ValueError(f"Failed {name} ACCOUNTING_V2")
        errors = [rec["co2_rel_error_v2"], rec["net_elec_rel_error_v2"]]
        groups = [rec[k] for k in ("split_edge_self_rel_error_v2", "lane_grouped_edge_rel_error_v2",
                                   "split_lane_rel_error_v2")]
        groups.extend(rec[k][z] for k in ("zone_rel_error_v2", "zone_self_rel_error_v2")
                      for z in ("core", "catchment_ring", "outside", "catchment_total"))
        errors.extend(group[field] for group in groups for field in runner.FIELDS[:5])
        errors.extend(rec["emergency_stop_meandata_audit"][k]
                      for k in ("max_corrected_rel_error", "max_uncorrected_sibling_rel_error"))
        _audit_errors(errors, name)
        _audit_service(ledger, name)
        # Both windows must refer to the same full system cohort, including deferred departures.
        if ledger["cohort_due_count"] != service["cohort_due_count"]:
            raise ValueError(f"Inconsistent {name} demand")
    final = run["complete_clearance"]["service_ledger"]
    if any(service[k] != final[k] for k in (*_SERVICE_METRICS, "cohort_arrived", "unfinished_running_end",
                                            "uninserted_waiting_end", "reservoir_removed")):
        raise ValueError("Complete-clearance service mismatch")


def _stage3b_row(job):
    cfg = job["cfg"]
    run = _read(cfg["out_json"])
    audit_v8_run(run, cfg)
    # v8_2 does not echo command latency. Use v8_3's existing config identity
    # without re-reading the entire city network and route files per result.
    inputs = dict(export_event_trace=False, export_advisory_trace=False) | cfg
    inputs.pop("out_json")
    canonical = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False)
    fingerprint = run["job_fingerprint"]
    if fingerprint["cfg_sha256"] != hashlib.sha256(canonical.encode()).hexdigest():
        raise ValueError("Wrong v8_3 job configuration or latency")
    files, code = fingerprint["input_files_sha256"], fingerprint["code_sha256"]
    if (fingerprint["accounting_version"] != runner.ACCOUNTING_VERSION
            or not isinstance(code, str) or not code or not isinstance(files, dict) or not files
            or not all(isinstance(v, str) and v for v in files.values())):
        raise ValueError("Incomplete v8_3 job fingerprint")
    row = dict(corridor_id=job["corridor_id"], strategy=cfg["strategy"], seed=cfg["seed"],
               catchment_sha256=run["catchment_sha256"], fleet_profile=cfg["fleet_profile"], bev_share=job["bev_share"],
               compliance=cfg["compliance"], cmd_latency_s=cfg["cmd_latency_s"], speed_noise_std=cfg["speed_noise_mps"],
               safety_ok=True, pair_identity=(code, files))
    for key in ("cohort_due_count", "cohort_arrived", *_SERVICE_METRICS, "collisions_total", "teleports_total"):
        row[key] = run["service_ledger"][key]
    # Removed vehicles also lack a completed trip and cannot be priced as zero.
    row["residual_unfinished_veh"] = row["cohort_due_count"] - row["cohort_arrived"]
    for window in runner.WINDOWS:
        for zone in ("catchment_total", "system_total"):
            values = run[window]["emissions_live"][zone]
            prefix = ("fixed_window_" if window == "fixed_window" else "") + ("system_" if zone == "system_total" else "")
            if (not all(math.isfinite(values[k]) for k in _FLEET_METRICS)
                    or min(values["co2_kg"], values["gross_elec_kwh"], values["regen_elec_kwh"]) < 0
                    or not math.isclose(values["net_elec_kwh"], values["gross_elec_kwh"] - values["regen_elec_kwh"],
                                        abs_tol=1e-6)):
                raise ValueError(f"Invalid {window} {zone} emissions or signed electricity")
            row.update({prefix + k: values[k] for k in _FLEET_METRICS})
    return row


def _stage3b_tables(manifest, summary):
    with Path(manifest).open(encoding="utf-8") as stream:
        jobs = [json.loads(line) for line in stream]
    design = dict(_stage3b_design(any(j["cfg"]["fleet_profile"] == "default" for j in jobs)))
    rows, masks, seeds, arms, identities = {}, {}, set(), set(), {}
    for job in jobs:
        cfg, cid = job["cfg"], job["corridor_id"]
        seed, arm = cfg["seed"], cfg["strategy"]
        point = (cfg["fleet_profile"], cfg["compliance"], cfg["cmd_latency_s"], cfg["speed_noise_mps"])
        key = cid, seed, point, arm
        mask = cfg["expected_catchment_sha256"]
        if (key in rows or not mask or masks.setdefault(cid, mask) != mask
                or cfg["accounting_version"] != runner.ACCOUNTING_VERSION
                or design.get(point) != (job["bev_share"], job["axes"]) or job["speed_noise_std"] != point[-1]):
            raise ValueError(f"Duplicate or inconsistent job {key}")
        seeds.add(seed)
        arms.add(arm)
        try:
            rows[key] = _stage3b_row(job)
            identity = rows[key].pop("pair_identity")
            if identities.setdefault((cid, seed, point), identity) != identity:
                raise ValueError("Mismatched paired worker code or input files")
        except (KeyError, ValueError, OSError, TypeError) as exc:
            raise ValueError(f"{job['job_id']} {exc}") from exc
    if ("no_eco" not in arms or len(arms) < 2 or len(rows) != len(masks) * len(seeds) * len(arms) * len(design)):
        raise ValueError("Incomplete Stage 3B factorial panel")

    tables = {"electrification": [], "compliance": []}
    groups = defaultdict(list)
    baselines = sorted(arms.intersection(batch.COMPARATORS))
    ambiguous = []
    for (cid, seed, point, arm), row in rows.items():
        base = rows[cid, seed, point, "no_eco"]
        if row["cohort_due_count"] != base["cohort_due_count"]:
            raise ValueError(f"Unequal paired demand for {cid} seed {seed} {point}")
        for k in (*_FLEET_METRICS, *_SERVICE_METRICS):
            row["delta_" + k] = row[k] - base[k]
        # As in v8_3._residual_bounds, use the matched untreated system cost
        # even when comparing against another strategy within the catchment.
        kg = base["system_co2_kg"] / max(1, base["cohort_arrived"])
        row["kg_per_vehicle"] = kg
        wins = {}
        for comparator in (baselines if arm not in baselines else ["no_eco"]):
            other = rows[cid, seed, point, comparator]
            delta = row["co2_kg"] - other["co2_kg"]
            a, b = row["residual_unfinished_veh"], other["residual_unfinished_veh"]
            adjusted = delta + max(0, a - b) * kg
            radius = (a + b) * kg
            bounds = dict(residual_adjusted_delta_upper_kg=adjusted,
                          symmetric_delta_lower_kg=delta - radius, symmetric_delta_upper_kg=delta + radius)
            if comparator == "no_eco":
                row.update(bounds)
            if arm != comparator and 0 < radius and abs(delta) <= radius:
                ambiguous.append(dict(corridor_id=cid, seed=seed, condition=point, strategy=arm,
                                      comparator=comparator, delta_co2_kg=delta, **bounds))
            wins[comparator] = (adjusted < 0 and delta + radius < 0
                                and row["completed_demand_ratio"] >= .99 * other["completed_demand_ratio"]
                                and row["total_travel_time_s"] <= 1.01 * other["total_travel_time_s"])
        row["dominates_no_eco"] = wins["no_eco"] if arm != "no_eco" else None
        row["dominates_selected_baselines"] = all(wins.values()) if arm not in baselines else None
        groups[arm, point].append(row)
        for axis in design[point][1]:
            tables[axis].append(row)
    summary.update(status="CENSORED_HOLD" if ambiguous else "PASS", ambiguous_pairs=ambiguous,
                   n_jobs=len(rows), safety_ok=True, baselines=baselines,
                   nominal_passenger_bev_shares={p[0]: share for p, (share, _) in design.items()},
                   basis="Complete-clearance catchment totals and paired changes vs no_eco. Service is system-wide.",
                   dominance="Both residual CO2 upper bounds below zero, CDR >= 99% and TT <= 101% of comparator, zero safety events.",
                   conditions=[])
    for (arm, _), group in groups.items():
        stat = {k: group[0][k] for k in ("strategy", "fleet_profile", "bev_share", "compliance",
                                        "cmd_latency_s", "speed_noise_std")}
        stat["n_pairs"] = len(group)
        for k in (*_FLEET_METRICS, *_SERVICE_METRICS):
            stat["mean_delta_" + k] = statistics.fmean(row["delta_" + k] for row in group)
        if arm != "no_eco":
            stat["n_dominates_no_eco"] = sum(row["dominates_no_eco"] for row in group)
        if arm not in baselines:
            stat["n_dominates_selected_baselines"] = sum(row["dominates_selected_baselines"] for row in group)
        summary["conditions"].append(stat)
    return tables


def evaluate_stage3b(args):
    summary = {}
    try:
        tables = _stage3b_tables(args.manifest, summary)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        summary = dict(status="INTEGRITY_HOLD", reason=str(exc))
        tables = {}
    for axis in ("electrification", "compliance"):
        _csv(args.out_root / f"STAGE3B_{axis.upper()}_TABLE.csv", tables.get(axis, []))
    _write(args.out_root / "STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json", summary)
    return summary


def add_stage3b_commands(subparsers):
    build = subparsers.add_parser("build-stage3b-manifest", help="Write a v8_3 run-shard manifest")
    build.add_argument("--corridors-meta", type=Path, required=True)
    build.add_argument("--frozen-catchments", type=Path)
    build.add_argument("--prospective-meta", type=Path, nargs="+", default=[], help="Stage 2C metadata files")
    build.add_argument("--corridors", nargs="+")
    build.add_argument("--strategies", nargs="+", choices=batch.V8_STRATEGIES,
                       default=["no_eco", *TREATMENTS])
    build.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    build.add_argument("--include-ice", action="store_true", help="Also encode the official mix conditional on ICE")
    build.add_argument("--calibration-json", type=Path)
    build.add_argument("--sumo-bin")
    build.add_argument("--manifest-out", type=Path, required=True)
    build.add_argument("--out-root", type=Path, required=True)
    build.set_defaults(func=build_stage3b_manifest)
    evaluate = subparsers.add_parser("evaluate-stage3b")
    evaluate.add_argument("--manifest", type=Path, required=True)
    evaluate.add_argument("--out-root", type=Path, required=True)
    evaluate.set_defaults(func=evaluate_stage3b)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build-cordon-map")
    build.add_argument("--sumo-net-xml", type=Path, required=True)
    build.add_argument("--matsim-net-xml-gz", type=Path, required=True)
    sources = build.add_mutually_exclusive_group(required=True)
    sources.add_argument("--controlled-edges", type=lambda value: value.replace(",", " ").split())
    sources.add_argument("--corridors-meta", type=Path)
    build.add_argument("--corridors", nargs="+", help="Registry IDs (default Berlin-Mitte entries)")
    build.add_argument("--out-root", type=Path, required=True)
    build.set_defaults(func=_build_map)

    run = commands.add_parser("run-cordon-arm")
    run.add_argument("--cordon-map", type=Path, required=True)
    run.add_argument("--out-root", type=Path, required=True)
    run.add_argument("--behavior", choices=BEHAVIORS, required=True)
    run.add_argument("--strategy", choices=(*batch.V8_STRATEGIES, SHAM), default="no_eco")
    run.add_argument("--coupling-mode", choices=(CLOSED, ONE_WAY, DISABLED, SHAM), default=CLOSED)
    run.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    run.add_argument("--threads", type=int, default=12)
    run.add_argument("--iterations", type=int, default=60)
    run.add_argument("--xmx-gb", type=int, default=32)
    run.add_argument("--java-bin", type=Path, default=berlin.JAVA)
    run.add_argument("--matsim-jar", type=Path, default=berlin.JAR)
    run.add_argument("--matsim-inputs", type=Path, help="10%% manifest with scale_factor and matsim_net_sha256")
    run.add_argument("--hbefa-map", type=Path,
                     default=ROOT / "04_simulation_assets/emissions/hbefa42_exact_emissions_map.json")
    run.add_argument("--sumocfg", type=Path,
                     default=ROOT / "04_simulation_assets/sumo/berlin_mitte_best/berlin-mitte.local.sumocfg")
    run.add_argument("--sumo-bin")
    run.add_argument("--warmup-s", type=int, default=1800)
    run.add_argument("--clearance-end-s", type=int, default=30600,
                     help="Common clearance cap on a 15-minute boundary, 08:00 through 36:00")
    run.set_defaults(func=run_cordon_arm)

    evaluate = commands.add_parser("evaluate-stage3a", help="Compare closed, one-way and pure macro panels")
    evaluate.add_argument("--out-root", type=Path, required=True)
    evaluate.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    evaluate.add_argument("--strategies", nargs="+", choices=batch.V8_STRATEGIES, default=TREATMENTS)
    evaluate.add_argument("--isolated-deltas", type=Path, required=True,
                          help="Matched CSV with strategy,seed,bin_15m,delta_i_kg")
    evaluate.set_defaults(func=evaluate_stage3a)
    add_stage3b_commands(commands)
    argv = list(sys.argv[1:] if argv is None else argv)
    # Keep negative Berlin edge IDs such as -33231769#1 out of argparse's option scanner.
    if "--controlled-edges" in argv:
        i = argv.index("--controlled-edges")
        j = i + 1
        while j < len(argv) and not argv[j].startswith("--"):
            j += 1
        argv[i:j] = ["--controlled-edges=" + ",".join(argv[i + 1:j])]
    args = parser.parse_args(argv)
    try:
        result = args.func(args)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        result = dict(status="INTEGRITY_HOLD", reason=str(exc))
    print(json.dumps({k: v for k, v in result.items() if k not in ("horizons", "service", "conditions", "ambiguous_pairs")},
                     allow_nan=False))
    return int(result["status"] in ("INTEGRITY_HOLD", "CENSORED_HOLD", "NONCONVERGED"))


if __name__ == "__main__":
    raise SystemExit(main())

