#!/usr/bin/env python3
"""Stage 2.0:
  1. Exact geometric + directional mapping of all 14 Berlin-Mitte 100%-scale SUMO corridors
     onto Open Berlin v6.4 MATSim links (EPSG:25832 / UTM Zone 32N, pure-Python WGS84->UTM32N).
  2. Outcome-independent discovery & stratified split (development vs held_out_independent) of
     100%-scale real signalized arterial corridors in InTAS (full-city Ingolstadt) using
     Stage 0.6 baseline morning-peak edgeData (07:00-08:00).
"""
from __future__ import annotations

import gzip
import json
import math
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import numpy as np
import sumolib

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
STAGE0_OUT = REPO / "05_experiment_runs" / "stage0_breakthrough_20261204"
STAGE1_OUT = REPO / "05_experiment_runs" / "stage1_breakthrough_20261204"
STAGE2_OUT = REPO / "05_experiment_runs" / "stage2_breakthrough_20261204"
STAGE2_OUT.mkdir(parents=True, exist_ok=True)


def wgs84_to_utm32n(lon_deg: float, lat_deg: float) -> tuple[float, float]:
    """Exact WGS84 (lon, lat) -> EPSG:25832 (UTM Zone 32N, central meridian 9 deg E), <0.01 m error."""
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    lon0 = math.radians(9.0)

    sin_lat = math.sin(lat)
    cos_lat = math.cos(lat)
    tan_lat = math.tan(lat)
    N = a / math.sqrt(1.0 - e2 * sin_lat * sin_lat)
    T = tan_lat * tan_lat
    C = ep2 * cos_lat * cos_lat
    A = cos_lat * (lon - lon0)

    M = a * (
        (1.0 - e2 / 4.0 - 3.0 * e2**2 / 64.0 - 5.0 * e2**3 / 256.0) * lat
        - (3.0 * e2 / 8.0 + 3.0 * e2**2 / 32.0 + 45.0 * e2**3 / 1024.0) * math.sin(2.0 * lat)
        + (15.0 * e2**2 / 256.0 + 45.0 * e2**3 / 1024.0) * math.sin(4.0 * lat)
        - (35.0 * e2**3 / 3072.0) * math.sin(6.0 * lat)
    )
    easting = 500000.0 + k0 * N * (
        A
        + (1.0 - T + C) * A**3 / 6.0
        + (5.0 - 18.0 * T + T**2 + 72.0 * C - 58.0 * ep2) * A**5 / 120.0
    )
    northing = k0 * (
        M
        + N * tan_lat * (
            A**2 / 2.0
            + (5.0 - T + 9.0 * C + 4.0 * C**2) * A**4 / 24.0
            + (61.0 - 58.0 * T + T**2 + 600.0 * C - 330.0 * ep2) * A**6 / 720.0
        )
    )
    return easting, northing


def bearing_deg(dx: float, dy: float) -> float:
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0


def ang_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def map_berlin_corridors_to_matsim() -> dict:
    """Spatially & directionally map all 14 Berlin-Mitte SUMO corridors onto Open Berlin MATSim links."""
    reg_path = STAGE1_OUT / "berlin_mitte_corridor_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    sumo_net = sumolib.net.readNet(str(REPO / "04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml"), withInternal=False)

    # Precompute UTM32N midpoints, bearings, and overall Mitte bbox for all SUMO corridor edges
    corridor_edge_geom: dict[str, list[dict]] = {}
    all_xs, all_ys = [], []
    for c in reg["corridors"]:
        cid = c["corridor_id"]
        e_list = []
        for eid in c["edges"]:
            eobj = sumo_net.getEdge(eid)
            sh = eobj.getShape()
            lon0, lat0 = sumo_net.convertXY2LonLat(sh[0][0], sh[0][1])
            lon1, lat1 = sumo_net.convertXY2LonLat(sh[-1][0], sh[-1][1])
            x0, y0 = wgs84_to_utm32n(lon0, lat0)
            x1, y1 = wgs84_to_utm32n(lon1, lat1)
            mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            all_xs.extend([x0, x1])
            all_ys.extend([y0, y1])
            e_list.append({
                "edge_id": eid,
                "x0": x0, "y0": y0, "x1": x1, "y1": y1,
                "mx": mx, "my": my,
                "bearing": bearing_deg(x1 - x0, y1 - y0),
                "length_m": eobj.getLength(),
            })
        corridor_edge_geom[cid] = e_list

    pad = 250.0
    bmin_x, bmax_x = min(all_xs) - pad, max(all_xs) + pad
    bmin_y, bmax_y = min(all_ys) - pad, max(all_ys) + pad

    # Stream Open Berlin MATSim network and keep car links inside Mitte bbox
    matsim_net = REPO / "04_simulation_assets/matsim/open_berlin/official_calibrated_1pct_013/013.output_network.xml.gz"
    nodes: dict[str, tuple[float, float]] = {}
    car_links: list[dict] = []
    with gzip.open(matsim_net, "rb") as fh:
        for _, elem in ET.iterparse(fh, events=("end",)):
            if elem.tag == "node":
                x = float(elem.attrib["x"])
                y = float(elem.attrib["y"])
                if bmin_x <= x <= bmax_x and bmin_y <= y <= bmax_y:
                    nodes[elem.attrib["id"]] = (x, y)
                elem.clear()
            elif elem.tag == "link":
                fn = elem.attrib["from"]
                tn = elem.attrib["to"]
                if fn in nodes and tn in nodes:
                    modes = elem.attrib.get("modes", "")
                    if "car" in modes.split(","):
                        x0, y0 = nodes[fn]
                        x1, y1 = nodes[tn]
                        car_links.append({
                            "link_id": elem.attrib["id"],
                            "mx": 0.5 * (x0 + x1),
                            "my": 0.5 * (y0 + y1),
                            "x0": x0, "y0": y0, "x1": x1, "y1": y1,
                            "bearing": bearing_deg(x1 - x0, y1 - y0),
                            "length_m": float(elem.attrib["length"]),
                            "capacity": float(elem.attrib["capacity"]),
                            "freespeed": float(elem.attrib["freespeed"]),
                            "permlanes": float(elem.attrib.get("permlanes", "1.0")),
                        })
                elem.clear()

    # Build simple 100m spatial grid for instant matching
    grid: dict[tuple[int, int], list[dict]] = defaultdict(list)
    for lk in car_links:
        gx, gy = int(lk["mx"] // 100.0), int(lk["my"] // 100.0)
        grid[(gx, gy)].append(lk)

    mappings = {}
    for c in reg["corridors"]:
        cid = c["corridor_id"]
        matched_links: dict[str, dict] = {}
        edge_matches = []
        for eg in corridor_edge_geom[cid]:
            gx, gy = int(eg["mx"] // 100.0), int(eg["my"] // 100.0)
            best = None
            best_sc = 1e9
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for lk in grid.get((gx + dx, gy + dy), ()):
                        # Point-to-segment distance from SUMO midpoint to MATSim link segment
                        vx, vy = lk["x1"] - lk["x0"], lk["y1"] - lk["y0"]
                        l2 = vx * vx + vy * vy
                        t = 0.0 if l2 < 1e-6 else max(0.0, min(1.0, ((eg["mx"] - lk["x0"]) * vx + (eg["my"] - lk["y0"]) * vy) / l2))
                        px, py = lk["x0"] + t * vx, lk["y0"] + t * vy
                        dist = math.hypot(eg["mx"] - px, eg["my"] - py)
                        if dist > 35.0:
                            continue
                        bd = ang_diff(eg["bearing"], lk["bearing"])
                        if bd > 40.0:
                            continue
                        sc = dist + 0.35 * bd
                        if sc < best_sc:
                            best_sc = sc
                            best = (lk, dist, bd)
            if best is not None:
                lk, dist, bd = best
                matched_links[lk["link_id"]] = lk
                edge_matches.append({
                    "sumo_edge": eg["edge_id"],
                    "matsim_link": lk["link_id"],
                    "dist_m": round(dist, 2),
                    "bearing_diff_deg": round(bd, 1),
                })

        sumo_len = sum(eg["length_m"] for eg in corridor_edge_geom[cid])
        matsim_len = sum(lk["length_m"] for lk in matched_links.values())
        mappings[cid] = {
            "corridor_id": cid,
            "evidence_role": c["evidence_role"],
            "n_sumo_edges": len(corridor_edge_geom[cid]),
            "n_sumo_edges_matched": len(edge_matches),
            "n_matsim_links": len(matched_links),
            "matsim_link_ids": sorted(matched_links.keys()),
            "sumo_total_length_m": round(sumo_len, 1),
            "matsim_total_length_m": round(matsim_len, 1),
            "length_ratio_matsim_over_sumo": round(matsim_len / max(sumo_len, 1.0), 3),
            "mean_match_dist_m": round(float(np.mean([m["dist_m"] for m in edge_matches])), 2) if edge_matches else None,
            "mean_bearing_diff_deg": round(float(np.mean([m["bearing_diff_deg"] for m in edge_matches])), 1) if edge_matches else None,
            "edge_matches": edge_matches,
        }

    out = STAGE2_OUT / "berlin_sumo_to_matsim_corridor_map.json"
    out.write_text(json.dumps({
        "n_matsim_mitte_car_links": len(car_links),
        "n_corridors": len(mappings),
        "corridors": mappings,
    }, indent=2), encoding="utf-8")
    return {cid: {k: v for k, v in m.items() if k != "edge_matches"} for cid, m in mappings.items()}


def discover_intas_corridors() -> dict:
    """Outcome-independent discovery & stratified split of 100%-scale signalized corridors in InTAS."""
    intas_net_path = REPO / "04_simulation_assets/sumo/intas/scenario/ingolstadt.net.xml"
    ed_tr = STAGE0_OUT / "intas_smoke_0630_0800" / "edgedata_traffic_0700_0800.xml"
    if not intas_net_path.exists() or not ed_tr.exists():
        return {"status": "missing_intas_inputs"}

    net = sumolib.net.readNet(str(intas_net_path), withInternal=False)
    # Parse TLS programs & links
    tls_phases: dict[str, list[tuple[float, str]]] = {}
    tls_type: dict[str, str] = {}
    edge_tls_links: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for _, elem in ET.iterparse(intas_net_path, events=("end",)):
        if elem.tag == "tlLogic":
            tid = elem.attrib["id"]
            if tid not in tls_phases:
                tls_type[tid] = elem.attrib.get("type", "static")
                tls_phases[tid] = [(float(p.attrib.get("duration", 0.0)), p.attrib.get("state", "")) for p in elem.findall("phase")]
            elem.clear()
        elif elem.tag == "connection":
            tl = elem.attrib.get("tl")
            if tl and elem.attrib.get("dir", "") in ("s", "r", "R", "l", "L"):
                lidx = int(elem.attrib.get("linkIndex", -1))
                if lidx >= 0:
                    edge_tls_links[elem.attrib.get("from", "")].append((tl, lidx))
            elem.clear()

    edge_gc, edge_tls_id = {}, {}
    for eid, links in edge_tls_links.items():
        best_gc, best_tl = 0.0, ""
        for tl, lidx in links:
            phs = tls_phases.get(tl, [])
            cyc = sum(d for d, _ in phs)
            if cyc <= 0:
                continue
            gc = sum(d for d, st in phs if lidx < len(st) and st[lidx] in ("G", "g")) / cyc
            if gc > best_gc:
                best_gc, best_tl = gc, tl
        if best_gc > 0:
            edge_gc[eid], edge_tls_id[eid] = best_gc, best_tl

    # Parse baseline edgeData
    ed_stats = {}
    for e in ET.parse(ed_tr).getroot().findall(".//edge"):
        eid = e.attrib["id"]
        flow = 0.5 * (float(e.attrib.get("entered", 0)) + float(e.attrib.get("departed", 0)) + float(e.attrib.get("left", 0)))
        ed_stats[eid] = {
            "flow_hr": flow,
            "speed_mps": float(e.attrib.get("speed", 0)),
            "timeloss_s": float(e.attrib.get("timeLoss", 0)),
            "waiting_s": float(e.attrib.get("waitingTime", 0)),
        }

    valid = {}
    for eid, st in ed_stats.items():
        if st["flow_hr"] < 150.0:
            continue
        try:
            eobj = net.getEdge(eid)
        except KeyError:
            continue
        if eobj.allows("passenger") and 8.0 <= eobj.getSpeed() <= 22.0:
            valid[eid] = eobj

    def e_bear(eobj):
        sh = eobj.getShape()
        return bearing_deg(sh[-1][0] - sh[0][0], sh[-1][1] - sh[0][1])

    candidates = []
    visited = set()
    seeds = sorted([e for e in valid if e in edge_tls_id and ed_stats[e]["flow_hr"] >= 250.0], key=lambda e: -ed_stats[e]["flow_hr"])
    for se in seeds:
        if se in visited:
            continue
        chain = [se]
        cur = valid[se]
        cb = e_bear(cur)
        for _ in range(2):
            incs = [(ed_stats[x.getID()]["flow_hr"], x) for x in cur.getIncoming() if x.getID() in valid and x.getID() not in chain and ang_diff(e_bear(x), cb) <= 35.0]
            if not incs:
                break
            incs.sort(key=lambda t: -t[0])
            chain.insert(0, incs[0][1].getID())
            cur = incs[0][1]
            cb = e_bear(cur)
        cur = valid[chain[-1]]
        cb = e_bear(cur)
        tls_seen = []
        for e in chain:
            if e in edge_tls_id and edge_tls_id[e] not in tls_seen:
                tls_seen.append(edge_tls_id[e])
        while len(tls_seen) < 5 and sum(valid[e].getLength() for e in chain) < 1600.0:
            outs = [(ed_stats[x.getID()]["flow_hr"], x) for x in cur.getOutgoing() if x.getID() in valid and x.getID() not in chain and ang_diff(e_bear(x), cb) <= 40.0 and ed_stats[x.getID()]["flow_hr"] >= 180.0]
            if not outs:
                break
            outs.sort(key=lambda t: -t[0])
            nxt = outs[0][1]
            chain.append(nxt.getID())
            if nxt.getID() in edge_tls_id and edge_tls_id[nxt.getID()] not in tls_seen:
                tls_seen.append(edge_tls_id[nxt.getID()])
            cur = nxt
            cb = e_bear(cur)

        tlen = sum(valid[e].getLength() for e in chain)
        if len(tls_seen) < 2 or tlen < 300.0:
            continue
        sig_e = [e for e in chain if e in edge_tls_id]
        rhos, flows = [], []
        for s_e in sig_e:
            n_l = max(1, sum(1 for l in valid[s_e].getLanes() if l.allows("passenger")))
            cap = 1800.0 * n_l * edge_gc.get(s_e, 0.45)
            q = ed_stats[s_e]["flow_hr"]
            rhos.append(q / max(cap, 100.0))
            flows.append(q)
        pts = [p for e in chain for p in valid[e].getShape()]
        cx, cy = float(np.mean([p[0] for p in pts])), float(np.mean([p[1] for p in pts]))
        candidates.append({
            "edges": chain,
            "sig_edges": sig_e,
            "tls_ids": tls_seen,
            "tls_types": sorted({tls_type.get(t, "static") for t in tls_seen}),
            "n_tls": len(tls_seen),
            "total_length_m": round(tlen, 1),
            "mean_flow_veh_h": round(float(np.mean(flows)), 1),
            "max_rho0": round(float(np.max(rhos)), 3),
            "total_timeloss_veh_s": round(sum(ed_stats[e]["timeloss_s"] for e in chain), 1),
            "centroid_xy": [round(cx, 1), round(cy, 1)],
        })
        visited.update(chain)

    candidates.sort(key=lambda c: (-c["n_tls"], -c["mean_flow_veh_h"]))
    sel, ue, ut = [], set(), set()
    for c in candidates:
        if ue.intersection(c["edges"]) or ut.intersection(c["tls_ids"]):
            continue
        if any(math.hypot(c["centroid_xy"][0] - s["centroid_xy"][0], c["centroid_xy"][1] - s["centroid_xy"][1]) < 400.0 for s in sel):
            continue
        sel.append(c)
        ue.update(c["edges"])
        ut.update(c["tls_ids"])
        if len(sel) >= 12:
            break

    sel.sort(key=lambda c: (-c["max_rho0"], -c["mean_flow_veh_h"]))
    for i, c in enumerate(sel):
        c["corridor_id"] = f"intas_c{i+1:02d}"
        c["evidence_role"] = "development" if (i % 2 == 0) else "held_out_independent"

    out = STAGE2_OUT / "intas_corridor_registry.json"
    out.write_text(json.dumps({
        "n_corridors": len(sel),
        "n_development": sum(1 for c in sel if c["evidence_role"] == "development"),
        "n_held_out": sum(1 for c in sel if c["evidence_role"] == "held_out_independent"),
        "corridors": sel,
    }, indent=2), encoding="utf-8")
    return {
        "status": "ok",
        "n_corridors": len(sel),
        "sample": [
            {k: c[k] for k in ("corridor_id", "evidence_role", "n_tls", "tls_types", "total_length_m", "mean_flow_veh_h", "max_rho0", "total_timeloss_veh_s")}
            for c in sel
        ],
    }


def main() -> None:
    t0 = time.monotonic()
    print("[1/2] Mapping Berlin-Mitte SUMO corridors -> Open Berlin MATSim links (EPSG:25832)...", flush=True)
    bmap = map_berlin_corridors_to_matsim()
    print("[2/2] Discovering InTAS 100%-scale full-city signalized corridors...", flush=True)
    imap = discover_intas_corridors()
    print(f"DONE in {time.monotonic()-t0:.2f}s", flush=True)
    print(json.dumps({"berlin_map": bmap, "intas_corridors": imap}, indent=2), flush=True)


if __name__ == "__main__":
    main()
