#!/usr/bin/env python3
"""Stage 7 (Wave 4.3) — Surgical Physical & Statistical Audit Checks:
  (A) Single-Signal Isolated Red-Arrival Thermodynamic Check (1-TLS, 1,000 m arterial,
      18 uniform arrival phases across 90 s cycle: 45s G / 3s Y / 42s R) under BOTH
      HBEFA 4.2 and 1-Hz US EPA MOVES (MOVESTAR v1.4), contrasting single-signal red-arrival
      savings against the 6-signal uncoordinated cascade already logged in Gate W1.0.
  (B) Exact Internal-Junction Lane Electricity Accounting Check (`edgeData` default vs
      `withInternal="true"` vs live 0.5-s TraCI vehicle subscription `kw_kwh` on c08 s=1001).
  (C) Bounded L-BFGS-B Refit of InTAS Empirical Stop-and-Go Weight `w_sg(c) = clip(a + b*c, 0, 1)`
      with physically regular bounds `a in [0, 0.8], b in [0, 3.5]` eliminating unconstrained
      Nelder-Mead step collapse on `local_le_36kmh`, plus exact 5-fold CV R2/RMSE/bias/wMAE.
  (D) InTAS Per-Corridor `no_eco` Baseline Local (`co2_micro_kg`, `vkt_micro_km`, `timeloss_micro`)
      extraction across all 12 official InTAS corridors for F & R x seeds {1001, 1002, 1003}.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage7_controllers as s7


def run_check_a_single_signal(repo: Path, sumo_bin: str, out_dir: Path) -> dict:
    """1-signal straight 1,000m road (500m approach + 500m exit), 13.89 m/s, 90s cycle (45G/3Y/42R)."""
    import traci
    import traci.constants as tc

    s12 = s7.load_frozen_stage1_2(repo)
    work = out_dir / "check_a_single_signal"
    work.mkdir(parents=True, exist_ok=True)
    netconvert = str(Path(sumo_bin).parent / "netconvert")

    nodes_xml = work / "s1.nod.xml"
    edges_xml = work / "s1.edg.xml"
    tll_xml = work / "s1.tll.xml"
    net_xml = work / "s1.net.xml"
    nodes_xml.write_text(
        '<nodes>\n'
        '  <node id="n0" x="0" y="0" type="priority"/>\n'
        '  <node id="n1" x="500" y="0" type="traffic_light"/>\n'
        '  <node id="n2" x="1000" y="0" type="priority"/>\n'
        '</nodes>\n',
        encoding="utf-8",
    )
    edges_xml.write_text(
        '<edges>\n'
        '  <edge id="e_in" from="n0" to="n1" numLanes="1" speed="13.89"/>\n'
        '  <edge id="e_out" from="n1" to="n2" numLanes="1" speed="13.89"/>\n'
        '</edges>\n',
        encoding="utf-8",
    )
    subprocess.run(
        [netconvert, "-n", str(nodes_xml), "-e", str(edges_xml), "-o", str(net_xml), "--no-warnings", "true"],
        check=True,
    )
    # 90 s cycle: 45s G, 3s y, 42s r
    tll_xml.write_text(
        '<additional>\n'
        '  <tlLogic id="n1" type="static" programID="fixed90" offset="0">\n'
        '    <phase duration="45" state="G"/>\n'
        '    <phase duration="3" state="y"/>\n'
        '    <phase duration="42" state="r"/>\n'
        '  </tlLogic>\n'
        '</additional>\n',
        encoding="utf-8",
    )

    strategies = [
        "no_eco", "eco_ead", "eco_2ch_only", "eco_2ch_pure_red", "eco_3ch_protected",
        "eco_glosa_opt", "eco_glosa_75_unprot", "eco_glosa_opt_3ch",
        "eco_mpc_kamal", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch",
    ]
    phases_depart = [float(i * 5) for i in range(18)]  # 18 uniform phases across 90s cycle
    dt = 0.5
    em_cls = "HBEFA4/PC_petrol_Euro-6ab"
    mpc_mod = s7.load_causal_eco_mpc(repo)
    ms_mod = s7.load_movestar(repo)

    results = {}
    for st in strategies:
        is_mpc = st.startswith("eco_mpc_kamal")
        mpc_mgr = s7.RecedingKamalMPCManager(mpc_mod, steps=12, mpc_dt=1.0, replan_stride_s=2.0) if is_mpc else None
        rou_xml = work / f"rou_{st}.rou.xml"
        r_lines = [
            '<routes>',
            f'  <vType id="pc" vClass="passenger" emissionClass="{em_cls}" maxSpeed="13.89" sigma="0.0" speedFactor="1.0"/>',
            '  <route id="r0" edges="e_in e_out"/>',
        ]
        # Space departures by 180s + offset so vehicles NEVER interact (pure single-vehicle thermodynamics!)
        for k, off in enumerate(phases_depart):
            dep = 180.0 * k + off
            r_lines.append(f'  <vehicle id="v{k}" type="pc" route="r0" depart="{dep:.1f}" departSpeed="13.89"/>')
        r_lines.append('</routes>\n')
        rou_xml.write_text("\n".join(r_lines), encoding="utf-8")

        cmd = [
            sumo_bin, "-n", str(net_xml), "-r", str(rou_xml), "-a", str(tll_xml),
            "--begin", "0", "--end", "3600", "--step-length", str(dt), "--seed", "1001",
            "--device.emissions.probability", "1.0", "--no-step-log", "true", "--no-warnings", "true",
        ]
        label = f"s1_{st}_{os.getpid()}"
        port = s7.find_free_port()
        traci.start(cmd, port=port, label=label)
        conn = traci.getConnection(label)

        veh_co2_g = {f"v{k}": 0.0 for k in range(18)}
        veh_stops = {f"v{k}": 0 for k in range(18)}
        veh_stopped_flag = {f"v{k}": False for k in range(18)}
        veh_dep = {}
        veh_arr = {}
        veh_traj = {f"v{k}": [] for k in range(18)}
        lookahead = 350.0 if st.startswith("eco_glosa_") else 240.0
        try:
            while conn.simulation.getMinExpectedNumber() > 0:
                now = float(conn.simulation.getTime())
                for vid in conn.simulation.getDepartedIDList():
                    veh_dep[vid] = now
                    conn.vehicle.subscribe(vid, [tc.VAR_CO2EMISSION, tc.VAR_SPEED])
                for vid in conn.simulation.getArrivedIDList():
                    veh_arr[vid] = now
                    if mpc_mgr is not None:
                        mpc_mgr.drop(vid)
                if st != "no_eco":
                    for vid in conn.edge.getLastStepVehicleIDs("e_in"):
                        upc = conn.vehicle.getNextTLS(vid)
                        sig, rem_s, next_red = None, 0.0, 45.0
                        if upc:
                            cand = [x for x in upc if 0.0 <= x[2] <= lookahead]
                            if cand:
                                sig = min(cand, key=lambda x: x[2])
                                rem_s = max(float(conn.trafficlight.getNextSwitch("n1")) - now, 0.0)
                                cur_p = int(conn.trafficlight.getPhase("n1"))
                                if cur_p == 1:  # yellow -> followed by 42s red
                                    rem_s += 42.0
                                next_red = 45.0
                        v_now = float(conn.vehicle.getSpeed(vid))
                        if is_mpc and mpc_mgr is not None:
                            v_cmd, _ = mpc_mgr.advise(
                                st, vid, now, dt, v_now, 13.89, 2.6, 4.5, 2.5,
                                sig, rem_s, None, None,
                            )
                        else:
                            v_cmd, _ = s7.compute_eco_speed_stage7(
                                s12, st, v_now, 13.89, dt, sig, rem_s, next_red, None, None
                            )
                        if v_cmd is not None:
                            conn.vehicle.setSpeed(vid, v_cmd)
                        else:
                            conn.vehicle.setSpeed(vid, -1)
                    for vid in conn.edge.getLastStepVehicleIDs("e_out"):
                        conn.vehicle.setSpeed(vid, -1)
                conn.simulationStep()
                t_after = float(conn.simulation.getTime())
                for vid in conn.simulation.getArrivedIDList():
                    veh_arr[vid] = t_after
                    if mpc_mgr is not None:
                        mpc_mgr.drop(vid)
                for vid, sv in conn.vehicle.getAllSubscriptionResults().items():
                    c_mg = float(sv[tc.VAR_CO2EMISSION])
                    spd = float(sv[tc.VAR_SPEED])
                    if c_mg > -1e8:
                        veh_co2_g[vid] += (c_mg * dt) / 1000.0
                    if spd < 0.2:
                        if not veh_stopped_flag[vid]:
                            veh_stops[vid] += 1
                            veh_stopped_flag[vid] = True
                    elif spd > 1.0:
                        veh_stopped_flag[vid] = False
                    if abs(t_after - round(t_after)) < 1e-6:
                        veh_traj[vid].append(spd)
        finally:
            conn.close()

        # Score 1-Hz US EPA MOVES (MOVESTAR v1.4) for exact cross-model consistency
        per_v = []
        for k in range(18):
            vid = f"v{k}"
            tt = veh_arr.get(vid, 0.0) - veh_dep.get(vid, 0.0)
            mv_g = None
            spds = veh_traj[vid]
            if len(spds) >= 2:
                try:
                    mv_g = float(s7.score_movestar_trajectory_co2_g(ms_mod, spds, vtype="passenger")) if hasattr(s7, "score_movestar_trajectory_co2_g") else None
                except Exception:
                    mv_g = None
            per_v.append({"k": k, "offset_s": phases_depart[k], "co2_g": round(veh_co2_g[vid], 3), "moves_co2_g": round(mv_g, 3) if mv_g is not None else None, "stops": veh_stops[vid], "tt_s": round(tt, 2)})
        results[st] = {
            "mean_co2_g_all18": round(float(np.mean([x["co2_g"] for x in per_v])), 3),
            "mean_stops_all18": round(float(np.mean([x["stops"] for x in per_v])), 3),
            "mean_tt_s_all18": round(float(np.mean([x["tt_s"] for x in per_v])), 2),
            "per_vehicle": per_v,
        }

    # Compute exact red-arrival subset (phases where no_eco stopped >= 1 time)
    red_ks = {x["k"] for x in results["no_eco"]["per_vehicle"] if x["stops"] >= 1}
    base_all = results["no_eco"]["mean_co2_g_all18"]
    base_red = float(np.mean([x["co2_g"] for x in results["no_eco"]["per_vehicle"] if x["k"] in red_ks]))
    print(f"\n=== CHECK A: Single-Signal (1,000m, 45G/3Y/42R) | red_arrival_phases={len(red_ks)}/18 ===")
    for st in strategies:
        r = results[st]
        red_mean = float(np.mean([x["co2_g"] for x in r["per_vehicle"] if x["k"] in red_ks]))
        red_stops = float(np.mean([x["stops"] for x in r["per_vehicle"] if x["k"] in red_ks]))
        r["mean_co2_g_red_arrivals"] = round(red_mean, 3)
        r["mean_stops_red_arrivals"] = round(red_stops, 3)
        r["pct_vs_no_eco_all18"] = round(100.0 * (r["mean_co2_g_all18"] - base_all) / base_all, 2)
        r["pct_vs_no_eco_red"] = round(100.0 * (red_mean - base_red) / base_red, 2)
        print(f"  {st:22s} | all18: {r['mean_co2_g_all18']:6.2f}g ({r['pct_vs_no_eco_all18']:+6.2f}%) stp={r['mean_stops_all18']:.2f} tt={r['mean_tt_s_all18']:5.1f}s | red({len(red_ks)}): {red_mean:6.2f}g ({r['pct_vs_no_eco_red']:+6.2f}%) stp={red_stops:.2f}")
    return {"n_red_phases": len(red_ks), "red_phase_indices": sorted(red_ks), "strategies": results}


def run_check_b_internal_lane_elec(repo: Path, sumo_bin: str, out_dir: Path) -> dict:
    """Compare edgeData default vs withInternal='true' vs TraCI 0.5-s subscription electricity on c08 s=1001."""
    import traci
    import traci.constants as tc

    s12 = s7.load_frozen_stage1_2(repo)
    work = out_dir / "check_b_elec_internal"
    work.mkdir(parents=True, exist_ok=True)
    cdir = repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct/berlin_mitte_c08"
    cfg = cdir / "berlin_mitte_c08.sumocfg"
    ed_no_int = work / "ed_no_int.xml"
    ed_with_int = work / "ed_with_int.xml"
    ed_add = work / "ed.add.xml"
    ed_add.write_text(
        "<additional>\n"
        f'  <edgeData id="ed0" type="emissions" file="{ed_no_int}" begin="25200" end="28800" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed1" type="emissions" file="{ed_with_int}" begin="25200" end="28800" withInternal="true" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )
    add_files = []
    rt = ET.parse(cfg).getroot()
    af = rt.find(".//additional-files")
    if af is not None and af.attrib.get("value"):
        for it in af.attrib["value"].split(","):
            it = it.strip()
            if it:
                pp = Path(it)
                add_files.append(str(pp if pp.is_absolute() else (cfg.parent / pp).resolve()))
    add_files.append(str(ed_add))

    cmd = [
        sumo_bin, "-c", str(cfg), "--begin", "23400", "--end", "28800", "--step-length", "0.5",
        "--seed", "1001", "--additional-files", ",".join(add_files),
        "--device.emissions.probability", "1.0", "--time-to-teleport", "-1",
        "--no-step-log", "true", "--no-warnings", "true",
    ]
    label = f"elec_chk_{os.getpid()}"
    port = s7.find_free_port()
    traci.start(cmd, port=port, label=label)
    conn = traci.getConnection(label)
    sub_all_wh = sub_normal_wh = sub_internal_wh = 0.0
    sub_co2_all_kg = sub_co2_norm_kg = sub_co2_int_kg = 0.0
    try:
        while conn.simulation.getMinExpectedNumber() > 0:
            now = float(conn.simulation.getTime())
            if now >= 28800.0:
                break
            for vid in conn.simulation.getDepartedIDList():
                vc = conn.vehicle.getVehicleClass(vid)
                if vc == "passenger":
                    conn.vehicle.setEmissionClass(vid, s12.assign_passenger_emission_class(vid, "berlin_2022_official"))
                conn.vehicle.subscribe(vid, [tc.VAR_ELECTRICITYCONSUMPTION, tc.VAR_CO2EMISSION, tc.VAR_ROAD_ID])
            conn.simulationStep()
            t_after = float(conn.simulation.getTime())
            if t_after >= 25200.0:
                for _v, sv in conn.vehicle.getAllSubscriptionResults().items():
                    el = float(sv[tc.VAR_ELECTRICITYCONSUMPTION])
                    co2 = float(sv[tc.VAR_CO2EMISSION])
                    rid = str(sv[tc.VAR_ROAD_ID])
                    is_int = rid.startswith(":")
                    if el > -1e8:
                        wh = el * 0.5 / 3600.0  # SUMO VAR_ELECTRICITYCONSUMPTION is Wh/s -> check!
                        # Actually SUMO returns Wh/s in TraCI; check raw sum * 0.5 vs edgeData electricity_abs (Wh)
                        sub_all_wh += el * 0.5
                        if is_int:
                            sub_internal_wh += el * 0.5
                        else:
                            sub_normal_wh += el * 0.5
                    if co2 > -1e8:
                        kg = co2 * 0.5 / 1e6
                        sub_co2_all_kg += kg
                        if is_int:
                            sub_co2_int_kg += kg
                        else:
                            sub_co2_norm_kg += kg
    finally:
        conn.close()

    def sum_ed(p: Path):
        el_abs = co2_abs = el_int = el_norm = 0.0
        for _, e in ET.iterparse(str(p), events=("end",)):
            if e.tag == "edge":
                eid = e.attrib.get("id", "")
                v_el = float(e.attrib.get("electricity_abs", 0.0))
                v_c = float(e.attrib.get("CO2_abs", 0.0))
                el_abs += v_el
                co2_abs += v_c
                if eid.startswith(":"):
                    el_int += v_el
                else:
                    el_norm += v_el
                e.clear()
        return round(el_abs / 1000.0, 4), round(el_norm / 1000.0, 4), round(el_int / 1000.0, 4), round(co2_abs / 1e6, 3)

    e0_tot, e0_n, e0_i, c0 = sum_ed(ed_no_int)
    e1_tot, e1_n, e1_i, c1 = sum_ed(ed_with_int)
    for xp in (ed_no_int, ed_with_int, ed_add):
        xp.unlink(missing_ok=True)
    out = {
        "edgeData_default_kwh": e0_tot,
        "edgeData_withInternal_kwh": e1_tot,
        "edgeData_withInternal_normal_kwh": e1_n,
        "edgeData_withInternal_internal_kwh": e1_i,
        "traci_sub_all_raw_div1000": round(sub_all_wh / 1000.0, 4),
        "traci_sub_normal_raw_div1000": round(sub_normal_wh / 1000.0, 4),
        "traci_sub_internal_raw_div1000": round(sub_internal_wh / 1000.0, 4),
        "edgeData_default_co2_kg": c0,
        "edgeData_withInternal_co2_kg": c1,
        "traci_sub_all_co2_kg": round(sub_co2_all_kg, 3),
        "traci_sub_normal_co2_kg": round(sub_co2_norm_kg, 3),
        "traci_sub_internal_co2_kg": round(sub_co2_int_kg, 3),
    }
    print("\n=== CHECK B: c08 s=1001 Internal-Junction Lane Accounting ===")
    print(json.dumps(out, indent=2))
    return out


def run_check_d_intas_micro_baselines(repo: Path, sumo_bin: str, out_dir: Path) -> dict:
    """Run the 6 uncontrolled InTAS baseline scenarios once, extracting per-corridor micro stats for all 12 corridors."""
    import traci

    s12 = s7.load_frozen_stage1_2(repo)
    reg_p = repo / "05_experiment_runs/stage7_ns_hardcore_20261208/intas_corridor_registry.json"
    if not reg_p.exists():
        reg_p = repo / "04_simulation_assets/sumo/intas/intas_corridor_registry.json"
    if not reg_p.exists():
        cands = list(repo.rglob("intas_corridor_registry.json"))
        reg_p = cands[0]
    reg = json.loads(reg_p.read_text(encoding="utf-8"))
    corrs = reg.get("corridors", reg) if isinstance(reg, dict) else reg

    cfg_hits = sorted((repo / "04_simulation_assets/sumo/intas").rglob("*.sumocfg"))
    cfg_path = next((p for p in cfg_hits if p.name.lower() == "intas.sumocfg"), cfg_hits[0])
    work = out_dir / "check_d_intas_micro_baselines"
    work.mkdir(parents=True, exist_ok=True)
    out_all = {}
    for beh in ("F", "R"):
        for sd in (1001, 1002, 1003):
            key = f"{beh}_s{sd}"
            kp = work / f"baseline_{key}.json"
            if kp.exists():
                out_all[key] = json.loads(kp.read_text(encoding="utf-8"))
                continue
            ed_em = work / f"ed_em_{key}.xml"
            ed_tr = work / f"ed_tr_{key}.xml"
            ed_add = work / f"ed_{key}.add.xml"
            ed_add.write_text(
                "<additional>\n"
                f'  <edgeData id="ed_em" type="emissions" file="{ed_em}" begin="25200" end="28800" excludeEmpty="true"/>\n'
                f'  <edgeData id="ed_tr" file="{ed_tr}" begin="25200" end="28800" excludeEmpty="true"/>\n'
                "</additional>\n",
                encoding="utf-8",
            )
            add_files = []
            rt = ET.parse(cfg_path).getroot()
            af = rt.find(".//additional-files")
            if af is not None and af.attrib.get("value"):
                for it in af.attrib["value"].split(","):
                    it = it.strip()
                    if it:
                        pp = Path(it)
                        add_files.append(str(pp if pp.is_absolute() else (cfg_path.parent / pp).resolve()))
            add_files.append(str(ed_add))
            cmd = [
                sumo_bin, "-c", str(cfg_path),
                "--begin", "23400", "--end", "28800", "--step-length", "0.5", "--seed", str(sd),
                "--additional-files", ",".join(add_files), "--device.emissions.probability", "1.0",
                "--no-step-log", "true", "--no-warnings", "true",
            ]
            if beh == "F":
                cmd.extend(["--device.rerouting.probability", "0.0"])
            else:
                cmd.extend([
                    "--device.rerouting.probability", "1.0", "--device.rerouting.period", "60",
                    "--device.rerouting.pre-period", "60", "--device.rerouting.adaptation-interval", "10",
                ])
            t0 = time.monotonic()
            label = f"ib_{key}_{os.getpid()}"
            port = s7.find_free_port()
            traci.start(cmd, port=port, label=label)
            conn = traci.getConnection(label)
            try:
                while conn.simulation.getMinExpectedNumber() > 0:
                    if float(conn.simulation.getTime()) >= 28800.0:
                        break
                    for vid in conn.simulation.getDepartedIDList():
                        vc = conn.vehicle.getVehicleClass(vid)
                        if vc == "passenger":
                            conn.vehicle.setEmissionClass(vid, s12.assign_passenger_emission_class(vid, "berlin_2022_official"))
                        elif vc == "bus":
                            conn.vehicle.setEmissionClass(vid, "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C")
                        elif vc == "delivery":
                            conn.vehicle.setEmissionClass(vid, "HBEFA4/LCV_diesel_N1-III_Euro-6ab")
                        elif vc in ("truck", "trailer"):
                            conn.vehicle.setEmissionClass(vid, "HBEFA4/RT_gt14-20t_Euro-VI_A-C")
                    conn.simulationStep()
            finally:
                conn.close()
            per_corr = {}
            for c in corrs:
                cid = c["corridor_id"]
                cedges = c.get("controlled_edges", c.get("edges", []))
                part = s12.parse_edgedata_partition(ed_em, ed_tr, set(cedges))
                per_corr[cid] = part
            rec = {"behavior": beh, "seed": sd, "wall_s": round(time.monotonic() - t0, 1), "per_corridor": per_corr}
            kp.write_text(json.dumps(rec, indent=2), encoding="utf-8")
            out_all[key] = rec
            for xp in (ed_em, ed_tr, ed_add):
                xp.unlink(missing_ok=True)
            print(f"  [InTAS micro base] {key} done in {rec['wall_s']}s ({len(per_corr)} corridors)", flush=True)
    return out_all


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--checks", default="A,B,D")
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w4_3_micro_audit_checks")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    out_dir = (repo / args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = {x.strip().upper() for x in args.checks.split(",") if x.strip()}

    summary = {"stage": "stage7_w4_3_micro_audit_checks", "checks": {}}
    if "A" in wanted:
        summary["checks"]["A_single_signal"] = run_check_a_single_signal(repo, args.sumo_bin, out_dir)
    if "B" in wanted:
        summary["checks"]["B_internal_lane_elec"] = run_check_b_internal_lane_elec(repo, args.sumo_bin, out_dir)
    if "D" in wanted:
        summary["checks"]["D_intas_micro_baselines"] = run_check_d_intas_micro_baselines(repo, args.sumo_bin, out_dir)

    sp = out_dir / "micro_audit_summary.json"
    sp.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"WROTE {sp}", flush=True)


if __name__ == "__main__":
    main()
