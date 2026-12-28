# 311linux Lightweight Execution Handoff

## 2026-10-04 Current Handoff

The current T91-T114 plan has been synchronized to 311linux through SSH/SFTP. Historical records and deferred CPU1/GPU1 data remain in place. This revision updates documents only, not simulation outputs.

Use `NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md`, `NATURE_SUBJOURNAL_EXECUTION_MATRIX.csv`, `../03_experiment_design/CONFIRMATORY_EXPERIMENT_PROTOCOL.md` and `../07_manuscript_materials/THEORY_OPERATIONAL_DEFINITIONS.md`.

Immediate work: T94/T104 common-mass counterfactuals and model bridge, then the T105 accounting prototype and a four-run single-site study; T92/T93 organize existing evidence alongside this work. Then complete T89 and the calibrated/converged census. Keep CPU1/GPU1 bulk data deferred. All analyses and raw results remain on 311linux; only small logs/summaries and the final paper bundle return locally.

Scientific order: accounting -> physical/behavioral intervention -> independent prediction -> deployment decisions. R1 concerns cross-scale strategy evaluation; R2 concerns prediction of benefit domains; R3 concerns equal-resource deployment and incremental policy value. T113 defines transfer scope before T97; T106 evaluates prospective predictions before broad T108 deployment searches. Preserve adverse and prediction-failure outcomes.

## Previous Handoff Records

Generated: 2026-07-03 12:40:00 +0800

## Current Mode

Work should proceed on 311linux using the lightweight synchronized repo:

```text
/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions
```

Do not pull CPU1/GPU1 raw outputs in the next step. They are inventoried
and explicitly deferred.

The Windows workstation is now a lightweight command-and-final-delivery copy.
On 2026-07-03, the remaining local `05_experiment_runs` raw outputs were
archived to 311linux and replaced locally with
`README_ARCHIVED_TO_311LINUX.md` pointers. The local project footprint is now
about 2.0 GB, and future analysis should use 311linux as the control and result
aggregation host.

## Next Scientific Tasks Without New Simulation

1. Build the main text Results scaffold:
   - cross-scale preservation inequality;
   - V5 weighted-panel micro benefit and B1/B2/B3 attenuation;
   - physical forensics;
   - policy-cost stochastic boundary.
2. Build a clean Fig.1 production specification from the three-layer
   mechanism sketch.
3. Audit Fig.5/Fig.6 captions so each claim says whether it is:
   - fixed-route SUMO micro evidence;
   - MATSim behavior feedback evidence;
   - replacement/accounting evidence;
   - conceptual traffic-flow theory;
   - policy-cost boundary evidence.
4. Prepare a high-coverage census-panel design note, but do not run it
   until the manuscript skeleton shows exactly what additional coverage
   is needed.

## Completed In This Lightweight Pass

- Generated `06_figures_and_tables/lightweight_manuscript_audit/`.
- Generated `07_manuscript_materials/LIGHTWEIGHT_311LINUX_MANUSCRIPT_WORK_PACKAGE.md`.
- Generated `07_manuscript_materials/MAIN_TEXT_RESULTS_SCAFFOLD.md`.
- Generated `06_figures_and_tables/FIGURE1_PRODUCTION_SPEC.md`.
- Archived the remaining local raw `05_experiment_runs` outputs to
  `/home/zhengliang/Nature_Emissions_Central/raw_archive/local/05_experiment_runs/`.
- Replaced verified local raw directories with lightweight archive pointers.
- Added stream-transfer and fast-verify helpers under `scripts/migration/`.

The next no-simulation writing task is to turn
`MAIN_TEXT_RESULTS_SCAFFOLD.md` into prose paragraphs and then align the
captions for Fig.5 and Fig.6 with the claim type of each panel.

The next storage task is not to pull more raw data. It is to keep using
311linux for manuscript/figure work and only pull the final TeX/PDF/submission
bundle back to the Windows project at the end.

## Deferred Data Sources

- CPU1: inventoried, deferred, not pulled.
- GPU1: inventoried, deferred, not pulled.
- GPU2/CPU2/node001-node007: needs connection information before any
  copy action.

## 2026-08-10 Canonical Handoff Update

The lightweight audit is complete and the project now follows:

- `02_execution_plan/NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md`;
- `02_execution_plan/NATURE_SUBJOURNAL_EXECUTION_MATRIX.csv`;
- `02_execution_plan/TASKBOARD.csv` tasks `T91+`.

The immediate 311linux task is `T92`: convert the scaffold into a verified-evidence-only Results v1. In lightweight parallel, prepare `T93` (claim-evidence-falsifier and figure-panel registers) and `T94` (operational theory definitions). Do not launch a new broad parameter sweep before these three outputs identify the exact missing evidence.

Compute-heavy execution resumes in dependency order: close Tier-3a (`T95`), rebuild the converged/calibrated census (`T96`), freeze the high-coverage panel (`T97`), and only then run the final multi-seed SUMO and MATSim experiments.

Synchronization note: the 2026-08-10 master-plan update remains in the local lightweight copy because port `24856` closed before the SSH banner during both OpenSSH and Paramiko checks. Rerun the lightweight sync when the Linux endpoint is available.
