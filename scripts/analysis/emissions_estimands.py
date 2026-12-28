"""Common-boundary mass contrasts and traffic-production definitions."""

from __future__ import annotations

from itertools import combinations
from math import factorial


def paired_contrasts(*, fixed_human_kg: float, fixed_eco_kg: float,
                     adaptive_human_kg: float, adaptive_eco_kg: float,
                     fixed_benefit_lower_bound_kg: float,
                     adaptive_joint_kg: float | None = None,
                     adaptive_policy_human_kg: float | None = None) -> dict[str, float | None]:
    fixed_delta = fixed_eco_kg - fixed_human_kg
    adaptive_delta = adaptive_eco_kg - adaptive_human_kg
    benefit = -fixed_delta
    rebound = adaptive_delta - fixed_delta
    result = {
        "fixed_delta_kg": fixed_delta,
        "adaptive_delta_kg": adaptive_delta,
        "fixed_benefit_kg": benefit,
        "adaptation_increment_kg": rebound,
        "AMF": adaptive_delta/fixed_delta if benefit > 0 and fixed_benefit_lower_bound_kg > 0 else None,
    }
    if adaptive_joint_kg is not None:
        policy_support = adaptive_eco_kg - adaptive_joint_kg
        result.update({"policy_support_kg": policy_support,
                       "package_delta_kg": adaptive_joint_kg-adaptive_human_kg,
                       "preservation_margin_kg": benefit-rebound+policy_support})
        if adaptive_policy_human_kg is not None:
            incremental = adaptive_joint_kg-adaptive_policy_human_kg
            result.update({"eco_increment_under_policy_kg": incremental,
                           "eco_policy_interaction_kg": incremental-adaptive_delta})
    return result


def activity_intensity_contrast(baseline_km: float, treated_km: float,
                               baseline_kg_per_km: float, treated_kg_per_km: float) -> dict[str, float]:
    dx = treated_km-baseline_km
    de = treated_kg_per_km-baseline_kg_per_km
    return {"activity_term_kg": baseline_kg_per_km*dx,
            "intensity_term_kg": baseline_km*de,
            "interaction_term_kg": dx*de,
            "delta_kg": treated_km*treated_kg_per_km-baseline_km*baseline_kg_per_km}


def behavior_shapley(treatment_effects: dict[frozenset[str], float]) -> dict[str, float]:
    choices = ("route", "departure", "mode")
    result = {}
    for choice in choices:
        others = [key for key in choices if key != choice]
        value = 0.0
        for size in range(3):
            for subset in combinations(others, size):
                group = frozenset(subset)
                weight = factorial(size)*factorial(2-size)/factorial(3)
                value += weight*(treatment_effects[group | {choice}]-treatment_effects[group])
        result[choice] = value
    return result


def reservoir_measures(vehicle_seconds: float, vehicle_distance_m: float,
                       duration_s: float, lane_length_m: float) -> dict[str, float]:
    if duration_s <= 0 or lane_length_m <= 0:
        raise ValueError("Positive duration and lane length are required")
    accumulation = vehicle_seconds/duration_s
    production = vehicle_distance_m/duration_s*3.6
    lane_km = lane_length_m/1000
    return {"accumulation_veh": accumulation, "production_veh_km_per_h": production,
            "density_veh_per_lane_km": accumulation/lane_km,
            "flow_veh_per_h_per_lane": production/lane_km}
