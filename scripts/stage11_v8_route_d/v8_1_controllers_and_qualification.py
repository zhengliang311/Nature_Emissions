#!/usr/bin/env python3
"""Movement-specific speed advisories and a single-junction SUMO qualification.

Supply a fresh ApproachState for each controlled vehicle each tick. Call suite.step
even with an empty collection. Only the dispatcher writes speed requests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict, deque
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, minimize

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.stage10_v7_rebirth import v7_1_controllers_and_isolated_gate as v7

RED = ("r", "R")
GREEN = ("g", "G")
ORIGINALS = {
    "glosa_std_v8": "glosa_std", "glidepath_ead_v8": "glidepath_ead",
    "queue_ead_v8": "queue_ead", "eco_mpc_v8": "eco_mpc_opt",
}
CHALLENGERS = {
    "glosa_di_v8": "glosa_std", "glidepath_di_v8": "glidepath_ead",
    "queue_di_v8": "queue_ead", "eco_mpc_di_v8": "eco_mpc_opt",
}
V8_STRATEGIES = (
    "no_eco", *ORIGINALS,
    "glosa_di_v7", "glidepath_di_v7", "queue_di_v7", "eco_mpc_di_v7",
    "pure_red_v7", "pure_red_v8", "pure_red_storage_v8", "grg_v8", "grg_h_v8",
    "grg_withholding_v8", *CHALLENGERS,
)


@dataclass(frozen=True, slots=True)
class MovementTiming:
    signal_state: str
    earliest_green_s: float
    latest_green_s: float
    earliest_red_s: float
    latest_red_s: float
    cycle_s: float
    timing_valid: bool
    # Yellow ends usable green before solid red. Originals also need the next opening.
    green_end_s: float | None = None
    next_green_s: float | None = None
    phase_index: int | None = None


def compute_movement_phase_windows(program_phases, current_phase_idx, phase_elapsed_s,
                                   tl_link_index, is_actuated, phase_remaining_s=None) -> MovementTiming:
    """Seconds from now to green (zero if open) and subsequent solid red.

    Follow explicit single successors or normal ring order. A branching program
    needs a resolved path. cycle_s is the sum of nominal durations. The observed
    next switch fixes the current static expiry. Actuated phases can extend it.
    """
    signal = ""
    try:
        phases = list(program_phases)
        i = current_phase_idx
        if not (0 <= i < len(phases) and tl_link_index >= 0 and
                math.isfinite(phase_elapsed_s) and phase_elapsed_s >= 0):
            raise ValueError
        ring = {}
        while i not in ring:
            p = phases[i]
            get = p.get if isinstance(p, Mapping) else lambda key, default=None: getattr(p, key, default)
            char = get("state")[tl_link_index]
            if not ring:
                signal = char
            duration = float(get("duration"))
            lo = hi = duration
            if is_actuated:
                low, high = get("minDur"), get("maxDur")
                lo = duration if low in (None, -1) else float(low)
                hi = duration if high in (None, -1) else float(high)
            if (char not in "rRyYgGsuOo" or not all(map(math.isfinite, (duration, lo, hi)))
                    or duration <= 0 or not 0 <= lo <= hi or hi <= 0):
                raise ValueError
            ring[i] = char, lo, hi, duration
            successors = get("next", ())
            if successors:
                i, = successors
                if not 0 <= i < len(phases):
                    raise ValueError
            else:
                i = (i + 1) % len(phases)
        if i != current_phase_idx:
            raise ValueError
        if phase_remaining_s is None and phase_elapsed_s > ring[i][2]:
            raise ValueError
        if phase_remaining_s is not None and not _nonnegative(phase_remaining_s):
            raise ValueError
        cycle = sum(row[3] for row in ring.values())
        t_min = t_max = 0.0
        opening = closing = red = None
        for k, (char, lo, hi, _) in enumerate(list(ring.values()) * 2):
            if char in GREEN:
                if opening is None:
                    opening = (t_min, t_max)
                elif closing is not None and red is not None:
                    return MovementTiming(signal, *opening, *red, cycle, True, closing, t_min,
                                          current_phase_idx)
            elif opening is not None:
                if closing is None:
                    closing = t_min
                if char in RED and red is None:
                    red = (t_min, t_max)
            if k == 0:
                lo, hi = max(0.0, lo - phase_elapsed_s), hi - phase_elapsed_s
                if phase_remaining_s is not None:
                    if is_actuated:
                        lo, hi = max(lo, phase_remaining_s), max(hi, phase_remaining_s)
                    else:
                        lo = hi = phase_remaining_s
            t_min += lo
            t_max += hi
        if opening is not None and red is not None:
            return MovementTiming(signal, *opening, *red, cycle, True, closing,
                                  phase_index=current_phase_idx)
    except (IndexError, KeyError, TypeError, ValueError, AttributeError):
        pass
    return MovementTiming(signal, 0, 0, 0, 0, 0, False)


@dataclass(frozen=True, slots=True)
class ApproachState:
    veh_id: str
    now_s: float
    sim_dt: float
    speed_mps: float
    speed_limit_mps: float
    dist_to_stopline_m: float
    lane_id: str
    edge_id: str
    movement_id: str
    tl_id: str
    tl_link_index: int
    signal_state: str
    is_actuated: bool
    timing: MovementTiming
    queue_veh_ahead_same_lane: int
    upstream_lane_occ_veh: int
    upstream_lane_cap_veh: int
    receiving_lane_occ_veh: int | None
    receiving_lane_cap_veh: int | None
    forecast_upstream_peak_veh: int | None = None
    forecast_receiving_peak_veh: int | None = None
    leader_gap_m: float | None = None
    leader_speed_mps: float | None = None
    detector_max_gap_s: float | None = None
    detector_time_since_last_veh_s: float | None = None
    predicted_det_headway_native_s: float | None = None
    predicted_det_headway_advised_s: float | None = None
    startup_lost_time_s: float = 2.0
    sat_headway_s: float = 2.0
    cmd_latency_s: float = 0.0
    headway_uncertainty_s: float = 0.25
    phase_index: int = 0
    follower_gap_m: float | None = None
    follower_speed_mps: float | None = None
    # A measured loop position allows projecting the proposed speed directly.
    detector_distance_m: float | None = None
    # Additional loops, each (distance to loop in m, detection age in s, max gap in s).
    secondary_detectors: tuple[tuple[float, float | None, float], ...] = ()
    # Scheduled phase expiry also informs the movement timing window.
    # V7 DI also needs its original edge-wide occupancy and queue observations.
    phase_remaining_s: float | None = None
    legacy_approach_occ: float | None = None
    legacy_queue_veh_ahead: int | None = None


def _count(telemetry, key):
    if telemetry is not None:
        telemetry[key] = telemetry.get(key, 0) + 1


def _abstain(telemetry, reason):
    _count(telemetry, "abstain_" + reason)
    return None


def _nonnegative(*values):
    return all(x is not None and math.isfinite(x) and x >= 0 for x in values)


def _sensed(s):
    return (s.veh_id and s.lane_id and s.edge_id and s.movement_id and s.tl_id
            and isinstance(s.is_actuated, bool)
            and _nonnegative(s.tl_link_index, s.phase_index, s.now_s, s.cmd_latency_s,
                             s.speed_mps, s.sim_dt, s.speed_limit_mps, s.dist_to_stopline_m,
                             s.queue_veh_ahead_same_lane)
            and min(s.sim_dt, s.speed_limit_mps, s.dist_to_stopline_m) > 0
            and ((s.leader_gap_m is None and s.leader_speed_mps is None)
                 or _nonnegative(s.leader_gap_m, s.leader_speed_mps)))


def _signal_ok(s, allow_green=False):
    w = s.timing
    if not (w and w.timing_valid and w.signal_state == s.signal_state
            and _nonnegative(w.earliest_green_s, w.latest_green_s, w.earliest_red_s,
                             w.latest_red_s, w.cycle_s)
            and w.earliest_green_s <= w.latest_green_s
            and w.earliest_green_s <= w.earliest_red_s and w.latest_green_s <= w.latest_red_s
            and w.earliest_red_s <= w.latest_red_s and w.cycle_s > 0):
        return False
    if s.signal_state in RED:
        return w.earliest_green_s - s.cmd_latency_s > s.sim_dt
    return (allow_green and s.signal_state in GREEN and _nonnegative(w.green_end_s, w.next_green_s)
            and w.green_end_s > s.cmd_latency_s + s.sim_dt and w.next_green_s >= w.green_end_s)


def forecast_storage_peaks(timing, upstream_occ, receiving_occ, approaching, outflow, *, on_stop_lane=True):
    """Keep GRG's one-slot allowance even when no other vehicle is approaching."""
    usable_green = max(0., timing.earliest_red_s - timing.earliest_green_s) if timing.timing_valid else 15.
    inflow = min(upstream_occ, max(1, int(usable_green // 2.)))
    return (upstream_occ + max(1, approaching + int(not on_stop_lane)),
            max(receiving_occ + 1, receiving_occ + inflow - outflow))


def _storage_ok(s):
    for occ, cap, peak in (
        (s.upstream_lane_occ_veh, s.upstream_lane_cap_veh, s.forecast_upstream_peak_veh),
        (s.receiving_lane_occ_veh, s.receiving_lane_cap_veh, s.forecast_receiving_peak_veh),
    ):
        if not _nonnegative(occ, cap) or cap < 2:
            return False
        if peak is None:
            peak = occ + 1
        if not _nonnegative(peak) or max(occ, peak) > cap - 1:
            return False
    return True


def _detector_ok(s, command):
    if not s.is_actuated:
        return True
    if not _nonnegative(s.headway_uncertainty_s):
        return False

    def preserves_gap(gap, native, advised):
        return (_nonnegative(gap, native, advised) and gap > 0
                and (native > gap or advised + s.headway_uncertainty_s <= gap))

    loops = s.secondary_detectors
    if s.detector_distance_m is None:
        if not preserves_gap(s.detector_max_gap_s, s.predicted_det_headway_native_s,
                             s.predicted_det_headway_advised_s):
            return False
    else:
        loops = ((s.detector_distance_m, s.detector_time_since_last_veh_s, s.detector_max_gap_s), *loops)
    for distance, age, gap in loops:
        if not math.isfinite(distance):
            return False
        if distance <= 0:
            continue
        if not _nonnegative(age) or min(command, s.speed_mps) <= 0:
            return False
        if not preserves_gap(gap, age + distance / s.speed_mps, age + distance / command):
            return False
    return True


def _discharge_ok(s, command, slot):
    """Project constant-speed arrivals and service at the lane's saturation headway."""
    end = s.timing.green_end_s
    if end is None:
        end = s.timing.earliest_red_s
    native = s.dist_to_stopline_m / s.speed_mps
    advised = s.dist_to_stopline_m / command
    clearance = max(native, slot)
    if not _nonnegative(end) or clearance >= end:
        return False
    if advised > clearance + 1e-9 or (advised > slot + 0.5 and native < advised):
        return False
    if s.follower_speed_mps is None and s.follower_gap_m is None:
        return True
    if not _nonnegative(s.follower_speed_mps, s.follower_gap_m):
        return False
    vf = s.follower_speed_mps
    if vf == 0:
        return True
    # Within one saturation headway, forecast a platoon maintaining its
    # spacing. A more distant follower approaches at its observed speed.
    def follower_clearance(speed):
        close = s.follower_gap_m <= vf * s.sat_headway_s
        arrival = (s.dist_to_stopline_m + s.follower_gap_m) / (min(vf, speed) if close else vf)
        return max(arrival, max(slot, s.dist_to_stopline_m / speed) + s.sat_headway_s)

    baseline = follower_clearance(s.speed_mps)
    return baseline >= end or follower_clearance(command) <= baseline + 1e-9


def compute_grg_command(state, b_c=1.5, enable_discharge_guard=True, enable_storage_guard=True,
                        enable_detector_guard=True, telemetry=None) -> float | None:
    """Request one speed for the next simulation interval, or yield to car following."""
    s = state
    if not (_sensed(s) and _nonnegative(s.startup_lost_time_s, s.sat_headway_s, b_c)
            and s.sat_headway_s > 0 and b_c > 0):
        return _abstain(telemetry, "sensing")
    if not _signal_ok(s):
        return _abstain(telemetry, "signal")
    if enable_storage_guard and not _storage_ok(s):
        return _abstain(telemetry, "storage")
    slot = s.timing.earliest_green_s + s.startup_lost_time_s + s.queue_veh_ahead_same_lane * s.sat_headway_s
    target = s.dist_to_stopline_m / slot
    if not 0 < target < s.speed_mps:
        return _abstain(telemetry, "target")
    command = min(s.speed_mps, s.speed_limit_mps, max(target, s.speed_mps - b_c * s.sim_dt))
    if ((command < 1.5 and s.dist_to_stopline_m > 15.0)
            or (s.leader_gap_m is not None and s.leader_gap_m < 8.0)):
        return _abstain(telemetry, "safety")
    if enable_discharge_guard and not _discharge_ok(s, command, slot):
        return _abstain(telemetry, "discharge")
    if enable_detector_guard and not _detector_ok(s, command):
        return _abstain(telemetry, "detector")
    return command


class _CheckedMPC(v7.CalibratedEcoMPC):
    """V7 horizon, nonlinear cost and constraints with checked SLSQP results."""

    def solve_speed(self, vid, now_s, sim_dt, v0, v_ref, v_max, a_max, d_max,
                    stop_dist_m, ldr_gap_m, ldr_spd, replan_stride_s=1.5):
        if ldr_gap_m is not None and ldr_gap_m < 8:
            self.stats["yields"] += 1
            return None
        cached = self._cache.get(vid)
        if cached and 0 < now_s - cached[0] < replan_stride_s - 1e-6:
            self.stats["cache_hits"] += 1
            return float(np.clip(v0 + cached[1] * sim_dt, 0, v_max))

        v = min(v0, v_max)
        ref = np.clip(v_ref, 0, v_max)
        x0 = v * self.time
        mats = [self.v_jac]
        upper = [np.full(self.steps, v_max - v)]
        if stop_dist_m is not None and stop_dist_m > 2:
            mats.append(self.x_jac)
            upper.append(stop_dist_m - 1.5 - x0)
        if ldr_gap_m is not None:
            mats.append(self.x_jac)
            upper.append(ldr_gap_m - 2.5 + ldr_spd * self.time - x0)
        ub = np.concatenate(upper)
        lb = np.full(ub.shape, -np.inf)
        lb[:self.steps] = -v
        constraint = LinearConstraint(np.vstack(mats), lb, ub)

        def braking(rate):
            return np.diff(np.maximum(0, v - rate * np.r_[0, self.time])) / self.dt

        initial = np.zeros(self.steps)
        if stop_dist_m is not None and stop_dist_m < x0[-1]:
            initial = braking(min(d_max, max(0.5, v*v / (2 * max(stop_dist_m - 2, 1)))))
        if len(mats) > 1 and np.min(upper[-1] - mats[-1] @ initial) < -0.5:
            initial = braking(d_max)
            if np.min(ub - constraint.A @ initial) < -0.2:
                self.stats["yields"] += 1
                return None

        def objective(a):
            speed = v + self.v_jac @ a
            denom = np.maximum(speed, 0.5)
            moving = speed > 0.5
            fuel = v7.B0 + v7.B1 * speed + v7.B2 * speed**2 + v7.B3 * speed**3
            df = v7.B1 + 2 * v7.B2 * speed + 3 * v7.B3 * speed**2
            econ = fuel / denom
            cost = self.w_fuel * econ**2 + 0.5 * (
                self.w_accel * a**2 + self.w_speed * (speed - ref)**2)
            dv = (2 * self.w_fuel * econ * (df - moving * econ) / denom
                  + self.w_speed * (speed - ref))
            dx = np.zeros_like(a)
            if ldr_gap_m is not None:
                gap = upper[-1] - self.x_jac @ a
                exp = -self.gap_alpha * (gap / denom - self.headway_s)
                weight = self.gap_weight * np.exp(np.clip(exp, -40, 40))
                deriv = (np.abs(exp) < 40) * weight * self.gap_alpha / denom
                error = self.headway_s * speed - gap
                cost += 0.5 * weight * error**2
                dv += (0.5 * moving * deriv * gap / denom * error**2
                       + weight * error * self.headway_s)
                dx = 0.5 * deriv * error**2 + weight * error
            grad = self.v_jac.T @ dv + self.x_jac.T @ dx + self.w_accel * a
            return float(self.dt * cost.sum()), self.dt * grad

        try:
            result = minimize(objective, initial, method="SLSQP", jac=True,
                              bounds=Bounds(-d_max, a_max), constraints=[constraint],
                              options={"maxiter": 40, "ftol": 1e-5})
        except (ValueError, ArithmeticError, RuntimeError):
            result = None
        if (result is None or not result.success or result.x is None
                or not np.isfinite(result.x).all() or not math.isfinite(result.fun)):
            self.stats["failures"] += 1
            self.drop(vid)
            return None
        a0 = float(np.clip(result.x[0], -d_max, a_max))
        self.stats["solves"] += 1
        self._cache[vid] = (now_s, a0)
        return float(np.clip(v + a0 * sim_dt, 0, v_max))


def _pure_red_v7(s):
    """Frozen _pure_red_speed from v7_2_complete_mfd_runner.py, lines 162–175."""
    d, v, dt = s.dist_to_stopline_m, s.speed_mps, s.sim_dt
    if s.signal_state not in ("r", "y", "Y") or d > 240 or d <= 20:
        return None
    if s.leader_gap_m is not None and s.leader_gap_m < 18 and s.leader_speed_mps < 2:
        return None
    vg = d / max(s.phase_remaining_s + 1, 0.5)
    if 7.5 <= vg <= s.speed_limit_mps - 0.5:
        return max(vg, v - 1.6 * dt)
    if d <= v**2 / 3.2 + 8 and v > 4:
        return max(3.5, v - 1.6 * dt)
    return None


def _legacy_command(strategy, s, solver, telemetry):
    if not _nonnegative(s.phase_remaining_s) or s.signal_state not in ("r", "y", "Y", "g", "G"):
        return _abstain(telemetry, "signal")
    if strategy == "pure_red_v7":
        return _pure_red_v7(s)
    if not _nonnegative(s.legacy_approach_occ, s.legacy_queue_veh_ahead):
        return _abstain(telemetry, "sensing")
    sig = s.tl_id, s.tl_link_index, s.dist_to_stopline_m, s.signal_state
    # V7 DI ignores max-gap and exits on green before using next_red_s.
    return v7.compute_v7_control_speed(
        strategy.removesuffix("_v7"), s.veh_id, s.now_s, s.sim_dt, s.speed_mps,
        s.speed_limit_mps, sig, s.phase_remaining_s, 40.0, s.legacy_queue_veh_ahead,
        s.legacy_approach_occ, s.detector_max_gap_s, s.leader_gap_m, s.leader_speed_mps, solver,
    )[0]


def _literature_command(strategy, s, solver, telemetry):
    di = strategy in CHALLENGERS
    if not _signal_ok(s, allow_green=not di):
        return _abstain(telemetry, "signal")
    if di and not _storage_ok(s):
        return _abstain(telemetry, "storage")
    w = s.timing
    on_green = s.signal_state in GREEN
    remaining = w.green_end_s if on_green else w.earliest_green_s
    intervening = w.next_green_s - remaining if on_green else 0.0
    family = CHALLENGERS[strategy] if di else ORIGINALS[strategy]
    # Preserve GLOSA, raised-cosine GlidePath, queue-wave and MPC reference laws.
    command, _ = v7._base_eco_target(
        family, s.veh_id, s.now_s, s.sim_dt, s.speed_mps, s.speed_limit_mps,
        s.dist_to_stopline_m, "G" if on_green else "r", remaining, intervening,
        s.queue_veh_ahead_same_lane, s.leader_gap_m, s.leader_speed_mps, solver,
    )
    if not di or command is None:
        return command
    n = s.queue_veh_ahead_same_lane
    sync = max(0, s.dist_to_stopline_m - 7.5 * n) / (remaining + 1.8 * n)
    if remaining <= 2.5 and n == 0 and s.speed_mps <= sync + 1.2:
        return _abstain(telemetry, "rolling_release")
    if 5.5 <= sync <= s.speed_limit_mps - 0.3:
        command = max(command, 0.95 * sync)
    if command >= s.speed_mps:
        return _abstain(telemetry, "target")
    weight = v7.smooth_ramp_down(s.upstream_lane_occ_veh / s.upstream_lane_cap_veh, 0.5, 0.78)
    if weight <= 0.03:
        return _abstain(telemetry, "spillback")
    speed = min(s.speed_limit_mps, s.speed_mps + weight * max(-1.8 * s.sim_dt, command - s.speed_mps))
    if not _detector_ok(s, speed):
        return _abstain(telemetry, "detector")
    return speed


def compute_matched_withhold_prob(grg_result_json, plain_red_result_json) -> float:
    """Keep fraction matching GRG's red advisory rate in paired runs.

    Accept a runner result, a qualification case, or its telemetry, as a
    mapping or JSON file. Thinning can only lower the plain-red rate.
    """
    def rate(result):
        if not isinstance(result, Mapping):
            result = json.loads(Path(result).read_text(encoding="utf-8"))
        stats = result.get("advisory_telemetry", result.get("telemetry", result))
        if not stats["eligible_red_steps"]:
            raise ValueError("Matching requires observed red opportunities in both runs")
        return stats["commanded_steps"] / stats["eligible_red_steps"]

    target, plain = rate(grg_result_json), rate(plain_red_result_json)
    if not plain:
        raise ValueError("Matching requires plain-red commands")
    return min(1.0, target / plain)


@dataclass(slots=True)
class _MovementLatch:
    latched: bool = False
    clean_cycles: int = 0
    last_state_kind: str | None = None
    pre_green_queued: set[str] = field(default_factory=set)
    final_green_queued: set[str] = field(default_factory=set)
    cycle_storage_breach: bool = False
    cycle_min_spare_slots: int | None = None

    def _latch(self, telemetry):
        if not self.latched:
            telemetry["hysteresis_latch_activations"] += 1
        self.latched = True
        self.clean_cycles = 0

    def observe(self, states, telemetry, movement_signal=None):
        """Process the movement once, before any command on this tick."""
        signal = states[0].signal_state if states else movement_signal[0]
        kind = "RED" if signal in RED else "GREEN" if signal in GREEN else "OTHER"
        queued = {s.veh_id for s in states if s.speed_mps < 2.}
        spare = min((
            cap - max(occ, occ + 1 if peak is None else peak)
            for s in states for occ, cap, peak in (
                (s.upstream_lane_occ_veh, s.upstream_lane_cap_veh, s.forecast_upstream_peak_veh),
                (s.receiving_lane_occ_veh, s.receiving_lane_cap_veh, s.forecast_receiving_peak_veh),
            ) if _nonnegative(occ, cap) and (peak is None or _nonnegative(peak))
        ), default=None)
        if not states:
            _, up, up_cap, rec, rec_cap = movement_signal
            spare = min(up_cap - up, rec_cap - rec) - 1
        breach = spare is not None and spare < 1
        if self.last_state_kind == "GREEN" and kind != "GREEN":
            # Either side of the switch may be the last observation of a stopped vehicle.
            residual = self.final_green_queued or self.pre_green_queued.intersection(queued)
            if residual or self.cycle_storage_breach or breach:
                self._latch(telemetry)
            elif self.cycle_min_spare_slots is not None and self.cycle_min_spare_slots >= 2:
                self.clean_cycles += 1
                if self.latched and self.clean_cycles >= 2:
                    self.latched = False
                    telemetry["hysteresis_latch_clears"] += 1
            else:
                self.clean_cycles = 0
            self.pre_green_queued.clear()
            self.final_green_queued.clear()
            self.cycle_storage_breach = False
            self.cycle_min_spare_slots = None

        if breach:
            self._latch(telemetry)
            self.cycle_storage_breach = True
        if spare is not None and (self.cycle_min_spare_slots is None or spare < self.cycle_min_spare_slots):
            self.cycle_min_spare_slots = spare
        if kind == "RED":
            self.pre_green_queued.update(queued)
        elif kind == "GREEN":
            self.final_green_queued = self.pre_green_queued.intersection(queued)
        self.last_state_kind = kind


class V8ControllerSuite:
    """One arm per run. set_speed(veh_id, -1.0) restores native car following."""

    def __init__(self, strategy: str, *, seed=1001, withhold_keep_prob=0.5, b_c=1.5,
                 cmd_latency_s=None, headway_uncertainty_s=None):
        if strategy not in V8_STRATEGIES:
            raise ValueError(f"Unknown strategy {strategy}")
        if not 0 <= withhold_keep_prob <= 1 or not math.isfinite(b_c) or b_c <= 0:
            raise ValueError("Expected a keep probability in [0,1] and positive braking rate")
        self.strategy, self.seed = strategy, seed
        self.withhold_keep_prob, self.b_c = withhold_keep_prob, b_c
        self.cmd_latency_s, self.headway_uncertainty_s = cmd_latency_s, headway_uncertainty_s
        if any(x is not None and not _nonnegative(x) for x in (cmd_latency_s, headway_uncertainty_s)):
            raise ValueError("Latency and headway uncertainty must be finite and nonnegative")
        self.telemetry = Counter(eligible_red_steps=0, commanded_steps=0, commanded_red_steps=0,
                                 empirical_advisory_rate=0.0)
        self.solver = _CheckedMPC() if strategy.startswith("eco_mpc") else None
        self._contexts = {}
        self._commanded = set()
        self._pending = {}
        if strategy == "grg_h_v8":
            self._latches = defaultdict(_MovementLatch)

    def _configured(self, s):
        if self.strategy == "grg_h_v8":
            # Direct suite callers can supply their own forecasts.
            for name, occ in (("forecast_upstream_peak_veh", s.upstream_lane_occ_veh),
                              ("forecast_receiving_peak_veh", s.receiving_lane_occ_veh)):
                peak = getattr(s, name)
                if _nonnegative(peak, occ) and peak < occ + 1:
                    s = replace(s, **{name: occ + 1})
        latency = self.cmd_latency_s if self.cmd_latency_s is not None else s.cmd_latency_s
        uncertainty = (self.headway_uncertainty_s if self.headway_uncertainty_s is not None
                       else s.headway_uncertainty_s)
        if latency == s.cmd_latency_s and uncertainty == s.headway_uncertainty_s:
            return s
        return replace(s, cmd_latency_s=latency, headway_uncertainty_s=uncertainty)

    def compute_command(self, state: ApproachState, step_idx: int = 0) -> float | None:
        """Compute an advisory without writing it or changing the latency queue."""
        return self._advisory(self._configured(state), step_idx)

    def _advisory(self, state, step_idx):
        arm, counts = self.strategy, self.telemetry
        if arm == "no_eco":
            return None
        if arm == "grg_h_v8":
            if self._latches[state.movement_id].latched:
                return _abstain(counts, "hysteresis_latch")
            return compute_grg_command(state, b_c=self.b_c, telemetry=counts)
        if arm in ("grg_v8", "pure_red_v8", "pure_red_storage_v8", "grg_withholding_v8"):
            full = arm == "grg_v8"
            speed = compute_grg_command(
                state, self.b_c, enable_discharge_guard=full,
                enable_storage_guard=full or arm == "pure_red_storage_v8",
                enable_detector_guard=full, telemetry=counts,
            )
            if speed is not None and arm == "grg_withholding_v8":
                key = f"{self.seed}:{state.veh_id}:{step_idx}".encode()
                draw = int.from_bytes(hashlib.sha256(key).digest(), "big") / 2**256
                if draw >= self.withhold_keep_prob:
                    return _abstain(counts, "withholding")
            return speed

        if not _sensed(state):
            return _abstain(counts, "sensing")
        before = self.solver.stats["failures"] if self.solver else 0
        if arm.endswith("_v7"):
            speed = _legacy_command(arm, state, self.solver, counts)
        else:
            # V7's stride reuses acceleration after feedback or a guard has changed.
            if self.solver:
                self.solver.drop(state.veh_id)
            speed = _literature_command(arm, state, self.solver, counts)
        if self.solver and self.solver.stats["failures"] != before:
            return _abstain(counts, "solver")
        if speed is not None and not _nonnegative(speed):
            return _abstain(counts, "nonfinite")
        return speed

    @staticmethod
    def _context(s):
        return (s.edge_id, s.lane_id, s.movement_id, s.tl_id, s.tl_link_index,
                s.phase_index, s.timing.phase_index if s.timing else None,
                s.signal_state, s.cmd_latency_s)

    def _release(self, vid, set_speed):
        if vid in self._commanded:
            set_speed(vid, -1.0)
            self._commanded.remove(vid)
            self.telemetry["released"] += 1

    def clear_stale_commands(self, active_vehicle_ids: set[str], set_speed: Callable,
                             states: Mapping[str, ApproachState] | None = None):
        """Discard both issued and pending requests on exit or context change."""
        for vid, old in list(self._contexts.items()):
            if vid in active_vehicle_ids and (
                states is None or (vid in states and self._context(states[vid]) == old)
            ):
                continue
            self._release(vid, set_speed)
            self._pending.pop(vid, None)
            del self._contexts[vid]
            if self.solver:
                self.solver.drop(vid)

    def _delayed(self, s, step_idx, speed):
        """Validate a due request against the current movement, speed and guards."""
        queue = self._pending.setdefault(s.veh_id, deque())
        if speed is not None:
            queue.append((s.now_s + s.cmd_latency_s, step_idx, speed))
        if not queue or queue[0][0] > s.now_s + 1e-9:
            return None
        due, origin, candidate = queue.popleft()
        if s.now_s - due >= s.sim_dt or candidate > s.speed_limit_mps:
            return _abstain(self.telemetry, "latency")
        # Reuse the current decision, including any solver failure. Withholding
        # refers to the original draw, and delivery consumes no further latency.
        valid = speed
        if self.strategy == "grg_withholding_v8" or (
            self.strategy.endswith("_v8") and not _signal_ok(s, self.strategy in ORIGINALS)
        ):
            valid = self._advisory(replace(s, cmd_latency_s=0.0), origin)
        if (self.strategy in ("grg_v8", "grg_h_v8") or self.strategy in CHALLENGERS) and not _detector_ok(s, candidate):
            return _abstain(self.telemetry, "delivery_detector")
        if valid is None:
            return _abstain(self.telemetry, "latency")
        if self.strategy not in ORIGINALS and self.strategy.endswith("_v8"):
            if candidate >= s.speed_mps or candidate < valid:
                return _abstain(self.telemetry, "latency")
        return candidate

    def step(self, states: Iterable[ApproachState], step_idx: int, set_speed: Callable,
             movement_signals: Mapping[str, tuple[str, int, int, int, int]] | None = None,
             abstentions: dict[str, str] | None = None):
        """Process the complete controlled membership, including an empty tick."""
        live = {s.veh_id: self._configured(s) for s in states}
        self.clear_stale_commands(set(live), set_speed, live)
        if self.strategy == "grg_h_v8":
            by_movement = defaultdict(list)
            for s in live.values():
                by_movement[s.movement_id].append(s)
            for movement, observed in by_movement.items():
                self._latches[movement].observe(observed, self.telemetry)
            for movement, observation in (movement_signals or {}).items():
                if movement not in by_movement:
                    self._latches[movement].observe((), self.telemetry, observation)
        for vid, s in live.items():
            self._contexts[vid] = self._context(s)
            self.telemetry["observations"] += 1
            self.telemetry["eligible_red_steps"] += int(s.signal_state in RED)
            # SUMO can report the old colour at exact switch time. A request
            # here would execute during the next phase's first integration step.
            if s.phase_remaining_s is not None and not (
                math.isfinite(s.phase_remaining_s) and s.phase_remaining_s > 0
            ):
                self.telemetry["abstain_phase_boundary"] += 1
                if abstentions is not None:
                    abstentions[vid] = "phase_boundary"
                self._release(vid, set_speed)
                self._pending.pop(vid, None)
                if self.solver:
                    self.solver.drop(vid)
                continue
            if abstentions is not None:
                before = self.telemetry.copy()
            speed = self._advisory(s, step_idx)
            if _nonnegative(s.cmd_latency_s) and s.cmd_latency_s > 0:
                speed = self._delayed(s, step_idx, speed)
            if speed is None:
                if abstentions is not None:
                    abstentions[vid] = next((key.removeprefix("abstain_") for key, n in self.telemetry.items()
                                             if key.startswith("abstain_") and n > before[key]),
                                            "latency_pending" if self._pending.get(vid) else "native")
                self._release(vid, set_speed)
                continue
            set_speed(vid, speed)
            self._commanded.add(vid)
            self.telemetry["commands"] += 1
            self.telemetry["commanded_steps"] += 1
            self.telemetry["commanded_red_steps"] += int(s.signal_state in RED)
        self.telemetry["empirical_advisory_rate"] = (
            self.telemetry["commanded_red_steps"] / max(1, self.telemetry["eligible_red_steps"]))


# The SUMO distribution's "cross" fixture has separate turn pockets and
# eight static / twelve actuated phases. Link 7 is the 1si_1 -> 2o_0 through lane.
_DT = 0.5
_IN, _OUT, _TLS, _LINK = "1si_1", "2o_0", "0", 7
_INCOMING = ("1fi_0",)  # Direct predecessor of 1si_1 in cross.net.xml.


def _observe_approach(api, phases, loop, latency, strategy=None):
    vehicle, tl = api.vehicle, api.trafficlight
    ids = api.lane.getLastStepVehicleIDs(_IN)
    if not ids:
        return {}
    now = api.simulation.getTime()
    phase = tl.getPhase(_TLS)
    phase_remaining = max(0.0, tl.getNextSwitch(_TLS) - now)
    timing = compute_movement_phase_windows(
        phases, phase, tl.getSpentDuration(_TLS), _LINK, loop is not None, phase_remaining)
    data = sorted((vehicle.getLanePosition(v), vehicle.getSpeed(v), v) for v in ids)
    length = api.lane.getLength(_IN)
    downstream = api.lane.getLastStepVehicleNumber(_OUT)
    upstream_peak = receiving_peak = None
    if strategy == "grg_h_v8":
        horizon = max(0., timing.earliest_green_s) if timing.timing_valid else 0.
        approaching = sum(
            api.lane.getLength(lane) - vehicle.getLanePosition(vid)
            <= max(vehicle.getAllowedSpeed(vid), vehicle.getSpeed(vid)) * horizon
            for lane in _INCOMING for vid in api.lane.getLastStepVehicleIDs(lane)
        )
        outflow = sum(
            (api.lane.getLength(_OUT) - vehicle.getLanePosition(vid)) / speed <= horizon
            for vid in api.lane.getLastStepVehicleIDs(_OUT) if (speed := vehicle.getSpeed(vid)) > 2.
        )
        upstream_peak, receiving_peak = forecast_storage_peaks(timing, len(ids), downstream, approaching, outflow)
    states = {}
    ahead = sum(speed < 2 for _, speed, _ in data)
    first = 0
    for i, (pos, speed, vid) in enumerate(data):
        signals = vehicle.getNextTLS(vid)
        if not signals or tuple(signals[0][:2]) != (_TLS, _LINK):
            raise RuntimeError(f"Unexpected movement for {vid} at {now} s")
        _, _, distance, signal = signals[0]
        while first < len(data) and data[first][0] <= pos + 1:
            ahead -= int(data[first][1] < 2)
            first += 1
        leader = vehicle.getLeader(vid, 120.0)
        following = data[i - 1] if i else None
        states[vid] = ApproachState(
            veh_id=vid, now_s=now, sim_dt=_DT, speed_mps=speed,
            speed_limit_mps=vehicle.getAllowedSpeed(vid), dist_to_stopline_m=distance,
            lane_id=_IN, edge_id="1si", movement_id=f"{_IN}|{_TLS}|{_LINK}|{_OUT}",
            tl_id=_TLS, tl_link_index=_LINK, signal_state=signal, is_actuated=loop is not None,
            timing=timing, phase_index=phase, queue_veh_ahead_same_lane=ahead,
            upstream_lane_occ_veh=len(ids), upstream_lane_cap_veh=int(length // 7.5),
            receiving_lane_occ_veh=downstream,
            receiving_lane_cap_veh=int(api.lane.getLength(_OUT) // 7.5),
            forecast_upstream_peak_veh=upstream_peak, forecast_receiving_peak_veh=receiving_peak,
            leader_gap_m=leader[1] if leader and leader[0] else None,
            leader_speed_mps=vehicle.getSpeed(leader[0]) if leader and leader[0] else None,
            follower_gap_m=pos - following[0] if following else None,
            follower_speed_mps=following[1] if following else None,
            detector_max_gap_s=float(tl.getParameter(_TLS, "max-gap")) if loop else None,
            detector_time_since_last_veh_s=api.inductionloop.getTimeSinceDetection(loop) if loop else None,
            detector_distance_m=api.inductionloop.getPosition(loop) - pos if loop else None,
            cmd_latency_s=latency, phase_remaining_s=phase_remaining,
            legacy_approach_occ=min(1.0, 6.5 * len(ids) / (3 * length)),
            legacy_queue_veh_ahead=ahead,
        )
    return states


def _run_case(api, fixture, strategy, offset, actuated, keep_prob, b_c, latency, uncertainty):
    cmd = ["sumo", "-n", str(fixture / "cross.net.xml"), "--step-length", str(_DT),
           "--seed", "1001", "--no-step-log", "--time-to-teleport", "-1"]
    if actuated:
        cmd.extend(["-a", str(fixture / "cross.tls_opt.add.xml")])
    api.start(cmd)
    try:
        tl, vehicle, sim = api.trafficlight, api.vehicle, api.simulation
        logic = next(p for p in tl.getAllProgramLogics(_TLS) if p.programID == tl.getProgram(_TLS))
        if logic.type != (3 if actuated else 0):
            raise RuntimeError("Qualification fixture has the wrong signal program")
        (_, receiving, internal), = tl.getControlledLinks(_TLS)[_LINK]
        if receiving != _OUT or not internal:
            raise RuntimeError("Unexpected through movement in SUMO cross fixture")
        loop = None
        if actuated:
            tl.setParameter(_TLS, "max-gap", "3.0")
            loop, = (d for d in api.inductionloop.getIDList() if api.inductionloop.getLaneID(d) == _IN)
        api.route.add("through", ["1si", "2o"])
        api.vehicletype.setImperfection("DEFAULT_VEHTYPE", 0)
        api.vehicletype.setSpeedDeviation("DEFAULT_VEHTYPE", 0)
        vehicles = [f"v{i}" for i in range(8 if actuated else 1)]
        for i, vid in enumerate(vehicles):
            vehicle.add(vid, "through", depart=str(offset + 2.5*i), departLane="1", departSpeed="max")

        suite = V8ControllerSuite(strategy, withhold_keep_prob=keep_prob, b_c=b_c,
                                  cmd_latency_s=latency, headway_uncertainty_s=uncertainty)
        departed, arrived, crossings, detections = [], [], {}, {}
        counts, active = Counter(), {}

        def send(vid, speed):
            vehicle.setSpeed(vid, speed)
            if speed < 0:
                active.pop(vid, None)
            else:
                active[vid] = speed

        if offset:
            api.simulationStep(offset)
        for tick in range(int(180 / _DT)):
            states = _observe_approach(api, logic.phases, loop, latency, strategy)
            empty_signal = None
            if strategy == "grg_h_v8" and not states:
                empty_signal = {f"{_IN}|{_TLS}|{_LINK}|{_OUT}": (
                    tl.getRedYellowGreenState(_TLS)[_LINK], 0, int(api.lane.getLength(_IN) // 7.5),
                    api.lane.getLastStepVehicleNumber(_OUT), int(api.lane.getLength(_OUT) // 7.5))}
            suite.step(states.values(), int(sim.getTime() / _DT), send, movement_signals=empty_signal)
            counts["stale"] += len(active.keys() - states.keys())
            for vid, s in states.items():
                counts["invalid_timing"] += int(not s.timing.timing_valid)
                if vid in active:
                    counts["red_accel"] += int(s.signal_state in RED and active[vid] > s.speed_mps)
                    counts["nonred"] += int(s.signal_state not in RED)
                    counts["yellow"] += int(s.signal_state in ("y", "Y"))
            api.simulationStep()
            now = sim.getTime()
            departed.extend(sim.getDepartedIDList())
            arrived.extend(sim.getArrivedIDList())
            counts["collisions"] += sim.getCollidingVehiclesNumber()
            counts["teleports"] += sim.getStartingTeleportNumber()
            if loop:
                for vid, _, entry, _, _ in api.inductionloop.getVehicleData(loop):
                    detections.setdefault(vid, entry)
            signal_after = tl.getRedYellowGreenState(_TLS)[_LINK]
            for vid, s in states.items():
                if vid in active and s.signal_state in RED:
                    counts["post_green"] += int(signal_after in GREEN)
                    counts["realized_red_accel"] += int(
                        signal_after in RED and vehicle.getSpeed(vid) > s.speed_mps + 1e-8)
                if vehicle.getLaneID(vid) == internal:
                    # Interpolate front crossing between observations on the two linked lanes.
                    d = s.dist_to_stopline_m
                    crossings[vid] = now - _DT + _DT * d / (d + vehicle.getLanePosition(vid))
            if len(arrived) == len(vehicles):
                break
        suite.clear_stale_commands(set(), send)
        conserved = sorted(departed) == sorted(arrived) == sorted(crossings) == vehicles
        guarded = strategy.endswith("_v8") and strategy not in ORIGINALS
        violations = counts["stale"] + counts["post_green"]
        if guarded:
            violations += counts["red_accel"] + counts["nonred"]
        elif strategy in ORIGINALS:
            violations += counts["yellow"]
        times = sorted(crossings.values())
        return {
            "strategy": strategy, "mode": "actuated" if actuated else "static", "offset_s": offset,
            "demand": len(vehicles), "departed": len(departed), "arrived": len(arrived),
            "conserved": conserved, "crossing_s": crossings, "detector_entry_s": detections,
            "discharge_headways_s": [b - a for a, b in zip(times, times[1:])],
            "observed": dict(counts), "telemetry": dict(suite.telemetry),
            "solver": suite.solver.stats if suite.solver else None,
            "prohibited_commands": violations,
            "passed": bool(conserved and not violations and not counts["invalid_timing"]
                           and not counts["collisions"] and not counts["teleports"]
                           and (not actuated or sorted(detections) == vehicles)),
        }
    finally:
        api.close()


def run_qualification(*, withhold_keep_prob=0.5, b_c=1.5, cmd_latency_s=0.0, headway_uncertainty_s=0.25):
    """One isolated car under static timing or eight vehicles under actuated timing.

    Offsets are departure times relative to program start. No traffic from another
    case is present. Return the complete ledger, including historical requests.
    """
    try:
        import libsumo as api
    except (ImportError, OSError):
        import traci as api
    import sumolib

    home = Path(os.environ.get("SUMO_HOME", Path(sumolib.__file__).resolve().parents[2]))
    fixture = home / "tools" / "game" / "cross"
    if not all((fixture / name).is_file() for name in ("cross.net.xml", "cross.tls_opt.add.xml")):
        raise FileNotFoundError("Set SUMO_HOME to a full SUMO installation containing tools/game/cross")
    cases = []
    for actuated in (False, True):
        for offset in range(0, 90, 5):
            for arm in V8_STRATEGIES:
                case = _run_case(api, fixture, arm, offset, actuated, withhold_keep_prob,
                                 b_c, cmd_latency_s, headway_uncertainty_s)
                if arm == "no_eco":
                    baseline = case["crossing_s"]
                case["crossing_delta_vs_no_eco_s"] = {
                    vid: t - baseline[vid] for vid, t in case["crossing_s"].items() if vid in baseline
                }
                cases.append(case)
    passed = sum(row["passed"] for row in cases)
    by_arm = {}
    for arm in V8_STRATEGIES:
        rows = [row["telemetry"] for row in cases if row["strategy"] == arm]
        stats = {key: sum(r[key] for r in rows)
                 for key in ("eligible_red_steps", "commanded_steps", "commanded_red_steps")}
        stats["empirical_advisory_rate"] = stats["commanded_red_steps"] / max(1, stats["eligible_red_steps"])
        by_arm[arm] = stats
    return {
        "backend": api.__name__, "fixture": "SUMO tools/game/cross, link 7",
        "sim_dt": _DT, "cmd_latency_s": cmd_latency_s, "b_c": b_c,
        "withhold_keep_prob": withhold_keep_prob, "seed": 1001,
        "headway_uncertainty_s": headway_uncertainty_s, "advisory_telemetry_by_arm": by_arm,
        "cases_run": len(cases), "cases_passed": passed,
        "red_acceleration_commands_by_arm": {
            arm: sum(row["observed"].get("red_accel", 0) for row in cases if row["strategy"] == arm)
            for arm in V8_STRATEGIES
        },
        "red_commands_across_green_onset": sum(row["observed"].get("post_green", 0) for row in cases),
        "prohibited_commands": sum(row["prohibited_commands"] for row in cases),
        "passed": passed == len(cases) == 684, "cases": cases,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-deterministic", action="store_true")
    mode.add_argument("--run-qualification", action="store_true")
    parser.add_argument("--out-json", "--out", type=Path,
                        help="Qualification result path (V8_1_QUALIFICATION_684.json), or - for standard output")
    parser.add_argument("--withhold-keep-prob", type=float, default=0.5)
    parser.add_argument("--b-c", type=float, default=1.5)
    parser.add_argument("--cmd-latency-s", type=float, default=0.0)
    parser.add_argument("--headway-uncertainty-s", type=float, default=0.25)
    args = parser.parse_args(argv)
    if args.check_deterministic:
        import pytest
        tests = Path(__file__).parent / "tests" / "test_v8_1_controllers.py"
        return pytest.main(["-q", "-p", "no:cacheprovider", "-k", "not test_full_qualification", str(tests)])
    if args.out_json is None or not _nonnegative(args.cmd_latency_s, args.headway_uncertainty_s):
        parser.error("Qualification requires --out-json and nonnegative latency and uncertainty")
    result = run_qualification(withhold_keep_prob=args.withhold_keep_prob, b_c=args.b_c,
                               cmd_latency_s=args.cmd_latency_s, headway_uncertainty_s=args.headway_uncertainty_s)
    payload = json.dumps(result, allow_nan=False)
    if str(args.out_json) == "-":
        print(payload)
    else:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(payload + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in result.items() if k != "cases"}, allow_nan=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
