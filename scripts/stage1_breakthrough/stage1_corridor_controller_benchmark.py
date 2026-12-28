#!/usr/bin/env python3
"""Stage 1 (T107): 100%-Scale Real-Corridor Controller Validity, Micro-Energy Benchmark,
and Three-Channel Signalized Capacity Decomposition (Delta h, Delta L/(G-L), -Delta G/(G-L)).

Supports:
  - no_eco              : Native SUMO driving (speedMode=31, unchanged TLS)
  - spat_glosa          : Closed-form SPaT Eco-Approach & Departure (eco-departure accel cap)
  - spat_glosa_protected: Mechanism prototype (red glide + 90m green startup release + gap-out guard)
  - causal_mpc          : Adapted Kamal (2013) causal local ecological MPC (no future SPaT)
  - causal_mpc_protected: Causal MPC on red/yellow + native green discharge handoff
"""
from __future__ import annotations

import argparse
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


# --- Kamal et al. (2013) Eq. (8) Causal Eco-MPC (with warm-start & German 'u' TLS handling) ---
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

        # Warm-start if feasible, otherwise max comfortable braking initializer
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
            options={"maxiter": 80, "ftol": 1e-6},
        )
        if not (res.success and np.isfinite(res.fun)):
            return None
        val = A @ res.x
        slack = float(min(np.min(val - L), np.min(U - val)))
        if slack < -1e-4:
            return None
        self.prev_u[veh_id] = res.x
        return float(np.clip(v0 + self.dt * res.x[0], 0.0, v_max))


# --- Closed-form SPaT GLOSA / Eco-Approach & Departure (O(1) per vehicle, speedMode=31 safe) ---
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
    """Returns (target_speed or None for native release, mode_tag)."""
    if state in ("o", "O", "s"):
        return None, "signal_off_native"

    # RED / YELLOW / RED-YELLOW: compute smooth arrival glide to reach stop-line at green onset
    if state in ("r", "y", "Y", "u"):
        if dist_m <= 15.0:
            # Too close to stop-line: let native car-following handle final stop safely
            return None, "close_red_native"
        t_target = max(rem_s + 1.5, 1.0)
        v_glide = dist_m / t_target
        if v_glide < min_glide_mps:
            # Long red ahead: smoothly cruise down toward min_glide_mps instead of racing to stop
            v_cmd = max(min_glide_mps, v_now - 1.2 * dt)
            return min(v_cmd, v_max), "red_glide_floor"
        if v_glide <= v_max:
            # Smoothly transition speed toward v_glide without harsh braking
            dv = np.clip(v_glide - v_now, -1.5 * dt, eco_accel_cap * dt)
            return float(np.clip(v_now + dv, min_glide_mps, v_max)), "red_glide_optimal"
        # Can't glide slow enough — smooth approach at allowed speed
        return None, "red_fast_native"

    # GREEN ('G' or 'g')
    if state in ("G", "g"):
        if protected:
            # Channel 2 protection: release immediately inside 90 m startup/discharge zone
            if dist_m <= protect_dist_m:
                return None, "green_discharge_protected_native"
            # Channel 3 protection: if close behind leader (<3.5s) within 160m, do NOT slow down (prevent actuated gap-out!)
            if dist_m <= 160.0 and leader_gap_s is not None and leader_gap_s < 3.5:
                return None, "green_gapout_protected_native"

        # Check if vehicle can clear the remaining green at allowed speed
        t_clear = dist_m / max(v_max, 1.0)
        if t_clear <= max(rem_s - 0.5, 0.0):
            # Unprotected eco-departure: cap acceleration to eco_accel_cap (classic eco-driving smoothing)
            v_cmd = min(v_max, v_now + eco_accel_cap * dt)
            return float(v_cmd), "green_eco_departure"
        else:
            # Likely won't make current green; start smooth glide down to avoid racing into red
            if protected and dist_m <= protect_dist_m:
                return None, "green_late_protected_native"
            v_cmd = max(min_glide_mps, v_now - 1.0 * dt)
            return float(min(v_cmd, v_max)), "green_tail_glide"

    return None, "unknown_native"


def deterministic_equipped(veh_id: str, penetration: float, salt: str) -> bool:
    if penetration >= 1.0:
        return True
    if penetration <= 0.0:
        return False
    import hashlib
    h = hashlib.sha256(f"{salt}:{veh_id}".encode("utf-8")).digest()
    val = int.from_bytes(h[:8], "big") / float(1 << 64)
    return val < penetration


def run_benchmark(args: argparse.Namespace) -> dict:
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tripinfo_xml = out_dir / "tripinfo.xml"
    stat_xml = out_dir / "statistics.xml"
    summary_xml = out_dir / "summary.xml"

    # Parse target controlled edges & optional HBEFA4 override
    controlled_edges = set(e.strip() for e in args.controlled_edges.split(",") if e.strip())
    sumo_cmd = [
        args.sumo_binary,
        "-c", args.sumocfg,
        "--begin", str(args.begin),
        "--end", str(args.end),
        "--step-length", str(args.step_length),
        "--seed", str(args.seed),
        "--tripinfo-output", str(tripinfo_xml),
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1.0",
        "--statistic-output", str(stat_xml),
        "--summary-output", str(summary_xml),
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    if args.additional_files:
        sumo_cmd.extend(["--additional-files", args.additional_files])
    if args.disable_teleport:
        sumo_cmd.extend(["--time-to-teleport", "-1"])

    dt = float(args.step_length)
    mpc = FastEcoMPC(steps=args.mpc_steps, dt=dt) if "mpc" in args.strategy else None
    protected = "protected" in args.strategy

    t0 = time.monotonic()
    traci.start(sumo_cmd)

    # Identify controlled lanes & stop-line TLS mappings
    lane_to_edge: dict[str, str] = {}
    controlled_lanes: set[str] = set()
    for lid in traci.lane.getIDList():
        eid = traci.lane.getEdgeID(lid)
        lane_to_edge[lid] = eid
        if eid in controlled_edges:
            controlled_lanes.add(lid)

    # Map each controlled lane to its controlling TLS (if any) and downstream receiving lanes
    tls_controlled_lane_map: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
    for tls_id in traci.trafficlight.getIDList():
        links = traci.trafficlight.getControlledLinks(tls_id)
        for idx, group in enumerate(links):
            for conn in group:
                if len(conn) >= 2 and conn[0] in controlled_lanes:
                    tls_controlled_lane_map[conn[0]].append((tls_id, idx, conn[1]))

    # Track three-channel green episode metrics per controlled stop-line lane
    @dataclass
    class GreenEpisode:
        tls_id: str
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

    # Accounting accumulators (mg -> kg)
    co2_micro_mg = 0.0
    co2_outside_mg = 0.0
    fuel_micro_mg = 0.0
    fuel_outside_mg = 0.0
    vkt_micro_m = 0.0
    vkt_outside_m = 0.0
    vht_micro_s = 0.0
    vht_outside_s = 0.0
    mode_counts: dict[str, int] = defaultdict(int)
    commanded_vehs: set[str] = set()
    equipped_seen: set[str] = set()
    mpc_solve_calls = 0
    mpc_solve_time_s = 0.0
    override_vtype_applied = set()

    step_idx = 0
    while traci.simulation.getMinExpectedNumber() > 0:
        now = float(traci.simulation.getTime())
        if now >= args.end:
            break

        # 1. Track newly departed & arrived
        for vid in traci.simulation.getArrivedIDList():
            commanded_vehs.discard(vid)
            if mpc is not None:
                mpc.prev_u.pop(vid, None)

        # Optional uniform HBEFA4 emission-class override for passenger cars so all classes use HBEFA4.2
        if args.passenger_hbefa4_class:
            for vid in traci.simulation.getDepartedIDList():
                if vid not in override_vtype_applied:
                    vcls = traci.vehicle.getVehicleClass(vid)
                    if vcls == "passenger":
                        traci.vehicle.setEmissionClass(vid, args.passenger_hbefa4_class)
                    elif vcls == "bus" and args.bus_hbefa4_class:
                        traci.vehicle.setEmissionClass(vid, args.bus_hbefa4_class)
                    elif vcls in ("truck", "trailer", "delivery") and args.truck_hbefa4_class:
                        traci.vehicle.setEmissionClass(vid, args.truck_hbefa4_class)
                    override_vtype_applied.add(vid)

        # 2. Apply local eco-driving control strictly inside controlled_edges
        active_ids = traci.vehicle.getIDList()
        if args.strategy != "no_eco":
            for vid in active_ids:
                lid = traci.vehicle.getLaneID(vid)
                eid = lane_to_edge.get(lid, "")
                in_region = eid in controlled_edges
                if not in_region:
                    if vid in commanded_vehs:
                        traci.vehicle.setSpeed(vid, -1)
                        commanded_vehs.discard(vid)
                    continue

                if traci.vehicle.getVehicleClass(vid) != "passenger":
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
                    if protected:
                        if sig is None or sig[3] in ("G", "g"):
                            if vid in commanded_vehs:
                                traci.vehicle.setSpeed(vid, -1)
                                commanded_vehs.discard(vid)
                            mode_counts["mpc_green_handoff_native"] += 1
                            continue
                    # Build causal obstacles (leader + current red/yellow/u signal within 100m)
                    min_gap = traci.vehicle.getMinGap(vid)
                    obs_list = []
                    ldr = traci.vehicle.getLeader(vid, 100.0)
                    if ldr and ldr[0]:
                        obs_list.append(Obstacle(ldr[1] + min_gap, traci.vehicle.getSpeed(ldr[0]), min_gap, "leader"))
                    if sig is not None and sig[2] <= 100.0:
                        if sig[3] in ("r", "y", "Y", "u"):
                            obs_list.append(Obstacle(sig[2] + min_gap, 0.0, min_gap, "signal"))
                        elif sig[3] in ("o", "O"):
                            if vid in commanded_vehs:
                                traci.vehicle.setSpeed(vid, -1)
                                commanded_vehs.discard(vid)
                            mode_counts["mpc_sig_off_native"] += 1
                            continue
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

        # 3. Advance simulation 1 step
        traci.simulationStep()
        step_idx += 1
        sim_t = float(traci.simulation.getTime())

        # 4. Accumulate exact mutually exclusive CO2/VKT/VHT partition
        for vid in traci.vehicle.getIDList():
            lid = traci.vehicle.getLaneID(vid)
            eid = lane_to_edge.get(lid, "")
            co2_step = traci.vehicle.getCO2Emission(vid) * dt  # mg
            fuel_step = traci.vehicle.getFuelConsumption(vid) * dt  # mg
            dist_step = traci.vehicle.getSpeed(vid) * dt  # m
            if eid in controlled_edges:
                co2_micro_mg += co2_step
                fuel_micro_mg += fuel_step
                vkt_micro_m += dist_step
                vht_micro_s += dt
            else:
                co2_outside_mg += co2_step
                fuel_outside_mg += fuel_step
                vkt_outside_m += dist_step
                vht_outside_s += dt

        # 5. Track Three-Channel Signalized Green Episodes on controlled stop-lines
        for lane_id, links in tls_controlled_lane_map.items():
            tls_id, tls_idx, ds_lane = links[0]
            ryg = traci.trafficlight.getRedYellowGreenState(tls_id)
            st = ryg[tls_idx] if tls_idx < len(ryg) else "r"
            curr_vehs = set(traci.lane.getLastStepVehicleIDs(lane_id))
            exited = prev_veh_on_lane[lane_id] - curr_vehs

            if st in ("G", "g"):
                if lane_id not in active_ep:
                    stopped = {v for v in curr_vehs if traci.vehicle.getSpeed(v) < 0.5}
                    active_ep[lane_id] = GreenEpisode(
                        tls_id=tls_id,
                        lane_id=lane_id,
                        start_s=sim_t - dt,
                        initial_stopped_ids=stopped,
                        initial_stopped_count=len(stopped),
                        crossings=[],
                    )
                ep = active_ep[lane_id]
                ep.total_steps += 1
                ep.end_s = sim_t
                # Check downstream stopped blockage near entry (<12 m)
                ds_vehs = traci.lane.getLastStepVehicleIDs(ds_lane)
                if ds_vehs:
                    for dv in ds_vehs:
                        if traci.vehicle.getLanePosition(dv) < 12.0 and traci.vehicle.getSpeed(dv) < 0.2:
                            ep.downstream_blocked_steps += 1
                            break
                for ev in exited:
                    ep.crossings.append((sim_t, ev, ev in (ep.initial_stopped_ids or set())))
            else:
                if lane_id in active_ep:
                    ep = active_ep.pop(lane_id)
                    c_list = ep.crossings or []
                    init_times = [t for (t, _, is_init) in c_list if is_init]
                    all_times = [t for (t, _, _) in c_list]
                    late_hw = []
                    if len(init_times) >= 6:
                        for i in range(4, len(init_times)):
                            hw = init_times[i] - init_times[i - 1]
                            if 0.5 <= hw <= 6.0:
                                late_hw.append(hw)
                    finished_eps.append({
                        "tls_id": ep.tls_id,
                        "lane_id": ep.lane_id,
                        "start_s": round(ep.start_s, 2),
                        "green_duration_s": round(ep.end_s - ep.start_s, 2),
                        "initial_stopped_count": ep.initial_stopped_count,
                        "total_crossings": len(all_times),
                        "initial_cohort_crossings": len(init_times),
                        "t_4th_s": round(init_times[3] - ep.start_s, 3) if len(init_times) >= 4 else None,
                        "t_8th_s": round(init_times[7] - ep.start_s, 3) if len(init_times) >= 8 else None,
                        "late_headway_mean_s": round(float(np.mean(late_hw)), 4) if late_hw else None,
                        "late_headway_n": len(late_hw),
                        "downstream_blocked_frac": round(ep.downstream_blocked_steps / max(ep.total_steps, 1), 3),
                    })
            prev_veh_on_lane[lane_id] = curr_vehs

    traci.close()
    wall_s = time.monotonic() - t0

    # Parse SUMO statistics.xml & tripinfo.xml cumulative CO2 for reconciliation
    stats: dict = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        for tag in ("vehicles", "teleports", "safety", "vehicleTripStatistics"):
            el = root.find(tag)
            if el is not None:
                stats[tag] = dict(el.attrib)

    trip_co2_mg = 0.0
    trip_depart_delay_s = 0.0
    trip_duration_s = 0.0
    trip_waiting_s = 0.0
    trip_timeloss_s = 0.0
    trip_count = 0
    if tripinfo_xml.exists():
        for _, elem in ET.iterparse(tripinfo_xml, events=("end",)):
            if elem.tag == "tripinfo":
                trip_count += 1
                trip_depart_delay_s += float(elem.attrib.get("departDelay", 0.0))
                trip_duration_s += float(elem.attrib.get("duration", 0.0))
                trip_waiting_s += float(elem.attrib.get("waitingTime", 0.0))
                trip_timeloss_s += float(elem.attrib.get("timeLoss", 0.0))
                em = elem.find("emissions")
                if em is not None:
                    trip_co2_mg += float(em.attrib.get("CO2_abs", 0.0))
                elem.clear()

    # Summarize Three-Channel capacity diagnostics across queued episodes (Q0 >= 4, open downstream)
    queued_eps = [e for e in finished_eps if e["initial_stopped_count"] >= 4 and e["downstream_blocked_frac"] < 0.1]
    hw_vals = [e["late_headway_mean_s"] for e in queued_eps if e["late_headway_mean_s"] is not None]
    t4_vals = [e["t_4th_s"] for e in queued_eps if e["t_4th_s"] is not None]
    g_vals = [e["green_duration_s"] for e in queued_eps]
    c_vals = [e["total_crossings"] for e in queued_eps]

    result = {
        "strategy": args.strategy,
        "seed": args.seed,
        "penetration": args.penetration,
        "begin_s": args.begin,
        "end_s": args.end,
        "step_length_s": dt,
        "wall_s": round(wall_s, 3),
        "controlled_edges_n": len(controlled_edges),
        "controlled_lanes_n": len(controlled_lanes),
        "equipped_seen_n": len(equipped_seen),
        "mpc_solve_calls": mpc_solve_calls,
        "mpc_ms_per_call": round(1000.0 * mpc_solve_time_s / max(mpc_solve_calls, 1), 3),
        "mode_counts": dict(mode_counts),
        "sumo_stats": stats,
        "tripinfo_summary": {
            "n_trips": trip_count,
            "trip_co2_kg": round(trip_co2_mg / 1e6, 6),
            "depart_delay_veh_s": round(trip_depart_delay_s, 3),
            "duration_veh_s": round(trip_duration_s, 3),
            "waiting_veh_s": round(trip_waiting_s, 3),
            "timeloss_veh_s": round(trip_timeloss_s, 3),
        },
        "partitioned_accounting": {
            "co2_micro_kg": round(co2_micro_mg / 1e6, 6),
            "co2_outside_kg": round(co2_outside_mg / 1e6, 6),
            "co2_whole_step_kg": round((co2_micro_mg + co2_outside_mg) / 1e6, 6),
            "fuel_micro_kg": round(fuel_micro_mg / 1e6, 6),
            "fuel_outside_kg": round(fuel_outside_mg / 1e6, 6),
            "vkt_micro_km": round(vkt_micro_m / 1e3, 4),
            "vkt_outside_km": round(vkt_outside_m / 1e3, 4),
            "vht_micro_h": round(vht_micro_s / 3600.0, 4),
            "vht_outside_h": round(vht_outside_s / 3600.0, 4),
        },
        "three_channel_capacity_diagnostics": {
            "total_green_episodes": len(finished_eps),
            "queued_open_episodes": len(queued_eps),
            "mean_green_duration_s": round(float(np.mean(g_vals)), 4) if g_vals else None,
            "mean_t_4th_startup_s": round(float(np.mean(t4_vals)), 4) if t4_vals else None,
            "mean_late_headway_s": round(float(np.mean(hw_vals)), 4) if hw_vals else None,
            "mean_green_crossings_veh": round(float(np.mean(c_vals)), 4) if c_vals else None,
        },
    }
    (out_dir / "stage1_run_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out_dir / "green_episodes.json").write_text(json.dumps(finished_eps, indent=2), encoding="utf-8")
    print(json.dumps({
        "strategy": args.strategy,
        "wall_s": result["wall_s"],
        "co2_micro_kg": result["partitioned_accounting"]["co2_micro_kg"],
        "co2_whole_kg": result["partitioned_accounting"]["co2_whole_step_kg"],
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
    ap.add_argument("--begin", type=float, default=25200.0)
    ap.add_argument("--end", type=float, default=28800.0)
    ap.add_argument("--step-length", type=float, default=0.5)
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--penetration", type=float, default=1.0)
    ap.add_argument("--assignment-salt", default="stage1_v1")
    ap.add_argument("--lookahead-m", type=float, default=250.0)
    ap.add_argument("--eco-accel-cap", type=float, default=1.30)
    ap.add_argument("--mpc-steps", type=int, default=40)
    ap.add_argument("--additional-files", default="")
    ap.add_argument("--disable-teleport", action="store_true")
    ap.add_argument("--passenger-hbefa4-class", default="HBEFA4/PC_petrol_Euro-6ab")
    ap.add_argument("--bus-hbefa4-class", default="HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C")
    ap.add_argument("--truck-hbefa4-class", default="HBEFA4/HGV_RT_gt14-20t_Euro-VI_A-C")
    args = ap.parse_args()
    run_benchmark(args)


if __name__ == "__main__":
    main()
