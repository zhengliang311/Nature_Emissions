# Deployment Policy Mapping for Manuscript

## Purpose

This note translates the model-side deployment guards into manuscript-safe policy language. The key point is that `demand_guard` and `route_guard` are not literal policy instruments. They are quantitative deployment-envelope parameters that summarize the aggregate effect that real transport policies would need to achieve if a microscopic eco-driving benefit is to survive city-scale behavioral feedback.

## Low-Carbon Control / Eco-Driving Strategy Classes

| Strategy class | Model representation | Intended microscopic benefit | Main cross-scale risk |
|---|---|---|---|
| Human baseline | `human` / `human_baseline` | Reference behavior without eco-driving control | None; comparison baseline |
| Ordinary eco-driving | `ordinary` / `ordinary_eco_driving` | Smoother speed, fewer hard accelerations and braking events, less idling | Slower start-up and larger headways can reduce discharge capacity |
| Aggressive smoothing | `aggressive` / `aggressive_smoothing` | Stronger speed smoothing and acceleration suppression | Capacity loss, queue spillback, extra delay and possible rebound |
| Signal-aware eco approach/departure | `signal_aware_eco_driving` | SPaT-informed approach and departure to reduce stops and acceleration peaks | Poor green-use timing can waste discharge opportunities |
| Queue-aware eco-driving | `queue_aware_eco_driving` | Anticipates downstream queues and spillback to avoid unnecessary acceleration | If not discharge-aware, can still amplify bottleneck delay |
| V2I / C-V2X speed guidance | `v2i_speed_guidance` | Infrastructure-assisted speed advice using signals and queue information | Depends on coverage, compliance and data reliability |
| Discharge-protected eco-driving | `protected_traci_v1` / `discharge_protected_eco_driving` | Smooth away from bottlenecks while protecting saturation discharge near bottlenecks | Still can induce city-scale rebound through route or mode feedback |

Manuscript wording:

> We separate vehicle-control benefits from deployment effects. Eco-driving strategies can reduce high-VSP exposure at the microscopic scale, but their city-scale effect depends on whether the resulting changes in capacity and generalized cost induce route, time, or mode feedback.

## Demand-Management Classes and Model Abstractions

| Real-world class | Examples | Primary model abstraction | Secondary abstraction | What the guard means |
|---|---|---|---|---|
| Pricing | congestion charging, cordon pricing, distance-based fees, parking fees, access charges | `cost_neutrality` / `demand_guard` | `route_guard` when pricing discourages detours | Offsets the car generalized-cost reduction created by eco-driving |
| Access control | low-traffic zones, permits, peak-entry restrictions, parking supply caps | `demand_guard` | `cost_neutrality` | Prevents induced non-car-to-car shifts |
| Parking management | higher parking prices, reduced supply, permits, employer parking cash-out | mostly `demand_guard` | `cost_neutrality`; `route_guard` if parking search/cruising is modeled | Directly affects mode choice and car-trip attractiveness |
| Travel alternatives | transit headway improvements, bike/walk access, mobility credits, commute programs | `demand_guard` as an outcome, or explicit non-car utility improvement | `cost_neutrality` when credits offset car utility gains | Keeps initially non-car travelers from being attracted into car |
| Network side-effect control | route guidance with externality constraints, bottleneck metering, neighborhood cut-through restrictions, signal/ramp control | `route_guard` | `cost_neutrality` if implemented through priced route choice | Limits extra car-km, route redistribution and spillover congestion |

Important interpretation:

- `demand_guard = 0.15` does not mean "raise parking price by 15%".
- It means the deployment package is strong enough to suppress roughly this share/intensity of induced non-car-to-car switching in the current model abstraction.
- `route_guard = 0.45` does not mean "45% route control compliance".
- It means about this fraction of SUMO-derived route-cost side effects is neutralized in the modeled deployment envelope.

## Relation to Quantitative Deployment Boundaries

The calibration experiments estimate how much deployment support is needed to prevent `benefit_reversed`. They do not directly price a toll or specify a parking fee. The mapping is two-stage:

1. Simulation boundary:
   - find the minimum `demand_guard`, `route_guard` or combined guard that keeps city emissions proxy from reversing;
   - report mean, majority-seed and all-seed stability.

2. Policy translation:
   - choose a real instrument or package, such as parking management plus congestion pricing;
   - calibrate its effect on car generalized cost, car share, car-km and route redistribution;
   - check whether those effects meet the simulated deployment boundary.

Manuscript-safe wording:

> The guard parameters should be interpreted as deployment-envelope strength, not as direct policy levers. They quantify the behavioral and network-side-effect suppression that a real policy package would need to deliver. Concrete instruments such as parking management, congestion pricing, access control, transit improvement and route guidance enter the model only after they are translated into effects on car generalized cost, car mode share, car-km and route redistribution.

## Parking Management Clarification

Parking management is closest to `demand_guard` because it directly changes mode choice and the attractiveness of car trips. Higher destination parking costs, limited parking supply and parking permits can stop initially non-car travelers from becoming induced car users. When parking is represented as a monetary generalized-cost term, it also contributes to `cost_neutrality`. If parking search, cruising, curbside friction or parking entrance queues are explicitly modeled, it can additionally affect `route_guard` or car-km side effects.

## Current Synthetic Boundary Reading

The refined synthetic grid results should be described as mechanism and deployment-boundary evidence, not as final city policy values:

- Low pressure: `demand_guard = 0.15` is a mean-plus-majority boundary; `0.25` is all-seed stable.
- Medium pressure: `demand_guard = 0.15` is mean-plus-majority stable; no all-seed boundary is found in the current grid.
- High pressure: `demand_guard = 0.15` is all-seed stable.
- High-pressure `route_guard = 0.45` is near break-even but seed-unstable, so it is a boundary marker rather than a robust policy threshold.

The real-road stage must recalibrate these values on a real MATSim/SUMO scenario before they can be interpreted as policy-equivalent thresholds.
