#!/usr/bin/env python3
"""Stage 1 (T107, v2): Fast, Protocol-Compliant 100%-Scale Real-Corridor Controller Benchmark,
HBEFA 4.2 Fleet/Electrification Accounting, and Three-Channel Signalized Capacity Decomposition.

Key upgrades over v1:
  - Uses verified SUMO 1.25.0 HBEFA4.2 classes (incl. RT_gt14-20t_Euro-VI_A-C, LCV_diesel_N1-III_Euro-6ab, PC_BEV).
  - Supports deterministic Berlin KBA 2022 official fleet mix + 0/25/50/100% BEV electrification profiles.
  - Uses SUMO native edgeData (type="emissions" + traffic) & tripinfo over [eval_begin, end] for exact
    motion-step mass accounting (eliminates TraCI insertion/arrival snapshot bias & 50x faster).
  - Queries TraCI vehicle state ONLY on controlled_edges (zero out-of-region leakage, <1s TraCI overhead/hr).
  - Fixes stop-line crossing detection to exclude intra-edge lane changes.
  - Supports exact phase7 SPEC.md causal MPC pair + SPaT GLOSA pair.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, minimize
import traci


# --- Official Berlin KBA / Senate Drucksache 19/12804 (10.08.2022, N=1,228,393 PC) HBEFA4.2 Fleet Mix ---
# Euro 1-3 petrol/diesel grouped conservatively into Euro-4 (lowest verified HBEFA4 class in SUMO 1.25.0 probe)
# Hybrid & LPG/CNG mapped to Euro-6 petrol; exact shares sum to 1.0000.
FLEET_PROFILES: dict[str, list[tuple[float, str]]] = {
    "reference_euro6_petrol": [
        (1.0000, "HBEFA4/PC_petrol_Euro-6ab"),
    ],
    "berlin_2022_official": [
        (0.2872, "HBEFA4/PC_petrol_Euro-4"),     # Petrol Euro 1-4 (0.84+4.51+2.86+20.51 = 28.72%)
        (0.1436, "HBEFA4/PC_petrol_Euro-5"),     # Petrol Euro 5 (14.36%)
        (0.2000, "HBEFA4/PC_petrol_Euro-6ab"),   # Petrol Euro 6a/b/c + Hybrid/LPG/CNG split
        (0.1398, "HBEFA4/PC_petrol_Euro-6d"),    # Petrol Euro 6d + newer Hybrid
        (0.0498, "HBEFA4/PC_diesel_Euro-4"),     # Diesel Euro 1-4 (0.02+0.20+1.18+3.58 = 4.98%)
        (0.0601, "HBEFA4/PC_diesel_Euro-5"),     # Diesel Euro 5 (6.01%)
        (0.0618, "HBEFA4/PC_diesel_Euro-6ab"),   # Diesel Euro 6a/b/c (60% of 10.30%)
        (0.0412, "HBEFA4/PC_diesel_Euro-6d"),    # Diesel Euro 6d (40% of 10.30%)
        (0.0165, "HBEFA4/PC_BEV"),               # Registered BEV (1.58% + Elektro 30xx)
    ],
    "berlin_2030_bev25": [
        (0.2191, "HBEFA4/PC_petrol_Euro-4"),
        (0.1095, "HBEFA4/PC_petrol_Euro-5"),
        (0.1525, "HBEFA4/PC_petrol_Euro-6ab"),
        (0.1066, "HBEFA4/PC_petrol_Euro-6d"),
        (0.0380, "HBEFA4/PC_diesel_Euro-4"),
        (0.0458, "HBEFA4/PC_diesel_Euro-5"),
        (0.0471, "HBEFA4/PC_diesel_Euro-6ab"),
        (0.0314, "HBEFA4/PC_diesel_Euro-6d"),
        (0.2500, "HBEFA4/PC_BEV"),
    ],
    "berlin_2035_bev50": [
        (0.1460, "HBEFA4/PC_petrol_Euro-4"),
        (0.0730, "HBEFA4/PC_petrol_Euro-5"),
        (0.1017, "HBEFA4/PC_petrol_Euro-6ab"),
        (0.0711, "HBEFA4/PC_petrol_Euro-6d"),
        (0.0253, "HBEFA4/PC_diesel_Euro-4"),
        (0.0306, "HBEFA4/PC_diesel_Euro-5"),
        (0.0314, "HBEFA4/PC_diesel_Euro-6ab"),
        (0.0209, "HBEFA4/PC_diesel_Euro-6d"),
        (0.5000, "HBEFA4/PC_BEV"),
    ],
    "bev_only": [
        (1.0000, "HBEFA4/PC_BEV"),
    ],
}


def deterministic_u01(key: str) -> float:
    h = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") / float(1 << 64)


def assign_passenger_emission_class(veh_id: str, profile_name: str, salt: str = "fleet_v1") -> str:
    table = FLEET_PROFILES[profile_name]
    if len(table) == 1:
        return table[0][1]
    u = deterministic_u01(f"{salt}:{veh_id}")
    acc = 0.0
    for share, cls in table:
        acc += share
        if u < acc:
            return cls
    return table[-1][1]


def deterministic_equipped(veh_id: str, penetration: float, salt: str) -> bool:
    if penetration >= 1.0:
        return True
    if penetration <= 0.0:
        return False
    return deterministic_u01(f"{salt}:{veh_id}") < penetration


# --- Kamal et al. (2013) Eq. (8) Causal Eco-MPC (aligned with phase7 SPEC.md) ---
B0, B1, B2, B3 = 0.1569, 0.0245, -7.415e-4, 5.975e-5
W_FUEL, W_ACCEL, W_SPEED = 110.0, 7.70, 0.30
HEADWAY, GAP_WEIGHT, GAP_ALPHA = 1.80, 0.016, 2.954
SPEED_FLOOR = 0.5


@dataclass(frozen=True)
class Obstacle:
    gap: float
    speed: float
    clearance: float
    kind: str


class FastEcoMPC:
    def __init__(self, steps: int = 40, dt: float = 0.5):
        self.steps = steps
        self.dt = dt
        row, col = np.indices((steps, steps))
        self.v_jac = dt * (col <= row)
        self.x_jac = dt**2 * np.where(col <= row, row - col + 0.5, 0.0)
        self.time = dt * np.arange(1, steps + 1)
        self.prev_u: dict[str, np.ndarray] = {}

    def objective(self, a: np.ndarray, v0: float, v_max: float, slope_rad: float, obstacles: tuple[Obstacle, ...]):
        v = v0 + self.v_jac @ a
        x = v0 * self.time + self.x_jac @ a
        denom = np.maximum(v, SPEED_FLOOR)
        fuel = B0 + B1 * v + B2 * v**2 + B3 * v**3
        econ = fuel / denom
        dfuel = B1 + 2.0 * B2 * v + 3.0 * B3 * v**2
        decon = dfuel / denom
        moving = v > SPEED_FLOOR
        decon[moving] -= fuel[moving] / (denom[moving] ** 2)
        g_acc = 9.81 * slope_rad

        cost = W_FUEL * econ**2 + 0.5 * W_ACCEL * (a + g_acc) ** 2 + 0.5 * W_SPEED * (v - v_max) ** 2
        dv = 2.0 * W_FUEL * econ * decon + W_SPEED * (v - v_max)
        dx = np.zeros(self.steps)

        for obs in obstacles:
            gap = obs.gap + obs.speed * self.time - x
            usable = gap - obs.clearance
            expo = -GAP_ALPHA * (usable / denom - HEADWAY)
            w = GAP_WEIGHT * np.exp(np.clip(expo, -60.0, 60.0))
            active = (expo > -60.0) & (expo < 60.0)
            dw_dv = np.where(active & moving, w * GAP_ALPHA * usable / (denom**2), 0.0)
            dw_dg = np.where(active, -w * GAP_ALPHA / denom, 0.0)
            err = HEADWAY * v + obs.clearance - gap
            cost += 0.5 * w * err**2
            dv += 0.5 * dw_dv * err**2 + w * err * HEADWAY
            dx -= 0.5 * dw_dg * err**2 - w * err

        grad = self.dt * (self.v_jac.T @ dv + self.x_jac.T @ dx + W_ACCEL * (a + g_acc))
        return float(self.dt * cost.sum()), grad

    def solve(
        self,
        veh_id: str,
        v0: float,
        v_max: float,
        accel: float,
        decel: float,
        slope_rad: float,
        obstacles: tuple[Obstacle, ...],
    ) -> float | None:
        if v_max <= 0.1 or v0 > v_max + 1e-5:
            return None
        mats = [self.v_jac]
        lb = [np.full(self.steps, -v0)]
        ub = [np.full(self.steps, v_max - v0)]
        for obs in obstacles:
            mats.append(self.x_jac)
            lb.append(np.full(self.steps, -np.inf))
            ub.append(obs.gap - obs.clearance + (obs.speed - v0) * self.time)
        A = np.vstack(mats)
        L = np.concatenate(lb)
        U = np.concatenate(ub)
        con = LinearConstraint(A, L, U)

        init = None
        if veh_id in self.prev_u:
            cand = np.empty(self.steps)
            cand[:-1] = self.prev_u[veh_id][1:]
            cand[-1] = 0.0
            cand = np.clip(cand, -decel, accel)
            val = A @ cand
            if float(min(np.min(val - L), np.min(U - val))) >= -1e-6:
                init = cand
        if init is None:
            init = np.zeros(self.steps)
            sp = v0
            for k in range(self.steps):
                init[k] = -min(decel, sp / self.dt)
                sp += init[k] * self.dt
            val = A @ init
            if float(min(np.min(val - L), np.min(U - val))) < -1e-6:
                return None

        res = minimize(
            lambda u: self.objective(u, v0, v_max, slope_rad, obstacles),
            init,
            method="SLSQP",
            jac=True,
            bounds=Bounds(-decel, accel),
            constraints=[con],
            options={"maxiter": 60, "ftol": 1e-5},
        )
        if not (res.success and np.isfinite(res.fun)):
            return None
        val = A @ res.x
        slack = float(min(np.min(val - L), np.min(U - val)))
        if slack < -1e-4:
            return None
        self.prev_u[veh_id] = res.x
        return float(np.clip(v0 + self.dt * res.x[0], 0.0, v_max))


# --- Closed-form SPaT GLOSA / Eco-Approach & Departure ---
def compute_spat_glosa_speed(
    v_now: float,
    v_max: float,
    dt: float,
    dist_m: float,
    state: str,
    rem_s: float,
    leader_gap_s: float | None,
    protected: bool,
    eco_accel_cap: float = 1.30,
    min_glide_mps: float = 3.0,
    protect_dist_m: float = 90.0,
) -> tuple[float | None, str]:
    if state in ("o", "O", "s"):
        return None, "signal_off_native"

    if state in ("r", "y", "Y", "u"):
        if dist_m <= 15.0:
            return None, "close_red_native"
        t_target = max(rem_s + 1.5, 1.0)
        v_glide = dist_m / t_target
        if v_glide < min_glide_mps:
            v_cmd = max(min_glide_mps, v_now - 1.2 * dt)
            return min(v_cmd, v_max), "red_glide_floor"
        if v_glide <= v_max:
            dv = float(np.clip(v_glide - v_now, -1.5 * dt, eco_accel_cap * dt))
            return float(np.clip(v_now + dv, min_glide_mps, v_max)), "red_glide_optimal"
        return None, "red_fast_native"

    if state in ("G", "g"):
        if protected:
            if dist_m <= protect_dist_m:
                return None, "green_discharge_protected_native"
            if dist_m <= 160.0 and leader_gap_s is not None and leader_gap_s < 3.5:
                return None, "green_gapout_protected_native"

        t_clear = dist_m / max(v_max, 1.0)
        if t_clear <= max(rem_s - 0.5, 0.0):
            v_cmd = min(v_max, v_now + eco_accel_cap * dt)
            return float(v_cmd), "green_eco_departure"
        else:
            if protected and dist_m <= protect_dist_m:
                return None, "green_late_protected_native"
            v_cmd = max(min_glide_mps, v_now - 1.0 * dt)
            return float(min(v_cmd, v_max)), "green_tail_glide"

    return None, "unknown_native"


def parse_edgedata_partition(
    em_xml: Path,
    tr_xml: Path,
    controlled_edges: set[str],
) -> dict:
    """Parse native SUMO edgeData (emissions + traffic) into exact mutually exclusive micro vs outside sums."""
    acc = {
        "micro": defaultdict(float),
        "outside": defaultdict(float),
        "n_edges_micro": 0,
        "n_edges_outside": 0,
    }
    if em_xml.exists():
        root = ET.parse(em_xml).getroot()
        for edge in root.findall(".//edge"):
            eid = edge.attrib["id"]
            bucket = "micro" if eid in controlled_edges else "outside"
            acc[f"n_edges_{bucket}"] += 1
            for field in ("CO2_abs", "fuel_abs", "electricity_abs", "NOx_abs", "PMx_abs"):
                acc[bucket][field] += float(edge.attrib.get(field, 0.0))

    tr_acc = {
        "micro": defaultdict(float),
        "outside": defaultdict(float),
    }
    if tr_xml.exists():
        root = ET.parse(tr_xml).getroot()
        for edge in root.findall(".//edge"):
            eid = edge.attrib["id"]
            bucket = "micro" if eid in controlled_edges else "outside"
            entered = float(edge.attrib.get("entered", 0.0))
            left = float(edge.attrib.get("left", 0.0))
            departed = float(edge.attrib.get("departed", 0.0))
            arrived = float(edge.attrib.get("arrived", 0.0))
            sampled_s = float(edge.attrib.get("sampledSeconds", 0.0))
            speed = float(edge.attrib.get("speed", 0.0))
            waiting_s = float(edge.attrib.get("waitingTime", 0.0))
            timeloss_s = float(edge.attrib.get("timeLoss", 0.0))
            tr_acc[bucket]["sampled_veh_s"] += sampled_s
            tr_acc[bucket]["est_vkt_m"] += sampled_s * max(speed, 0.0)
            tr_acc[bucket]["waiting_veh_s"] += waiting_s
            tr_acc[bucket]["timeloss_veh_s"] += timeloss_s
            tr_acc[bucket]["entered"] += entered
            tr_acc[bucket]["left"] += left
            tr_acc[bucket]["departed"] += departed
            tr_acc[bucket]["arrived"] += arrived

    # SUMO HBEFA4 edgeData units: CO2_abs in mg, fuel_abs in mg, electricity_abs in Wh, NOx/PMx in mg
    co2_micro_kg = acc["micro"]["CO2_abs"] / 1e6
    co2_outside_kg = acc["outside"]["CO2_abs"] / 1e6
    elec_micro_kwh = acc["micro"]["electricity_abs"] / 1e3
    elec_outside_kwh = acc["outside"]["electricity_abs"] / 1e3

    return {
        "co2_micro_kg": round(co2_micro_kg, 6),
        "co2_outside_kg": round(co2_outside_kg, 6),
        "co2_whole_kg": round(co2_micro_kg + co2_outside_kg, 6),
        "fuel_micro_kg": round(acc["micro"]["fuel_abs"] / 1e6, 6),
        "fuel_outside_kg": round(acc["outside"]["fuel_abs"] / 1e6, 6),
        "electricity_micro_kwh": round(elec_micro_kwh, 6),
        "electricity_outside_kwh": round(elec_outside_kwh, 6),
        "electricity_whole_kwh": round(elec_micro_kwh + elec_outside_kwh, 6),
        "nox_micro_g": round(acc["micro"]["NOx_abs"] / 1e3, 4),
        "nox_outside_g": round(acc["outside"]["NOx_abs"] / 1e3, 4),
        "pmx_micro_g": round(acc["micro"]["PMx_abs"] / 1e3, 4),
        "pmx_outside_g": round(acc["outside"]["PMx_abs"] / 1e3, 4),
        "vkt_micro_km": round(tr_acc["micro"]["est_vkt_m"] / 1e3, 4),
        "vkt_outside_km": round(tr_acc["outside"]["est_vkt_m"] / 1e3, 4),
        "vht_micro_h": round(tr_acc["micro"]["sampled_veh_s"] / 3600.0, 4),
        "vht_outside_h": round(tr_acc["outside"]["sampled_veh_s"] / 3600.0, 4),
        "waiting_micro_veh_s": round(tr_acc["micro"]["waiting_veh_s"], 2),
        "waiting_outside_veh_s": round(tr_acc["outside"]["waiting_veh_s"], 2),
        "timeloss_micro_veh_s": round(tr_acc["micro"]["timeloss_veh_s"], 2),
        "timeloss_outside_veh_s": round(tr_acc["outside"]["timeloss_veh_s"], 2),
        "micro_entered_veh": int(round(tr_acc["micro"]["entered"])),
        "micro_left_veh": int(round(tr_acc["micro"]["left"])),
        "n_edges_micro": acc["n_edges_micro"],
        "n_edges_outside": acc["n_edges_outside"],
    }


def run_benchmark(args: argparse.Namespace) -> dict:
    out_dir = Path(args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    tripinfo_xml = out_dir / "tripinfo.xml"
    stat_xml = out_dir / "statistics.xml"
    summary_xml = out_dir / "summary.xml"
    ed_em_xml = out_dir / "edgedata_emissions.xml"
    ed_tr_xml = out_dir / "edgedata_traffic.xml"
    ed_add_xml = out_dir / "edgedata_outputs.add.xml"

    eval_begin = args.eval_begin if args.eval_begin is not None else args.begin
    ed_add_xml.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em_eval" type="emissions" file="{ed_em_xml}" begin="{eval_begin}" end="{args.end}" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr_eval" file="{ed_tr_xml}" begin="{eval_begin}" end="{args.end}" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )

    controlled_edges = set(e.strip() for e in args.controlled_edges.split(",") if e.strip())
    cfg_path = Path(args.sumocfg).resolve()
    add_files: list[str] = []
    # Preserve any <additional-files> declared inside the .sumocfg (e.g., bus stops!)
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
    if args.additional_files:
        for item in args.additional_files.split(","):
            item = item.strip()
            if item and item not in add_files:
                add_files.append(item)
    add_files.append(str(ed_add_xml))

    sumo_cmd = [
        args.sumo_binary,
        "-c", str(cfg_path),
        "--begin", str(args.begin),
        "--end", str(args.end),
        "--step-length", str(args.step_length),
        "--seed", str(args.seed),
        "--additional-files", ",".join(add_files),
        "--tripinfo-output", str(tripinfo_xml),
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1.0",
        "--statistic-output", str(stat_xml),
        "--summary-output", str(summary_xml),
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    if args.disable_teleport:
        sumo_cmd.extend(["--time-to-teleport", "-1"])
    if args.demand_scale != 1.0:
        sumo_cmd.extend(["--scale", str(args.demand_scale)])

    dt = float(args.step_length)
    mpc = FastEcoMPC(steps=args.mpc_steps, dt=dt) if "mpc" in args.strategy else None
    protected = "protected" in args.strategy

    t0 = time.monotonic()
    for _attempt in range(5):
        try:
            traci.start(sumo_cmd)
            break
        except Exception:
            if _attempt == 4:
                raise
            time.sleep(0.5 + 0.5 * _attempt)

    # Map controlled edges -> lanes & stop-line TLS links
    lane_to_edge: dict[str, str] = {}
    edge_to_lanes: dict[str, list[str]] = defaultdict(list)
    controlled_lanes: set[str] = set()
    for lid in traci.lane.getIDList():
        eid = traci.lane.getEdgeID(lid)
        lane_to_edge[lid] = eid
        edge_to_lanes[eid].append(lid)
        if eid in controlled_edges:
            controlled_lanes.add(lid)

    tls_controlled_lane_map: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
    for tls_id in traci.trafficlight.getIDList():
        links = traci.trafficlight.getControlledLinks(tls_id)
        for idx, group in enumerate(links):
            for conn in group:
                if len(conn) >= 2 and conn[0] in controlled_lanes:
                    tls_controlled_lane_map[conn[0]].append((tls_id, idx, conn[1]))

    @dataclass
    class GreenEpisode:
        tls_id: str
        edge_id: str
        lane_id: str
        start_s: float
        end_s: float = 0.0
        initial_stopped_ids: set[str] | None = None
        initial_stopped_count: int = 0
        crossings: list[tuple[float, str, bool]] | None = None
        downstream_blocked_steps: int = 0
        total_steps: int = 0

    active_ep: dict[str, GreenEpisode] = {}
    finished_eps: list[dict] = []
    prev_veh_on_lane: dict[str, set[str]] = defaultdict(set)

    mode_counts: dict[str, int] = defaultdict(int)
    fleet_counts: dict[str, int] = defaultdict(int)
    commanded_vehs: set[str] = set()
    equipped_seen: set[str] = set()
    veh_class_cache: dict[str, str] = {}
    mpc_solve_calls = 0
    mpc_solve_time_s = 0.0
    leakage_violations = 0
    mpc_stride = max(1, int(round(args.mpc_control_dt / dt)))
    step_idx = 0

    while traci.simulation.getMinExpectedNumber() > 0:
        now = float(traci.simulation.getTime())
        if now >= args.end:
            break

        # 1. Clean arrived vehicles & assign deterministic HBEFA4.2 emission class on departure
        for vid in traci.simulation.getArrivedIDList():
            commanded_vehs.discard(vid)
            veh_class_cache.pop(vid, None)
            if mpc is not None:
                mpc.prev_u.pop(vid, None)

        for vid in traci.simulation.getDepartedIDList():
            vcls = traci.vehicle.getVehicleClass(vid)
            veh_class_cache[vid] = vcls
            if vcls == "passenger":
                ecls = assign_passenger_emission_class(vid, args.fleet_profile)
                traci.vehicle.setEmissionClass(vid, ecls)
                fleet_counts[ecls] += 1
            elif vcls == "bus" and args.bus_hbefa4_class:
                traci.vehicle.setEmissionClass(vid, args.bus_hbefa4_class)
                fleet_counts[args.bus_hbefa4_class] += 1
            elif vcls == "delivery" and args.delivery_hbefa4_class:
                traci.vehicle.setEmissionClass(vid, args.delivery_hbefa4_class)
                fleet_counts[args.delivery_hbefa4_class] += 1
            elif vcls in ("truck", "trailer") and args.truck_hbefa4_class:
                traci.vehicle.setEmissionClass(vid, args.truck_hbefa4_class)
                fleet_counts[args.truck_hbefa4_class] += 1
            else:
                fleet_counts[f"native:{vcls}"] += 1

        # 2. Apply strictly local eco-driving ONLY to vehicles currently on controlled_edges
        if args.strategy != "no_eco":
            curr_in_region: set[str] = set()
            for eid in controlled_edges:
                for vid in traci.edge.getLastStepVehicleIDs(eid):
                    curr_in_region.add(vid)

            # Immediately release any previously commanded vehicle that exited controlled_edges
            exited_cmd = commanded_vehs - curr_in_region
            for vid in list(exited_cmd):
                try:
                    traci.vehicle.setSpeed(vid, -1)
                except traci.TraCIException:
                    pass
                commanded_vehs.discard(vid)
                if mpc is not None:
                    mpc.prev_u.pop(vid, None)

            for vid in curr_in_region:
                vcls = veh_class_cache.get(vid)
                if vcls is None:
                    vcls = traci.vehicle.getVehicleClass(vid)
                    veh_class_cache[vid] = vcls
                if vcls != "passenger":
                    continue
                if not deterministic_equipped(vid, args.penetration, args.assignment_salt):
                    continue
                equipped_seen.add(vid)

                upcoming = traci.vehicle.getNextTLS(vid)
                sig = None
                if upcoming:
                    cand = [x for x in upcoming if 0.0 <= x[2] <= args.lookahead_m]
                    if cand:
                        sig = min(cand, key=lambda x: x[2])

                v_now = traci.vehicle.getSpeed(vid)
                v_max = traci.vehicle.getAllowedSpeed(vid)

                if args.strategy.startswith("spat_glosa"):
                    if sig is None:
                        if vid in commanded_vehs:
                            traci.vehicle.setSpeed(vid, -1)
                            commanded_vehs.discard(vid)
                        mode_counts["no_signal_native"] += 1
                        continue
                    tls_id, tls_idx, dist_m, st = sig
                    rem_s = max(float(traci.trafficlight.getNextSwitch(tls_id)) - now, 0.0)
                    ldr = traci.vehicle.getLeader(vid, 100.0)
                    ldr_gap_s = (ldr[1] / max(v_now, 1.0)) if (ldr and ldr[0]) else None
                    v_cmd, mtag = compute_spat_glosa_speed(
                        v_now=v_now,
                        v_max=v_max,
                        dt=dt,
                        dist_m=dist_m,
                        state=st,
                        rem_s=rem_s,
                        leader_gap_s=ldr_gap_s,
                        protected=protected,
                        eco_accel_cap=args.eco_accel_cap,
                    )
                    mode_counts[mtag] += 1
                    if v_cmd is not None:
                        traci.vehicle.setSpeed(vid, v_cmd)
                        commanded_vehs.add(vid)
                    elif vid in commanded_vehs:
                        traci.vehicle.setSpeed(vid, -1)
                        commanded_vehs.discard(vid)

                elif args.strategy.startswith("causal_mpc"):
                    assert mpc is not None
                    # Exact SPEC.md GreenServiceProtectedAdvisor handoff: release on G/g or no signal in 0-100m
                    sig100 = sig if (sig is not None and sig[2] <= 100.0) else None
                    if protected and (sig100 is None or sig100[3] in ("G", "g")):
                        if vid in commanded_vehs:
                            traci.vehicle.setSpeed(vid, -1)
                            commanded_vehs.discard(vid)
                        mode_counts["mpc_green_handoff_native"] += 1
                        continue
                    if sig100 is not None and sig100[3] in ("o", "O"):
                        if vid in commanded_vehs:
                            traci.vehicle.setSpeed(vid, -1)
                            commanded_vehs.discard(vid)
                        mode_counts["mpc_sig_off_native"] += 1
                        continue
                    if step_idx % mpc_stride != 0 and vid in commanded_vehs:
                        mode_counts["mpc_hold"] += 1
                        continue

                    min_gap = traci.vehicle.getMinGap(vid)
                    obs_list = []
                    ldr = traci.vehicle.getLeader(vid, 100.0)
                    if ldr and ldr[0]:
                        obs_list.append(Obstacle(ldr[1] + min_gap, traci.vehicle.getSpeed(ldr[0]), min_gap, "leader"))
                    if sig100 is not None and sig100[3] in ("r", "y", "Y", "u"):
                        obs_list.append(Obstacle(sig100[2] + min_gap, 0.0, min_gap, "signal"))
                    tm0 = time.monotonic()
                    v_cmd = mpc.solve(
                        veh_id=vid,
                        v0=v_now,
                        v_max=v_max,
                        accel=traci.vehicle.getAccel(vid),
                        decel=traci.vehicle.getDecel(vid),
                        slope_rad=math.radians(traci.vehicle.getSlope(vid)),
                        obstacles=tuple(obs_list),
                    )
                    mpc_solve_time_s += time.monotonic() - tm0
                    mpc_solve_calls += 1
                    if v_cmd is not None:
                        traci.vehicle.setSpeed(vid, v_cmd)
                        commanded_vehs.add(vid)
                        mode_counts["mpc_advice"] += 1
                    else:
                        if vid in commanded_vehs:
                            traci.vehicle.setSpeed(vid, -1)
                            commanded_vehs.discard(vid)
                        mode_counts["mpc_native_yield"] += 1

            # Sanity-verify zero out-of-region active commands
            if commanded_vehs - curr_in_region:
                leakage_violations += len(commanded_vehs - curr_in_region)

        # 3. Advance simulation 1 step
        traci.simulationStep()
        step_idx += 1
        sim_t = float(traci.simulation.getTime())

        # 4. Track Three-Channel Signalized Capacity Diagnostics during evaluation window
        if sim_t >= eval_begin:
            # Precompute current vehicles on each controlled stop-line edge to exclude intra-edge lane changes
            edge_curr_vehs: dict[str, set[str]] = {}
            for lane_id, links in tls_controlled_lane_map.items():
                eid = lane_to_edge[lane_id]
                if eid not in edge_curr_vehs:
                    edge_curr_vehs[eid] = set(traci.edge.getLastStepVehicleIDs(eid))

            for lane_id, links in tls_controlled_lane_map.items():
                tls_id, tls_idx, ds_lane = links[0]
                eid = lane_to_edge[lane_id]
                ryg = traci.trafficlight.getRedYellowGreenState(tls_id)
                st = ryg[tls_idx] if tls_idx < len(ryg) else "r"
                curr_vehs = set(traci.lane.getLastStepVehicleIDs(lane_id))
                # True stop-line crossing: was on lane_id last step, AND no longer on ANY lane of parent edge eid
                exited_stopline = (prev_veh_on_lane[lane_id] - curr_vehs) - edge_curr_vehs[eid]

                if st in ("G", "g"):
                    if lane_id not in active_ep:
                        stopped = {v for v in curr_vehs if traci.vehicle.getSpeed(v) < 0.5}
                        active_ep[lane_id] = GreenEpisode(
                            tls_id=tls_id,
                            edge_id=eid,
                            lane_id=lane_id,
                            start_s=sim_t - dt,
                            initial_stopped_ids=stopped,
                            initial_stopped_count=len(stopped),
                            crossings=[],
                        )
                    ep = active_ep[lane_id]
                    ep.total_steps += 1
                    ep.end_s = sim_t
                    ds_vehs = traci.lane.getLastStepVehicleIDs(ds_lane)
                    if ds_vehs:
                        for dv in ds_vehs:
                            if traci.vehicle.getLanePosition(dv) < 12.0 and traci.vehicle.getSpeed(dv) < 0.2:
                                ep.downstream_blocked_steps += 1
                                break
                    for ev in exited_stopline:
                        ep.crossings.append((sim_t, ev, ev in (ep.initial_stopped_ids or set())))
                else:
                    if lane_id in active_ep:
                        ep = active_ep.pop(lane_id)
                        c_list = ep.crossings or []
                        init_times = sorted(t for (t, _, is_init) in c_list if is_init)
                        all_times = sorted(t for (t, _, _) in c_list)
                        late_hw = []
                        if len(init_times) >= 6:
                            for i in range(4, len(init_times)):
                                hw = init_times[i] - init_times[i - 1]
                                if 0.5 <= hw <= 6.0:
                                    late_hw.append(hw)
                        h_late = float(np.mean(late_hw)) if late_hw else None
                        t4 = (init_times[3] - ep.start_s) if len(init_times) >= 4 else None
                        l4 = (t4 - 4.0 * h_late) if (t4 is not None and h_late is not None) else None
                        finished_eps.append({
                            "tls_id": ep.tls_id,
                            "edge_id": ep.edge_id,
                            "lane_id": ep.lane_id,
                            "start_s": round(ep.start_s, 2),
                            "green_duration_s": round(ep.end_s - ep.start_s, 2),
                            "initial_stopped_count": ep.initial_stopped_count,
                            "total_crossings": len(all_times),
                            "initial_cohort_crossings": len(init_times),
                            "t_4th_s": round(t4, 3) if t4 is not None else None,
                            "t_8th_s": round(init_times[7] - ep.start_s, 3) if len(init_times) >= 8 else None,
                            "late_headway_mean_s": round(h_late, 4) if h_late is not None else None,
                            "startup_lost_L4_s": round(l4, 4) if l4 is not None else None,
                            "late_headway_n": len(late_hw),
                            "downstream_blocked_frac": round(ep.downstream_blocked_steps / max(ep.total_steps, 1), 3),
                        })
                prev_veh_on_lane[lane_id] = curr_vehs

    traci.close()
    wall_s = time.monotonic() - t0

    # Parse SUMO statistics.xml
    stats: dict = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        for tag in ("vehicles", "teleports", "safety", "vehicleTripStatistics"):
            el = root.find(tag)
            if el is not None:
                stats[tag] = dict(el.attrib)

    # Parse tripinfo.xml (distinguishing finished vs unfinished trips!)
    trip_co2_mg = 0.0
    trip_elec_wh = 0.0
    trip_depart_delay_s = 0.0
    trip_duration_s = 0.0
    trip_waiting_s = 0.0
    trip_timeloss_s = 0.0
    trip_route_m = 0.0
    n_finished = 0
    n_unfinished = 0
    if tripinfo_xml.exists():
        for _, elem in ET.iterparse(tripinfo_xml, events=("end",)):
            if elem.tag == "tripinfo":
                arr = float(elem.attrib.get("arrival", -1.0))
                if arr >= 0.0:
                    n_finished += 1
                else:
                    n_unfinished += 1
                trip_depart_delay_s += float(elem.attrib.get("departDelay", 0.0))
                trip_duration_s += float(elem.attrib.get("duration", 0.0))
                trip_waiting_s += float(elem.attrib.get("waitingTime", 0.0))
                trip_timeloss_s += float(elem.attrib.get("timeLoss", 0.0))
                trip_route_m += float(elem.attrib.get("routeLength", 0.0))
                em = elem.find("emissions")
                if em is not None:
                    trip_co2_mg += float(em.attrib.get("CO2_abs", 0.0))
                    trip_elec_wh += float(em.attrib.get("electricity_abs", 0.0))
                elem.clear()

    partition = parse_edgedata_partition(ed_em_xml, ed_tr_xml, controlled_edges)

    # Summarize Three-Channel capacity diagnostics across queued open-downstream green episodes
    queued_eps = [e for e in finished_eps if e["initial_stopped_count"] >= 4 and e["downstream_blocked_frac"] < 0.1]
    hw_vals = [e["late_headway_mean_s"] for e in queued_eps if e["late_headway_mean_s"] is not None]
    t4_vals = [e["t_4th_s"] for e in queued_eps if e["t_4th_s"] is not None]
    l4_vals = [e["startup_lost_L4_s"] for e in queued_eps if e["startup_lost_L4_s"] is not None]
    g_vals = [e["green_duration_s"] for e in queued_eps]
    c_vals = [e["total_crossings"] for e in queued_eps]
    all_c_vals = [e["total_crossings"] for e in finished_eps]

    result = {
        "strategy": args.strategy,
        "fleet_profile": args.fleet_profile,
        "seed": args.seed,
        "penetration": args.penetration,
        "begin_s": args.begin,
        "eval_begin_s": eval_begin,
        "end_s": args.end,
        "step_length_s": dt,
        "wall_s": round(wall_s, 3),
        "controlled_edges_n": len(controlled_edges),
        "controlled_lanes_n": len(controlled_lanes),
        "equipped_seen_n": len(equipped_seen),
        "leakage_violations": leakage_violations,
        "mpc_solve_calls": mpc_solve_calls,
        "mpc_ms_per_call": round(1000.0 * mpc_solve_time_s / max(mpc_solve_calls, 1), 3),
        "mode_counts": dict(mode_counts),
        "fleet_counts": dict(fleet_counts),
        "sumo_stats": stats,
        "tripinfo_summary": {
            "n_finished": n_finished,
            "n_unfinished": n_unfinished,
            "trip_co2_kg": round(trip_co2_mg / 1e6, 6),
            "trip_electricity_kwh": round(trip_elec_wh / 1e3, 6),
            "depart_delay_veh_s": round(trip_depart_delay_s, 3),
            "duration_veh_s": round(trip_duration_s, 3),
            "waiting_veh_s": round(trip_waiting_s, 3),
            "timeloss_veh_s": round(trip_timeloss_s, 3),
            "route_vkt_km": round(trip_route_m / 1e3, 4),
        },
        "partitioned_eval_accounting": partition,
        "three_channel_capacity_diagnostics": {
            "total_green_episodes": len(finished_eps),
            "queued_open_episodes": len(queued_eps),
            "mean_green_duration_s": round(float(np.mean(g_vals)), 4) if g_vals else None,
            "mean_t_4th_startup_s": round(float(np.mean(t4_vals)), 4) if t4_vals else None,
            "mean_late_headway_s": round(float(np.mean(hw_vals)), 4) if hw_vals else None,
            "mean_startup_lost_L4_s": round(float(np.mean(l4_vals)), 4) if l4_vals else None,
            "mean_queued_green_crossings_veh": round(float(np.mean(c_vals)), 4) if c_vals else None,
            "mean_all_green_crossings_veh": round(float(np.mean(all_c_vals)), 4) if all_c_vals else None,
        },
    }
    (out_dir / "stage1_run_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out_dir / "green_episodes.json").write_text(json.dumps(finished_eps, indent=2), encoding="utf-8")
    print(json.dumps({
        "strategy": args.strategy,
        "fleet": args.fleet_profile,
        "seed": args.seed,
        "wall_s": result["wall_s"],
        "leakage": leakage_violations,
        "co2_micro_kg": partition["co2_micro_kg"],
        "co2_whole_kg": partition["co2_whole_kg"],
        "elec_whole_kwh": partition["electricity_whole_kwh"],
        "trip_co2_kg": result["tripinfo_summary"]["trip_co2_kg"],
        "depart_delay_veh_s": result["tripinfo_summary"]["depart_delay_veh_s"],
        "collisions": stats.get("safety", {}).get("collisions"),
        "teleports": stats.get("teleports", {}).get("total"),
        "three_channel": result["three_channel_capacity_diagnostics"],
    }, indent=2))
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sumo-binary", required=True)
    ap.add_argument("--sumocfg", required=True)
    ap.add_argument("--controlled-edges", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--strategy", required=True, choices=["no_eco", "spat_glosa", "spat_glosa_protected", "causal_mpc", "causal_mpc_protected"])
    ap.add_argument("--fleet-profile", default="berlin_2022_official", choices=sorted(FLEET_PROFILES.keys()))
    ap.add_argument("--begin", type=float, default=23400.0)
    ap.add_argument("--eval-begin", type=float, default=25200.0)
    ap.add_argument("--end", type=float, default=28800.0)
    ap.add_argument("--step-length", type=float, default=0.5)
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--penetration", type=float, default=1.0)
    ap.add_argument("--assignment-salt", default="stage1_v2")
    ap.add_argument("--lookahead-m", type=float, default=250.0)
    ap.add_argument("--eco-accel-cap", type=float, default=1.30)
    ap.add_argument("--mpc-steps", type=int, default=40)
    ap.add_argument("--mpc-control-dt", type=float, default=0.5)
    ap.add_argument("--additional-files", default="")
    ap.add_argument("--disable-teleport", action="store_true")
    ap.add_argument("--demand-scale", type=float, default=1.0)
    ap.add_argument("--bus-hbefa4-class", default="HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C")
    ap.add_argument("--delivery-hbefa4-class", default="HBEFA4/LCV_diesel_N1-III_Euro-6ab")
    ap.add_argument("--truck-hbefa4-class", default="HBEFA4/RT_gt14-20t_Euro-VI_A-C")
    args = ap.parse_args()
    run_benchmark(args)


if __name__ == "__main__":
    main()
