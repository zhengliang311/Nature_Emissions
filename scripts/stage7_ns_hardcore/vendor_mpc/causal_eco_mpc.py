"""Causal local ecological MPC adapted from Kamal et al. (2013), Eq. (8).

No traffic engine is imported or started. See SPEC.md for adaptations.
"""
from dataclasses import dataclass
import math

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, minimize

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


@dataclass(frozen=True)
class Observation:
    speed: float
    allowed_speed: float
    accel: float
    decel: float
    slope_radians: float
    obstacles: tuple = ()


@dataclass(frozen=True)
class Decision:
    status: str
    target_speed: float | None
    objective: float | None
    minimum_slack: float | None
    iterations: int
    acceleration: tuple = ()
    message: str = ""


def cruise_rate(speed):
    """Published reference CVT cruising fuel curve in mL/s, not SUMO CO2."""
    return B0 + B1 * speed + B2 * speed**2 + B3 * speed**3


class EcoMPC:
    def __init__(self, steps=100, dt=0.5):
        if steps < 1 or dt <= 0:
            raise ValueError("Positive prediction length and interval required")
        self.steps, self.dt = steps, dt
        row, col = np.indices((steps, steps))
        self.v_jac = dt * (col <= row)
        self.x_jac = dt**2 * np.where(col <= row, row - col + 0.5, 0.0)
        self.time = dt * np.arange(1, steps + 1)

    def trajectory(self, acceleration, observation):
        velocity = observation.speed + self.v_jac @ acceleration
        position = observation.speed * self.time + self.x_jac @ acceleration
        return position, velocity

    def objective(self, acceleration, observation):
        position, velocity = self.trajectory(acceleration, observation)
        denominator = np.maximum(velocity, SPEED_FLOOR)
        fuel = cruise_rate(velocity)
        economy = fuel / denominator
        fuel_derivative = B1 + 2 * B2 * velocity + 3 * B3 * velocity**2
        economy_derivative = fuel_derivative / denominator
        moving = velocity > SPEED_FLOOR
        economy_derivative[moving] -= fuel[moving] / denominator[moving]**2
        grade_accel = 9.81 * observation.slope_radians
        cost = (
            W_FUEL * economy**2
            + 0.5 * W_ACCEL * (acceleration + grade_accel)**2
            + 0.5 * W_SPEED * (velocity - observation.allowed_speed)**2
        )
        d_velocity = (
            2 * W_FUEL * economy * economy_derivative
            + W_SPEED * (velocity - observation.allowed_speed)
        )
        d_position = np.zeros(self.steps)
        for obstacle in observation.obstacles:
            gap = obstacle.gap + obstacle.speed * self.time - position
            usable_gap = gap - obstacle.clearance
            exponent = -GAP_ALPHA * (usable_gap / denominator - HEADWAY)
            # Infeasible SLSQP iterates may otherwise overflow the headway penalty.
            weight = GAP_WEIGHT * np.exp(np.clip(exponent, -60.0, 60.0))
            active = (exponent > -60.0) & (exponent < 60.0)
            dw_dv = np.where(
                active & moving,
                weight * GAP_ALPHA * usable_gap / denominator**2,
                0.0,
            )
            dw_dgap = np.where(active, -weight * GAP_ALPHA / denominator, 0.0)
            error = HEADWAY * velocity + obstacle.clearance - gap
            cost += 0.5 * weight * error**2
            d_velocity += 0.5 * dw_dv * error**2 + weight * error * HEADWAY
            d_position -= 0.5 * dw_dgap * error**2 - weight * error
        gradient = self.dt * (
            self.v_jac.T @ d_velocity
            + self.x_jac.T @ d_position
            + W_ACCEL * (acceleration + grade_accel)
        )
        return float(self.dt * cost.sum()), gradient

    def constraints(self, observation):
        matrices = [self.v_jac]
        lower = [np.full(self.steps, -observation.speed)]
        upper = [np.full(self.steps, observation.allowed_speed - observation.speed)]
        for obstacle in observation.obstacles:
            matrices.append(self.x_jac)
            lower.append(np.full(self.steps, -np.inf))
            upper.append(
                obstacle.gap - obstacle.clearance
                + (obstacle.speed - observation.speed) * self.time
            )
        return LinearConstraint(
            np.vstack(matrices), np.concatenate(lower), np.concatenate(upper)
        )

    def solve(self, observation):
        values = (
            observation.speed, observation.allowed_speed, observation.accel,
            observation.decel, observation.slope_radians,
        )
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Non-finite measured vehicle state")
        if observation.speed < 0 or observation.accel <= 0 or observation.decel <= 0:
            raise ValueError("Invalid speed or native acceleration bounds")
        if observation.allowed_speed <= 0 or observation.speed > observation.allowed_speed + 1e-7:
            return Decision("native_yield", None, None, None, 0, message="native speed limit")
        for obstacle in observation.obstacles:
            if not all(math.isfinite(v) for v in (obstacle.gap, obstacle.speed, obstacle.clearance)):
                raise ValueError("Non-finite obstacle")
            if obstacle.speed < 0 or obstacle.clearance < 0:
                raise ValueError("Invalid obstacle speed or clearance")
        constraint = self.constraints(observation)
        # Maximal comfortable braking supplies a feasible initializer if one exists
        # under the current constant-speed obstacle forecast.
        initial = np.zeros(self.steps)
        speed = observation.speed
        for k in range(self.steps):
            initial[k] = -min(observation.decel, speed / self.dt)
            speed += initial[k] * self.dt
        initial_slack = self.slack(initial, constraint)
        if initial_slack < -1e-7:
            return Decision(
                "native_yield", None, None, initial_slack, 0,
                message="no feasible forecast under native comfortable braking",
            )
        result = minimize(
            lambda a: self.objective(a, observation), initial,
            method="SLSQP", jac=True,
            bounds=Bounds(-observation.decel, observation.accel),
            constraints=[constraint],
            options={"maxiter": 200, "ftol": 1e-8},
        )
        slack = self.slack(result.x, constraint)
        bound_slack = min(
            float(np.min(result.x + observation.decel)),
            float(np.min(observation.accel - result.x)),
        )
        slack = min(slack, bound_slack)
        accepted = result.success and np.isfinite(result.fun) and slack >= -1e-6
        if not accepted:
            return Decision(
                "solver_failure", None, float(result.fun), slack,
                int(result.nit), message=str(result.message),
            )
        target = float(np.clip(
            observation.speed + self.dt * result.x[0], 0, observation.allowed_speed
        ))
        return Decision(
            "advice", target, float(result.fun), slack, int(result.nit),
            tuple(float(a) for a in result.x), str(result.message),
        )

    @staticmethod
    def slack(acceleration, constraint):
        value = constraint.A @ acceleration
        return float(min(np.min(value - constraint.lb), np.min(constraint.ub - value)))


def nearest_local_signal(upcoming):
    forward = [item for item in upcoming if 0 <= item[2] <= 100.0]
    return min(forward, key=lambda item: item[2]) if forward else None


def current_obstacles(vehicle, vehicle_id, min_gap, signal):
    obstacles = []
    leader = vehicle.getLeader(vehicle_id, 100.0)
    if leader and leader[0]:
        # SUMO 1.25 getLeader distance EXCLUDES ego minGap.
        obstacles.append(Obstacle(
            leader[1] + min_gap, vehicle.getSpeed(leader[0]), min_gap, "leader"
        ))
    if signal is not None:
        _, _, distance, state = signal
        if state in ("r", "y", "Y"):
            # Dummy rear is minGap past the line: ego front must stay before line.
            obstacles.append(Obstacle(distance + min_gap, 0.0, min_gap, "signal"))
        elif state not in ("G", "g"):
            raise ValueError("Unsupported current signal state: " + state)
    return tuple(obstacles)


class LocalAdvisor:
    """One-step setSpeed advice; no parameter, route, lane or TLS changes."""
    def __init__(self, region, equipped, planner=None):
        self.region = dict(region)
        self.equipped = frozenset(equipped)
        self.planner = planner or EcoMPC()
        self.commanded = set()

    def release(self, vehicle, vehicle_id):
        if vehicle_id in self.commanded:
            vehicle.setSpeed(vehicle_id, -1)
            self.commanded.remove(vehicle_id)

    def native_handoff(self, signal):
        return None

    def update(self, connection, vehicle_id):
        vehicle = connection.vehicle
        if vehicle_id not in self.equipped:
            return Decision("unequipped", None, None, None, 0)
        lane = vehicle.getLaneID(vehicle_id)
        interval = self.region.get(lane)
        position = vehicle.getLanePosition(vehicle_id) if interval else None
        if interval is None or not interval[0] <= position <= interval[1]:
            self.release(vehicle, vehicle_id)
            return Decision("outside", None, None, None, 0)
        try:
            signal = nearest_local_signal(vehicle.getNextTLS(vehicle_id))
            handoff = self.native_handoff(signal)
            if handoff is not None:
                self.release(vehicle, vehicle_id)
                return Decision(handoff, None, None, None, 0)
            if vehicle.getVehicleClass(vehicle_id) != "passenger":
                raise ValueError("Published reference fuel objective is passenger-only")
            if vehicle.getSpeedMode(vehicle_id) != 31:
                raise ValueError("This adapter requires unchanged native speedMode 31")
            if not math.isclose(connection.simulation.getDeltaT(), self.planner.dt, abs_tol=1e-9):
                raise ValueError("Observation interval must equal the MPC interval")
            minimum_gap = vehicle.getMinGap(vehicle_id)
            observation = Observation(
                vehicle.getSpeed(vehicle_id), vehicle.getAllowedSpeed(vehicle_id),
                vehicle.getAccel(vehicle_id), vehicle.getDecel(vehicle_id),
                math.radians(vehicle.getSlope(vehicle_id)),
                current_obstacles(vehicle, vehicle_id, minimum_gap, signal),
            )
            decision = self.planner.solve(observation)
            if decision.status == "advice":
                self.commanded.add(vehicle_id)
                vehicle.setSpeed(vehicle_id, decision.target_speed)
            else:
                self.release(vehicle, vehicle_id)
            if decision.status == "solver_failure":
                raise RuntimeError("Ecological MPC failed: " + decision.message)
            return decision
        except Exception:
            self.release(vehicle, vehicle_id)
            raise

    def forget_departed(self, vehicle_id):
        """Call only after observing an actual departure from the simulation."""
        self.commanded.discard(vehicle_id)
