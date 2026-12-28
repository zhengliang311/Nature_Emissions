# Open Berlin Local Inspection

Status: cloned, built, and smoke-tested as a standalone MATSim scenario.

Date: 2026-05-28.

## Local Asset Policy

The Open Berlin source repository is a large external asset and is intentionally not tracked by this project Git repository.

Local path:

```text
04_simulation_assets/matsim/open_berlin/repo
```

Tracked project files should store only inspection notes, command recipes, mapping tables, and summarized outputs. Raw Open Berlin source, build products, and large smoke outputs remain local-only.

## Source And Version

Cloned source:

```text
https://github.com/matsim-scenarios/matsim-berlin.git
```

Local HEAD:

```text
04d23cd1147228543282234befc98f2d0a683cb7
```

The repository README describes the `input/v6.4` scenario as containing 10pct, 3pct, and 1pct samples of the Greater Berlin population with capacities reduced accordingly. The first engineering target is therefore `v6.4 / 1pct`, not the newer `v7.0` archive, because `v6.4` is directly runnable through the cloned repository and keeps continuity with the current README/config.

## Build Result

Build runtime:

```text
Java: D:/PyCharm 2025.2.5/jbr/bin/java.exe
Maven wrapper: 04_simulation_assets/matsim/open_berlin/repo/mvnw.cmd
Compiler release in pom.xml: 21
```

Runnable jar generated:

```text
04_simulation_assets/matsim/open_berlin/repo/matsim-berlin-6.4-v6.0-350-g04d23cd.jar
```

Jar size:

```text
235,982,940 bytes
```

The jar help command succeeds and exposes the expected run flags, including:

```text
--config
--iterations
--output
--post-processing
--1pct
--3pct
--10pct
run
```

## Config Facts

Default config:

```text
input/v6.4/berlin-v6.4.config.xml
```

Important facts inspected locally:

- default `lastIteration` is 500;
- default output path is `./output/berlin-v6.4-10pct`;
- default network, plans, transit and facilities files are remote VSP public-SVN URLs;
- strategy modules include `subtourModeChoice`;
- configured modes include `car`, `pt`, `bike`, `walk`, and `ride`;
- travel-time calculation analyzes `car` and `truck`.

## Standalone Smoke Status

The first smoke target has passed the core MATSim run gate:

```text
scenario: Open Berlin v6.4 / 1pct
iterations: 0
output: 05_experiment_runs/phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it
exit code: 0
```

This means the real-road route is no longer merely a paper option. A realistic Berlin MATSim behavior layer can start locally and produce events, plans, network, trips, legs, persons, links, and mode-share outputs.

## Caveats Before Coupling

The smoke is a feasibility pass, not yet an analysis-clean real-road experiment.

Observed caveat:

- the core MATSim run exits successfully, but Open Berlin post-processing invokes an emissions analysis that requires `MATSIM_DECRYPTION_PASSWORD` for encrypted HBEFA resources.

Required cleanup before using this route for publication-grade real-road AMF:

1. create a no-postprocessing smoke/run mode or provide the required external emission resources explicitly;
2. run at least a short multi-iteration 1pct test after post-processing is cleanly controlled;
3. inspect route-choice, departure-time and mode-choice strategy settings in the emitted `output_config.xml`;
4. spatially identify Berlin-Mitte inside the emitted MATSim network;
5. build the versioned Open Berlin to SUMO Berlin-Mitte mapping package before any coupled experiment.

## Decision

Open Berlin now becomes the primary real-road validation route.

The synthetic grid remains the mechanism sandbox and should not be expanded further unless a real-road blocker needs a controlled fallback. The local Berlin-Mitte SUMO asset remains the first micro-region candidate, but it must be mapped against Open Berlin links before the MATSim-SUMO spine is replicated.
