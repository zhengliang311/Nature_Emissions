#!/usr/bin/env python3
"""Stage V7-3 (Step A): Strictly Ex-Ante (Baseline-Only, Zero Treatment Leakage!)
First-Principles Physical & Topological Feature Extractor across ALL 32 Berlin Corridors.

Computes for every corridor directly from its .net.xml + baseline (no_eco) XML/JSON:
  1. Capacity margin: max_rho0, mean_rho0, base_halt_max, base_wait_ins
  2. Actuated gap-out susceptibility (Gamma_act):
     - exact actuated TLS count/share, max-gap parameter, minDur/maxDur green slack
     - baseline flow-to-green-capacity headway ratio relative to max-gap
  3. Upstream queue storage & spillback percolation (Phi_spill):
     - controlled approach length L_ctrl, shortest upstream feeder length L_up_min,
       lane-weighted upstream storage L_up_mean, signalized upstream junction proximity,
       single-cycle red queue length / available storage ratio
     - local Street Network Entropy (SNE, 36 bearing bins — directly comparable to Wang et al. 2026)
     - intersection density (nodes/km) and upstream cross-street signalized degree
  4. Downstream bottleneck & metering asymmetry (Psi_topo):
     - baseline occupancy & speed ratio on downstream receiving links (within 1-2 hops)
       minus controlled links -> isolates Regime II (upstream metering of downstream jam!)
       vs Regime III (upstream spillback cascade!).
"""
from __future__ import annotations

import json
import math
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np


def _edge_bearing_deg(shape_str: str) -> float | None:
    pts = []
    for tok in shape_str.strip().split():
        if "," in tok:
            xs, ys = tok.split(",", 1)
            pts.append((float(xs), float(ys)))
    if len(pts) < 2:
        return None
    dx = pts[-1][0] - pts[0][0]
    dy = pts[-1][1] - pts[0][1]
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return None
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0


def _street_network_entropy(bearings: list[float]) -> float:
    """Normalized Shannon entropy of road-segment bearings (36 bins of 10 deg, Wang et al. 2026)."""
    if len(bearings) < 4:
        return 0.0
    # 72 bins of 5 deg, shifted by 1 bin, merged pairwise to 36 bins of 10 deg
    h72 = np.zeros(72, dtype=float)
    for b in bearings:
        idx = int((b % 360.0) // 5.0) % 72
        h72[idx] += 1.0
    h72 = np.roll(h72, 1)
    h36 = h72.reshape(36, 2).sum(axis=1)
    tot = h36.sum()
    if tot <= 0:
        return 0.0
    p = h36[h36 > 0] / tot
    return float(-np.sum(p * np.log(p)) / math.log(36.0))


def extract_corridor_physics(
    cid: str,
    net_xml: Path,
    controlled_edges: list[str],
    base_edge_xml: Path | None = None,
) -> dict[str, Any]:
    ctrl_set = set(controlled_edges)
    root = ET.parse(net_xml).getroot()

    # 1. Parse normal road edges (length, lanes, speed, from/to nodes, bearing)
    edges: dict[str, dict[str, Any]] = {}
    out_edges: dict[str, list[str]] = defaultdict(list)
    in_edges: dict[str, list[str]] = defaultdict(list)
    all_bearings: list[float] = []
    for e in root.findall("edge"):
        eid = e.attrib["id"]
        if eid.startswith(":") or e.attrib.get("function") == "internal":
            continue
        lanes = e.findall("lane")
        if not lanes:
            continue
        # Skip non-motorized edges
        if all("passenger" in ln.attrib.get("disallow", "") for ln in lanes):
            continue
        elen = float(lanes[0].attrib.get("length", 0.0))
        espd = float(lanes[0].attrib.get("speed", 13.89))
        nl = len(lanes)
        fnode = e.attrib.get("from", "")
        tnode = e.attrib.get("to", "")
        b = _edge_bearing_deg(e.attrib.get("shape", lanes[0].attrib.get("shape", "")))
        if b is not None:
            all_bearings.append(b)
        edges[eid] = {"len": elen, "lanes": nl, "speed": espd, "from": fnode, "to": tnode, "bearing": b}
        out_edges[fnode].append(eid)
        in_edges[tnode].append(eid)

    # 2. Parse junctions & traffic lights
    sig_nodes = {j.attrib["id"] for j in root.findall("junction") if "traffic_light" in j.attrib.get("type", "")}
    tls_info: dict[str, dict[str, Any]] = {}
    for tl in root.findall("tlLogic"):
        tid = tl.attrib["id"]
        ttype = tl.attrib.get("type", "static")
        mg = 3.0
        for p in tl.findall("param"):
            if p.attrib.get("key") == "max-gap":
                try:
                    mg = float(p.attrib["value"])
                except Exception:
                    pass
        phases = tl.findall("phase")
        nom_cycle = sum(float(ph.attrib.get("duration", 0.0)) for ph in phases)
        green_durs, min_durs, max_durs = [], [], []
        for ph in phases:
            st = ph.attrib.get("state", "")
            d = float(ph.attrib.get("duration", 0.0))
            if ("G" in st or "g" in st) and ("y" not in st.lower()):
                green_durs.append(d)
                min_durs.append(float(ph.attrib.get("minDur", d)))
                max_durs.append(float(ph.attrib.get("maxDur", d)))
        tls_info[tid] = {
            "type": ttype,
            "max_gap": mg,
            "nom_cycle": nom_cycle,
            "mean_g": float(np.mean(green_durs)) if green_durs else 25.0,
            "mean_min_g": float(np.mean(min_durs)) if min_durs else 25.0,
            "mean_max_g": float(np.mean(max_durs)) if max_durs else 25.0,
        }

    # Map controlled edges -> TLS IDs via connections
    ctrl_tls: set[str] = set()
    up_adj: dict[str, set[str]] = defaultdict(set)
    down_adj: dict[str, set[str]] = defaultdict(set)
    for c in root.findall("connection"):
        fe = c.attrib.get("from", "")
        te = c.attrib.get("to", "")
        if fe in edges and te in edges:
            down_adj[fe].add(te)
            up_adj[te].add(fe)
            if fe in ctrl_set and "tl" in c.attrib:
                ctrl_tls.add(c.attrib["tl"])

    # 3. Upstream feeder topology & downstream receiving topology (1-hop & 2-hop outside ctrl_set!)
    up1 = {u for e in ctrl_set for u in up_adj.get(e, ()) if u not in ctrl_set}
    up2 = {u2 for u in up1 for u2 in up_adj.get(u, ()) if u2 not in ctrl_set and u2 not in up1}
    down1 = {d for e in ctrl_set for d in down_adj.get(e, ()) if d not in ctrl_set}
    down2 = {d2 for d in down1 for d2 in down_adj.get(d, ()) if d2 not in ctrl_set and d2 not in down1}

    ctrl_lens = [edges[e]["len"] for e in ctrl_set if e in edges]
    ctrl_lanes = [edges[e]["lanes"] for e in ctrl_set if e in edges]
    up1_lens = [edges[e]["len"] for e in up1 if e in edges]
    down1_lens = [edges[e]["len"] for e in down1 if e in edges]

    # Upstream cross-street exposure: how many OTHER (non-ctrl) edges enter the upstream boundary nodes?
    up_boundary_nodes = {edges[e]["from"] for e in ctrl_set if e in edges}
    up_sig_nodes = sum(1 for n in up_boundary_nodes if n in sig_nodes)
    up_cross_in_deg = sum(len([x for x in in_edges.get(n, ()) if x not in ctrl_set]) for n in up_boundary_nodes)
    down_boundary_nodes = {edges[e]["to"] for e in ctrl_set if e in edges}
    down_sig_nodes = sum(1 for n in down_boundary_nodes if n in sig_nodes)

    # Actuated TLS physics across controlled signals
    act_cnt = sum(1 for tid in ctrl_tls if tls_info.get(tid, {}).get("type") == "actuated")
    mg_vals = [tls_info[tid]["max_gap"] for tid in ctrl_tls if tid in tls_info]
    cyc_vals = [tls_info[tid]["nom_cycle"] for tid in ctrl_tls if tid in tls_info and tls_info[tid]["nom_cycle"] > 0]
    g_slacks = [
        (tls_info[tid]["mean_max_g"] - tls_info[tid]["mean_min_g"]) / max(tls_info[tid]["mean_g"], 1.0)
        for tid in ctrl_tls if tid in tls_info
    ]

    # 4. Baseline (no_eco) traffic state on ctrl vs upstream vs downstream links (strictly EX-ANTE!)
    bm: dict[str, Any] = {}
    if base_edge_xml is not None and base_edge_xml.exists():
        eroot = ET.parse(base_edge_xml).getroot()
        em: dict[str, dict[str, float]] = {}
        for e in eroot.findall(".//edge"):
            eid = e.attrib["id"]
            if eid not in edges:
                continue
            ent = float(e.attrib.get("entered", 0.0)) + float(e.attrib.get("departed", 0.0))
            lft = float(e.attrib.get("left", 0.0))
            q_hr = 0.5 * (ent + lft)
            spd = float(e.attrib.get("speed", 0.0))
            occ = float(e.attrib.get("occupancy", 0.0))
            tl = float(e.attrib.get("timeLoss", 0.0))
            wt = float(e.attrib.get("waitingTime", 0.0))
            sr = spd / max(edges[eid]["speed"], 1.0) if spd > 0 else 0.0
            em[eid] = {"q_hr": q_hr, "spd": spd, "occ": occ, "tl": tl, "wt": wt, "sr": sr}

        def _grp(eset: set[str]) -> dict[str, float]:
            vals = [em[x] for x in eset if x in em and em[x]["q_hr"] >= 10.0]
            if not vals:
                return {"n": 0, "mean_occ": 0.0, "max_occ": 0.0, "mean_sr": 1.0, "min_sr": 1.0, "tot_wt": 0.0, "mean_q_lane": 0.0}
            qls = [em[x]["q_hr"] / max(edges[x]["lanes"], 1) for x in eset if x in em and em[x]["q_hr"] >= 10.0]
            return {
                "n": len(vals),
                "mean_occ": round(float(np.mean([v["occ"] for v in vals])), 3),
                "max_occ": round(float(np.max([v["occ"] for v in vals])), 3),
                "mean_sr": round(float(np.mean([v["sr"] for v in vals])), 4),
                "min_sr": round(float(np.min([v["sr"] for v in vals])), 4),
                "tot_wt": round(float(np.sum([v["wt"] for v in vals])), 1),
                "mean_q_lane": round(float(np.mean(qls)), 1),
            }

        g_ctrl = _grp(ctrl_set)
        g_up = _grp(up1 | up2)
        g_dn = _grp(down1 | down2)
        g_all = _grp(set(edges.keys()) - ctrl_set)

        # First-principles dimensionless numbers (purely ex-ante!)
        nom_c = float(np.mean(cyc_vals)) if cyc_vals else 90.0
        nom_r = 0.55 * nom_c
        # Single-cycle queue storage length (m) on peak controlled lane / shortest upstream + ctrl storage
        q_lane_s = g_ctrl["mean_q_lane"] / 3600.0
        q_cyc_m = q_lane_s * nom_r * 7.2
        avail_storage_m = max(25.0, float(np.median(ctrl_lens)) if ctrl_lens else 80.0) + (float(np.min(up1_lens)) if up1_lens else 50.0)
        phi_spill = q_cyc_m / avail_storage_m

        # Downstream bottleneck / metering asymmetry Psi_topo:
        # Positive when downstream receiving network is MORE congested than controlled corridor (metering relief!)
        psi_occ = (g_dn["mean_occ"] - g_ctrl["mean_occ"]) / 100.0
        psi_sr = g_ctrl["mean_sr"] - g_dn["mean_sr"]  # positive when downstream speed ratio is LOWER (more jammed!)

        # Actuated gap-out susceptibility Gamma_act:
        act_share = act_cnt / max(len(ctrl_tls), 1)
        mg_mean = float(np.mean(mg_vals)) if mg_vals else 3.0
        slack_mean = float(np.mean(g_slacks)) if g_slacks else 0.0
        arr_hw_s = 3600.0 / max(g_ctrl["mean_q_lane"], 60.0)
        # Peaks when arrivals are frequent enough to build queues yet headway sits near max-gap (1.5-5s)
        gamma_act = act_share * slack_mean * math.exp(-0.5 * ((arr_hw_s - mg_mean) / max(mg_mean, 1.0)) ** 2)

        bm = {
            "ctrl": g_ctrl,
            "up12": g_up,
            "down12": g_dn,
            "buffer_all": g_all,
            "phi_spill_cycle_storage_ratio": round(phi_spill, 4),
            "psi_topo_occ_diff": round(psi_occ, 4),
            "psi_topo_speed_ratio_diff": round(psi_sr, 4),
            "gamma_act_gapout_suscept": round(gamma_act, 4),
        }

    return {
        "corridor_id": cid,
        "n_edges_net": len(edges),
        "n_ctrl_edges": len(ctrl_set),
        "ctrl_total_len_m": round(sum(ctrl_lens), 1),
        "ctrl_min_edge_len_m": round(min(ctrl_lens), 1) if ctrl_lens else 0.0,
        "ctrl_median_edge_len_m": round(float(np.median(ctrl_lens)), 1) if ctrl_lens else 0.0,
        "ctrl_mean_lanes": round(float(np.mean(ctrl_lanes)), 2) if ctrl_lanes else 1.0,
        "up1_min_len_m": round(min(up1_lens), 1) if up1_lens else 0.0,
        "up1_median_len_m": round(float(np.median(up1_lens)), 1) if up1_lens else 0.0,
        "down1_median_len_m": round(float(np.median(down1_lens)), 1) if down1_lens else 0.0,
        "n_ctrl_tls": len(ctrl_tls),
        "act_tls_share": round(act_cnt / max(len(ctrl_tls), 1), 3),
        "mean_max_gap_s": round(float(np.mean(mg_vals)), 2) if mg_vals else 3.0,
        "mean_nom_cycle_s": round(float(np.mean(cyc_vals)), 1) if cyc_vals else 90.0,
        "mean_green_slack": round(float(np.mean(g_slacks)), 3) if g_slacks else 0.0,
        "up_sig_nodes": up_sig_nodes,
        "up_cross_in_deg": up_cross_in_deg,
        "down_sig_nodes": down_sig_nodes,
        "street_network_entropy_sne": round(_street_network_entropy(all_bearings), 4),
        "baseline_traffic_physics": bm,
    }


def _run_fast_baseline_edgedata(
    sumo_bin: str, sumocfg: Path, out_xml: Path, teleport_s: str = "-1", step_s: str = "0.5"
) -> Path | None:
    """Fast pure-SUMO (non-TraCI) baseline edgeData extraction for exact ex-ante physics."""
    import subprocess
    import tempfile

    if out_xml.exists() and out_xml.stat().st_size > 200:
        return out_xml
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v7_base_ed_") as td:
        add_xml = Path(td) / "ed.xml"
        add_xml.write_text(
            f'<additional>\n  <edgeData id="tr" begin="25200" end="28800" file="{out_xml}" excludeEmpty="true"/>\n</additional>\n',
            encoding="utf-8",
        )
        cmd = [
            sumo_bin, "-c", str(sumocfg),
            "--additional-files", str(add_xml),
            "--begin", "23400", "--end", "28800",
            "--step-length", step_s, "--seed", "1001",
            "--time-to-teleport", teleport_s,
            "--no-step-log", "true", "--no-warnings", "true",
        ]
        # Preserve original non-polygon additional-files from sumocfg if present
        try:
            croot = ET.parse(sumocfg).getroot()
            orig_add = croot.find(".//additional-files")
            if orig_add is not None and orig_add.attrib.get("value"):
                orig_p = [
                    str((sumocfg.parent / p.strip()).resolve())
                    for p in orig_add.attrib["value"].split(",")
                    if p.strip() and not p.strip().endswith(".poly.xml")
                ]
                orig_p.append(str(add_xml))
                idx = cmd.index("--additional-files")
                cmd[idx + 1] = ",".join(orig_p)
        except Exception:
            pass
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if p.returncode == 0 and out_xml.exists():
            return out_xml
    return None


def _process_one_corridor(args_tuple: tuple[str, str, str, str, str]) -> tuple[str, dict[str, Any]]:
    cid, net_s, cfg_s, mani_s, ed_cache_s = args_tuple
    mj = json.loads(Path(mani_s).read_text(encoding="utf-8"))
    sub_m = mj.get("corridor", mj.get("extraction", mj))
    c_edges = sub_m.get("controlled_edges", sub_m.get("edges", mj.get("controlled_edges", mj.get("edges", []))))
    sumo_bin = "/home/zhengliang01/scheduleurm_work/Nature_Emissions_runtime_20261015/python/bin/sumo"
    base_ed = _run_fast_baseline_edgedata(sumo_bin, Path(cfg_s), Path(ed_cache_s))
    feat = extract_corridor_physics(cid, Path(net_s), c_edges, base_ed)
    # Attach manifest baseline scalars (strictly baseline/ex-ante!)
    for k in ("mean_rho0", "max_rho0", "mean_gc", "mean_flow_veh_h", "max_flow_veh_h", "speed_ratio", "n_tls", "tls_types"):
        if k in sub_m:
            feat[f"manifest_{k}"] = sub_m[k]
        elif k in mj:
            feat[f"manifest_{k}"] = mj[k]
    return cid, feat


def main() -> None:
    """Run on HPC against all 32 Berlin corridor .net.xml + fast pure-SUMO baseline edgeData."""
    from concurrent.futures import ProcessPoolExecutor, as_completed

    base = Path("/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7")
    assets = base / "04_simulation_assets/sumo"
    ed_cache_dir = base / "05_experiment_runs/stage10_v7_rebirth/v7_3_baseline_edgedata_cache"
    ed_cache_dir.mkdir(parents=True, exist_ok=True)

    tasks = []
    for sub in ("berlin_mitte_corridors_100pct", "berlin_sat_corridors_100pct", "berlin_midband_corridors_100pct"):
        adir = assets / sub
        if not adir.exists():
            continue
        for cdir in sorted(adir.iterdir()):
            if not cdir.is_dir():
                continue
            cid = cdir.name
            net_xml = cdir / f"{cid}.net.xml"
            sumocfg = cdir / f"{cid}.sumocfg"
            mani_j = cdir / "corridor_manifest.json"
            if not (net_xml.exists() and sumocfg.exists() and mani_j.exists()):
                continue
            tasks.append((cid, str(net_xml), str(sumocfg), str(mani_j), str(ed_cache_dir / f"{cid}_base_tr.xml")))

    print(f"Found {len(tasks)} Berlin corridors; extracting topology + baseline traffic physics...", flush=True)
    out_rows: dict[str, Any] = {}
    with ProcessPoolExecutor(max_workers=16) as ex:
        futs = {ex.submit(_process_one_corridor, t): t[0] for t in tasks}
        for fut in as_completed(futs):
            cid, feat = fut.result()
            out_rows[cid] = feat
            bm = feat.get("baseline_traffic_physics", {})
            print(
                f"EXTRACTED {cid:16s} rho={feat.get('manifest_max_rho0', 0):.3f} "
                f"phi={bm.get('phi_spill_cycle_storage_ratio', 0):.3f} "
                f"psi_occ={bm.get('psi_topo_occ_diff', 0):+.3f} "
                f"psi_sr={bm.get('psi_topo_speed_ratio_diff', 0):+.3f} "
                f"gamma={bm.get('gamma_act_gapout_suscept', 0):.3f} "
                f"sne={feat['street_network_entropy_sne']:.3f}",
                flush=True,
            )

    out_p = base / "05_experiment_runs/stage10_v7_rebirth/V7_3_BERLIN32_EXANTE_PHYSICS.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(dict(sorted(out_rows.items())), indent=2), encoding="utf-8")
    print(f"WROTE {out_p} ({len(out_rows)} corridors)", flush=True)


if __name__ == "__main__":
    main()
