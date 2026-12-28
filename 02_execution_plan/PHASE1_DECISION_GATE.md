# Phase 1 Decision Gate

Status: A5 updated after A2-A4 planning. Phase 1 experiments remain paused until the user explicitly confirms resuming runs.

## Current State

Phase 1 has completed one Berlin-Mitte `0-1800 s` smoke baseline. That run validated that SUMO and the local Berlin-Mitte asset can execute, but it was too light to test the capacity-smoothness mechanism.

The current project priority has been:

1. A2 Figure 1 mechanism sketch,
2. A3 refined asset inventory,
3. A4 MATSim scenario route decision,
4. then return to this decision gate.

## Completed Before Resuming Experiments

- SUMO 1.25.0 availability recorded.
- Berlin-Mitte SUMO assets copied into `04_simulation_assets/sumo/berlin_mitte_best`.
- Smoke baseline output archived under `05_experiment_runs/phase1_sumo_micro_mechanism`.
- Figure 1 three-layer mechanism draft created: `06_figures_and_tables/Figure1_mechanism_sketch.md`.
- Refined asset inventory created: `04_simulation_assets/ASSET_INVENTORY.md`.
- MATSim scenario route decision created: `04_simulation_assets/MATSIM_SCENARIO_DECISION.md`.
- Phase 1 paper run design created: `05_experiment_runs/phase1_sumo_micro_mechanism/PHASE1_RUN_DESIGN.md`.
- Exact first-pass vType parameters created: `05_experiment_runs/phase1_sumo_micro_mechanism/PHASE1_VARIANT_PARAMETERS.md`.
- Local baseline config draft created: `05_experiment_runs/phase1_sumo_micro_mechanism/configs/drafts/w57600_61200_s100_baseline.local.sumocfg`.

## Still Paused

Do not run these until the user confirms Phase 1 resumption:

- new high-peak SUMO baseline,
- demand-scale sensitivity,
- eco-driving controller implementation,
- TraCI control loop,
- MATSim download/build,
- MATSim-SUMO coupling implementation.

## Resume Conditions

Phase 1 can resume only if all items below are answered:

1. **Scenario**: continue with local `04_simulation_assets/sumo/berlin_mitte_best` Berlin-Mitte?
2. **Control implementation**: approve the drafted SUMO `vType` variants for V1/V2, or revise them before generating route files?
3. **Control variants**: include `human_baseline`, `ordinary_eco_driving`, `aggressive_smoothing`, and `discharge_protected_eco_driving`?
4. **Demand windows**: use real higher-demand windows from `mitte.rou.gz`, demand scaling, or both?
5. **Emission metric**: start with VSP/MOVES-style proxy and keep the interface replaceable?
6. **Output location**: write all generated configs and outputs under `05_experiment_runs/phase1_sumo_micro_mechanism`, not under `04_simulation_assets`?

## Recommended Resume Plan

If the user confirms Phase 1, use the smallest non-invasive sequence:

1. Generate a new high-demand-window baseline config from the local SUMO asset.
2. Add edge/lane outputs for queue, occupancy, speed and throughput.
3. Run baseline only and verify outputs.
4. Add ordinary and aggressive smoothing as parameterized variants.
5. Add discharge-protected logic only after the baseline and simple variants are stable.
6. Produce a Phase 1 metric table: emissions proxy, idle time, acceleration variance, throughput, queue, spillback duration and capacity proxy.

## Decision

Current decision: **do not resume Phase 1 yet unless the user explicitly says to run experiments.**

Next safe action if no experiment is approved:

**Prepare MATSim Open Berlin feasibility notes**, or, if Phase 1 is explicitly resumed, generate formal V1/V2 route/config files and run baseline only.
