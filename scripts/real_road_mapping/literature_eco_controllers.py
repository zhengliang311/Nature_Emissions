from __future__ import annotations

import csv
import hashlib
import math
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class VehicleParams:
    accel: float
    decel: float
    sigma: float
    tau: float
    min_gap: float = 2.0


@dataclass(frozen=True)
class ControllerConfig:
    strategy_key: str
    penetration_rate: float = 1.0
    seed: int = 251920
    assignment_key: str | None = None
    lookahead_m: float = 260.0
    control_period_s: float = 1.0
    command_duration_s: float = 4.0
    controlled_roles: tuple[str, ...] = ("upstream", "cluster")
    discharge_guard_roles: tuple[str, ...] = ("upstream", "cluster")
    min_coast_speed_mps: float = 1.5
    min_guidance_speed_mps: float = 3.0
    close_signal_no_command_m: float = 25.0
    max_hold_for_green_s: float = 45.0
    max_speed_drop_per_command_mps: float = 1.5
    green_margin_s: float = 2.0
    red_arrival_buffer_s: float = 1.5
    queue_speed_threshold_mps: float = 1.0
    queue_lookahead_m: float = 180.0
    saturation_headway_s: float = 2.0
    startup_lost_time_s: float = 2.0
    queue_clearance_buffer_s: float = 1.0
    discharge_distance_m: float = 90.0
    cacc_follow_distance_m: float = 45.0
    cacc_relative_speed_mps: float = 1.5
    trace_controls: bool = True


@dataclass(frozen=True)
class NextSignal:
    tls_id: str
    tls_index: int
    distance_m: float
    state: str


@dataclass(frozen=True)
class SignalWindow:
    start_s: float
    end_s: float
    state: str


@dataclass(frozen=True)
class ControlDecision:
    vehicle_id: str
    strategy_key: str
    mode: str
    params_key: str
    road_id: str
    role: str
    speed_mps: float
    commanded_speed_mps: float | None = None
    tls_id: str = ""
    tls_state: str = ""
    tls_distance_m: float | None = None
    queue_ahead_veh: int = 0
    queue_delay_s: float = 0.0
    notes: str = ""


HUMAN = VehicleParams(accel=1.50, decel=4.50, sigma=0.50, tau=1.00)
SPAT_ECO = VehicleParams(accel=1.30, decel=4.00, sigma=0.20, tau=1.00)
QUEUE_ECO = VehicleParams(accel=1.30, decel=4.00, sigma=0.20, tau=1.00)
QUEUE_DISCHARGE = VehicleParams(accel=1.50, decel=4.50, sigma=0.15, tau=1.00)
ACC_FREE = VehicleParams(accel=1.35, decel=4.25, sigma=0.10, tau=1.05)
ACC_CACC_FOLLOW = VehicleParams(accel=1.50, decel=4.50, sigma=0.05, tau=0.90)
ACC_DISCHARGE = VehicleParams(accel=1.50, decel=4.50, sigma=0.05, tau=0.90)


STRATEGY_METADATA: dict[str, dict[str, str]] = {
    "spat_eco_approach": {
        "label": "SPaT-aware eco-approach/departure",
        "literature_anchor": "Yang et al. 2020; Chen et al. 2014",
        "mechanism": "Use signal phase and timing to smooth arrival at green windows and reduce stop-and-go.",
        "controller_scope": "TraCI speed guidance plus mild low-randomness longitudinal parameters.",
    },
    "queue_aware_eco_approach": {
        "label": "queue-aware / discharge-aware eco-approach",
        "literature_anchor": "Dong et al. 2021; Qian 2013",
        "mechanism": "Add a queue-discharge prediction guard so eco-driving does not obstruct stop-line discharge.",
        "controller_scope": "SPaT speed guidance, same-lane queue delay prediction, and human-like discharge protection.",
    },
    "acc_cacc_adaptive": {
        "label": "ACC/CACC-inspired adaptive car-following",
        "literature_anchor": "Kesting et al. 2008; Eco-CACC/platooning literature",
        "mechanism": "Adapt car-following parameters by traffic state to smooth free-flow motion and preserve congested discharge.",
        "controller_scope": "TraCI car-following parameter updates with deterministic penetration-rate sampling.",
    },
}


PARAMETER_PRESETS: dict[str, VehicleParams] = {
    "human": HUMAN,
    "spat_eco": SPAT_ECO,
    "queue_eco": QUEUE_ECO,
    "queue_discharge": QUEUE_DISCHARGE,
    "acc_free": ACC_FREE,
    "acc_cacc_follow": ACC_CACC_FOLLOW,
    "acc_discharge": ACC_DISCHARGE,
}


def run_literature_controller(
    traci_module: object,
    command: list[str],
    variant: str,
    output_dir: Path,
    begin: float,
    end: float,
    edge_roles: dict[str, str],
    config: ControllerConfig,
) -> dict[str, str]:
    counters: Counter[str] = Counter()
    unique_vehicles: set[str] = set()
    controlled_vehicles: set[str] = set()
    errors: list[str] = []
    trace_path = output_dir / "control_traces" / f"{variant}_control_trace.csv"
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    log_path = output_dir / "logs" / f"{variant}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    exit_code = 0
    start = time.monotonic()
    trace_file = None
    writer: csv.DictWriter[str] | None = None
    try:
        if config.trace_controls:
            trace_file = trace_path.open("w", newline="", encoding="utf-8")
            writer = csv.DictWriter(trace_file, fieldnames=trace_fields())
            writer.writeheader()
        traci_module.start(command)
        next_control_time = begin
        while traci_module.simulation.getMinExpectedNumber() > 0:
            now = float(traci_module.simulation.getTime())
            if now > end + 1.0:
                errors.append(f"simulation stopped by guard at {now:.1f} s")
                break
            traci_module.simulationStep()
            now = float(traci_module.simulation.getTime())
            if now + 1e-6 < next_control_time:
                continue
            next_control_time = now + max(config.control_period_s, 0.1)
            for vehicle_id in traci_module.vehicle.getIDList():
                unique_vehicles.add(vehicle_id)
                if not is_controlled_vehicle(vehicle_id, config):
                    counters["uncontrolled_samples"] += 1
                    continue
                decision = control_vehicle(traci_module, vehicle_id, edge_roles, config, counters, errors)
                controlled_vehicles.add(vehicle_id)
                counters["control_samples"] += 1
                counters[f"mode_{decision.mode}_samples"] += 1
                counters[f"role_{decision.role}_samples"] += 1
                if writer is not None:
                    writer.writerow(decision_row(now, decision))
    except Exception as exc:  # pragma: no cover - depends on external SUMO runtime
        exit_code = 1
        errors.append(f"{type(exc).__name__}: {exc}")
    finally:
        try:
            traci_module.close()
        except Exception as exc:  # pragma: no cover
            errors.append(f"close error: {type(exc).__name__}: {exc}")
        if trace_file is not None:
            trace_file.close()

    elapsed = time.monotonic() - start
    lines = [
        f"command: {' '.join(command)}",
        f"strategy_key: {config.strategy_key}",
        f"elapsed_s: {elapsed:.3f}",
        f"exit_code: {exit_code}",
        f"unique_vehicles_seen: {len(unique_vehicles)}",
        f"unique_vehicles_controlled: {len(controlled_vehicles)}",
        f"penetration_rate: {config.penetration_rate:.6f}",
    ]
    lines.extend(f"{key}: {value}" for key, value in sorted(counters.items()))
    if errors:
        lines.extend(["errors:", *errors[:40]])
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "variant": variant,
        "strategy_key": config.strategy_key,
        "exit_code": str(exit_code),
        "elapsed_s": f"{elapsed:.3f}",
        "unique_vehicles_seen": str(len(unique_vehicles)),
        "unique_vehicles_controlled": str(len(controlled_vehicles)),
        "control_samples": str(counters["control_samples"]),
        "control_errors": str(counters["control_errors"]),
        "commanded_speed_samples": str(counters["commanded_speed_samples"]),
        "trace_file": relative_to_root(trace_path) if config.trace_controls else "",
        "log_file": relative_to_root(log_path),
    }


def control_vehicle(
    traci_module: object,
    vehicle_id: str,
    edge_roles: dict[str, str],
    config: ControllerConfig,
    counters: Counter[str],
    errors: list[str],
) -> ControlDecision:
    if config.strategy_key == "spat_eco_approach":
        return control_spat_eco(traci_module, vehicle_id, edge_roles, config, counters, errors)
    if config.strategy_key == "queue_aware_eco_approach":
        return control_queue_aware(traci_module, vehicle_id, edge_roles, config, counters, errors)
    if config.strategy_key == "acc_cacc_adaptive":
        return control_acc_cacc(traci_module, vehicle_id, edge_roles, config, counters, errors)
    raise RuntimeError(f"Unknown literature controller: {config.strategy_key}")


def control_spat_eco(
    traci_module: object,
    vehicle_id: str,
    edge_roles: dict[str, str],
    config: ControllerConfig,
    counters: Counter[str],
    errors: list[str],
) -> ControlDecision:
    road_id = safe_call(lambda: traci_module.vehicle.getRoadID(vehicle_id), "")
    role = control_role(road_id, edge_roles)
    speed = safe_float(safe_call(lambda: traci_module.vehicle.getSpeed(vehicle_id), 0.0))
    if not is_in_control_window(role, config):
        return ControlDecision(vehicle_id, config.strategy_key, "outside_control_window", "human", road_id, role, speed)
    tls = next_signal(traci_module, vehicle_id, config.lookahead_m)
    apply_params(traci_module, vehicle_id, SPAT_ECO, "spat_eco", counters, errors)
    if tls is None:
        return ControlDecision(vehicle_id, config.strategy_key, "spat_cruise", "spat_eco", road_id, role, speed)

    command_speed, mode, notes = spat_speed_command(
        traci_module=traci_module,
        vehicle_id=vehicle_id,
        tls=tls,
        queue_delay_s=0.0,
        config=config,
    )
    if command_speed is not None:
        slow_down(traci_module, vehicle_id, command_speed, config.command_duration_s, counters, errors)
    return ControlDecision(
        vehicle_id=vehicle_id,
        strategy_key=config.strategy_key,
        mode=mode,
        params_key="spat_eco",
        road_id=road_id,
        role=role,
        speed_mps=speed,
        commanded_speed_mps=command_speed,
        tls_id=tls.tls_id,
        tls_state=tls.state,
        tls_distance_m=tls.distance_m,
        notes=notes,
    )


def control_queue_aware(
    traci_module: object,
    vehicle_id: str,
    edge_roles: dict[str, str],
    config: ControllerConfig,
    counters: Counter[str],
    errors: list[str],
) -> ControlDecision:
    road_id = safe_call(lambda: traci_module.vehicle.getRoadID(vehicle_id), "")
    role = control_role(road_id, edge_roles)
    speed = safe_float(safe_call(lambda: traci_module.vehicle.getSpeed(vehicle_id), 0.0))
    if not is_in_control_window(role, config):
        return ControlDecision(vehicle_id, config.strategy_key, "outside_control_window", "human", road_id, role, speed)
    tls = next_signal(traci_module, vehicle_id, config.lookahead_m)
    queue_count = estimate_queue_ahead(traci_module, vehicle_id, tls.distance_m if tls else config.queue_lookahead_m, config)
    queue_delay = queue_discharge_delay(queue_count, config)

    discharge_guard = False
    if role in set(config.discharge_guard_roles):
        discharge_guard = True
    if tls is not None and tls.distance_m <= config.discharge_distance_m and tls.state in {"G", "g"}:
        discharge_guard = True
    if discharge_guard:
        apply_params(traci_module, vehicle_id, QUEUE_DISCHARGE, "queue_discharge", counters, errors)
        return ControlDecision(
            vehicle_id=vehicle_id,
            strategy_key=config.strategy_key,
            mode="queue_discharge_guard",
            params_key="queue_discharge",
            road_id=road_id,
            role=role,
            speed_mps=speed,
            tls_id=tls.tls_id if tls else "",
            tls_state=tls.state if tls else "",
            tls_distance_m=tls.distance_m if tls else None,
            queue_ahead_veh=queue_count,
            queue_delay_s=queue_delay,
            notes="human-like discharge parameters inside the protected approach/core window",
        )

    apply_params(traci_module, vehicle_id, QUEUE_ECO, "queue_eco", counters, errors)
    if tls is None:
        return ControlDecision(
            vehicle_id,
            config.strategy_key,
            "queue_eco_cruise",
            "queue_eco",
            road_id,
            role,
            speed,
            queue_ahead_veh=queue_count,
            queue_delay_s=queue_delay,
        )

    command_speed, mode, notes = spat_speed_command(
        traci_module=traci_module,
        vehicle_id=vehicle_id,
        tls=tls,
        queue_delay_s=queue_delay,
        config=config,
    )
    if command_speed is not None:
        slow_down(traci_module, vehicle_id, command_speed, config.command_duration_s, counters, errors)
    if queue_count > 0:
        mode = "queue_aware_" + mode
    return ControlDecision(
        vehicle_id=vehicle_id,
        strategy_key=config.strategy_key,
        mode=mode,
        params_key="queue_eco",
        road_id=road_id,
        role=role,
        speed_mps=speed,
        commanded_speed_mps=command_speed,
        tls_id=tls.tls_id,
        tls_state=tls.state,
        tls_distance_m=tls.distance_m,
        queue_ahead_veh=queue_count,
        queue_delay_s=queue_delay,
        notes=notes,
    )


def control_acc_cacc(
    traci_module: object,
    vehicle_id: str,
    edge_roles: dict[str, str],
    config: ControllerConfig,
    counters: Counter[str],
    errors: list[str],
) -> ControlDecision:
    road_id = safe_call(lambda: traci_module.vehicle.getRoadID(vehicle_id), "")
    role = control_role(road_id, edge_roles)
    speed = safe_float(safe_call(lambda: traci_module.vehicle.getSpeed(vehicle_id), 0.0))
    if not is_in_control_window(role, config):
        return ControlDecision(vehicle_id, config.strategy_key, "outside_control_window", "human", road_id, role, speed)
    tls = next_signal(traci_module, vehicle_id, config.discharge_distance_m)
    leader_id, leader_gap = leader_info(traci_module, vehicle_id, config.cacc_follow_distance_m)
    leader_speed = safe_float(safe_call(lambda: traci_module.vehicle.getSpeed(leader_id), speed)) if leader_id else speed
    relative_speed = speed - leader_speed

    if role in {"upstream", "cluster"} or (tls is not None and tls.state in {"G", "g"}):
        params = ACC_DISCHARGE
        params_key = "acc_discharge"
        mode = "acc_cacc_discharge"
    elif leader_id and leader_gap <= config.cacc_follow_distance_m and abs(relative_speed) <= config.cacc_relative_speed_mps:
        params = ACC_CACC_FOLLOW
        params_key = "acc_cacc_follow"
        mode = "cacc_follow"
    else:
        params = ACC_FREE
        params_key = "acc_free"
        mode = "acc_free_smooth"

    apply_params(traci_module, vehicle_id, params, params_key, counters, errors)
    command_speed = None
    if leader_id and speed > leader_speed + 0.5:
        command_speed = bounded_speed_reduction(speed, max(0.0, leader_speed), config)
        slow_down(traci_module, vehicle_id, command_speed, config.command_duration_s, counters, errors)
    return ControlDecision(
        vehicle_id=vehicle_id,
        strategy_key=config.strategy_key,
        mode=mode,
        params_key=params_key,
        road_id=road_id,
        role=role,
        speed_mps=speed,
        commanded_speed_mps=command_speed,
        tls_id=tls.tls_id if tls else "",
        tls_state=tls.state if tls else "",
        tls_distance_m=tls.distance_m if tls else None,
        notes=f"leader={leader_id or ''}; gap={leader_gap:.3f}; rel_speed={relative_speed:.3f}",
    )


def spat_speed_command(
    traci_module: object,
    vehicle_id: str,
    tls: NextSignal,
    queue_delay_s: float,
    config: ControllerConfig,
) -> tuple[float | None, str, str]:
    speed = max(0.0, safe_float(safe_call(lambda: traci_module.vehicle.getSpeed(vehicle_id), 0.0)))
    lane_id = safe_call(lambda: traci_module.vehicle.getLaneID(vehicle_id), "")
    speed_limit = max(config.min_coast_speed_mps, safe_float(safe_call(lambda: traci_module.lane.getMaxSpeed(lane_id), 13.9)))
    distance = max(0.1, tls.distance_m)
    if not is_passable_state(tls.state) and distance <= config.close_signal_no_command_m:
        return None, "spat_close_signal_no_command", "close to non-passable signal; leave stopping to SUMO car-following"
    windows = predict_pass_windows(traci_module, tls.tls_id, tls.tls_index, tls.state, horizon_s=180.0)
    if not windows:
        return None, "spat_no_program", "no predictable green window"

    min_travel_time = distance / max(speed_limit, 0.1)
    now_arrival_time = distance / max(speed, config.min_coast_speed_mps)
    for window in windows:
        if window.start_s > config.max_hold_for_green_s:
            continue
        earliest = window.start_s + config.red_arrival_buffer_s
        if queue_delay_s > 0.0:
            earliest = max(earliest, window.start_s + queue_delay_s + config.queue_clearance_buffer_s)
        latest = max(0.0, window.end_s - config.green_margin_s)
        if latest < earliest:
            continue
        if min_travel_time > latest:
            continue
        if window.start_s <= 0.0:
            target_time = min(max(now_arrival_time, earliest), latest)
            mode = "spat_current_green"
        else:
            target_time = max(earliest, min_travel_time)
            mode = "spat_hold_for_green"
        target_speed = clamp(distance / max(target_time, 0.1), config.min_guidance_speed_mps, speed_limit)
        if target_speed < speed - 0.25:
            return bounded_speed_reduction(speed, target_speed, config), mode, f"window={window.start_s:.1f}-{window.end_s:.1f}s"
        return None, mode, f"already compatible with window={window.start_s:.1f}-{window.end_s:.1f}s"
    return None, "spat_unreachable_green", "no feasible near green; leave stop-and-go response to SUMO"


def predict_pass_windows(
    traci_module: object,
    tls_id: str,
    tls_index: int,
    current_state: str,
    horizon_s: float,
) -> list[SignalWindow]:
    now = safe_float(safe_call(lambda: traci_module.simulation.getTime(), 0.0))
    next_switch = safe_float(safe_call(lambda: traci_module.trafficlight.getNextSwitch(tls_id), now))
    remaining = max(0.0, next_switch - now)
    phases = traffic_light_phases(traci_module, tls_id)
    current_phase = int(safe_float(safe_call(lambda: traci_module.trafficlight.getPhase(tls_id), 0)))
    if not phases:
        if is_passable_state(current_state):
            return [SignalWindow(0.0, max(remaining, 0.1), current_state)]
        return [SignalWindow(max(remaining, 0.1), horizon_s, "G")]

    windows: list[SignalWindow] = []
    cursor = 0.0
    phase_count = len(phases)
    for step in range(max(phase_count * 4, 8)):
        phase_index = (current_phase + step) % phase_count
        state, duration = phases[phase_index]
        if step == 0:
            duration = remaining if remaining > 0.0 else duration
        if duration <= 0.0:
            duration = 0.1
        state_char = state[tls_index] if 0 <= tls_index < len(state) else current_state
        if is_passable_state(state_char):
            windows.append(SignalWindow(cursor, cursor + duration, state_char))
        cursor += duration
        if cursor >= horizon_s:
            break
    return windows


def traffic_light_phases(traci_module: object, tls_id: str) -> list[tuple[str, float]]:
    try:
        active_program = traci_module.trafficlight.getProgram(tls_id)
        logics = traci_module.trafficlight.getAllProgramLogics(tls_id)
        logic = None
        for candidate in logics:
            if getattr(candidate, "programID", None) == active_program:
                logic = candidate
                break
        if logic is None and logics:
            logic = logics[0]
        if logic is None:
            return []
        phases = []
        for phase in getattr(logic, "phases", []):
            phases.append((str(getattr(phase, "state", "")), float(getattr(phase, "duration", 0.0))))
        return phases
    except Exception:
        return []


def next_signal(traci_module: object, vehicle_id: str, lookahead_m: float) -> NextSignal | None:
    tls_list = safe_call(lambda: traci_module.vehicle.getNextTLS(vehicle_id), [])
    if not tls_list:
        return None
    raw = tls_list[0]
    if len(raw) < 4:
        return None
    tls_id = str(raw[0])
    tls_index = int(safe_float(raw[1], 0.0))
    distance = safe_float(raw[2], math.inf)
    state = str(raw[3])
    if distance < 0.0 or distance > lookahead_m:
        return None
    return NextSignal(tls_id=tls_id, tls_index=tls_index, distance_m=distance, state=state)


def estimate_queue_ahead(
    traci_module: object,
    vehicle_id: str,
    tls_distance_m: float,
    config: ControllerConfig,
) -> int:
    lane_id = safe_call(lambda: traci_module.vehicle.getLaneID(vehicle_id), "")
    if not lane_id:
        return 0
    this_pos = safe_float(safe_call(lambda: traci_module.vehicle.getLanePosition(vehicle_id), 0.0))
    max_distance = max(0.0, min(config.queue_lookahead_m, tls_distance_m + 10.0))
    queue_count = 0
    for other_id in safe_call(lambda: traci_module.lane.getLastStepVehicleIDs(lane_id), []):
        if other_id == vehicle_id:
            continue
        other_pos = safe_float(safe_call(lambda oid=other_id: traci_module.vehicle.getLanePosition(oid), -1.0))
        if other_pos <= this_pos:
            continue
        distance = other_pos - this_pos
        if distance > max_distance:
            continue
        other_speed = safe_float(safe_call(lambda oid=other_id: traci_module.vehicle.getSpeed(oid), 0.0))
        if other_speed <= config.queue_speed_threshold_mps:
            queue_count += 1
    return queue_count


def queue_discharge_delay(queue_count: int, config: ControllerConfig) -> float:
    if queue_count <= 0:
        return 0.0
    return config.startup_lost_time_s + queue_count * config.saturation_headway_s


def leader_info(traci_module: object, vehicle_id: str, distance_m: float) -> tuple[str, float]:
    leader = safe_call(lambda: traci_module.vehicle.getLeader(vehicle_id, distance_m), None)
    if not leader:
        return "", math.inf
    return str(leader[0]), safe_float(leader[1], math.inf)


def is_controlled_vehicle(vehicle_id: str, config: ControllerConfig) -> bool:
    if config.penetration_rate >= 1.0:
        return True
    if config.penetration_rate <= 0.0:
        return False
    assignment_key = config.assignment_key or config.strategy_key
    text = f"{config.seed}:{assignment_key}:{vehicle_id}"
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()
    bucket = int(digest[:12], 16) / float(0xFFFFFFFFFFFF)
    return bucket < config.penetration_rate


def is_in_control_window(role: str, config: ControllerConfig) -> bool:
    return role in set(config.controlled_roles)


def bounded_speed_reduction(current_speed_mps: float, target_speed_mps: float, config: ControllerConfig) -> float:
    target = max(config.min_guidance_speed_mps, target_speed_mps)
    if current_speed_mps > config.min_guidance_speed_mps:
        target = max(target, current_speed_mps - config.max_speed_drop_per_command_mps)
    return max(0.0, target)


def apply_params(
    traci_module: object,
    vehicle_id: str,
    params: VehicleParams,
    params_key: str,
    counters: Counter[str],
    errors: list[str],
) -> None:
    try:
        traci_module.vehicle.setAccel(vehicle_id, params.accel)
        traci_module.vehicle.setDecel(vehicle_id, params.decel)
        traci_module.vehicle.setImperfection(vehicle_id, params.sigma)
        traci_module.vehicle.setTau(vehicle_id, params.tau)
        traci_module.vehicle.setMinGap(vehicle_id, params.min_gap)
        counters[f"params_{params_key}_samples"] += 1
    except Exception as exc:  # pragma: no cover - depends on SUMO runtime state
        counters["control_errors"] += 1
        if len(errors) < 40:
            errors.append(f"{vehicle_id}: set params {params_key}: {type(exc).__name__}: {exc}")


def slow_down(
    traci_module: object,
    vehicle_id: str,
    target_speed_mps: float,
    duration_s: float,
    counters: Counter[str],
    errors: list[str],
) -> None:
    try:
        traci_module.vehicle.slowDown(vehicle_id, max(0.0, target_speed_mps), max(0.1, duration_s))
        counters["commanded_speed_samples"] += 1
    except Exception as exc:  # pragma: no cover
        counters["control_errors"] += 1
        if len(errors) < 40:
            errors.append(f"{vehicle_id}: slowDown: {type(exc).__name__}: {exc}")


def control_role(road_id: str, edge_roles: dict[str, str]) -> str:
    if road_id in edge_roles:
        return edge_roles[road_id]
    if road_id.startswith(":"):
        return "internal"
    return "other"


def is_passable_state(state: str) -> bool:
    return state in {"G", "g"}


def safe_call(fn: Any, default: Any) -> Any:
    try:
        return fn()
    except Exception:
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def trace_fields() -> list[str]:
    return [
        "time_s",
        "vehicle_id",
        "strategy_key",
        "mode",
        "params_key",
        "road_id",
        "role",
        "speed_mps",
        "commanded_speed_mps",
        "tls_id",
        "tls_state",
        "tls_distance_m",
        "queue_ahead_veh",
        "queue_delay_s",
        "notes",
    ]


def decision_row(time_s: float, decision: ControlDecision) -> dict[str, str]:
    return {
        "time_s": f"{time_s:.3f}",
        "vehicle_id": decision.vehicle_id,
        "strategy_key": decision.strategy_key,
        "mode": decision.mode,
        "params_key": decision.params_key,
        "road_id": decision.road_id,
        "role": decision.role,
        "speed_mps": f"{decision.speed_mps:.6f}",
        "commanded_speed_mps": "" if decision.commanded_speed_mps is None else f"{decision.commanded_speed_mps:.6f}",
        "tls_id": decision.tls_id,
        "tls_state": decision.tls_state,
        "tls_distance_m": "" if decision.tls_distance_m is None else f"{decision.tls_distance_m:.6f}",
        "queue_ahead_veh": str(decision.queue_ahead_veh),
        "queue_delay_s": f"{decision.queue_delay_s:.6f}",
        "notes": decision.notes,
    }


def relative_to_root(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve())).replace("\\", "/")
    except ValueError:
        return str(path)
