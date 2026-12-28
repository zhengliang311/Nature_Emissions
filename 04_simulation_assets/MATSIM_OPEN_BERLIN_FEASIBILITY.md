# MATSim Open Berlin Feasibility

Status: feasibility memo only. No MATSim repository, scenario data, Maven dependency, or public-SVN asset has been downloaded in this step.

Date checked: 2026-05-26.

## Executive Verdict

Open Berlin is feasible as the primary realistic MATSim scenario for the paper, but it should enter through a conservative smoke-test path:

```text
first target: Open Berlin v6.4, 1pct sample
first goal: standalone MATSim smoke run, no SUMO coupling
first blocker: Java path and network download/build approval
```

The reason to keep Open Berlin primary is strong: it is a real Berlin-region MATSim scenario, has multimodal synthetic demand, and is geographically aligned with the existing Berlin-Mitte SUMO/BeST assets. The reason not to run it immediately is also strong: large inputs are pulled from the VSP public SVN/server path, and the current project has no local MATSim clone, no local MATSim jar, and no scenario inputs.

## Source Check

| Source | What it confirms | Implication |
|---|---|---|
| MATSim open-data model registry: https://www.matsim.org/install/open-data-models/ | Berlin is listed among open MATSim scenario datasets; the page warns that not all datasets include every file needed to run a complete model. | Open Berlin is an appropriate candidate, but local completeness must be verified after download. |
| Open Berlin GitHub: https://github.com/matsim-scenarios/matsim-berlin | The repository provides an open MATSim transport model for Berlin; `input/v6.4` contains 10pct, 3pct and 1pct Greater Berlin samples with reduced capacities and calibration against counts, modal split and trip distances. | Use `v6.4` as first practical smoke-test target because the README documents it clearly. |
| Open Berlin GitHub README | Large input/output files are stored outside Git in VSP public SVN; running configs may pull additional material from the server. | A later implementation step needs network approval and an asset cache rule. |
| GitHub release page: https://github.com/matsim-scenarios/matsim-berlin/releases | v6.4 release notes include updated GTFS schedule, bike recalibration, dashboards, emissions and noise outputs. | v6.4 is mature enough for a first behavior-layer feasibility run. |
| Zenodo archive: https://zenodo.org/records/19594229 | A v7.0 software archive exists, published 2026-04-15, linked to the same GitHub repository. | v7.0 should be recorded as the newest archived candidate, but not used for the first smoke run until the repository/config path is inspected. |
| Open Berlin paper: https://doi.org/10.1016/j.procs.2019.04.120 | The scenario is a Berlin metropolitan-area MATSim model based on synthetic demand and open data. | Citable justification for using Open Berlin rather than a purely synthetic city as the main realistic layer. |
| BeST SUMO scenario: https://github.com/mosaic-addons/best-scenario | BeST states that its traffic demand was extracted from the MATSim Open Berlin scenario and recalibrated. | This strengthens the Berlin-Mitte continuity argument, but it does not remove the need for network/link mapping. |

## Local Environment Check

| Item | Local result | Feasibility consequence |
|---|---|---|
| Git | Available: `d:\Git\cmd\git.exe` | Can clone Open Berlin once approved. |
| Java on PATH | Not available via `java -version` | Do not assume shell Java works. |
| Java candidate | Available: `D:\PyCharm 2025.2.5\jbr\bin\java.exe`, OpenJDK 21.0.9 | Suitable for Open Berlin's JDK 21+ requirement. Use explicit path or set temporary `JAVA_HOME`. |
| Disk on E: | About 170 GB free at check time | Enough for a first clone/cache, but large outputs should be managed carefully. |
| MATSim scenario files | Absent in this project | T08 is still not implementation-ready. |
| MATSim jar | Absent in this project | Build/download step required. |
| Network access | Not performed from shell in this step | Download/build needs explicit approval later. |

## Recommended Version Choice

Use this order:

1. **Open Berlin v6.4 / 1pct** for first local smoke test.
2. **Open Berlin v6.4 / 3pct or 10pct** only after the run pipeline is stable.
3. **Open Berlin v7.0** after inspecting the repository state, config paths and compatibility.

Rationale:

- v6.4 is explicitly documented in the current GitHub README and public SimWrapper/SVN path.
- 1pct should be enough to verify Java, Maven, config loading, outputs and behavior modules.
- v7.0 is newer and citable through Zenodo, but the first engineering target should favor the most documented runnable path over the newest label.

## Why Open Berlin Fits The Paper

Open Berlin can support the paper's main city-layer questions better than a toy model:

| Paper need | Open Berlin fit | Remaining check |
|---|---|---|
| Citywide behavior feedback | MATSim agent-based replanning and multimodal demand are native to the scenario. | Inspect v6.4 config to identify exact strategy modules and toggles. |
| Route choice | MATSim route replanning should be available. | Confirm strategy names and weights in config. |
| Departure-time response | Likely configurable through MATSim replanning/scoring modules. | Confirm whether v6.4 includes departure-time mutation by default or needs a controlled edit. |
| Mode choice | Scenario is multimodal and calibrated for modal split. | Confirm mode-choice strategy and whether pt/car/bike/walk are enabled in the target config. |
| Berlin-Mitte continuity | Existing SUMO/BeST asset is Berlin-Mitte and BeST is based on Open Berlin demand lineage. | Create mapping from MATSim network links to SUMO micro-region boundaries. |
| AMF calculation | MATSim provides citywide travel-time, mode-share and events outputs; SUMO provides micro-region physical/emission proxies. | Define exact common time windows and link/vehicle transfer variables. |

## Main Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Public config pulls remote assets during run | High | Cache all downloaded inputs under `04_simulation_assets/matsim/open_berlin/cache` and record URLs/checksums. |
| Java not on PATH | Medium | Use `D:\PyCharm 2025.2.5\jbr\bin\java.exe` explicitly, or set `JAVA_HOME` only inside run scripts. |
| Maven/dependency download time | Medium | Build once under `04_simulation_assets/matsim/open_berlin/repo`; keep dependency cache outside committed outputs if needed. |
| v6.4/v7.0 ambiguity | Medium | Smoke-test v6.4 first; record v7.0 as future upgrade candidate. |
| Network mismatch with SUMO Berlin-Mitte | High | Treat mapping as a separate task; never assume MATSim and SUMO link ids align. |
| Full-scale runtime and output size | Medium | Start with 1pct and short iteration count; keep 3pct/10pct for later. |
| Behavior toggle uncertainty | Medium | Inspect config before claiming route/departure/mode ablation is runnable. |
| License/citation | Low | Cite Open Berlin paper; respect GPL-2.0 code and CC BY 4.0 inputs/outputs stated in the repo. |

## First Implementation Step When Approved

Do not start here without explicit user approval, because it will use network and may download dependencies/assets.

Target local layout:

```text
04_simulation_assets/matsim/open_berlin/
  repo/              # cloned matsim-scenarios/matsim-berlin
  cache/             # downloaded scenario inputs from VSP/public SVN
  notes/             # version, URLs, checksums, local edits
  smoke_runs/        # small standalone MATSim output, not coupled to SUMO
```

Recommended commands conceptually:

```text
git clone https://github.com/matsim-scenarios/matsim-berlin.git 04_simulation_assets/matsim/open_berlin/repo
cd 04_simulation_assets/matsim/open_berlin/repo
set JAVA_HOME=D:\PyCharm 2025.2.5\jbr
mvnw.cmd clean package -DskipTests=true
```

After cloning, inspect before running:

```text
input/v6.4/
src/main/java/org/matsim/run/RunOpenBerlinScenario.java
pom.xml
README.md
```

First smoke-test target:

```text
scenario = Open Berlin v6.4
sample = 1pct
iterations = minimal smoke run first, then 20 iterations if stable
output = 05_experiment_runs/phase2_matsim_open_berlin_smoke/
coupling = none
```

## Outputs Needed From The Smoke Test

Minimum outputs for T08:

- config actually used,
- final plans or population output,
- events,
- link travel times or travel-time memory equivalent,
- scores by iteration,
- mode share or trips by mode,
- run log with Java/MATSim/scenario version.

Minimum checks:

1. The scenario starts and terminates cleanly.
2. Output directory is reproducible and isolated from source assets.
3. The run can be repeated with an explicit Java path.
4. Berlin-Mitte can be located spatially in the MATSim network.
5. Route choice can be toggled or isolated.
6. Departure-time choice can be toggled, approximated or explicitly marked unavailable.
7. Mode choice can be toggled or isolated.

## Mapping Work Needed Before Coupling

Open Berlin feasibility does not imply coupling readiness. Before Phase 3, create:

```text
04_simulation_assets/mapping/open_berlin_to_sumo_mitte/
  micro_region_definition.md
  matsim_links_inside_mitte.csv
  sumo_edges_inside_mitte.csv
  boundary_gates.csv
  coordinate_system_notes.md
```

The mapping must answer:

- Which MATSim links correspond to the Berlin-Mitte SUMO cutout?
- Which entrances/exits become boundary gates?
- Which links should receive SUMO-derived travel-time/capacity corrections?
- How will spillback pressure be represented in MATSim without double-counting vehicles?

## Synthetic Fallback Trigger

Start the synthetic city fallback if any of these happen:

- Open Berlin cannot build/run after Java and network setup are fixed.
- Remote assets are too large or unstable for the current machine.
- Behavior toggles cannot be isolated within a reasonable time.
- Mapping to Berlin-Mitte blocks progress longer than the mechanism work can tolerate.

Fallback should not replace Open Berlin in the final story unless necessary. Its role is to keep mechanism development moving while Open Berlin engineering is resolved.

## Decision

Proceed as follows:

```text
Now:
    Keep experiments paused.
    Use this memo as the gate for T08.

Next if user approves downloads/build:
    Clone Open Berlin under 04_simulation_assets/matsim/open_berlin/repo.
    Build with explicit JBR Java 21.
    Inspect v6.4 config and identify behavior toggles.
    Run only a standalone 1pct smoke test.

Next if user does not approve downloads/build:
    Draft the synthetic city fallback specification and behavior-ablation design.
```

