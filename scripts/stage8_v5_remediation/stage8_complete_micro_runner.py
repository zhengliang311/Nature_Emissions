#!/usr/bin/env python3
"""Stage 8 (V5 Remediation) — Complete-Boundary, True-Queue, Actuated-Loop-Telemetry
Microscopic Traffic & Emission Engine for Paper 1 (Nature Sustainability).

Design invariants:
1. Read-only toward all frozen Stage 0..7 assets and output directories; verifies frozen
   `stage1_2_physics_optimal_controllers.py` SHA-256 bit-for-bit.
2. Enables `withInternal="true"` on ALL SUMO `edgeData` exports (emissions & traffic) and
   performs exact 4-way non-overlapping spatial partitioning using exact `.net.xml`
   `<connection from="..." via="..."/>` topology:
     - `controlled_normal`   : declared target corridor normal edges
     - `controlled_internal` : internal `:junction` edges entered from controlled_normal
     - `buffer_normal`       : surrounding 750-1,250 m normal edges
     - `buffer_internal`     : remaining internal `:junction` edges
   Verifies exact conservation (`sum(4 regions) == whole_xml`) and live 0.5-s TraCI
   reconciliation (`|whole_xml - live_traci| / whole_xml < 0.005`) on EVERY run.
3. Explicitly separates:
     - `waiting_insert_end` (SUMO statistics `vehicles.waiting`, peak-end insertion backlog)
     - True on-road halting/queue (`mean/p95/max` on-road vehicles with v < 0.1 m/s,
       `halting_veh_h`, edge `waitingTime` and `timeLoss`)
     - Complete service conservation ledger (`loaded`, `inserted`, `arrived`, `running_end`,
       `waiting_insert_end`, `collisions`, `teleports`, finished vs unfinished bus/car trips).
4. Directly instruments actuated signal physics on controlled junctions:
     - Realized green duration G, realized cycle length T (measuring Delta T / T_0 directly!),
       startup lost time L4, late headway h_late, cycle discharge Qx;
     - Exact actuated phase termination classification (`early_gap_out` G < maxDur - 0.5 s,
       `min_green_end` G <= minDur + 0.5 s, `max_out` G >= maxDur - 0.5 s) plus
       time-since-last-stopline-crossing at green termination.
5. Adds fair surgical ablations requested in the V4 independent review:
     - `eco_3ch_pregreen_only` : pure red glide >= 7.5 + ONLY 4.5 s pre-green release (<=140 m)
     - `eco_3ch_gapguard_only` : pure red glide >= 7.5 + ONLY 2.6 s leader-gap guard (<=150 m)
     - `eco_mpc_kamal_sig100`  : matched-scope Kamal (2013) Eco-MPC active ONLY when
       local_sig <= 100 m (identical activation scope to `eco_mpc_kamal_green` & `_3ch`).
6. Supports optional high-resolution 0.5-s trajectory & signal trace export for real-data Fig. 1.
"""
from __future__ import annotations

import argparse
import gzip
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
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np

FROZEN_STAGE1_2_SHA256 = "86509c486368dcc805b92964ee0f497b3fa8bae9c9c66a551ea6aa76737049d3"

VALID_STRATEGIES = (
    "no_eco",
    "eco_ead",
    "eco_2ch_only",
    "eco_2ch_pure_red",
    "eco_3ch_pregreen_only",
    "eco_3ch_gapguard_only",
    "eco_3ch_protected",
    "eco_glosa_opt",
    "eco_glosa_75_unprot",
    "eco_glosa_opt_3ch",
    "eco_mpc_kamal",
    "eco_mpc_kamal_sig100",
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
        repo_root / "scripts" / "stage7_ns_hardcore" / "vendor_mpc",
        repo_root / "05_experiment_runs" / "phase7_physical_reference_closure_20261016" / "controller",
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
    """Return 7-element EPA MOVES vector [CO, HC, NOx, PM2.5_ele, PM2.5_org, Energy_kJ, CO2_g]."""
    if speeds_1hz.size < 3:
        return np.zeros(7, dtype=np.float64)
    spd = np.asarray(speeds_1hz, dtype=np.float64)
    acc = ms_mod.Spd2Acc(spd)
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


def compute_eco_speed_stage8(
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
    """Deterministic longitudinal speed advisory for all non-MPC Stage 8 strategies."""
    if strategy == "no_eco":
        return None, "native"

    # Bit-for-bit delegation to SHA-256-frozen Stage 1.2 for benchmark arms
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

    a_fuel_cut = 1.60
    in_stopped_queue = (
        leader_gap_m is not None and leader_gap_m < 18.0 and (leader_spd or 0.0) < 2.0
    )
    ldr_gap_s = (leader_gap_m / max(v_now, 1.5)) if leader_gap_m is not None else None

    # Pure red-phase glide and separated Ch.3 component ablations
    if strategy in ("eco_2ch_pure_red", "eco_3ch_pregreen_only", "eco_3ch_gapguard_only"):
        use_pregreen = strategy == "eco_3ch_pregreen_only"
        use_gapguard = strategy == "eco_3ch_gapguard_only"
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
            if use_pregreen and rem_s <= 4.5 and dist_m <= 140.0:
                return None, "red_ch3_pregreen_close_native"
            if dist_m <= 20.0 or in_stopped_queue:
                return None, "red_close_or_queue_native"
            t_arr = max(rem_s + 1.0, 0.5)
            v_glide = dist_m / t_arr
            if 7.5 <= v_glide <= (v_max - 0.5):
                if use_gapguard and ldr_gap_s is not None and ldr_gap_s > 2.6 and dist_m <= 150.0:
                    return None, "red_ch3_platoon_cohesion_native"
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

    # Literature SPaT GLOSA / GlidePath family
    if strategy in ("eco_glosa_opt", "eco_glosa_75_unprot", "eco_glosa_opt_3ch"):
        if sig is None:
            return None, "free_native"
        _tid, _idx, dist_m, st = sig
        if st in ("o", "O", "s"):
            return None, "sig_off_native"
        v_min = 4.5 if strategy == "eco_glosa_opt" else 7.5
        is_3ch = strategy == "eco_glosa_opt_3ch"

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
            t_clear = dist_m / max(v_max, 1.0)
            if t_clear <= max(rem_s - 0.5, 0.0) or dist_m <= 30.0 or in_stopped_queue:
                return None, "glosa_green_clear_native"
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
    """Receding-horizon wrapper over unmodified repo `causal_eco_mpc.EcoMPC`."""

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
        local_sig = sig if (sig is not None and sig[2] <= 100.0) else None
        st = local_sig[3] if local_sig is not None else "none"

        # Matched-scope Eco-MPC (`eco_mpc_kamal_sig100`): exits cleanly to native when >100 m
        # from signal (exact same spatial activation scope as `_green` & `_3ch`), while keeping
        # MPC active on BOTH green and red inside 100 m!
        if strategy == "eco_mpc_kamal_sig100":
            if local_sig is None or st in ("o", "O", "s"):
                self.cache.pop(vid, None)
                return None, "mpc_no_signal_native"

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

        if v_now < 0.5 and ldr_gap_m is not None and ldr_gap_m < 6.0:
            self.cache.pop(vid, None)
            return None, "mpc_stopped_queue_native"
        if v_now > v_max + 1e-6 or v_max <= 0.5:
            self.cache.pop(vid, None)
            return None, "mpc_speed_limit_native"

        emergency = ldr_gap_m is not None and ldr_gap_m < 12.0 and (ldr_spd or 0.0) < v_now - 1.5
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


def parse_net_topology_and_tls(cfg_path: Path, add_files: list[str], controlled_edges: set[str]) -> tuple[set[str], dict[str, dict[str, Any]]]:
    """Parse exact SUMO `.net.xml` + overriding `<additional-files>` to extract:
    1. `controlled_internal_edges`: unique set of internal `:junction` edge IDs whose incoming
       normal edge belongs to `controlled_edges` (exact non-overlapping ownership!).
    2. `tls_program_specs`: per-TLS dict `{type, phases: [{duration, minDur, maxDur, state}]}`
       applying last-loaded `<tlLogic>` precedence matching SUMO runtime.
    """
    cfg_root = ET.parse(cfg_path).getroot()
    nf_el = cfg_root.find(".//net-file")
    if nf_el is None or not nf_el.attrib.get("value"):
        raise RuntimeError(f"No <net-file> in {cfg_path}")
    net_p = Path(nf_el.attrib["value"])
    net_path = net_p if net_p.is_absolute() else (cfg_path.parent / net_p).resolve()

    controlled_internal_edges: set[str] = set()
    tls_specs: dict[str, dict[str, Any]] = {}

    def _open_xml(p: Path):
        if str(p).endswith(".gz"):
            return gzip.open(p, "rb")
        return p.open("rb")

    def _parse_tls_from(p: Path, collect_conns: bool = False):
        if not p.exists():
            return
        with _open_xml(p) as fh:
            for _, elem in ET.iterparse(fh, events=("end",)):
                if elem.tag == "tlLogic":
                    tid = elem.attrib.get("id")
                    if tid:
                        phs = []
                        for ph in elem.findall("phase"):
                            dur = float(ph.attrib.get("duration", 0.0))
                            mn = float(ph.attrib["minDur"]) if "minDur" in ph.attrib else dur
                            mx = float(ph.attrib["maxDur"]) if "maxDur" in ph.attrib else dur
                            phs.append({
                                "duration": dur,
                                "minDur": mn,
                                "maxDur": mx,
                                "state": ph.attrib.get("state", ""),
                            })
                        tls_specs[tid] = {
                            "type": elem.attrib.get("type", "static"),
                            "programID": elem.attrib.get("programID", "0"),
                            "phases": phs,
                        }
                    elem.clear()
                elif collect_conns and elem.tag == "connection":
                    frm = elem.attrib.get("from", "")
                    via = elem.attrib.get("via", "")
                    if via and frm in controlled_edges:
                        # Strip lane suffix `_0` -> internal edge ID `:J_k`
                        int_edge = via.rsplit("_", 1)[0] if "_" in via else via
                        if int_edge.startswith(":"):
                            controlled_internal_edges.add(int_edge)
                    elem.clear()

    _parse_tls_from(net_path, collect_conns=True)
    for af in add_files:
        afp = Path(af)
        if afp.exists() and afp.name != "edgedata_outputs.add.xml":
            try:
                _parse_tls_from(afp, collect_conns=False)
            except Exception:
                pass
    return controlled_internal_edges, tls_specs


def parse_edgedata_4way(
    em_xml: Path,
    tr_xml: Path,
    controlled_edges: set[str],
    controlled_internal_edges: set[str],
) -> dict[str, Any]:
    """Exact 4-way non-overlapping spatial boundary accounting (withInternal='true'):
      - controlled_normal   : normal edge in controlled_edges
      - controlled_internal : internal `:` edge entered from controlled_edges
      - buffer_normal       : remaining normal edges
      - buffer_internal     : remaining internal `:` edges
    """
    buckets = ("controlled_normal", "controlled_internal", "buffer_normal", "buffer_internal")
    em = {b: defaultdict(float) for b in buckets}
    tr = {b: defaultdict(float) for b in buckets}

    def classify(eid: str) -> str:
        if eid.startswith(":"):
            return "controlled_internal" if eid in controlled_internal_edges else "buffer_internal"
        return "controlled_normal" if eid in controlled_edges else "buffer_normal"

    if em_xml.exists():
        for _, edge in ET.iterparse(str(em_xml), events=("end",)):
            if edge.tag == "edge":
                b = classify(edge.attrib["id"])
                for f in ("CO2_abs", "fuel_abs", "electricity_abs", "NOx_abs", "PMx_abs"):
                    em[b][f] += float(edge.attrib.get(f, 0.0))
                edge.clear()

    if tr_xml.exists():
        for _, edge in ET.iterparse(str(tr_xml), events=("end",)):
            if edge.tag == "edge":
                b = classify(edge.attrib["id"])
                ss = float(edge.attrib.get("sampledSeconds", 0.0))
                sp = float(edge.attrib.get("speed", 0.0))
                tr[b]["sampled_s"] += ss
                tr[b]["vkt_m"] += ss * max(sp, 0.0)
                tr[b]["wait_s"] += float(edge.attrib.get("waitingTime", 0.0))
                tr[b]["tl_s"] += float(edge.attrib.get("timeLoss", 0.0))
                tr[b]["left"] += float(edge.attrib.get("left", 0.0))
                tr[b]["entered"] += float(edge.attrib.get("entered", 0.0))
                edge.clear()

    by_region = {}
    for b in buckets:
        co2_kg = em[b]["CO2_abs"] / 1e6
        vkt_km = tr[b]["vkt_m"] / 1e3
        by_region[b] = {
            "co2_kg": round(co2_kg, 6),
            "elec_kwh": round(em[b]["electricity_abs"] / 1e3, 6),
            "nox_g": round(em[b]["NOx_abs"] / 1e3, 4),
            "pmx_g": round(em[b]["PMx_abs"] / 1e3, 4),
            "vkt_km": round(vkt_km, 4),
            "veh_s": round(tr[b]["sampled_s"], 2),
            "co2_gpkm": round((co2_kg * 1000.0) / vkt_km, 4) if vkt_km > 1e-6 else None,
            "wait_veh_s": round(tr[b]["wait_s"], 2),
            "timeloss_veh_s": round(tr[b]["tl_s"], 2),
            "left_veh": int(round(tr[b]["left"])),
        }

    c_cn = em["controlled_normal"]["CO2_abs"] / 1e6
    c_ci = em["controlled_internal"]["CO2_abs"] / 1e6
    c_bn = em["buffer_normal"]["CO2_abs"] / 1e6
    c_bi = em["buffer_internal"]["CO2_abs"] / 1e6
    e_cn = em["controlled_normal"]["electricity_abs"] / 1e3
    e_ci = em["controlled_internal"]["electricity_abs"] / 1e3
    e_bn = em["buffer_normal"]["electricity_abs"] / 1e3
    e_bi = em["buffer_internal"]["electricity_abs"] / 1e3

    return {
        "with_internal_enabled": True,
        "regions": by_region,
        # Exact complete-boundary totals (normal + internal!)
        "co2_controlled_total_kg": round(c_cn + c_ci, 6),
        "co2_buffer_total_kg": round(c_bn + c_bi, 6),
        "co2_whole_with_internal_kg": round(c_cn + c_ci + c_bn + c_bi, 6),
        "co2_internal_total_kg": round(c_ci + c_bi, 6),
        # Backward-comparable normal-only fields (for exact V4 vs V5 reconciliation!)
        "co2_micro_normal_kg": round(c_cn, 6),
        "co2_outside_normal_kg": round(c_bn, 6),
        "co2_whole_normal_only_kg": round(c_cn + c_bn, 6),
        # Electricity complete-boundary totals
        "elec_controlled_total_kwh": round(e_cn + e_ci, 6),
        "elec_whole_with_internal_kwh": round(e_cn + e_ci + e_bn + e_bi, 6),
        "elec_internal_total_kwh": round(e_ci + e_bi, 6),
        "elec_whole_normal_only_kwh": round(e_cn + e_bn, 6),
        # Pollutants & traffic totals (with internal)
        "nox_whole_with_internal_g": round(sum(em[b]["NOx_abs"] for b in buckets) / 1e3, 4),
        "pmx_whole_with_internal_g": round(sum(em[b]["PMx_abs"] for b in buckets) / 1e3, 4),
        "vkt_controlled_total_km": round((tr["controlled_normal"]["vkt_m"] + tr["controlled_internal"]["vkt_m"]) / 1e3, 4),
        "vkt_whole_with_internal_km": round(sum(tr[b]["vkt_m"] for b in buckets) / 1e3, 4),
        "wait_whole_with_internal_veh_s": round(sum(tr[b]["wait_s"] for b in buckets), 2),
        "timeloss_whole_with_internal_veh_s": round(sum(tr[b]["tl_s"] for b in buckets), 2),
        "micro_left_veh": int(round(tr["controlled_normal"]["left"])),
    }


def run_single_stage8(job: dict[str, Any]) -> dict[str, Any]:
    """Execute one 100%-scale SUMO run with complete internal-lane, queue, and actuated-loop telemetry."""
    import traci
    import traci.constants as tc_const

    repo = Path(job["repo_root"]).resolve()
    sumo_bin = Path(job["sumo_bin"]).resolve()
    s12 = load_frozen_stage1_2(repo)

    out_dir = Path(job["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    summary_path = out_dir / "run_summary_v5.json"
    if summary_path.exists() and not job.get("force", False):
        try:
            cached = json.loads(summary_path.read_text(encoding="utf-8"))
            if (
                cached.get("stage8_schema") == 1
                and float((cached.get("reconciliation") or {}).get("co2_rel_diff", 1.0)) < 0.005
                and float((cached.get("reconciliation") or {}).get("elec_rel_diff", 0.0)) < 0.005
            ):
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
    export_fig1_trace = bool(job.get("export_fig1_trace", False))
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
    extra_sumo_args = list(job.get("extra_sumo_args") or [])

    # CRITICAL FIX (V5): withInternal="true" on BOTH emissions & traffic edgeData!
    ed_add_xml.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em" type="emissions" file="{ed_em_xml}" begin="{eval_begin}" end="{end_s}" withInternal="true" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr" file="{ed_tr_xml}" begin="{eval_begin}" end="{end_s}" withInternal="true" excludeEmpty="true"/>\n'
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
    for extra_af in (job.get("extra_additional_files") or []):
        ep = Path(extra_af)
        add_files.append(str((ep if ep.is_absolute() else (repo / ep)).resolve()))
    add_files.append(str(ed_add_xml))

    controlled_edges = set(job["controlled_edges"])
    controlled_internal_edges, tls_specs = parse_net_topology_and_tls(cfg_path, add_files, controlled_edges)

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
    if extra_sumo_args:
        sumo_cmd.extend(extra_sumo_args)

    lookahead_m = 350.0 if strategy.startswith("eco_glosa_") else 240.0
    lag_steps = max(0, int(round(react_lag_s / dt)))

    t0 = time.monotonic()
    label = f"s8_{os.getpid()}_{int(t0 * 1000) % 1000000}"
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
    controlled_tls_ids: set[str] = set()
    for tls_id in conn.trafficlight.getIDList():
        try:
            logics = conn.trafficlight.getAllProgramLogics(tls_id)
            if logics:
                cur_prog = conn.trafficlight.getProgram(tls_id)
                active_lg = next((lg for lg in logics if lg.programID == cur_prog), logics[0])
                tls_phases_cache[tls_id] = [(float(p.duration), str(p.state)) for p in active_lg.phases]
        except Exception:
            pass
        links = conn.trafficlight.getControlledLinks(tls_id)
        for idx, group in enumerate(links):
            for c_item in group:
                if len(c_item) >= 2 and c_item[0] in controlled_lanes:
                    tls_lane_map[c_item[0]].append((tls_id, idx, c_item[1]))
                    controlled_tls_ids.add(tls_id)

    def estimate_phase_timing(tls_id: str, tls_idx: int, cur_st: str, now_s: float) -> tuple[float, float]:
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
        phase_idx_start: int = -1
        end_s: float = 0.0
        init_stopped: set[str] | None = None
        init_n: int = 0
        crossings: list[tuple[float, str, bool]] | None = None
        ds_blocked: int = 0
        steps: int = 0

    active_ep: dict[str, GreenEp] = {}
    last_green_start: dict[str, float] = {}
    finished_eps: list[dict[str, Any]] = []
    prev_on_lane: dict[str, set[str]] = defaultdict(set)

    # Direct actuated TLS phase-level termination tracking (exact gap-out vs max-out!)
    tls_cur_phase: dict[str, int] = {}
    tls_phase_start: dict[str, float] = {}
    act_phase_events: list[dict[str, Any]] = []

    mode_counts: dict[str, int] = defaultdict(int)
    commanded: set[str] = set()
    equipped_seen: set[str] = set()
    complied_seen: set[str] = set()
    vcls_cache: dict[str, str] = {}
    vparam_cache: dict[str, tuple[float, float, float]] = {}
    cmd_delay_q: dict[str, deque[float | None]] = {}
    leakage = 0

    sub_vars = [
        tc_const.VAR_SPEED,
        tc_const.VAR_CO2EMISSION,
        tc_const.VAR_NOXEMISSION,
        tc_const.VAR_ELECTRICITYCONSUMPTION,
        tc_const.VAR_ROAD_ID,
    ]
    cls_co2_mg: dict[str, float] = defaultdict(float)
    cls_nox_mg: dict[str, float] = defaultdict(float)
    cls_elec_wh: dict[str, float] = defaultdict(float)
    cls_veh_s: dict[str, float] = defaultdict(float)
    cls_vkt_m: dict[str, float] = defaultdict(float)
    cls_ids_eval: dict[str, set[str]] = defaultdict(set)
    reg_live_co2_mg: dict[str, float] = defaultdict(float)
    reg_live_elec_wh: dict[str, float] = defaultdict(float)
    bev_ids: set[str] = set()
    step_elec_kw: list[float] = []
    step_whole_halting: list[int] = []
    step_ctrl_halting: list[int] = []
    pc_traj_1hz: dict[str, list[float]] = defaultdict(list) if score_movestar else {}

    # Optional Fig 1 real-data microscopic trace (e.g. 07:10-07:20 window = [25800, 26400])
    trace_begin = float(job.get("trace_begin", 25800.0))
    trace_end = float(job.get("trace_end", 26400.0))
    fig1_trace_veh: list[list[Any]] = []
    fig1_trace_tls: list[list[Any]] = []
    last_mode_by_vid: dict[str, str] = {}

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
                last_mode_by_vid.pop(vid, None)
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
                    last_mode_by_vid.pop(vid, None)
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
                        v_cmd, mtag = compute_eco_speed_stage8(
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
                    last_mode_by_vid[vid] = mtag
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
                all_subs = conn.vehicle.getAllSubscriptionResults()
                is_1hz = score_movestar and (abs(sim_t - round(sim_t)) < 1e-6)
                elec_wh_s_sum = 0.0
                n_halt_whole = 0
                n_halt_ctrl = 0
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
                    rid = str(sv[tc_const.VAR_ROAD_ID])
                    if rid.startswith(":"):
                        reg_key = "controlled_internal" if rid in controlled_internal_edges else "buffer_internal"
                    else:
                        reg_key = "controlled_normal" if rid in controlled_edges else "buffer_normal"

                    if spd < 0.1:
                        n_halt_whole += 1
                        if reg_key in ("controlled_normal", "controlled_internal"):
                            n_halt_ctrl += 1

                    if co2_mgs > -1e8:
                        cls_co2_mg[bucket] += co2_mgs * dt
                        reg_live_co2_mg[reg_key] += co2_mgs * dt
                    if nox_mgs > -1e8:
                        cls_nox_mg[bucket] += nox_mgs * dt
                    if elec_whs > -1e8:
                        cls_elec_wh[bucket] += elec_whs * dt
                        reg_live_elec_wh[reg_key] += elec_whs * dt
                        if vid in bev_ids:
                            elec_wh_s_sum += elec_whs
                    cls_veh_s[bucket] += dt
                    cls_vkt_m[bucket] += max(0.0, spd) * dt
                    cls_ids_eval[bucket].add(vid)
                    if is_1hz and bucket == "passenger":
                        pc_traj_1hz[vid].append(max(0.0, spd))

                step_elec_kw.append(elec_wh_s_sum * 3.6)
                step_whole_halting.append(n_halt_whole)
                step_ctrl_halting.append(n_halt_ctrl)

                # Direct actuated TLS phase-duration & termination classification
                for tid in controlled_tls_ids:
                    try:
                        pi = int(conn.trafficlight.getPhase(tid))
                    except Exception:
                        continue
                    if tid not in tls_cur_phase:
                        tls_cur_phase[tid] = pi
                        tls_phase_start[tid] = sim_t - dt
                    elif tls_cur_phase[tid] != pi:
                        old_pi = tls_cur_phase[tid]
                        dur_real = (sim_t - dt) - tls_phase_start[tid]
                        spec = tls_specs.get(tid)
                        if spec and 0 <= old_pi < len(spec["phases"]):
                            ph_sp = spec["phases"][old_pi]
                            st_str = ph_sp["state"]
                            is_green_ph = ("G" in st_str or "g" in st_str) and ("y" not in st_str and "Y" not in st_str and "u" not in st_str)
                            if is_green_ph and spec["type"] == "actuated" and ph_sp["maxDur"] > ph_sp["minDur"] + 0.5:
                                if dur_real >= ph_sp["maxDur"] - 0.5:
                                    term = "max_out"
                                elif dur_real <= ph_sp["minDur"] + 0.5:
                                    term = "min_green_end"
                                else:
                                    term = "early_gap_out"
                                act_phase_events.append({
                                    "tls_id": tid,
                                    "phase_idx": old_pi,
                                    "real_dur_s": round(dur_real, 2),
                                    "min_dur_s": ph_sp["minDur"],
                                    "max_dur_s": ph_sp["maxDur"],
                                    "termination": term,
                                })
                        tls_cur_phase[tid] = pi
                        tls_phase_start[tid] = sim_t - dt

                # Optional Fig. 1 real-data microscopic trajectory & signal trace
                if export_fig1_trace and trace_begin <= sim_t <= trace_end:
                    for eid in controlled_edges:
                        for vid in conn.edge.getLastStepVehicleIDs(eid):
                            fig1_trace_veh.append([
                                round(sim_t, 1),
                                vid,
                                eid,
                                round(float(conn.vehicle.getLanePosition(vid)), 2),
                                round(float(conn.vehicle.getSpeed(vid)), 2),
                                last_mode_by_vid.get(vid, "native"),
                            ])
                    for tid in sorted(controlled_tls_ids):
                        fig1_trace_tls.append([
                            round(sim_t, 1),
                            tid,
                            int(conn.trafficlight.getPhase(tid)),
                            conn.trafficlight.getRedYellowGreenState(tid),
                        ])

                # Four-channel (G, T, L4, h_late, Qx + end gap) green episode measurements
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
                            pi_now = int(conn.trafficlight.getPhase(tls_id))
                            active_ep[lid] = GreenEp(
                                tls_id, eid, lid, sim_t - dt, phase_idx_start=pi_now,
                                init_stopped=stopped, init_n=len(stopped), crossings=[],
                            )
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
                        cyc_T = None
                        if lid in last_green_start:
                            c_diff = ep.start_s - last_green_start[lid]
                            if 20.0 <= c_diff <= 240.0:
                                cyc_T = round(c_diff, 2)
                        last_green_start[lid] = ep.start_s

                        cl = ep.crossings or []
                        it = sorted(t for (t, _, is_i) in cl if is_i)
                        at = sorted(t for (t, _, _) in cl)
                        lhw = [it[i] - it[i - 1] for i in range(4, len(it)) if 0.5 <= (it[i] - it[i - 1]) <= 6.0] if len(it) >= 6 else []
                        hl = float(np.mean(lhw)) if lhw else None
                        t4 = (it[3] - ep.start_s) if len(it) >= 4 else None
                        l4 = (t4 - 4.0 * hl) if (t4 is not None and hl is not None) else None
                        end_gap_s = round(ep.end_s - at[-1], 2) if at else None

                        # Phase maxDur check for this green episode
                        term_ep = "static_or_fixed"
                        spec = tls_specs.get(ep.tls_id)
                        green_dur = ep.end_s - ep.start_s
                        if spec and spec["type"] == "actuated" and 0 <= ep.phase_idx_start < len(spec["phases"]):
                            ph_sp = spec["phases"][ep.phase_idx_start]
                            if ph_sp["maxDur"] > ph_sp["minDur"] + 0.5:
                                if green_dur >= ph_sp["maxDur"] - 0.5:
                                    term_ep = "max_out"
                                elif green_dur <= ph_sp["minDur"] + 0.5:
                                    term_ep = "min_green_end"
                                else:
                                    term_ep = "early_gap_out"

                        finished_eps.append({
                            "tls_id": ep.tls_id,
                            "edge_id": ep.edge_id,
                            "lane_id": ep.lane_id,
                            "green_s": round(green_dur, 2),
                            "cycle_T_s": cyc_T,
                            "init_n": ep.init_n,
                            "total_x": len(at),
                            "init_x": len(it),
                            "t4": round(t4, 3) if t4 is not None else None,
                            "h_late": round(hl, 4) if hl is not None else None,
                            "L4": round(l4, 4) if l4 is not None else None,
                            "end_gap_s": end_gap_s,
                            "term_type": term_ep,
                            "ds_blk": round(ep.ds_blocked / max(ep.steps, 1), 3),
                        })
                    prev_on_lane[lid] = curr
    finally:
        try:
            conn.close()
        except Exception:
            pass

    # Wait for SUMO child process to flush edgeData XML buffers cleanly on shared NFS
    t_flush0 = time.monotonic()
    while time.monotonic() - t_flush0 < 15.0:
        ready = True
        for xp in (ed_em_xml, ed_tr_xml, stat_xml):
            if not xp.exists() or xp.stat().st_size < 32:
                ready = False
                break
            try:
                with xp.open("rb") as _fh:
                    _fh.seek(max(0, xp.stat().st_size - 64))
                    tail = _fh.read()
                if b"</meandata>" not in tail and b"</statistics>" not in tail:
                    ready = False
                    break
            except OSError:
                ready = False
                break
        if ready:
            break
        time.sleep(0.25)

    wall_s = round(time.monotonic() - t0, 2)

    stats: dict[str, Any] = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        stats = {
            t: dict(root.find(t).attrib)
            for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics")
            if root.find(t) is not None
        }

    # Complete tripinfo service breakdown (strictly separating finished vs unfinished trips!)
    n_fin = n_unfin = 0
    t_dur = t_wait = t_dep = t_tl = t_co2 = t_elec = t_len = t_len_fin = 0.0
    bus_fin_trips = bus_unfin_trips = pc_fin_trips = pc_unfin_trips = 0
    bus_fin_tl = bus_unfin_tl = bus_fin_dur = bus_unfin_dur = 0.0
    pc_fin_tl = pc_unfin_tl = pc_fin_dur = pc_unfin_dur = 0.0
    if tripinfo_xml.exists():
        for _, elem in ET.iterparse(str(tripinfo_xml), events=("end",)):
            if elem.tag == "tripinfo":
                is_fin = float(elem.attrib.get("arrival", -1.0)) >= 0.0
                if is_fin:
                    n_fin += 1
                else:
                    n_unfin += 1
                dur = float(elem.attrib.get("duration", 0.0))
                tl = float(elem.attrib.get("timeLoss", 0.0))
                rl = float(elem.attrib.get("routeLength", 0.0))
                vt = elem.attrib.get("vType", "").lower()
                vid_t = elem.attrib.get("id", "").lower()
                t_dur += dur
                t_wait += float(elem.attrib.get("waitingTime", 0.0))
                t_dep += float(elem.attrib.get("departDelay", 0.0))
                t_tl += tl
                t_len += rl
                if is_fin:
                    t_len_fin += rl
                if "bus" in vt or vid_t.startswith("bus") or "pt_" in vid_t:
                    if is_fin:
                        bus_fin_trips += 1
                        bus_fin_dur += dur
                        bus_fin_tl += tl
                    else:
                        bus_unfin_trips += 1
                        bus_unfin_dur += dur
                        bus_unfin_tl += tl
                elif "truck" not in vt and "hgv" not in vt and "deliv" not in vt and "lcv" not in vt:
                    if is_fin:
                        pc_fin_trips += 1
                        pc_fin_dur += dur
                        pc_fin_tl += tl
                    else:
                        pc_unfin_trips += 1
                        pc_unfin_dur += dur
                        pc_unfin_tl += tl
                em = elem.find("emissions")
                if em is not None:
                    t_co2 += float(em.attrib.get("CO2_abs", 0.0))
                    t_elec += float(em.attrib.get("electricity_abs", 0.0))
                elem.clear()

    part = parse_edgedata_4way(ed_em_xml, ed_tr_xml, controlled_edges, controlled_internal_edges)

    # Exact XML-withInternal vs Live-TraCI 0.5-s reconciliation check!
    live_co2_total_kg = sum(cls_co2_mg.values()) / 1e6
    live_elec_total_kwh = sum(cls_elec_wh.values()) / 1e3
    xml_co2 = part["co2_whole_with_internal_kg"]
    xml_elec = part["elec_whole_with_internal_kwh"]
    co2_reconcile_rel = abs(xml_co2 - live_co2_total_kg) / max(abs(xml_co2), 1e-6)
    elec_reconcile_rel = abs(xml_elec - live_elec_total_kwh) / max(abs(xml_elec), 1e-6) if abs(xml_elec) > 0.1 else 0.0

    # On-board aggregate fleet electric power demand (kW; explicitly NOT distribution grid load!)
    onboard_elec_kw: dict[str, float] | None = None
    if step_elec_kw:
        arr_kw = np.asarray(step_elec_kw, dtype=np.float64)
        win5 = max(1, int(round(300.0 / dt)))
        if arr_kw.size >= win5:
            csum = np.cumsum(np.insert(arr_kw, 0, 0.0))
            peak_5m = float(np.max((csum[win5:] - csum[:-win5]) / float(win5)))
        else:
            peak_5m = float(np.mean(arr_kw))
        onboard_elec_kw = {
            "mean_kw": round(float(np.mean(arr_kw)), 3),
            "p95_kw": round(float(np.percentile(arr_kw, 95)), 3),
            "max_kw": round(float(np.max(arr_kw)), 3),
            "peak_5min_kw": round(peak_5m, 3),
            "positive_mean_kw": round(float(np.mean(np.maximum(arr_kw, 0.0))), 3),
            "regen_kwh": round(float(-np.sum(np.minimum(arr_kw, 0.0)) * dt / 3600.0), 4),
            "net_kwh_from_kw": round(float(np.sum(arr_kw) * dt / 3600.0), 4),
        }

    # True on-road halting/queue telemetry (distinct from insertion backlog!)
    arr_hw = np.asarray(step_whole_halting, dtype=np.float64) if step_whole_halting else np.zeros(1)
    arr_hc = np.asarray(step_ctrl_halting, dtype=np.float64) if step_ctrl_halting else np.zeros(1)
    onroad_queue = {
        "whole_mean_halting_veh": round(float(np.mean(arr_hw)), 2),
        "whole_p95_halting_veh": round(float(np.percentile(arr_hw, 95)), 2),
        "whole_max_halting_veh": int(np.max(arr_hw)),
        "whole_halting_veh_h": round(float(np.sum(arr_hw) * dt / 3600.0), 3),
        "ctrl_mean_halting_veh": round(float(np.mean(arr_hc)), 2),
        "ctrl_p95_halting_veh": round(float(np.percentile(arr_hc, 95)), 2),
        "ctrl_max_halting_veh": int(np.max(arr_hc)),
        "ctrl_halting_veh_h": round(float(np.sum(arr_hc) * dt / 3600.0), 3),
    }

    # In-process 1-Hz EPA MOVES (MOVESTAR v1.4)
    movestar_res: dict[str, Any] | None = None
    if score_movestar and ms_mod is not None:
        t_ms = time.monotonic()
        tot_ems = np.zeros(7, dtype=np.float64)
        n_scored = n_vehs_1hz = 0
        for spds in pc_traj_1hz.values():
            if len(spds) >= 3:
                tot_ems += score_movestar_1hz_array(ms_mod, np.asarray(spds, dtype=np.float64), veh_type=2)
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

    # Direct actuated termination telemetry summary
    n_act_ev = len(act_phase_events)
    n_early_go = sum(1 for e in act_phase_events if e["termination"] == "early_gap_out")
    n_min_end = sum(1 for e in act_phase_events if e["termination"] == "min_green_end")
    n_max_out = sum(1 for e in act_phase_events if e["termination"] == "max_out")
    n_qep_early = sum(1 for e in qeps if e["term_type"] in ("early_gap_out", "min_green_end"))
    n_qep_act = sum(1 for e in qeps if e["term_type"] in ("early_gap_out", "min_green_end", "max_out"))

    vstats = stats.get("vehicles", {})
    bus_all_trips = bus_fin_trips + bus_unfin_trips
    pc_all_trips = pc_fin_trips + pc_unfin_trips
    res: dict[str, Any] = {
        "stage8_schema": 1,
        "frozen_stage1_2_sha256": FROZEN_STAGE1_2_SHA256,
        "corridor_id": job["corridor_id"],
        "panel": job.get("panel", ""),
        "signal_mode": job.get("signal_mode", "native"),
        "behavior": job.get("behavior", "F"),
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
        # Service conservation ledger (renamed honestly!)
        "service_ledger": {
            "loaded": int(vstats.get("loaded", -1)),
            "inserted": int(vstats.get("inserted", -1)),
            "arrived": n_fin,
            "running_end": int(vstats.get("running", -1)),
            "waiting_insert_end": int(vstats.get("waiting", -1)),
            "collisions": int(stats.get("safety", {}).get("collisions", -1)),
            "teleports": int(stats.get("teleports", {}).get("total", -1)),
            "emergency_stops": int(stats.get("safety", {}).get("emergencyStops", -1)),
            "completed_vkt_km": round(t_len_fin / 1000.0, 3),
            "all_trips_vkt_km": round(t_len / 1000.0, 3),
        },
        # Backward-compat top-level aliases
        "waiting_insert_end": int(vstats.get("waiting", -1)),
        "collisions": int(stats.get("safety", {}).get("collisions", -1)),
        "teleports": int(stats.get("teleports", {}).get("total", -1)),
        "onroad_queue": onroad_queue,
        "mode_counts": dict(mode_counts),
        "partition_4way": part,
        "reconciliation": {
            "xml_with_internal_co2_kg": xml_co2,
            "live_traci_co2_kg": round(live_co2_total_kg, 6),
            "co2_rel_diff": round(co2_reconcile_rel, 6),
            "xml_with_internal_elec_kwh": xml_elec,
            "live_traci_elec_kwh": round(live_elec_total_kwh, 6),
            "elec_rel_diff": round(elec_reconcile_rel, 6),
            "live_co2_by_region_kg": {k: round(v / 1e6, 6) for k, v in reg_live_co2_mg.items()},
            "live_elec_by_region_kwh": {k: round(v / 1e3, 6) for k, v in reg_live_elec_wh.items()},
        },
        "by_vclass": by_vclass,
        "onboard_fleet_power_kw": onboard_elec_kw,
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
            "pc_trips_all": pc_all_trips,
            "pc_trips_finished": pc_fin_trips,
            "pc_trips_unfinished": pc_unfin_trips,
            "pc_timeloss_all_s": round(pc_fin_tl + pc_unfin_tl, 2),
            "pc_timeloss_finished_s": round(pc_fin_tl, 2),
            "bus_trips_all": bus_all_trips,
            "bus_trips_finished": bus_fin_trips,
            "bus_trips_unfinished": bus_unfin_trips,
            "bus_timeloss_all_s": round(bus_fin_tl + bus_unfin_tl, 2),
            "bus_timeloss_finished_s": round(bus_fin_tl, 2),
            "bus_timeloss_per_fin_trip_s": round(bus_fin_tl / bus_fin_trips, 3) if bus_fin_trips > 0 else None,
            "bus_timeloss_per_all_trip_s": round((bus_fin_tl + bus_unfin_tl) / bus_all_trips, 3) if bus_all_trips > 0 else None,
        },
        "four_channel_signal": {
            "n_eps": len(finished_eps),
            "n_queued_open": len(qeps),
            "G_s": m_f(qeps, "green_s"),
            "G_all_s": m_f(finished_eps, "green_s"),
            "T_cycle_s": m_f(qeps, "cycle_T_s"),
            "T_cycle_all_s": m_f(finished_eps, "cycle_T_s"),
            "t4_s": m_f(qeps, "t4"),
            "h_late_s": m_f(qeps, "h_late"),
            "L4_s": m_f(qeps, "L4"),
            "Qx": m_f(qeps, "total_x"),
            "Allx": m_f(finished_eps, "total_x"),
            "end_gap_s": m_f(qeps, "end_gap_s"),
            "act_phase_total": n_act_ev,
            "act_early_gap_out_count": n_early_go,
            "act_min_green_end_count": n_min_end,
            "act_max_out_count": n_max_out,
            "act_early_termination_frac": round((n_early_go + n_min_end) / n_act_ev, 4) if n_act_ev > 0 else None,
            "qep_act_total": n_qep_act,
            "qep_early_termination_count": n_qep_early,
            "qep_early_termination_frac": round(n_qep_early / n_qep_act, 4) if n_qep_act > 0 else None,
        },
    }
    if mpc_mgr is not None:
        res["mpc_stats"] = {
            "n_solves": mpc_mgr.n_solves,
            "n_cache_hits": mpc_mgr.n_cache_hits,
            "n_failures": mpc_mgr.n_failures,
            "n_native_yield": mpc_mgr.n_native_yield,
        }

    if export_fig1_trace:
        trace_path = out_dir / "fig1_trace.json.gz"
        with gzip.open(trace_path, "wt", encoding="utf-8") as fh:
            json.dump({
                "corridor_id": job["corridor_id"],
                "strategy": strategy,
                "seed": seed,
                "trace_window": [trace_begin, trace_end],
                "controlled_edges": sorted(controlled_edges),
                "controlled_tls_ids": sorted(controlled_tls_ids),
                "veh_cols": ["t", "vid", "edge_id", "pos_m", "speed_mps", "mode_tag"],
                "veh_rows": fig1_trace_veh,
                "tls_cols": ["t", "tls_id", "phase_idx", "state"],
                "tls_rows": fig1_trace_tls,
            }, fh)
        res["fig1_trace_path"] = str(trace_path)

    tmp_path = out_dir / "run_summary_v5.json.tmp"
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


def _worker_call(job: dict[str, Any]) -> dict[str, Any]:
    return run_single_stage8(job)


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 8 V5 sharded microscopic complete-boundary runner")
    ap.add_argument("--jobs-json", required=True, help="JSON list of job dicts")
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--out-root", required=True)
    ap.add_argument("--shard-index", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--receipt-dir", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    out_root = Path(args.out_root).resolve()
    jobs_raw = json.loads(Path(args.jobs_json).read_text(encoding="utf-8"))
    if isinstance(jobs_raw, dict):
        jobs_raw = jobs_raw["jobs"]

    my_jobs = []
    for idx, j in enumerate(jobs_raw):
        if (idx % args.num_shards) != args.shard_index:
            continue
        jj = dict(j)
        jj["repo_root"] = str(repo)
        jj["sumo_bin"] = str(args.sumo_bin)
        if not Path(jj["output_dir"]).is_absolute():
            jj["output_dir"] = str((out_root / jj["output_dir"]).resolve())
        if args.force:
            jj["force"] = True
        my_jobs.append(jj)

    print(
        f"[Stage8] Shard {args.shard_index}/{args.num_shards}: {len(my_jobs)}/{len(jobs_raw)} jobs (workers={args.workers})",
        flush=True,
    )
    t0 = time.monotonic()
    done = cached = failed = 0
    errors: list[dict[str, str]] = []
    max_reconcile_diff = 0.0

    with ProcessPoolExecutor(max_workers=max(1, min(args.workers, max(1, len(my_jobs))))) as ex:
        futs = {ex.submit(_worker_call, j): j for j in my_jobs}
        for fut in as_completed(futs):
            j = futs[fut]
            try:
                r = fut.result()
                st = r.get("status", "ok")
                if st == "cached":
                    cached += 1
                else:
                    done += 1
                res = r["result"]
                rd = float((res.get("reconciliation") or {}).get("co2_rel_diff", 0.0))
                if rd > max_reconcile_diff:
                    max_reconcile_diff = rd
                tot = done + cached + failed
                if tot <= 10 or tot % 20 == 0 or tot == len(my_jobs):
                    p4 = res["partition_4way"]
                    fc = res["four_channel_signal"]
                    print(
                        f"  [{tot:04d}/{len(my_jobs):04d}] {j.get('panel','')} {j['corridor_id']} "
                        f"{j['strategy']:21s} s={j['seed']} | co2_int={p4['co2_whole_with_internal_kg']:.1f} "
                        f"(norm={p4['co2_whole_normal_only_kg']:.1f}, diff={rd*100:.3f}%) "
                        f"halt_max={res['onroad_queue']['whole_max_halting_veh']} "
                        f"we={res['waiting_insert_end']} G={fc['G_s']} T={fc['T_cycle_s']} "
                        f"ego={fc['act_early_termination_frac']} ({st})",
                        flush=True,
                    )
            except Exception as exc:
                failed += 1
                errors.append({"job_id": j.get("job_id", str(j.get("output_dir"))), "error": repr(exc)})
                print(f"  [FAIL] {j.get('corridor_id')} {j.get('strategy')} s={j.get('seed')}: {exc}", flush=True)

    receipt = {
        "shard_index": args.shard_index,
        "num_shards": args.num_shards,
        "n_assigned": len(my_jobs),
        "done": done,
        "cached": cached,
        "failed": failed,
        "max_xml_vs_traci_co2_rel_diff": round(max_reconcile_diff, 6),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "errors": errors,
    }
    rdir = Path(args.receipt_dir) if args.receipt_dir else (out_root / "_shard_receipts")
    rdir.mkdir(parents=True, exist_ok=True)
    rpath = rdir / f"receipt_shard_{args.shard_index:03d}_of_{args.num_shards:03d}.json"
    rpath.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(f"[Stage8] Shard {args.shard_index}/{args.num_shards} complete: {json.dumps(receipt)}", flush=True)
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
