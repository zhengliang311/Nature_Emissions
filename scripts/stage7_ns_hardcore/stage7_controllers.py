#!/usr/bin/env python3
"""Stage 7 — Nature Sustainability Hardcore Controller & Telemetry Engine.

Design invariants:
1. NEVER modifies frozen `stage1_2_physics_optimal_controllers.py` (verifies exact SHA-256).
2. Delegates `eco_ead`, `eco_2ch_only`, and `eco_3ch_protected` bit-for-bit to frozen Stage 1.2.
3. Adds surgical pure ablation `eco_2ch_pure_red` (100% native green everywhere, red glide >= 7.5 m/s,
   no 4.5 s pre-green release and no 2.6 s leader-gap guard) to resolve audit item B2.
4. Adds genuine literature-grade non-straw-man controllers:
   - `eco_glosa_opt`        : Literature SPaT GlidePath/GLOSA (350 m lookahead, NO departure accel cap,
                              v_glide_min = 4.5 m/s, green-tail early coast to next green).
   - `eco_glosa_75_unprot`  : Same SPaT GLOSA with dual-model thermodynamic floor v_glide_min = 7.5 m/s.
   - `eco_glosa_opt_3ch`    : Same 350 m SPaT GLOSA with 7.5 m/s floor + full green release + Ch. 3 guard.
   - `eco_mpc_kamal`        : Exact Kamal et al. (2013) Eq. (8) causal Eco-MPC reusing repository
                              `causal_eco_mpc.py` (steps=12, dt=1.0 s, receding replan stride 2.0 s).
   - `eco_mpc_kamal_green`  : Kamal (2013) Eco-MPC + repository `green_service_protected.py` rule
                              (native on green and no local signal; MPC on red/yellow).
   - `eco_mpc_kamal_3ch`    : Kamal (2013) Eco-MPC + green release + Ch. 3 actuated cohesion guards.
5. Explicitly separates equipment/activation (`penetration`) from execution (`compliance`,
   `react_lag_s`, `speed_noise_sd`).
6. Uses TraCI variable subscriptions for fast, exact 07:00-08:00 per-vehicle-class CO2/NOx/timeLoss,
   instantaneous BEV traction grid power (kW), and optional in-process 1-Hz EPA MOVES (`MOVESTAR v1.4`).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import socket
import sys
import time
import warnings
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

FROZEN_STAGE1_2_SHA256 = "86509c486368dcc805b92964ee0f497b3fa8bae9c9c66a551ea6aa76737049d3"

VALID_STRATEGIES = (
    "no_eco",
    "eco_ead",
    "eco_2ch_only",
    "eco_2ch_pure_red",
    "eco_3ch_protected",
    "eco_glosa_opt",
    "eco_glosa_75_unprot",
    "eco_glosa_opt_3ch",
    "eco_mpc_kamal",
    "eco_mpc_kamal_green",
    "eco_mpc_kamal_3ch",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_frozen_stage1_2(repo_root: Path):
    s12_path = repo_root / "scripts" / "stage1_breakthrough" / "stage1_2_physics_optimal_controllers.py"
    digest = sha256_file(s12_path)
    if digest != FROZEN_STAGE1_2_SHA256:
        raise RuntimeError(
            f"Frozen stage1_2 SHA-256 mismatch! Expected {FROZEN_STAGE1_2_SHA256}, got {digest}"
        )
    sdir = str(s12_path.parent)
    if sdir not in sys.path:
        sys.path.insert(0, sdir)
    import stage1_2_physics_optimal_controllers as s12
    return s12


def load_causal_eco_mpc(repo_root: Path):
    cands = [
        repo_root / "05_experiment_runs" / "phase7_physical_reference_closure_20261016" / "controller",
        repo_root / "scripts" / "stage7_ns_hardcore" / "vendor_mpc",
    ]
    for c in cands:
        if (c / "causal_eco_mpc.py").exists():
            sc = str(c)
            if sc not in sys.path:
                sys.path.insert(0, sc)
            import causal_eco_mpc as mpc_mod
            return mpc_mod
    raise FileNotFoundError(f"causal_eco_mpc.py not found in {cands}")


def load_movestar(repo_root: Path):
    mdir = repo_root / "04_simulation_assets" / "emissions" / "movestar" / "MOVESTAR_Python_v1.4"
    if not (mdir / "movestar.py").exists():
        raise FileNotFoundError(f"MOVESTAR v1.4 not found at {mdir}")
    sm = str(mdir)
    if sm not in sys.path:
        sys.path.insert(0, sm)
    import movestar as ms_mod
    return ms_mod


def score_movestar_1hz_array(ms_mod, speeds_1hz: np.ndarray, veh_type: int = 2) -> np.ndarray:
    """Return 7-element EPA MOVES emissions vector [CO, HC, NOx, PM2.5_ele, PM2.5_org, Energy_kJ, CO2_g]."""
    if speeds_1hz.size < 3:
        return np.zeros(7, dtype=np.float64)
    spd = np.asarray(speeds_1hz, dtype=np.float64)
    acc = ms_mod.Spd2Acc(spd)
    # Passenger car (veh_type=2): A=0.156461, B=0.002002, C=0.000493, M=1.4788, f=1.4788
    vsp = (0.156461 * spd + 0.002002 * spd**2 + 0.000493 * spd**3 + 1.4788 * acc * spd) / 1.4788
    bins = ms_mod.OMCal(spd, acc, vsp)
    ems, ok = ms_mod.ems_rate_cal(bins, veh_type)
    if not ok:
        return np.zeros(7, dtype=np.float64)
    return np.asarray(ems[:7], dtype=np.float64)


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def deterministic_u01(key: str) -> float:
    h = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") / float(1 << 64)


def deterministic_gauss(key: str) -> float:
    u1 = max(1e-12, deterministic_u01(key + ":u1"))
    u2 = deterministic_u01(key + ":u2")
    return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)


def compute_eco_speed_stage7(
    s12,
    strategy: str,
    v_now: float,
    v_max: float,
    dt: float,
    sig: tuple[str, int, float, str] | None,
    rem_s: float,
    next_red_s: float,
    leader_gap_m: float | None,
    leader_spd: float | None,
) -> tuple[float | None, str]:
    """Deterministic longitudinal speed advisory for all non-MPC Stage 7 strategies."""
    if strategy == "no_eco":
        return None, "native"

    # Exact bit-for-bit delegation to SHA-256-frozen Stage 1.2 for V2 benchmark arms
    if strategy in ("eco_ead", "eco_2ch_only", "eco_3ch_protected"):
        return s12.compute_eco_speed(
            strategy=strategy,
            v_now=v_now,
            v_max=v_max,
            dt=dt,
            sig=sig,
            rem_s=rem_s,
            leader_gap_m=leader_gap_m,
            leader_spd=leader_spd,
        )

    a_fuel_cut = 1.60  # HBEFA 4.2 exact zero-fuel deceleration coast rate (m/s^2)
    in_stopped_queue = (
        leader_gap_m is not None and leader_gap_m < 18.0 and (leader_spd or 0.0) < 2.0
    )
    ldr_gap_s = (leader_gap_m / max(v_now, 1.5)) if leader_gap_m is not None else None

    # Surgical pure ablation: identical to eco_3ch_protected EXCEPT NO 4.5s pre-green release & NO 2.6s gap guard
    # (100% native green everywhere, resolving audit B2 confounding of >120 m green accel cap!)
    if strategy == "eco_2ch_pure_red":
        if sig is None:
            return None, "free_native"
        _tid, _idx, dist_m, st = sig
        if st in ("o", "O", "s"):
            return None, "sig_off_native"
        if st in ("G", "g"):
            return None, "green_pure_full_native"
        if st == "u":
            return None, "pregreen_u_protected_native"
        if st in ("r", "y", "Y"):
            if dist_m <= 20.0 or in_stopped_queue:
                return None, "red_close_or_queue_native"
            t_arr = max(rem_s + 1.0, 0.5)
            v_glide = dist_m / t_arr
            if 7.5 <= v_glide <= (v_max - 0.5):
                if v_now > v_glide + 0.3:
                    return float(min(max(v_glide, v_now - a_fuel_cut * dt), v_max)), "red_greenwave_fuelcut"
                if v_now >= v_glide - 0.3:
                    return float(min(v_glide, v_max)), "red_greenwave_hold"
                return None, "red_greenwave_native_catchup"
            elif v_glide < 7.5:
                d_coast = (v_now * v_now) / (2.0 * a_fuel_cut) + 8.0
                if dist_m <= d_coast and v_now > 4.0:
                    return float(min(max(3.5, v_now - a_fuel_cut * dt), v_max)), "red_fuelcut_coast_stop"
                return None, "red_upstream_native"
            return None, "red_fast_native"
        return None, "fallback_native"

    # Textbook Literature SPaT GLOSA / GlidePath EAD (NO slow departure accel cap!)
    if strategy in ("eco_glosa_opt", "eco_glosa_75_unprot", "eco_glosa_opt_3ch"):
        if sig is None:
            return None, "free_native"
        _tid, _idx, dist_m, st = sig
        if st in ("o", "O", "s"):
            return None, "sig_off_native"
        v_min = 4.5 if strategy == "eco_glosa_opt" else 7.5
        is_3ch = (strategy == "eco_glosa_opt_3ch")

        if st in ("r", "y", "Y", "u"):
            if st == "u":
                return None, "pregreen_u_native"
            if is_3ch and rem_s <= 4.5 and dist_m <= 140.0:
                return None, "red_ch3_pregreen_native"
            if dist_m <= 20.0 or in_stopped_queue:
                return None, "red_close_or_queue_native"
            t_arr = max(rem_s + 0.5, 0.5)
            v_glide = dist_m / t_arr
            if v_min <= v_glide <= (v_max - 0.3):
                if is_3ch and ldr_gap_s is not None and ldr_gap_s > 2.6 and dist_m <= 150.0:
                    return None, "red_ch3_gap_native"
                if v_now > v_glide + 0.25:
                    # Smooth fuel-cut deceleration down to optimal green-wave cruise
                    return float(min(max(v_glide, v_now - a_fuel_cut * dt), v_max)), "glosa_red_coast"
                if v_now >= v_glide - 0.25:
                    return float(min(v_glide, v_max)), "glosa_red_hold"
                return None, "glosa_red_native_catchup"
            elif v_glide < v_min:
                d_coast = (v_now * v_now) / (2.0 * a_fuel_cut) + 8.0
                if dist_m <= d_coast and v_now > 4.0:
                    return float(min(max(3.5, v_now - a_fuel_cut * dt), v_max)), "glosa_stop_coast"
                return None, "glosa_red_upstream_native"
            return None, "glosa_red_fast_native"

        if st in ("G", "g"):
            if is_3ch:
                return None, "glosa_green_3ch_native"
            # Can clear current green at free speed -> native discharge (NO slow accel cap!)
            t_clear = dist_m / max(v_max, 1.0)
            if t_clear <= max(rem_s - 0.5, 0.0) or dist_m <= 30.0 or in_stopped_queue:
                return None, "glosa_green_clear_native"
            # Cannot clear current green -> textbook GlidePath coast to NEXT green onset
            t_next_green = rem_s + max(next_red_s, 10.0) + 0.5
            v_next = dist_m / t_next_green
            if v_min <= v_next < v_now - 0.3:
                return float(min(max(v_next, v_now - a_fuel_cut * dt), v_max)), "glosa_green_tail_nextgreen"
            if v_next < v_min:
                d_coast = (v_now * v_now) / (2.0 * a_fuel_cut) + 8.0
                if dist_m <= d_coast and v_now > 4.0:
                    return float(min(max(3.5, v_now - a_fuel_cut * dt), v_max)), "glosa_green_tail_stop_coast"
            return None, "glosa_green_tail_native"

    raise ValueError(f"Unsupported non-MPC strategy: {strategy}")


class RecedingKamalMPCManager:
    """Fast, exact receding-horizon wrapper over unmodified repo `causal_eco_mpc.EcoMPC`.

    Matches Kamal et al. (2013) IEEE T-CST receding horizon (T = 12 s, dt = 1.0 s) with
    2.0 s replanning stride and immediate replanning on signal phase flip or close braking leader.
    """

    def __init__(self, mpc_mod, steps: int = 12, mpc_dt: float = 1.0, replan_stride_s: float = 2.0):
        self.mpc_mod = mpc_mod
        self.mpc_dt = mpc_dt
        self.replan_stride_s = replan_stride_s
        self.planner = mpc_mod.EcoMPC(steps=steps, dt=mpc_dt)
        self.cache: dict[str, tuple[float, str, tuple[float, ...]]] = {}
        self.n_solves = 0
        self.n_cache_hits = 0
        self.n_failures = 0
        self.n_native_yield = 0

    def drop(self, vid: str) -> None:
        self.cache.pop(vid, None)

    def advise(
        self,
        strategy: str,
        vid: str,
        now_s: float,
        sim_dt: float,
        v_now: float,
        v_max: float,
        accel: float,
        decel: float,
        min_gap: float,
        sig: tuple[str, int, float, str] | None,
        rem_s: float,
        ldr_gap_m: float | None,
        ldr_spd: float | None,
    ) -> tuple[float | None, str]:
        # Local signal window follows unmodified repo causal_eco_mpc.nearest_local_signal (<= 100 m)
        local_sig = sig if (sig is not None and sig[2] <= 100.0) else None
        st = local_sig[3] if local_sig is not None else "none"

        # Green-service handoff (exact green_service_protected.py semantics)
        if strategy in ("eco_mpc_kamal_green", "eco_mpc_kamal_3ch"):
            if local_sig is None:
                self.cache.pop(vid, None)
                return None, "mpc_no_signal_native"
            if st in ("G", "g", "o", "O", "s"):
                self.cache.pop(vid, None)
                return None, "mpc_green_native"
            if strategy == "eco_mpc_kamal_3ch":
                if st == "u":
                    self.cache.pop(vid, None)
                    return None, "mpc_ch3_u_native"
                if rem_s <= 4.5:
                    self.cache.pop(vid, None)
                    return None, "mpc_ch3_pregreen_native"
                ldr_gap_s = (ldr_gap_m / max(v_now, 1.5)) if ldr_gap_m is not None else None
                if ldr_gap_s is not None and ldr_gap_s > 2.6:
                    self.cache.pop(vid, None)
                    return None, "mpc_ch3_gap_native"

        # Ignore stopped queue creeping to avoid degenerate QP at v ~ 0
        if v_now < 0.5 and ldr_gap_m is not None and ldr_gap_m < 6.0:
            self.cache.pop(vid, None)
            return None, "mpc_stopped_queue_native"
        if v_now > v_max + 1e-6 or v_max <= 0.5:
            self.cache.pop(vid, None)
            return None, "mpc_speed_limit_native"

        # Check valid cached open-loop acceleration plan
        emergency = (ldr_gap_m is not None and ldr_gap_m < 12.0 and (ldr_spd or 0.0) < v_now - 1.5)
        cached = self.cache.get(vid)
        if cached is not None and not emergency:
            t_plan, st_plan, acc_seq = cached
            age = now_s - t_plan
            if st_plan == st and 0.0 <= age < self.replan_stride_s:
                idx = min(int(age // self.mpc_dt), len(acc_seq) - 1)
                a_cmd = acc_seq[idx]
                self.n_cache_hits += 1
                v_tgt = float(np.clip(v_now + sim_dt * a_cmd, 0.0, v_max))
                return v_tgt, "mpc_cached_advice"

        # Build exact Observation
        obstacles = []
        if ldr_gap_m is not None and ldr_gap_m <= 100.0:
            obstacles.append(self.mpc_mod.Obstacle(
                gap=float(ldr_gap_m + min_gap),
                speed=max(0.0, float(ldr_spd or 0.0)),
                clearance=float(min_gap),
                kind="leader",
            ))
        if local_sig is not None and st in ("r", "y", "Y", "u"):
            obstacles.append(self.mpc_mod.Obstacle(
                gap=float(local_sig[2] + min_gap),
                speed=0.0,
                clearance=float(min_gap),
                kind="signal",
            ))

        obs = self.mpc_mod.Observation(
            speed=max(0.0, float(v_now)),
            allowed_speed=float(v_max),
            accel=max(0.5, float(accel)),
            decel=max(1.0, float(decel)),
            slope_radians=0.0,
            obstacles=tuple(obstacles),
        )
        self.n_solves += 1
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            dec = self.planner.solve(obs)

        if dec.status == "advice" and dec.acceleration:
            self.cache[vid] = (now_s, st, dec.acceleration)
            a0 = dec.acceleration[0]
            v_tgt = float(np.clip(v_now + sim_dt * a0, 0.0, v_max))
            return v_tgt, "mpc_solved_advice"
        self.cache.pop(vid, None)
        if dec.status == "native_yield":
            self.n_native_yield += 1
            return None, "mpc_native_yield"
        self.n_failures += 1
        return None, "mpc_solver_failure_native"


def run_single_stage7(job: dict[str, Any]) -> dict[str, Any]:
    """Execute one 100%-scale SUMO corridor run with full Stage 7 sustainability telemetry."""
    import traci
    import traci.constants as tc_const

    repo = Path(job["repo_root"]).resolve()
    sumo_bin = Path(job["sumo_bin"]).resolve()
    s12 = load_frozen_stage1_2(repo)

    out_dir = Path(job["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    summary_path = out_dir / "run_summary.json"
    if summary_path.exists() and not job.get("force", False):
        try:
            cached = json.loads(summary_path.read_text(encoding="utf-8"))
            if cached.get("stage7_schema") == 1:
                return {"job": job, "status": "cached", "result": cached}
        except Exception:
            pass

    strategy = str(job["strategy"])
    if strategy not in VALID_STRATEGIES:
        raise ValueError(f"Unknown strategy {strategy!r}; valid={VALID_STRATEGIES}")

    is_mpc = strategy.startswith("eco_mpc_kamal")
    mpc_mgr = None
    if is_mpc:
        mpc_mod = load_causal_eco_mpc(repo)
        mpc_mgr = RecedingKamalMPCManager(
            mpc_mod,
            steps=int(job.get("mpc_steps", 12)),
            mpc_dt=float(job.get("mpc_dt", 1.0)),
            replan_stride_s=float(job.get("mpc_stride_s", 2.0)),
        )

    score_movestar = bool(job.get("score_movestar", False))
    ms_mod = load_movestar(repo) if score_movestar else None
    track_vclass_live = bool(job.get("track_vclass_live", True))
    track_grid_kw = bool(job.get("track_grid_kw", True))
    cleanup_xml = bool(job.get("cleanup_xml", True))

    cfg_path = Path(job["sumocfg"])
    if not cfg_path.exists() and "04_simulation_assets/" in str(cfg_path):
        cfg_path = repo / "04_simulation_assets" / str(cfg_path).split("04_simulation_assets/", 1)[1]
    cfg_path = cfg_path.resolve()

    tripinfo_xml = out_dir / "tripinfo.xml"
    stat_xml = out_dir / "statistics.xml"
    ed_em_xml = out_dir / "edgedata_emissions.xml"
    ed_tr_xml = out_dir / "edgedata_traffic.xml"
    ed_add_xml = out_dir / "edgedata_outputs.add.xml"

    begin_s = float(job.get("begin", 23400.0))
    eval_begin = float(job.get("eval_begin", 25200.0))
    end_s = float(job.get("end", 28800.0))
    dt = float(job.get("step_length", 0.5))
    seed = int(job["seed"])
    demand_scale = float(job.get("demand_scale", 1.0))
    fleet_profile = str(job.get("fleet_profile", "berlin_2022_official"))
    penetration = float(job.get("penetration", 1.0))
    compliance = float(job.get("compliance", 1.0))
    react_lag_s = float(job.get("react_lag_s", 0.0))
    speed_noise_sd = float(job.get("speed_noise_sd", 0.0))
    salt = str(job.get("salt", "stage1_v3"))
    teleport_s = int(job.get("time_to_teleport", -1))

    ed_add_xml.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em" type="emissions" file="{ed_em_xml}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr" file="{ed_tr_xml}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )

    add_files: list[str] = []
    try:
        cfg_root = ET.parse(cfg_path).getroot()
        af = cfg_root.find(".//additional-files")
        if af is not None and af.attrib.get("value"):
            for item in af.attrib["value"].split(","):
                item = item.strip()
                if item:
                    p = Path(item)
                    add_files.append(str(p if p.is_absolute() else (cfg_path.parent / p).resolve()))
    except Exception:
        pass
    add_files.append(str(ed_add_xml))

    sumo_cmd = [
        str(sumo_bin),
        "-c", str(cfg_path),
        "--begin", str(begin_s),
        "--end", str(end_s),
        "--step-length", str(dt),
        "--seed", str(seed),
        "--additional-files", ",".join(add_files),
        "--tripinfo-output", str(tripinfo_xml),
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1.0",
        "--statistic-output", str(stat_xml),
        "--time-to-teleport", str(teleport_s),
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    if demand_scale != 1.0:
        sumo_cmd.extend(["--scale", str(demand_scale)])

    controlled_edges = set(job["controlled_edges"])
    lookahead_m = 350.0 if strategy.startswith("eco_glosa_") else 240.0
    lag_steps = max(0, int(round(react_lag_s / dt)))

    t0 = time.monotonic()
    label = f"s7_{os.getpid()}_{int(t0*1000)%1000000}"
    for _att in range(8):
        port = find_free_port()
        try:
            traci.start(sumo_cmd, port=port, label=label)
            conn = traci.getConnection(label)
            break
        except Exception:
            if _att == 7:
                raise
            time.sleep(0.4 + 0.4 * _att)

    lane_to_edge: dict[str, str] = {}
    controlled_lanes: set[str] = set()
    for lid in conn.lane.getIDList():
        eid = conn.lane.getEdgeID(lid)
        lane_to_edge[lid] = eid
        if eid in controlled_edges:
            controlled_lanes.add(lid)

    tls_lane_map: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
    tls_phases_cache: dict[str, list[tuple[float, str]]] = {}
    for tls_id in conn.trafficlight.getIDList():
        try:
            logics = conn.trafficlight.getAllProgramLogics(tls_id)
            if logics:
                tls_phases_cache[tls_id] = [(float(p.duration), str(p.state)) for p in logics[0].phases]
        except Exception:
            pass
        links = conn.trafficlight.getControlledLinks(tls_id)
        for idx, group in enumerate(links):
            for c_item in group:
                if len(c_item) >= 2 and c_item[0] in controlled_lanes:
                    tls_lane_map[c_item[0]].append((tls_id, idx, c_item[1]))

    def estimate_phase_timing(tls_id: str, tls_idx: int, cur_st: str, now_s: float) -> tuple[float, float]:
        """Return (time_to_phase_flip_s, following_red_duration_s)."""
        rem = max(float(conn.trafficlight.getNextSwitch(tls_id)) - now_s, 0.0)
        phases = tls_phases_cache.get(tls_id)
        if not phases:
            return rem, 30.0
        try:
            cur_p = int(conn.trafficlight.getPhase(tls_id))
        except Exception:
            return rem, 30.0
        want_green = cur_st in ("r", "y", "Y", "u")
        n_p = len(phases)
        acc = rem
        flip_step = None
        for step in range(1, n_p):
            dur, st_str = phases[(cur_p + step) % n_p]
            if tls_idx < len(st_str):
                ch = st_str[tls_idx]
                if want_green and ch in ("G", "g"):
                    return acc, 0.0
                if (not want_green) and ch not in ("G", "g"):
                    flip_step = step
                    break
            acc += dur
        if flip_step is None:
            return acc, 30.0
        # Measure nominal red/yellow block following this green end
        red_acc = 0.0
        for step in range(flip_step, flip_step + n_p):
            dur, st_str = phases[(cur_p + step) % n_p]
            if tls_idx < len(st_str) and st_str[tls_idx] in ("G", "g"):
                break
            red_acc += dur
        return acc, red_acc

    @dataclass
    class GreenEp:
        tls_id: str
        edge_id: str
        lane_id: str
        start_s: float
        end_s: float = 0.0
        init_stopped: set[str] | None = None
        init_n: int = 0
        crossings: list[tuple[float, str, bool]] | None = None
        ds_blocked: int = 0
        steps: int = 0

    active_ep: dict[str, GreenEp] = {}
    finished_eps: list[dict[str, Any]] = []
    prev_on_lane: dict[str, set[str]] = defaultdict(set)

    mode_counts: dict[str, int] = defaultdict(int)
    commanded: set[str] = set()
    equipped_seen: set[str] = set()
    complied_seen: set[str] = set()
    vcls_cache: dict[str, str] = {}
    vparam_cache: dict[str, tuple[float, float, float]] = {}
    cmd_delay_q: dict[str, deque[float | None]] = {}
    leakage = 0

    # Live per-class accumulators (exact eval window [eval_begin, end_s])
    sub_vars: list[int] = []
    if track_vclass_live or track_grid_kw or score_movestar:
        sub_vars = [
            tc_const.VAR_SPEED,
            tc_const.VAR_CO2EMISSION,
            tc_const.VAR_NOXEMISSION,
            tc_const.VAR_ELECTRICITYCONSUMPTION,
            tc_const.VAR_TIMELOSS,
        ]
    cls_co2_mg: dict[str, float] = defaultdict(float)
    cls_nox_mg: dict[str, float] = defaultdict(float)
    cls_elec_wh: dict[str, float] = defaultdict(float)
    cls_veh_s: dict[str, float] = defaultdict(float)
    cls_vkt_m: dict[str, float] = defaultdict(float)
    cls_ids_eval: dict[str, set[str]] = defaultdict(set)
    bev_ids: set[str] = set()
    step_elec_kw: list[float] = []
    pc_traj_1hz: dict[str, list[float]] = defaultdict(list) if score_movestar else {}

    step_idx = 0
    try:
        while conn.simulation.getMinExpectedNumber() > 0:
            now = float(conn.simulation.getTime())
            if now >= end_s:
                break

            for vid in conn.simulation.getArrivedIDList():
                commanded.discard(vid)
                vcls_cache.pop(vid, None)
                vparam_cache.pop(vid, None)
                cmd_delay_q.pop(vid, None)
                bev_ids.discard(vid)
                if mpc_mgr is not None:
                    mpc_mgr.drop(vid)

            for vid in conn.simulation.getDepartedIDList():
                vcls = conn.vehicle.getVehicleClass(vid)
                vcls_cache[vid] = vcls
                if vcls == "passenger":
                    ec = s12.assign_passenger_emission_class(vid, fleet_profile)
                    conn.vehicle.setEmissionClass(vid, ec)
                    if "BEV" in ec:
                        bev_ids.add(vid)
                elif vcls == "bus":
                    conn.vehicle.setEmissionClass(vid, "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C")
                elif vcls == "delivery":
                    conn.vehicle.setEmissionClass(vid, "HBEFA4/LCV_diesel_N1-III_Euro-6ab")
                elif vcls in ("truck", "trailer"):
                    conn.vehicle.setEmissionClass(vid, "HBEFA4/RT_gt14-20t_Euro-VI_A-C")
                if sub_vars:
                    conn.vehicle.subscribe(vid, sub_vars)

            if strategy != "no_eco":
                curr_in: set[str] = set()
                for eid in controlled_edges:
                    for vid in conn.edge.getLastStepVehicleIDs(eid):
                        curr_in.add(vid)

                for vid in list(commanded - curr_in):
                    try:
                        conn.vehicle.setSpeed(vid, -1)
                    except traci.TraCIException:
                        pass
                    commanded.discard(vid)
                    cmd_delay_q.pop(vid, None)
                    if mpc_mgr is not None:
                        mpc_mgr.drop(vid)

                for vid in curr_in:
                    vcls = vcls_cache.get(vid)
                    if vcls is None:
                        vcls = conn.vehicle.getVehicleClass(vid)
                        vcls_cache[vid] = vcls
                    if vcls != "passenger" or not s12.deterministic_equipped(vid, penetration, salt):
                        continue
                    equipped_seen.add(vid)
                    if compliance < 1.0:
                        if deterministic_u01(f"comp:{seed}:{salt}:{vid}") >= compliance:
                            mode_counts["advisory_noncompliant"] += 1
                            continue
                    complied_seen.add(vid)

                    upcoming = conn.vehicle.getNextTLS(vid)
                    sig = None
                    rem_s = 0.0
                    next_red_s = 30.0
                    if upcoming:
                        cand = [x for x in upcoming if 0.0 <= x[2] <= lookahead_m]
                        if cand:
                            sig = min(cand, key=lambda x: x[2])
                            rem_s, next_red_s = estimate_phase_timing(sig[0], sig[1], sig[3], now)

                    v_now = conn.vehicle.getSpeed(vid)
                    v_max = conn.vehicle.getAllowedSpeed(vid)
                    ldr = conn.vehicle.getLeader(vid, 120.0)
                    ldr_gap_m = float(ldr[1]) if (ldr and ldr[0]) else None
                    ldr_spd = float(conn.vehicle.getSpeed(ldr[0])) if (ldr and ldr[0]) else None

                    if is_mpc and mpc_mgr is not None:
                        vp = vparam_cache.get(vid)
                        if vp is None:
                            vp = (
                                float(conn.vehicle.getAccel(vid)),
                                float(conn.vehicle.getDecel(vid)),
                                float(conn.vehicle.getMinGap(vid)),
                            )
                            vparam_cache[vid] = vp
                        v_cmd, mtag = mpc_mgr.advise(
                            strategy=strategy,
                            vid=vid,
                            now_s=now,
                            sim_dt=dt,
                            v_now=v_now,
                            v_max=v_max,
                            accel=vp[0],
                            decel=vp[1],
                            min_gap=vp[2],
                            sig=sig,
                            rem_s=rem_s,
                            ldr_gap_m=ldr_gap_m,
                            ldr_spd=ldr_spd,
                        )
                    else:
                        v_cmd, mtag = compute_eco_speed_stage7(
                            s12=s12,
                            strategy=strategy,
                            v_now=v_now,
                            v_max=v_max,
                            dt=dt,
                            sig=sig,
                            rem_s=rem_s,
                            next_red_s=next_red_s,
                            leader_gap_m=ldr_gap_m,
                            leader_spd=ldr_spd,
                        )

                    # Optional imperfect human advisory execution (lag + speed tracking noise)
                    if lag_steps > 0:
                        q = cmd_delay_q.setdefault(vid, deque([None] * lag_steps, maxlen=lag_steps + 1))
                        q.append(v_cmd)
                        v_exec = q.popleft()
                    else:
                        v_exec = v_cmd
                    if v_exec is not None and speed_noise_sd > 0.0:
                        eps = speed_noise_sd * deterministic_gauss(f"sn:{seed}:{step_idx}:{vid}")
                        v_exec = float(np.clip(v_exec + eps, 0.0, v_max))

                    mode_counts[mtag] += 1
                    if v_exec is not None:
                        conn.vehicle.setSpeed(vid, v_exec)
                        commanded.add(vid)
                    elif vid in commanded:
                        conn.vehicle.setSpeed(vid, -1)
                        commanded.discard(vid)

                if commanded - curr_in:
                    leakage += len(commanded - curr_in)

            conn.simulationStep()
            step_idx += 1
            sim_t = float(conn.simulation.getTime())

            if sim_t >= eval_begin:
                # 1) Single-packet subscription telemetry (per-class CO2/NOx/elec + BEV kW + 1-Hz MOVESTAR)
                if sub_vars:
                    all_subs = conn.vehicle.getAllSubscriptionResults()
                    is_1hz = score_movestar and (abs(sim_t - round(sim_t)) < 1e-6)
                    elec_wh_s_sum = 0.0
                    for vid, sv in all_subs.items():
                        vc = vcls_cache.get(vid, "other")
                        bucket = (
                            "passenger" if vc == "passenger" else
                            "bus" if vc == "bus" else
                            "delivery" if vc == "delivery" else
                            "truck" if vc in ("truck", "trailer") else "other"
                        )
                        spd = float(sv[tc_const.VAR_SPEED])
                        co2_mgs = float(sv[tc_const.VAR_CO2EMISSION])
                        nox_mgs = float(sv[tc_const.VAR_NOXEMISSION])
                        elec_whs = float(sv[tc_const.VAR_ELECTRICITYCONSUMPTION])
                        if co2_mgs > -1e8:
                            cls_co2_mg[bucket] += co2_mgs * dt
                        if nox_mgs > -1e8:
                            cls_nox_mg[bucket] += nox_mgs * dt
                        if elec_whs > -1e8:
                            cls_elec_wh[bucket] += elec_whs * dt
                            if track_grid_kw and vid in bev_ids:
                                elec_wh_s_sum += elec_whs
                        cls_veh_s[bucket] += dt
                        cls_vkt_m[bucket] += max(0.0, spd) * dt
                        cls_ids_eval[bucket].add(vid)
                        if is_1hz and bucket == "passenger":
                            pc_traj_1hz[vid].append(max(0.0, spd))
                    if track_grid_kw:
                        # Wh/s * 3.6 = kW (1 Wh = 3600 J; 1 Wh/s = 3600 W = 3.6 kW)
                        step_elec_kw.append(elec_wh_s_sum * 3.6)

                # 2) Three-channel green episode measurements (identical to frozen Stage 1.2)
                edge_vehs: dict[str, set[str]] = {}
                for lid in tls_lane_map:
                    eid = lane_to_edge[lid]
                    if eid not in edge_vehs:
                        edge_vehs[eid] = set(conn.edge.getLastStepVehicleIDs(eid))
                for lid, links in tls_lane_map.items():
                    tls_id, tls_idx, ds_lane = links[0]
                    eid = lane_to_edge[lid]
                    ryg = conn.trafficlight.getRedYellowGreenState(tls_id)
                    st = ryg[tls_idx] if tls_idx < len(ryg) else "r"
                    curr = set(conn.lane.getLastStepVehicleIDs(lid))
                    exited = (prev_on_lane[lid] - curr) - edge_vehs[eid]
                    if st in ("G", "g"):
                        if lid not in active_ep:
                            stopped = {v for v in curr if conn.vehicle.getSpeed(v) < 0.5}
                            active_ep[lid] = GreenEp(tls_id, eid, lid, sim_t - dt, init_stopped=stopped, init_n=len(stopped), crossings=[])
                        ep = active_ep[lid]
                        ep.steps += 1
                        ep.end_s = sim_t
                        for dv in conn.lane.getLastStepVehicleIDs(ds_lane):
                            if conn.vehicle.getLanePosition(dv) < 12.0 and conn.vehicle.getSpeed(dv) < 0.2:
                                ep.ds_blocked += 1
                                break
                        for ev in exited:
                            ep.crossings.append((sim_t, ev, ev in (ep.init_stopped or set())))
                    elif lid in active_ep:
                        ep = active_ep.pop(lid)
                        cl = ep.crossings or []
                        it = sorted(t for (t, _, is_i) in cl if is_i)
                        at = sorted(t for (t, _, _) in cl)
                        lhw = [it[i] - it[i - 1] for i in range(4, len(it)) if 0.5 <= (it[i] - it[i - 1]) <= 6.0] if len(it) >= 6 else []
                        hl = float(np.mean(lhw)) if lhw else None
                        t4 = (it[3] - ep.start_s) if len(it) >= 4 else None
                        l4 = (t4 - 4.0 * hl) if (t4 is not None and hl is not None) else None
                        finished_eps.append({
                            "tls_id": ep.tls_id, "edge_id": ep.edge_id, "lane_id": ep.lane_id,
                            "green_s": round(ep.end_s - ep.start_s, 2),
                            "init_n": ep.init_n, "total_x": len(at), "init_x": len(it),
                            "t4": round(t4, 3) if t4 is not None else None,
                            "h_late": round(hl, 4) if hl is not None else None,
                            "L4": round(l4, 4) if l4 is not None else None,
                            "ds_blk": round(ep.ds_blocked / max(ep.steps, 1), 3),
                        })
                    prev_on_lane[lid] = curr
    finally:
        try:
            conn.close()
        except Exception:
            pass

    wall_s = round(time.monotonic() - t0, 2)

    stats: dict[str, Any] = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        stats = {
            t: dict(root.find(t).attrib)
            for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics")
            if root.find(t) is not None
        }

    n_fin = n_unfin = 0
    t_dur = t_wait = t_dep = t_tl = t_co2 = t_elec = 0.0
    bus_tl = bus_dur = pc_tl = pc_dur = 0.0
    bus_trips = pc_trips = 0
    if tripinfo_xml.exists():
        for _, elem in ET.iterparse(tripinfo_xml, events=("end",)):
            if elem.tag == "tripinfo":
                if float(elem.attrib.get("arrival", -1.0)) >= 0.0:
                    n_fin += 1
                else:
                    n_unfin += 1
                dur = float(elem.attrib.get("duration", 0.0))
                tl = float(elem.attrib.get("timeLoss", 0.0))
                vt = elem.attrib.get("vType", "").lower()
                vid_t = elem.attrib.get("id", "").lower()
                t_dur += dur
                t_wait += float(elem.attrib.get("waitingTime", 0.0))
                t_dep += float(elem.attrib.get("departDelay", 0.0))
                t_tl += tl
                if "bus" in vt or vid_t.startswith("bus") or "pt_" in vid_t:
                    bus_trips += 1
                    bus_dur += dur
                    bus_tl += tl
                elif "truck" not in vt and "hgv" not in vt and "deliv" not in vt and "lcv" not in vt:
                    pc_trips += 1
                    pc_dur += dur
                    pc_tl += tl
                em = elem.find("emissions")
                if em is not None:
                    t_co2 += float(em.attrib.get("CO2_abs", 0.0))
                    t_elec += float(em.attrib.get("electricity_abs", 0.0))
                elem.clear()

    part = s12.parse_edgedata_partition(ed_em_xml, ed_tr_xml, controlled_edges)
    # Add micro NOx separately
    nox_m_mg = nox_o_mg = pm_w_mg = 0.0
    if ed_em_xml.exists():
        eroot = ET.parse(ed_em_xml).getroot()
        for edge in eroot.findall(".//edge"):
            nx = float(edge.attrib.get("NOx_abs", 0.0))
            pm_w_mg += float(edge.attrib.get("PMx_abs", 0.0))
            if edge.attrib["id"] in controlled_edges:
                nox_m_mg += nx
            else:
                nox_o_mg += nx
    part["nox_micro_g"] = round(nox_m_mg / 1e3, 4)
    part["nox_outside_g"] = round(nox_o_mg / 1e3, 4)
    part["pmx_whole_g"] = round(pm_w_mg / 1e3, 4)

    # Grid power statistics (instantaneous kW and 5-min rolling mean kW)
    grid_kw: dict[str, float] | None = None
    if track_grid_kw and step_elec_kw:
        arr_kw = np.asarray(step_elec_kw, dtype=np.float64)
        win = max(1, int(round(300.0 / dt)))
        if arr_kw.size >= win:
            csum = np.cumsum(np.insert(arr_kw, 0, 0.0))
            roll5 = (csum[win:] - csum[:-win]) / float(win)
            peak_5m = float(np.max(roll5))
        else:
            peak_5m = float(np.mean(arr_kw))
        grid_kw = {
            "mean_kw": round(float(np.mean(arr_kw)), 3),
            "p95_kw": round(float(np.percentile(arr_kw, 95)), 3),
            "max_kw": round(float(np.max(arr_kw)), 3),
            "peak_5min_kw": round(peak_5m, 3),
            "positive_mean_kw": round(float(np.mean(np.maximum(arr_kw, 0.0))), 3),
            "regen_kwh": round(float(-np.sum(np.minimum(arr_kw, 0.0)) * dt / 3600.0), 4),
            "net_kwh_from_kw": round(float(np.sum(arr_kw) * dt / 3600.0), 4),
        }

    # In-process live 1-Hz EPA MOVES (MOVESTAR v1.4) scoring
    movestar_res: dict[str, Any] | None = None
    if score_movestar and ms_mod is not None:
        t_ms = time.monotonic()
        tot_ems = np.zeros(7, dtype=np.float64)
        n_scored = 0
        n_vehs_1hz = 0
        for spds in pc_traj_1hz.values():
            if len(spds) >= 3:
                arr = np.asarray(spds, dtype=np.float64)
                tot_ems += score_movestar_1hz_array(ms_mod, arr, veh_type=2)
                n_scored += 1
                n_vehs_1hz += len(spds)
        movestar_res = {
            "n_pc_scored": n_scored,
            "n_veh_s_1hz": n_vehs_1hz,
            "co_g": round(float(tot_ems[0]), 4),
            "hc_g": round(float(tot_ems[1]), 4),
            "nox_g": round(float(tot_ems[2]), 4),
            "pm25_ele_g": round(float(tot_ems[3]), 5),
            "pm25_org_g": round(float(tot_ems[4]), 5),
            "energy_mj": round(float(tot_ems[5]) / 1e3, 4),
            "co2_kg": round(float(tot_ems[6]) / 1e3, 6),
            "hbefa_pc_co2_live_kg": round(cls_co2_mg["passenger"] / 1e6, 6),
            "score_wall_s": round(time.monotonic() - t_ms, 2),
        }

    by_vclass = {}
    for bk in ("passenger", "bus", "delivery", "truck", "other"):
        if cls_veh_s[bk] > 0:
            by_vclass[bk] = {
                "n_unique": len(cls_ids_eval[bk]),
                "veh_s": round(cls_veh_s[bk], 2),
                "vkt_km": round(cls_vkt_m[bk] / 1e3, 4),
                "co2_kg": round(cls_co2_mg[bk] / 1e6, 6),
                "nox_g": round(cls_nox_mg[bk] / 1e3, 4),
                "elec_kwh": round(cls_elec_wh[bk] / 1e3, 6),
            }

    qeps = [e for e in finished_eps if e["init_n"] >= 4 and e["ds_blk"] < 0.1]

    def m_f(lst, k):
        vs = [e[k] for e in lst if e[k] is not None]
        return round(float(np.mean(vs)), 4) if vs else None

    vstats = stats.get("vehicles", {})
    res: dict[str, Any] = {
        "stage7_schema": 1,
        "frozen_stage1_2_sha256": FROZEN_STAGE1_2_SHA256,
        "corridor_id": job["corridor_id"],
        "sentinel": job.get("sentinel", job["corridor_id"]),
        "demand_scale": demand_scale,
        "fleet_profile": fleet_profile,
        "strategy": strategy,
        "seed": seed,
        "penetration": penetration,
        "compliance": compliance,
        "react_lag_s": react_lag_s,
        "speed_noise_sd": speed_noise_sd,
        "wall_s": wall_s,
        "leakage": leakage,
        "equipped_seen": len(equipped_seen),
        "complied_seen": len(complied_seen),
        "collisions": int(stats.get("safety", {}).get("collisions", -1)),
        "teleports": int(stats.get("teleports", {}).get("total", -1)),
        "loaded": int(vstats.get("loaded", -1)),
        "inserted": int(vstats.get("inserted", -1)),
        "running_end": int(vstats.get("running", -1)),
        "waiting_end": int(vstats.get("waiting", -1)),
        "mode_counts": dict(mode_counts),
        "partition": part,
        "by_vclass": by_vclass,
        "grid_power_kw": grid_kw,
        "movestar_1hz": movestar_res,
        "trips": {
            "n_finished": n_fin,
            "n_unfinished": n_unfin,
            "co2_kg": round(t_co2 / 1e6, 4),
            "elec_kwh": round(t_elec / 1e3, 4),
            "duration_veh_s": round(t_dur, 2),
            "waiting_veh_s": round(t_wait, 2),
            "depart_delay_veh_s": round(t_dep, 2),
            "timeloss_veh_s": round(t_tl, 2),
            "pc_trips": pc_trips,
            "pc_duration_s": round(pc_dur, 2),
            "pc_timeloss_s": round(pc_tl, 2),
            "bus_trips": bus_trips,
            "bus_duration_s": round(bus_dur, 2),
            "bus_timeloss_s": round(bus_tl, 2),
        },
        "three_channel": {
            "n_eps": len(finished_eps),
            "n_queued_open": len(qeps),
            "G_s": m_f(qeps, "green_s"),
            "t4_s": m_f(qeps, "t4"),
            "h_late_s": m_f(qeps, "h_late"),
            "L4_s": m_f(qeps, "L4"),
            "Qx": m_f(qeps, "total_x"),
            "Allx": m_f(finished_eps, "total_x"),
        },
    }
    if mpc_mgr is not None:
        res["mpc_stats"] = {
            "n_solves": mpc_mgr.n_solves,
            "n_cache_hits": mpc_mgr.n_cache_hits,
            "n_failures": mpc_mgr.n_failures,
            "n_native_yield": mpc_mgr.n_native_yield,
        }

    tmp_path = out_dir / "run_summary.json.tmp"
    tmp_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    os.replace(tmp_path, summary_path)

    if cleanup_xml:
        for xp in (tripinfo_xml, stat_xml, ed_em_xml, ed_tr_xml, ed_add_xml):
            try:
                if xp.exists():
                    xp.unlink()
            except OSError:
                pass

    return {"job": job, "status": "ok", "result": res}
