# Literature-Aligned Eco-Driving Controller Plan

Status: implementation scaffold complete; dry-run, shortened runtime API check, and SUMO-only canonical gate v2 complete. No literature-aligned controller is promoted to MATSim reinjection yet.

Primary scripts:

- `scripts/real_road_mapping/literature_eco_controllers.py`
- `scripts/real_road_mapping/run_real_road_literature_eco_controllers.py`

Dry-run output:

- `05_experiment_runs/phase3_real_road_literature_eco_controllers_v1/LITERATURE_ECO_CONTROLLER_PACKAGE_REPORT.md`
- `05_experiment_runs/phase3_real_road_literature_eco_controllers_v1/literature_eco_controller_parameters.csv`
- `05_experiment_runs/phase3_real_road_literature_eco_controllers_v1/routes/*.rou.xml`
- `05_experiment_runs/phase3_real_road_literature_eco_controllers_v1/configs/*.sumocfg`

Runtime API check:

- `05_experiment_runs/phase3_real_road_literature_eco_controllers_runtime_check_v1/`
- check scope: shortened `54000-54200 s` run for `human_baseline` and `spat_eco_approach`;
- result: both exit with code `0`; `spat_eco_approach` controls 42 vehicles, records 4386 control samples, issues 2898 speed commands, and has 0 control errors;
- interpretation: this verifies TraCI API access, TLS lookup, green-window prediction and speed-command plumbing. It is not a scientific CO2 result because the window is deliberately truncated before full trip completion.

Canonical SUMO gates:

- v1 output: `05_experiment_runs/phase3_real_road_literature_eco_controllers_gate_v1/`;
- v2 output: `05_experiment_runs/phase3_real_road_literature_eco_controllers_gate_v2/`;
- v2 report: `05_experiment_runs/phase3_real_road_literature_eco_controllers_gate_v2/LITERATURE_ECO_CONTROLLER_PACKAGE_REPORT.md`.

Interpretation:

- v1 exposed an invalid experimental scope: SPaT speed guidance applied over the full route slice rather than only the selected micro-region/upstream control window. It raised route-slice CO2 by `+63.282%`, micro-region CO2 by `+49.229%`, lowered peak outflow by `-300 veh/h`, and increased mean time loss by `+457.423 s`. This is useful as a gate failure because it shows that an eco-driving controller must be spatially bounded before it is interpreted as a bottleneck strategy.
- v2 fixes the scope by keeping TraCI intervention local to `upstream,cluster` roles and adding safety-bounded speed guidance. The controller only reduces speed, caps per-command speed drops, avoids forcing crawl near a non-passable signal, and does not force an infeasible green-window target.
- v2 results: `spat_eco_approach` is safety-gate failed because it produces `17` collision teleports and does not reduce CO2 (`+1.417%` route-slice, `+0.166%` micro-region). `acc_cacc_adaptive` is also safety-gate failed despite large apparent CO2 reductions (`-4.771%` route-slice, `-26.733%` micro-region) because it produces `1350` collision teleports. `queue_aware_eco_approach` is the only clean literature-aligned candidate in this gate, with `0` collisions/teleports, micro-region CO2 `-0.479%`, route-slice CO2 `+1.442%`, mean time loss `-12.324 s`, and peak outflow `-60 veh/h`.
- Therefore the canonical gate does not yet supply a publication-grade positive literature-strategy input for MATSim B1/B2/B3. It supplies a refined next target: queue-aware/discharge-aware eco-approach needs a local calibration sweep to improve route-slice CO2 and discharge/outflow while preserving the zero-collision safety result.

Queue-aware refinement pilots:

- pilot v1 output: `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_pilot_v1/`;
- pilot v2 output: `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_pilot_v2/`.

Pilot interpretation:

- v1 relaxes the queue-aware discharge guard from `upstream,cluster` to `cluster`, allowing upstream speed guidance. This improves the emissions direction (`+0.728%` route CO2, `-5.570%` micro-region CO2) but creates `21` collision teleports. It is therefore scientifically useful as a boundary point but fails the hard safety gate.
- v2 keeps the same `cluster`-only hard guard but makes speed guidance gentler: command duration `6 s`, max speed drop `0.5 m/s` per command, max hold-for-green `20 s`, min guidance speed `4.0 m/s`, and close-signal no-command distance `40 m`. This restores the safety gate (`0` collisions/teleports), improves the direct micro-region signal (`-3.134%` CO2), reduces mean time loss (`-11.895 s`), and improves peak outflow (`+120 veh/h`). Route-slice CO2 remains positive (`+0.802%`), so v2 is a clean partial-benefit candidate, not a strict-pass positive input.
- The queue-aware refinement result is promising because it identifies a feasible direction: gentle upstream speed guidance can preserve safety and improve the micro-region signal, but route-level emissions neutrality still requires additional calibration, a lower penetration-rate test, or a narrower control window.

Mini-sweep update:

- report: `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_pilot_v2/QUEUE_AWARE_REFINEMENT_MINI_SWEEP_SUMMARY.md`;
- penetration sweep at pilot-v2 settings found no strict-pass point:
  - `p = 0.10`: safe but no micro-region CO2 benefit (`+2.786%`) and outflow falls (`-60 veh/h`);
  - `p = 0.25`: current best clean near-boundary point, with route CO2 `+0.329%`, micro-region CO2 `-2.127%`, and outflow `+480 veh/h`;
  - `p = 0.50` and `p = 0.75`: safety failed with additional collision teleports and no micro CO2 benefit;
  - `p = 1.00`: clean partial benefit, with route CO2 `+0.802%`, micro-region CO2 `-3.134%`, and outflow `+120 veh/h`.
- four `p = 0.25` intensity/guard checks also failed to cross the gate. Lower speed-drop intensity, shorter hold-for-green, wider close-signal no-command distance, and upstream+cluster hard guarding either caused safety failures, removed the micro-region CO2 benefit, or reduced discharge.
- conclusion: `queue_aware_eco_approach` is not yet eligible for MATSim B1/B2/B3 positive AMF propagation. Its current role is a literature-aligned boundary diagnostic showing that micro-region benefit, route-slice neutrality, and city-scale preserved benefit are separate gates.

Route-side-effect diagnosis:

- script: `scripts/real_road_mapping/analyze_queue_aware_route_side_effects.py`;
- `p = 0.25` diagnostic report: `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_penetration_p025_v1/route_side_effect_diagnostics/QUEUE_AWARE_ROUTE_SIDE_EFFECT_DIAGNOSTIC_REPORT.md`;
- `p = 1.00` diagnostic report: `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_pilot_v2/route_side_effect_diagnostics/QUEUE_AWARE_ROUTE_SIDE_EFFECT_DIAGNOSTIC_REPORT.md`.

The diagnosis explains the route-slice CO2 failure. For `p = 0.25`, route-slice CO2 rises by `+5.809 kg`, while the treated micro-region falls by `-3.117 kg`; the non-micro route-slice remainder rises by `+8.926 kg`, contributing `+153.7%` of the net positive route delta. For `p = 1.00`, route-slice CO2 rises by `+14.159 kg`, while the treated micro-region falls by `-4.593 kg`; the non-micro route-slice remainder rises by `+18.752 kg`, contributing `+132.4%` of the net positive route delta.

This confirms that the current queue-aware controller has a local treated-region benefit but not route-slice neutrality. The route-side-effect gate fails because non-treated links experience enough extra emissions intensity or exposure to overcompensate the micro-region gain.

Next controller-development direction:

- keep `p = 0.25` pilot-v2 settings as the main near-boundary reference;
- inspect route-slice CO2 increases outside the upstream/core/downstream micro-region by edge role and time bin;
- test narrower upstream eligibility and route-side-effect guards before expanding the global grid;
- keep calibrated static protected variants as the current strict-pass AMF inputs.

## Role in the Hybrid City Deployment Workflow

The literature-aligned controllers now feed the mixed-fleet hybrid workflow defined in:

- `02_execution_plan/HYBRID_CITY_DEPLOYMENT_EXPERIMENT_FLOW.md`

The next SUMO gate should not treat a controller as if every vehicle were equipped unless `penetration = 1.00`. Each controller run must support mixed-fleet assignment:

```text
equipped vehicles:
  receive the controller inside the controlled micro-region/upstream window.

non-equipped vehicles:
  retain human driving parameters.
```

For hybrid strategies, the controller is only the local override:

```text
trip_wide_mild_eco:
  mild eco-driving across the full route.

local_spat_aware:
  human outside the controlled window;
  SPaT-aware eco-approach inside the bottleneck/signal/queue window.

local_queue_aware:
  human outside the controlled window;
  queue-aware/discharge-aware control inside the controlled window.

local_acc_cacc:
  human outside the controlled window;
  ACC/CACC-inspired adaptive control inside the controlled window.

hybrid_mild_plus_spat:
  mild eco outside the micro-region;
  SPaT-aware override inside the controlled window.

hybrid_mild_plus_queue:
  mild eco outside the micro-region;
  queue-aware/discharge-aware override inside the controlled window.

hybrid_mild_plus_acc_cacc:
  mild eco outside the micro-region;
  ACC/CACC-inspired override inside the controlled window.
```

The queue-aware controller is currently a partial-pass diagnostic because it has local micro-region benefit but not route-slice neutrality. Therefore it can be used in the next SUMO-only hybrid gate, but it should not be promoted to MATSim positive AMF evidence until the mixed-fleet gate reports:

```text
zero additional safety artifacts
micro-region CO2 <= human
full route-slice CO2 <= human or a clearly labelled partial-pass diagnosis
no material outflow/discharge loss
```

The SUMO gate should also estimate `r_outside_observed` for any trip-wide mild or hybrid strategy:

```text
r_outside_observed =
1 - (CO2/km)_eco_non_micro_route_slice /
    (CO2/km)_human_non_micro_route_slice
```

This value becomes one of the inputs to the MATSim Stage 2B outside-intensity accounting boundary. It is not an automatic citywide discount.

### Mixed-Fleet Gate v1 Result

The first mixed-fleet hybrid gate has been run with:

```text
script:
  scripts/real_road_mapping/run_real_road_hybrid_strategy_gate.py

output:
  05_experiment_runs/phase3_real_road_hybrid_strategy_gate_v1/HYBRID_STRATEGY_GATE_REPORT.md

route slice:
  1029 fixed vehicles
  54000-61200 s
  60333313 / Molkenmarkt

penetration:
  p = 0.25 and p = 1.00
```

The result is a useful correction to the expectation that a hybrid queue-aware controller must dominate simple mild eco-driving. In this first real-road route slice, whole-trip mild eco-driving passes the fixed-route direct-CO2 gate more cleanly than local or hybrid queue-aware control:

- `trip_wide_mild_eco_weaker` passes at both `p = 0.25` and `p = 1.00`: route CO2 changes by `-0.280%` and `-0.737%`, while micro-region CO2 changes by `-3.447%` and `-4.733%`.
- `trip_wide_mild_eco_balanced` passes at `p = 1.00` and is partial at `p = 0.25`: the full-penetration route CO2 change is `-0.267%`, with micro-region CO2 `-4.062%`.
- `local_queue_aware` remains a diagnostic rather than a positive AMF input: at `p = 0.25`, both route and micro-region CO2 increase; at `p = 1.00`, micro-region CO2 falls but route-slice CO2 rises and extra collision/teleport artifacts appear.
- `hybrid_weaker_plus_queue_aware` and `hybrid_balanced_plus_queue_aware` do not pass the v1 gate. The local queue override can create outside-slice penalties, outflow loss, or safety artifacts.

Manuscript interpretation:

```text
Literature-aligned local control is not automatically a stronger deployment package than a simple calibrated mild-eco driving style. On the current real-road route slice, the clean fixed-route signal comes from whole-trip mild eco. Queue-aware/discharge-aware control remains valuable because it diagnoses the local bottleneck mechanism and route-side-effect boundary, but it should not be promoted into MATSim positive AMF runs until it passes safety, route-slice CO2, micro-region CO2 and discharge gates together.
```

This result also clarifies the Stage-2 split:

```text
Stage 2A:
  use strict-pass SUMO traffic/cost signals to test MATSim behavioral propagation.

Stage 2B:
  use the mild-eco outside-intensity evidence as a bounded accounting input;
  keep queue-aware hybrid as a diagnostic branch until route-side effects are controlled.
```

## Why This Package Was Added

The earlier real-road strategy set includes `protected_static_weaker` and `protected_static_balanced`. These are useful mechanism probes because they isolate the capacity-smoothness trade-off with a small number of SUMO car-following parameters. They should not be described as fully literature-derived eco-driving algorithms.

For publication-grade strategy evidence, the paper needs literature-aligned controller classes that represent canonical eco-driving approaches:

- signal-aware speed guidance;
- queue-aware/discharge-aware eco-approach;
- connected/adaptive longitudinal control.

The new scripts keep both layers. The calibrated static variants remain mechanism probes. The new controller package provides executable literature-aligned strategies for later SUMO direct-CO2 gates, multi-bottleneck panels, penetration-rate sweeps, and MATSim B1/B2/B3 AMF propagation.

## Implemented Strategy Classes

### 1. SPaT-Aware Eco-Approach

Literature role:

- classic signal-aware eco-driving / GLOSA / eco-approach-departure class;
- aligned with Yang, Almutairi and Rakha style multi-signal eco-driving and Chen et al. signalized-intersection eco-driving.

Implementation:

- for each controlled vehicle, TraCI queries the next traffic signal through `vehicle.getNextTLS`;
- the controller reads the active TLS program and predicts passable green windows;
- if the vehicle would arrive too early or during red/yellow, it computes a target arrival time in the next feasible green window;
- speed guidance is issued with `vehicle.slowDown`;
- mild low-randomness longitudinal parameters are applied:

```text
accel = 1.30 m/s2
decel = 4.00 m/s2
sigma = 0.20
tau = 1.00 s
minGap = 2.00 m
```

Control law:

```text
t_min = distance_to_stopline / speed_limit
t_target = feasible green-window arrival time
v_cmd = clamp(distance_to_stopline / t_target, min_coast_speed, speed_limit)
```

Scientific role:

- baseline literature strategy;
- tests whether signal-timing information alone can produce a direct SUMO CO2 benefit without explicit discharge protection.

### 2. Queue-Aware / Discharge-Aware Eco-Approach

Literature role:

- queue-discharge prediction eco-approach class;
- aligned with Dong et al. queue discharge prediction and Qian's queue-discharge eco-driving warning.

Implementation:

- starts from the SPaT-aware controller;
- estimates the same-lane queue ahead using stopped or slow vehicles between the ego vehicle and the stop line;
- converts queue count into discharge delay using startup lost time and saturation headway;
- shifts the target green-window arrival time until after the predicted queue has discharged;
- switches to discharge-protected parameters in upstream/core protected windows, so the vehicle does not create an artificial headway penalty during bottleneck discharge.

Queue model:

```text
t_queue = startup_lost_time + n_queue_ahead * saturation_headway

default:
startup_lost_time = 2.0 s
saturation_headway = 2.0 s/veh
```

Eco parameters outside the protected discharge window:

```text
accel = 1.30 m/s2
decel = 4.00 m/s2
sigma = 0.20
tau = 1.00 s
minGap = 2.00 m
```

Discharge parameters inside upstream/core windows:

```text
accel = 1.50 m/s2
decel = 4.50 m/s2
sigma = 0.15
tau = 1.00 s
minGap = 2.00 m
```

Scientific role:

- primary literature-aligned strategy for the paper's constructive mechanism;
- directly tests whether adding queue/discharge awareness improves on ordinary signal-aware smoothing.

### 3. ACC/CACC-Inspired Adaptive Car-Following

Literature role:

- connected/adaptive longitudinal control class;
- aligned with traffic-adaptive ACC/CACC work showing that car-following parameters can alter dynamic capacity and congestion propagation.

Implementation:

- vehicles are deterministically assigned to the equipped fleet according to `penetration_rate` and `seed`;
- the controller adapts car-following parameters by local traffic state;
- if the vehicle is in the upstream/core discharge window, it receives low-randomness discharge parameters;
- if a leader is close and stable, it receives CACC-like following parameters;
- otherwise it receives free-flow ACC smoothing parameters.

Free-flow ACC parameters:

```text
accel = 1.35 m/s2
decel = 4.25 m/s2
sigma = 0.10
tau = 1.05 s
minGap = 2.00 m
```

CACC-following and discharge parameters:

```text
accel = 1.50 m/s2
decel = 4.50 m/s2
sigma = 0.05
tau = 0.90 s
minGap = 2.00 m
```

Scientific role:

- connected/adaptive control robustness class;
- tests whether a controller can reduce speed fluctuations while preserving or increasing discharge capacity.

Safety caveat:

- because `tau = 0.90 s` is shorter than the human baseline, every ACC/CACC run must be checked for teleports, collisions and emergency braking before it is used for AMF propagation.

## How To Run

Dry-run:

```powershell
python scripts\real_road_mapping\run_real_road_literature_eco_controllers.py --dry-run
```

Full canonical-bottleneck SUMO run:

```powershell
python scripts\real_road_mapping\run_real_road_literature_eco_controllers.py
```

Run only the queue-aware controller:

```powershell
python scripts\real_road_mapping\run_real_road_literature_eco_controllers.py --strategies human_baseline,queue_aware_eco_approach
```

Penetration-rate sweep example:

```powershell
python scripts\real_road_mapping\run_real_road_literature_eco_controllers.py --penetration-rate 0.10 --seed 251920
```

## Required Gates Before MATSim Reinjection

Each literature-aligned strategy must pass the same gates as the calibrated static probes before it can become a B1/B2/B3 input:

```text
Gate 1: direct route-slice SUMO CO2 reduction
Gate 2: direct micro-region SUMO CO2 reduction
Gate 3: no material bottleneck outflow/discharge loss
Gate 4: no severe waiting/time-loss/teleport/collision penalty
Gate 5: stable enough under seeds or penetration rates for its intended manuscript role
```

Only after these gates should a strategy be converted into MATSim-facing time-windowed link-cost/capacity feedback.

Hard safety rule:

```text
If collision/teleport count exceeds the human baseline, the controller is not eligible for MATSim reinjection,
even if direct SUMO CO2 appears lower.
```

This rule is necessary because collision-induced teleports can shorten trips, alter discharge, and create artificial CO2 gains. It is especially important for ACC/CACC-like short-headway tests.

## Manuscript Wording

Recommended wording:

> We distinguish parameterized mechanism probes from literature-aligned eco-driving controllers. The calibrated static variants isolate the capacity-smoothness trade-off by changing a small set of car-following parameters. Literature-aligned controllers then test whether the same cross-scale mechanism holds for canonical strategy classes: SPaT-aware eco-approach, queue-aware discharge-protected eco-approach, and ACC/CACC-inspired adaptive car-following.

Avoid:

> `protected_static_weaker` and `protected_static_balanced` are literature eco-driving algorithms.

Use instead:

> `protected_static_weaker` and `protected_static_balanced` are mechanism-calibrated proxies. They are retained because they expose the physical boundary cleanly, while SPaT-aware, queue-aware and ACC/CACC controllers provide the literature-aligned strategy tests.

## Next Step

The immediate next experimental step is a queue-aware clean refinement, not MATSim reinjection:

```text
human_baseline
queue_aware_eco_approach with saturation-headway / startup-lost-time / discharge-distance / penetration-rate sweep
```

The sweep should search for the minimum queue/discharge-aware intervention that gives:

- zero additional teleports/collisions;
- direct micro-region CO2 below human;
- route-slice CO2 at least near-neutral, preferably below human;
- no material bottleneck outflow loss;
- lower or neutral waiting/time-loss.

The next sweep should start from pilot v2 rather than v1. The natural small grid is:

```text
penetration_rate: 0.25, 0.50, 0.75, 1.00
max_speed_drop_per_command_mps: 0.25, 0.50, 0.75
max_hold_for_green_s: 10, 20, 30
discharge_guard_roles: cluster vs upstream,cluster
```

The sweep should report all cells, including safety failures. The objective is not to find a pretty number, but to identify the boundary where micro-region benefit, route-level neutrality, discharge preservation and safety can coexist.

SPaT-only and ACC/CACC can remain supplementary sensitivity classes, but their current v2 gate results should not be fed to Open Berlin B1/B2/B3. SPaT-only currently lacks a clean CO2 benefit and ACC/CACC currently fails the safety gate.
