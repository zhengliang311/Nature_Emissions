# MATSim Scenario Route Decision

Status: A4 decision draft. This file decides how to obtain the MATSim behavior layer before Phase 2.

## Decision

Recommended route:

**Use a two-track MATSim plan:**

1. **Track A: Open Berlin as the primary realistic route.**
2. **Track B: synthetic prototype city as the fallback and mechanism sandbox.**

Do **not** make a Berlin-Mitte-only interface bridge the primary MATSim scenario. Use it only as an interface prototype after a runnable MATSim layer exists.

## Why This Decision

The paper's core claim requires both:

- a realistic enough behavior layer to test route, departure-time and mode feedback;
- a controlled enough mechanism setting to reveal capacity-smoothness trade-offs and phase boundaries.

Open Berlin gives realism and geographic continuity with Berlin-Mitte SUMO. A synthetic prototype city gives control and speed but is not a real city. A Berlin-Mitte-only interface bridge gives continuity with current SUMO assets, but it is a district-level interface prototype rather than a credible city-scale behavior model.

## Option Comparison

| Option | Role | Pros | Cons | Decision |
|---|---|---|---|---|
| Open Berlin / public Berlin MATSim | Primary realistic scenario | Aligns with Berlin-Mitte; supports multimodal behavior; credible for Nature-style city story | Download/build may take time; MATSim-SUMO network matching needed | Primary route |
| Synthetic prototype city | Mechanism sandbox and fallback, not a real city | Fully controllable demand, network topology and behavior switches; fast iteration | Less realistic; must be framed as mechanism proof | Build in parallel after Open Berlin feasibility check |
| Berlin-Mitte interface bridge from SUMO | Interface prototype only, not a full city | Uses existing local SUMO asset; good for boundary/mapping tests | No real activity-based MATSim demand; weak behavior validity | Not primary |

## Primary Route: Open Berlin

### Goal

Create a runnable MATSim behavior layer with route choice, departure-time choice and mode choice that can later interact with the Berlin-Mitte SUMO micro-region.

### Current Local Status

2026-05-28 update: Open Berlin has moved from planned route to executable local route.

Completed:

- cloned `matsim-scenarios/matsim-berlin` under `04_simulation_assets/matsim/open_berlin/repo`;
- built `matsim-berlin-6.4-v6.0-350-g04d23cd.jar` with Java 21;
- ran a standalone `v6.4 / 1pct / 0it` smoke test with exit code 0;
- confirmed emitted events, plans, network, trips, legs, persons, links, config and mode-share outputs;
- documented the smoke in `05_experiment_runs/phase2_matsim_open_berlin_smoke/OPEN_BERLIN_SMOKE_REPORT.md`.

Remaining before coupling:

- cleanly control or disable post-processing that requires encrypted emission resources;
- inspect behavior strategy toggles in the emitted config;
- adapt and run a small real-road SUMO-only human/protected smoke for the selected primary cluster;
- use observed delay/spillback from that smoke, not only static exposure, before MATSim reinjection.

### Required Assets

Target directory:

`04_simulation_assets/matsim/open_berlin`

Needed files or generated equivalents:

- MATSim config,
- network,
- population/plans,
- facilities,
- transit schedule if available,
- vehicles,
- optional counts or calibration metadata.

### Minimum Success Criteria

Before any coupling work:

1. MATSim runs for at least 20 iterations.
2. Output includes events, link travel times or equivalent travel-time memory.
3. Route choice can be enabled/disabled.
4. Departure-time replanning can be enabled/disabled or approximated.
5. Mode choice can be enabled/disabled or approximated.
6. Berlin-Mitte micro-region can be spatially identified inside the MATSim network.

### Risks

- Scenario download may require network access and can be large.
- Public scenario version may differ from the SUMO Berlin-Mitte network.
- Coordinate systems and link matching may require a mapping stage.
- Transit schedule and mode-choice modules may add setup complexity.

### Mitigation

- First run a small sample or reduced population.
- Keep a synthetic city fallback ready.
- Do not attempt online boundary coupling before outer-loop coupling works.
- Build a reusable mapping table after both MATSim and SUMO networks are fixed.

## Fallback Route: Synthetic Prototype City

### Goal

Build a controlled artificial MATSim city to test behavior feedback and phase boundaries even if Open Berlin takes longer. This is a mechanism sandbox, not a claim about a named real city.

Detailed specification:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_SPEC.md`

Implementation checklist:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_IMPLEMENTATION_CHECKLIST.md`

Generator design:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_GENERATOR_DESIGN.md`

### Candidate Geometry

Start with a high-density grid or Manhattan-like network:

- 10 x 10 or 20 x 20 grid,
- central bottleneck corridor,
- optional transit spine,
- controlled OD / activity locations,
- car, public transport and walk/bike modes as needed.

### Minimum Behavior Switches

- route-only replanning,
- route + departure-time replanning,
- route + departure-time + mode replanning,
- no-feedback control.

### Why It Matters

This route is best for proving the mechanism cleanly:

```text
demand scale x smoothing intensity x penetration
  -> phase boundary
  -> AMF shift under behavior feedback
```

It is also the safest fallback if Open Berlin setup blocks implementation.

## Interface Prototype: Berlin-Mitte Interface Bridge

### Role

Use the existing SUMO Berlin-Mitte asset for:

- micro-region definition,
- boundary gate design,
- SUMO route slicing,
- capacity/spillback output design,
- discharge-protected control tests.

### What It Should Not Do

It should not be presented as the main MATSim behavior model unless a credible population/plans layer is added. SUMO route files alone are not a substitute for MATSim activity-based behavior. In paper language, this is a Berlin-Mitte micro-region bridge, not "the Berlin city scenario."

## Recommended Execution Sequence

1. Check Open Berlin feasibility: source, size, Java/MATSim version, runnable example. Current memo: `04_simulation_assets/MATSIM_OPEN_BERLIN_FEASIBILITY.md`.
2. If feasible, download/build under `04_simulation_assets/matsim/open_berlin`.
3. Run a small MATSim smoke test with no SUMO coupling.
4. In parallel or immediately after, define a synthetic city fallback spec. Current spec: `04_simulation_assets/MATSIM_SYNTHETIC_CITY_SPEC.md`.
5. Only after a runnable MATSim scenario exists, build the MATSim-SUMO mapping plan.

## Decision Gate

Proceed to Phase 2 MATSim implementation only when one of these is true:

- Open Berlin smoke test runs locally; or
- synthetic prototype city smoke test runs locally and Open Berlin is explicitly deferred.

Proceed to coupling only when:

- a MATSim behavior layer produces stable travel-time feedback;
- a micro-region can be mapped to SUMO;
- the feedback variables needed by AMF and the three-layer mechanism are defined.

## Current Recommendation For The Next Work Item

The synthetic mechanism spine has now advanced beyond the original fallback gate. It has run MATSim B1/B2/B3 behavior checks, SUMO-derived feedback, time-windowed capacity-aware feedback, emissions AMF, eco-driving strategy variants, true TraCI discharge protection, behavior attribution, feedback-neutrality accounting, D3 deployment MVP, coarse/refined deployment-boundary sweeps, medium-pressure extra-seed robustness, and Fig. 6 deployment-boundary assets.

Open Berlin has now been cloned, built, and smoke-tested as a standalone `v6.4 / 1pct` MATSim run. The next recommended action is no longer to expand the synthetic feedback pool or merely check feasibility. It is to prepare the real-road handoff:

1. keep the synthetic city as a mechanism sandbox only;
2. clean the Open Berlin run recipe so post-processing is explicit and controlled;
3. use the generated visual QA package to confirm the first-pass geometry. **Current status: no gross coordinate mismatch; primary cluster `bn_0001`-`bn_0004`.**
4. run topology-aware route-gate review and rank candidate bottlenecks by flow, delay, spillback risk, behavioral relevance and SUMO overlap. **Current status: primary cluster and fallback selected for smoke.**
5. prepare a SUMO-only human/protected small-sample test for the selected cluster. **Current status: demand slice design exists for 50400-54000 s with 1,073 vehicles; runner adaptation pending.**
6. rerun only the validated spine first: human baseline, `protected_traci_v1`, B1/B2/B3 reinjection, and AMF.

Detailed kickoff note: `04_simulation_assets/REAL_ROAD_VALIDATION_PREP.md`.
