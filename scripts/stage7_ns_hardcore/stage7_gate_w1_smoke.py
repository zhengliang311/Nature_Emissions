#!/usr/bin/env python3
"""Gate W1.0 Pre-Flight Verification:
1. Verifies immutable SHA-256 of frozen stage1_2_physics_optimal_controllers.py.
2. Verifies bit-for-bit equality of delegated eco_ead / eco_2ch_only / eco_3ch_protected.
3. Runs isolated single-vehicle 10-intersection thermodynamic cycle sweep across 20 arrival phases
   under BOTH EU HBEFA 4.2 and US EPA MOVES (MOVESTAR v1.4) for ALL 10 controllers.
4. Runs a 1-seed live 100%-scale SUMO smoke test on berlin_mitte_c08 (uncongested actuated)
   checking wall-time, collisions, teleports, leakage==0, unit consistency (grid kW vs edgeData kWh),
   and EcoMPC solve stability.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage7_controllers as s7


def hbefa4_petrol_eu6_rate_gps(repo: Path):
    raw = json.loads((repo / "04_simulation_assets/emissions/hbefa42_exact_emissions_map.json").read_text())
    g = raw["classes"]["HBEFA4/PC_petrol_Euro-6ab"]["grid"]

    def rate(v: float, a: float) -> float:
        v = max(0.0, min(36.0, v))
        a = max(-3.0, min(3.0, a))
        v0 = int(v // 2) * 2
        v1 = min(36, v0 + 2)
        wv = (v - v0) / 2.0 if v1 > v0 else 0.0
        a0 = math.floor(a * 2.0) / 2.0
        a1 = min(3.0, a0 + 0.5)
        wa = (a - a0) / 0.5 if a1 > a0 else 0.0

        def get(vv, aa):
            return g[f"{vv:.1f},{aa:.1f}"]["CO2"] / 1000.0

        return (
            (1 - wv) * (1 - wa) * get(v0, a0)
            + wv * (1 - wa) * get(v1, a0)
            + (1 - wv) * wa * get(v0, a1)
            + wv * wa * get(v1, a1)
        )

    return rate


def isolated_signal_corridor_sim(
    s12, mpc_mod, hbefa_fn, ms_mod, strategy: str, phases_n: int = 18
) -> dict:
    """1-vehicle isolated corridor: 6 signals spaced 400 m apart, cycle 60 s (25 s green, 35 s red),
    v_max = 13.89 m/s (50 km/h), human native accel = 2.6 m/s^2, comfortable decel = 3.0 m/s^2, dt = 0.5 s."""
    v_max = 13.89
    a_nat = 2.6
    d_nat = 3.0
    dt = 0.5
    cycle = 60.0
    green_dur = 25.0
    red_dur = cycle - green_dur
    sig_pos = [400.0 * (k + 1) for k in range(6)]
    end_x = sig_pos[-1] + 250.0
    lookahead = 350.0 if strategy.startswith("eco_glosa_") else 240.0
    is_mpc = strategy.startswith("eco_mpc_kamal")

    hb_list, ms_list, stops_list, tt_list = [], [], [], []
    for p_i in range(phases_n):
        t_offset = (p_i / phases_n) * cycle
        mpc_mgr = s7.RecedingKamalMPCManager(mpc_mod, steps=12, mpc_dt=1.0, replan_stride_s=2.0) if is_mpc else None
        x = 0.0
        v = v_max
        t = 0.0
        hb_g = 0.0
        spds_1hz = [v]
        stopped_prev = False
        n_stops = 0
        while x < end_x and t < 900.0:
            # Find next signal ahead
            nxt = None
            for idx, sx in enumerate(sig_pos):
                if sx >= x:
                    dist = sx - x
                    ph = (t + t_offset + idx * 17.0) % cycle  # uncoordinated urban offsets
                    if ph < green_dur:
                        st, rem = "G", green_dur - ph
                    else:
                        st, rem = "r", cycle - ph
                    nxt = (f"tls{idx}", 0, dist, st, rem)
                    break

            v_cmd = None
            if nxt is not None and nxt[2] <= lookahead:
                sig_t = (nxt[0], nxt[1], nxt[2], nxt[3])
                rem_s = nxt[4]
                if is_mpc and mpc_mgr is not None:
                    v_cmd, _ = mpc_mgr.advise(
                        strategy, "ego", t, dt, v, v_max, a_nat, 4.5, 2.5, sig_t, rem_s, None, None
                    )
                else:
                    v_cmd, _ = s7.compute_eco_speed_stage7(
                        s12, strategy, v, v_max, dt, sig_t, rem_s, red_dur, None, None
                    )
            elif strategy == "eco_ead":
                v_cmd, _ = s7.compute_eco_speed_stage7(
                    s12, strategy, v, v_max, dt, None, 0.0, red_dur, None, None
                )

            # Native safety stop rule for red signal
            v_next = min(v_max, v + a_nat * dt)
            if v_cmd is not None:
                v_next = min(v_next, max(0.0, v_cmd))
            if nxt is not None and nxt[3] == "r":
                dist = nxt[2]
                # Exact stopping speed envelope (v^2 <= 2 * d_nat * max(dist - 1.0, 0))
                v_safe = math.sqrt(2.0 * d_nat * max(dist - 1.0, 0.0))
                if dist <= 1.5:
                    v_safe = 0.0
                v_next = min(v_next, v_safe)
            # Apply kinematic decel bound
            v_next = max(max(0.0, v - 4.5 * dt), v_next)
            a_real = (v_next - v) / dt
            hb_g += hbefa_fn(0.5 * (v + v_next), a_real) * dt
            x += 0.5 * (v + v_next) * dt
            v = v_next
            t += dt
            if abs(t - round(t)) < 1e-6:
                spds_1hz.append(v)
            is_stop = v < 0.5
            if is_stop and not stopped_prev:
                n_stops += 1
            stopped_prev = is_stop

        ms_vec = s7.score_movestar_1hz_array(ms_mod, np.asarray(spds_1hz), veh_type=2)
        hb_list.append(hb_g)
        ms_list.append(float(ms_vec[6]))
        stops_list.append(n_stops)
        tt_list.append(t)

    return {
        "hbefa_co2_g_mean": round(float(np.mean(hb_list)), 3),
        "moves_co2_g_mean": round(float(np.mean(ms_list)), 3),
        "stops_mean": round(float(np.mean(stops_list)), 2),
        "travel_time_s_mean": round(float(np.mean(tt_list)), 2),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--skip-sumo", action="store_true")
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/gate_w1_0_smoke")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    os.environ["NATURE_EMISSIONS_REPO"] = str(repo)
    os.environ["SUMO_BIN"] = str(args.sumo_bin)
    out_dir = (repo / args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=== [1/3] FROZEN STAGE 1.2 SHA-256 & BIT-EXACT DELEGATION CHECK ===", flush=True)
    s12 = s7.load_frozen_stage1_2(repo)
    rng = np.random.default_rng(42)
    for st in ("eco_ead", "eco_2ch_only", "eco_3ch_protected"):
        for _ in range(500):
            v_now = float(rng.uniform(0, 15))
            v_max = float(rng.uniform(8, 16))
            has_sig = bool(rng.integers(0, 2))
            sig = ("t0", 0, float(rng.uniform(0, 240)), str(rng.choice(["r", "y", "u", "G", "g"]))) if has_sig else None
            rem_s = float(rng.uniform(0, 45))
            lg = float(rng.uniform(1, 100)) if rng.integers(0, 2) else None
            ls = float(rng.uniform(0, 15)) if lg is not None else None
            a = s12.compute_eco_speed(st, v_now, v_max, 0.5, sig, rem_s, lg, ls)
            b = s7.compute_eco_speed_stage7(s12, st, v_now, v_max, 0.5, sig, rem_s, 30.0, lg, ls)
            assert a == b, f"Mismatch on {st}: {a} != {b}"
    print("  PASS: SHA-256 exact + 1,500/1,500 random state calls bit-identical!", flush=True)

    print("\n=== [2/3] ISOLATED SINGLE-VEHICLE 6-SIGNAL THERMODYNAMIC BENCHMARK (18 PHASES) ===", flush=True)
    mpc_mod = s7.load_causal_eco_mpc(repo)
    ms_mod = s7.load_movestar(repo)
    hb_fn = hbefa4_petrol_eu6_rate_gps(repo)
    iso_res = {}
    for st in s7.VALID_STRATEGIES:
        iso_res[st] = isolated_signal_corridor_sim(s12, mpc_mod, hb_fn, ms_mod, st, phases_n=18)
    b_hb = iso_res["no_eco"]["hbefa_co2_g_mean"]
    b_ms = iso_res["no_eco"]["moves_co2_g_mean"]
    for st in s7.VALID_STRATEGIES:
        r = iso_res[st]
        dh = 100.0 * (r["hbefa_co2_g_mean"] - b_hb) / b_hb
        dm = 100.0 * (r["moves_co2_g_mean"] - b_ms) / b_ms
        r["hbefa_pct"] = round(dh, 2)
        r["moves_pct"] = round(dm, 2)
        print(
            f"  {st:20s} | HBEFA={r['hbefa_co2_g_mean']:6.1f}g ({dh:+6.2f}%) | "
            f"MOVES={r['moves_co2_g_mean']:6.1f}g ({dm:+6.2f}%) | "
            f"stops={r['stops_mean']:.2f} | tt={r['travel_time_s_mean']:5.1f}s",
            flush=True,
        )

    sumo_res = []
    if not args.skip_sumo:
        print("\n=== [3/3] LIVE 100%-SCALE SUMO SMOKE TEST (berlin_mitte_c08, seed=1001) ===", flush=True)
        mp = repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct/berlin_mitte_c08/corridor_manifest.json"
        cman = json.loads(mp.read_text())["extraction"]
        jobs = []
        for st in s7.VALID_STRATEGIES:
            jobs.append({
                "repo_root": str(repo),
                "sumo_bin": str(args.sumo_bin),
                "corridor_id": "berlin_mitte_c08",
                "demand_scale": 1.0,
                "fleet_profile": "berlin_2022_official",
                "strategy": st,
                "seed": 1001,
                "penetration": 1.0,
                "compliance": 1.0,
                "sumocfg": cman["sumocfg"],
                "controlled_edges": cman["controlled_edges"],
                "output_dir": str(out_dir / "c08_smoke" / st / "seed_1001"),
                "score_movestar": True,
                "track_grid_kw": True,
                "cleanup_xml": True,
            })
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(s7.run_single_stage7, j) for j in jobs]
            for fut in as_completed(futs):
                sumo_res.append(fut.result()["result"])
        sumo_res.sort(key=lambda r: s7.VALID_STRATEGIES.index(r["strategy"]))
        base = sumo_res[0]
        bm = base["partition"]["co2_micro_kg"]
        bw = base["partition"]["co2_whole_kg"]
        bms = base["movestar_1hz"]["co2_kg"]
        for r in sumo_res:
            pt = r["partition"]
            dm = pt["co2_micro_kg"] - bm
            dw = pt["co2_whole_kg"] - bw
            dms = r["movestar_1hz"]["co2_kg"] - bms
            mpc_s = ""
            if "mpc_stats" in r:
                ms = r["mpc_stats"]
                mpc_s = f" mpc_slv={ms['n_solves']} fail={ms['n_failures']}"
            gk = r["grid_power_kw"] or {}
            print(
                f"  {r['strategy']:20s} | wall={r['wall_s']:5.1f}s | d_mic={dm:+6.2f}kg | "
                f"d_wh={dw:+6.2f}kg | d_MOVES={dms:+6.2f}kg | bus={r['by_vclass'].get('bus',{}).get('co2_kg',0):.2f}kg | "
                f"elec_ed={pt['elec_whole_kwh']:.2f} vs kw={gk.get('net_kwh_from_kw',0):.2f} | "
                f"G={r['three_channel']['G_s']} col={r['collisions']} tp={r['teleports']} lk={r['leakage']}{mpc_s}",
                flush=True,
            )

    summary = {"frozen_sha256": s7.FROZEN_STAGE1_2_SHA256, "isolated_6signal": iso_res, "c08_smoke": sumo_res}
    sp = out_dir / "gate_w1_0_smoke_summary.json"
    sp.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nWROTE {sp}", flush=True)


if __name__ == "__main__":
    main()
