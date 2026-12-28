# Central 311linux Migration Plan

Last updated: 2026-07-03

## Purpose

The local workstation is nearly full, and the Nature_Emissions project now has
data scattered across the local workstation and several compute nodes. The
project should move to a 311linux-centered workflow:

- `jtl311linux` becomes the authoritative project archive and analysis host.
- Local storage is no longer used as the collection point for remote jobs.
- All future jobs launched on `jtl110gpu`, `gpu2`, `cpu`, `cpu2`, and
  `node001`-`node007` should push or be pulled back to 311linux.
- Manuscript writing, figure generation, TeX/PDF building, references,
  supplementary materials, and final analysis should run on 311linux.
- The local workstation keeps only a light working copy and, at the end, the
  final submission bundle copied back to the original local project location.

This is a storage and reproducibility migration, not a data deletion plan.
Nothing should be deleted locally or remotely until the target copy has been
verified by manifest and checksum.

## Proposed Central Root

Default target root:

```text
/home/zhengliang/Nature_Emissions_Central
```

If the actual 311linux path differs, set:

```bash
export CENTRAL_ROOT=/actual/path/Nature_Emissions_Central
```

Recommended structure:

```text
Nature_Emissions_Central/
  repo/
    Nature_Emissions/                 # active git working tree
  raw_archive/
    local/                            # large local raw runs migrated from E:
    cpu1/                             # Traffic Building CPU1 / jtl110cpu
    gpu1/                             # jtl110gpu / GPU1
    gpu2/
    cpu2/
    node001/
    node002/
    node003/
    node004/
    node005/
    node006/
    node007/
  pulled_results/
    incoming/                         # future remote jobs land here first
    curated/                          # validated result packages used by papers
  manuscript_workspace/
    tex/
    pdf/
    figures/
    supplementary/
    references/
  manifests/
    local/
    cpu1/
    gpu1/
    gpu2/
    cpu2/
    node001/
    node002/
    node003/
    node004/
    node005/
    node006/
    node007/
  transfer_logs/
  final_delivery_to_local/
```

## Known Sources

The following paths are confirmed from project records or live checks.

| Source | Status | Known path | Notes |
|---|---|---|---|
| local workstation | confirmed | `E:\papers\Nature_Emissions` | Current active workspace is now lightweight after the 2026-07-03 raw archive pass: about 2.0 GB total; `05_experiment_runs` contains archive pointers only. |
| CPU1 / jtl110cpu | confirmed | `F:\migrated_from_C\Users\erzhu419\Nature_Emissions_cpu1_d159583_20260605_115807` | Same content is also visible through the old `C:\Users\...` junction. Do not double-count. Live size checked as about 53.8 GB. |
| GPU1 / jtl110gpu | confirmed by logs | `/home/erzhu419/Nature_Emissions_gpu1_balanced_p100_20260605_153448` | Ran Stage-2A p100, routeguard050, actual-demand replacement, and five-candidate panel jobs. Exact current remote size still needs login. |
| GPU2 | not confirmed | TBD | No current project-side proof of a completed Nature_Emissions job. Must inventory before copying. |
| CPU2 / jtl110cpu2 | not confirmed | TBD | Mentioned in server migration context, but project job output is not confirmed in current records. |
| node001-node007 | not confirmed | TBD | Treat as possible sources until inventoried. |

## What Must Be Preserved for a Nature Submission

The active repository and central archive must preserve enough information to
make the study auditable and reproducible:

- Source code and scripts.
- Git history or a git bundle.
- Execution plans, task board, project status, and decision logs.
- Figure input tables and final plotted figures.
- Manuscript text, TeX/PDF outputs, references, and supplementary materials.
- Raw or compressed raw outputs needed to regenerate key tables/figures:
  MATSim `output_trips`, configs, events where needed, SUMO `tripinfo`,
  edgeData, laneData, FCD subsets, and controller logs.
- Run metadata: commit hash, host, command line, random seed, strategy,
  penetration rate, time window, input network, and output path.
- Checksums for archived raw packages.

The local active workspace does not need to keep every raw output once the
verified central copy exists. It should keep:

- lightweight summaries,
- figure inputs,
- archive pointers,
- scripts,
- manuscript materials,
- final delivery bundle.

## Migration Phases

### Phase 0: Connectivity Gate

Confirmed working 311linux entry point:

```text
ssh -p 24856 zhengliang@<REDACTED_INTERNAL_SSH_HOST>
```

Live check on 2026-07-01:

```text
hostname: zhengliang-C246-WU4
user: zhengliang
home: /home/zhengliang
target root: /home/zhengliang/Nature_Emissions_Central
filesystem: /home has about 5.3T available
```

Password is intentionally not recorded in repository files. Local transfer
helpers should read it from an environment variable or prompt.

Naming clarification:

- `server3112080` and `311linux` refer to the same physical server.
- `server3112080` was the Windows-system identity / local SSH alias used
  previously.
- The currently booted Linux system should be treated as `311linux` for this
  project migration.
- Use the Linux account `zhengliang` on port `24856` for the central archive.

The old local SSH alias `server3112080` still points to the previous Windows
entry:

```text
HostName <REDACTED_INTERNAL_SSH_HOST>
Port 22974
User erzhu419
```

That alias/port is not the active Linux entry for this migration while the
machine is booted into 311linux.

### Phase 1: Inventory Without Moving Data

Create inventories for all sources:

- local size inventory,
- local file manifest,
- CPU1 remote size inventory,
- GPU1/GPU2/CPU2/node inventories after login is available.

Inventory output should go to:

```text
99_archive/migration_311linux/
```

and later be copied to:

```text
$CENTRAL_ROOT/manifests/
```

### Phase 2: Create 311linux Central Root

Run:

```bash
bash scripts/migration/prepare_311linux_project_root.sh
```

on 311linux.

### Phase 3: Copy Lightweight Control Layer First

Copy the active code/docs layer to:

```text
$CENTRAL_ROOT/repo/Nature_Emissions
```

Include:

- `00_literature_sources`
- `01_research_package`
- `02_execution_plan`
- `03_experiment_design`
- `04_simulation_assets`
- `06_figures_and_tables`
- `07_manuscript_materials`
- `scripts`
- `tools`
- root-level PDFs and README
- `.git`

Do not copy the full `05_experiment_runs` in this phase.

### Phase 4: Copy Heavy Raw Archives

Copy large raw result directories into:

```text
$CENTRAL_ROOT/raw_archive/<source>/05_experiment_runs/
```

High-priority local directories to migrate first:

| Directory | Approx. size | Reason |
|---|---:|---|
| `phase3_real_road_b123_primary_correction_v1` | 28.243 GB | Largest local directory; old but important B1/B2/B3 bridge evidence. |
| `phase3_real_road_b123_time_windowed_feedback_v1` | 20.239 GB | Large time-windowed feedback run. |
| `phase3_real_road_b123_wrapper_smoke_v1` | 5.863 GB | Runtime/wrapper smoke evidence. |
| `phase3_real_road_hybrid_strategy_gate_v1` | 3.697 GB | Hybrid strategy gate. |
| `phase3_real_road_micro_emissions_calibration_v1` | 3.034 GB | Micro-emissions calibration. |

These five directories account for about 61 GB and are the main local storage
pressure.

2026-07-03 update:

- The original five high-priority local raw directories were already archived
  earlier and retained locally as pointer files.
- The remaining local `05_experiment_runs` raw outputs were archived in batched
  tar streams to
  `/home/zhengliang/Nature_Emissions_Central/raw_archive/local/05_experiment_runs/`.
- The major remaining raw batch covered 89 verified directories and released
  about 19.0 GiB from the Windows working tree.
- The local active project is now a light working copy: code, plans, figures,
  manuscripts, assets, migration manifests, and archive pointers.
- CPU1 and GPU1 raw project roots remain inventoried but intentionally deferred;
  they should not be pulled unless a reproducibility package or a specific
  figure/table audit requires them.

### Phase 5: Verify Before Cleanup

For each migrated package:

1. Compare file counts.
2. Compare total bytes.
3. Generate and compare SHA256 checksums for critical raw files.
4. Write an archive pointer locally:

```text
05_experiment_runs/<experiment>/README_ARCHIVED_TO_311LINUX.md
```

Only after verification should local raw directories be compressed, moved to
cold local storage, or removed from the active workspace.

2026-07-03 verification status:

- `remote_archive_verify_20260703_092553.json` confirms the first streamed
  batch (`phase3_outer_loop_feedback_mvp`) after removing one zero-byte
  interrupted-upload `.part` file.
- `remote_archive_fast_verify_20260703_123155.json` confirms the main streamed
  batches.
- Matched rows in `remote_archive_fast_verify_20260703_123241.json` confirm the
  final small-directory batch.
- `local_pointer_replacement_log_20260703.csv` records the local directories
  replaced with `README_ARCHIVED_TO_311LINUX.md` pointers.

Literal verification of already-pointerized local directories can report
mismatches because the local directory intentionally contains only a pointer
while the remote archive contains the full raw output.

### Phase 6: Change Future Job Flow

Future workflow:

```text
local/light planning
  -> launch job on compute node
  -> compute node writes local scratch output
  -> 311linux pulls result from compute node
  -> 311linux validates and updates manuscript/figures
  -> local receives only final PDF/TeX/submission bundle
```

The local workstation should no longer be the default destination for remote
job output.

## Immediate Execution Sequence

Connectivity is now confirmed through `zhengliang@<REDACTED_INTERNAL_SSH_HOST>`
on port `24856`. Execute:

1. `prepare_311linux_project_root.sh` on 311linux.
2. `make_local_inventory.ps1` locally.
3. Copy lightweight repo layer.
4. Pull local and node raw data to 311linux.
5. Verify manifests.
6. Replace local heavy directories with archive pointers.

## 2026-07-02 Local Raw Migration Status

The first local storage-relief batch has been completed. The following local
raw experiment directories were copied to 311linux, verified by file count and
logical byte total, and replaced locally by `README_ARCHIVED_TO_311LINUX.md`
pointers.

Remote base:

```text
/home/zhengliang/Nature_Emissions_Central/raw_archive/local/05_experiment_runs
```

| Directory | Files | Logical GiB | Local status |
|---|---:|---:|---|
| `phase3_real_road_micro_emissions_calibration_v1` | 214 | 3.033572 | archived pointer only |
| `phase3_real_road_hybrid_strategy_gate_v1` | 130 | 3.697222 | archived pointer only |
| `phase3_real_road_b123_wrapper_smoke_v1` | 1,258 | 5.862937 | archived pointer only |
| `phase3_real_road_b123_time_windowed_feedback_v1` | 4,267 | 20.239180 | archived pointer only |
| `phase3_real_road_b123_primary_correction_v1` | 6,496 | 28.242781 | archived pointer only |

Total logical raw data moved in this batch: about 61.076 GiB. The local `E:`
drive recovered from roughly 1 GiB free before migration to about 60.34 GiB
free after the batch. The 311linux archive remains lightly used, with `/home`
showing about 5.3T available during the post-migration check.

Important interpretation:

- The raw data are not deleted from the project record; the authoritative raw
  copy is now on 311linux.
- Local git status will show deletions under these raw directories plus new
  archive-pointer README files. This is expected and should be committed as a
  storage-layout change after reviewing the pointer files.
- Future analysis should run from the 311linux central root. New compute-node
  outputs should be pulled to 311linux, not to the local workstation.

## 2026-07-02 V5 Local Raw Migration Status

The remaining untracked local V5 Open Berlin experiment directories were also
copied to 311linux, verified by exact local/remote file count and byte total,
and replaced locally by `README_ARCHIVED_TO_311LINUX.md` pointers.

Remote base:

```text
/home/zhengliang/Nature_Emissions_Central/raw_archive/local/05_experiment_runs
```

| Directory | Files | Logical GiB | Local status |
|---|---:|---:|---|
| `phase3_open_berlin_multibottleneck_stage2_gate_root_v5` | 63 | 0.870154 | archived pointer only |
| `phase3_open_berlin_multibottleneck_stage2_gate_root_v5_p025` | 126 | 1.376068 | archived pointer only |
| `phase3_open_berlin_panel_local_b3_20it_v5` | 57 | 0.272879 | archived pointer only |
| `phase3_open_berlin_panel_stage2a_micro_only_v5` | 121 | 0.347041 | archived pointer only |

Verification artifacts:

- Upload manifest:
  `99_archive/migration_311linux/local_raw_upload_manifest_20260702_154718.csv`
- Remote verification report:
  `99_archive/migration_311linux/remote_archive_verify_20260702_155252.json`
- Experiment registry:
  `99_archive/migration_311linux/experiment_registry_311linux.csv`

Interpretation:

- These V5 runs are now part of the 311linux raw archive, not loose local-only
  results.
- The local workstation now preserves only lightweight pointers for these four
  directories.
- The next migration task is to inventory and pull confirmed CPU1/GPU1/GPU2/
  CPU2/node outputs into the same 311linux archive and append them to the
  experiment registry.

## 2026-07-02 Remote Source Inventory Status

The first read-only remote inventory pass has been completed for the two
confirmed compute sources with known project roots. The inventory was generated
locally and uploaded to:

```text
/home/zhengliang/Nature_Emissions_Central/manifests/remote_inventory
```

Local inventory artifacts:

- `99_archive/migration_311linux/remote_source_inventory_20260702_161834.json`
- `99_archive/migration_311linux/remote_source_inventory_20260702_161834.csv`

Confirmed sources:

| Source | Project root | Files | Root logical GiB | 05_experiment_runs dirs | Run-dir logical GiB | Status |
|---|---|---:|---:|---:|---:|---|
| CPU1 / jtl110cpu | `F:\migrated_from_C\Users\erzhu419\Nature_Emissions_cpu1_d159583_20260605_115807` | 14,036 | 53.842 | 72 | 52.816 | inventoried, deferred, not pulled |
| GPU1 / jtl110gpu | `/home/erzhu419/Nature_Emissions_gpu1_balanced_p100_20260605_153448` | 1,510 | 6.922 | 11 | 6.543 | inventoried, deferred, not pulled |

Top CPU1 raw directories by logical size:

- `phase3_open_berlin_panel_cpu1_b3_policy_cost_proxy_seed_sweep_v1`
  about 16.231 GiB.
- `phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs`
  about 10.568 GiB.
- `phase3_open_berlin_panel_cpu1_b3_policy_cost_proxy_mvp_v1`
  about 4.677 GiB.
- `phase3_open_berlin_panel_stage2b_behavior_20it_v1`
  about 2.092 GiB.
- Several V5 guarded/runtime/policy-cost runs are each around 1.2-1.7 GiB.

Top GPU1 raw directories by logical size:

- `phase3_remote_gpu1_stage2c_routeguard050_v1` about 2.987 GiB.
- `phase3_open_berlin_panel_gpu1_b3_20it_v1` about 1.051 GiB.
- `phase3_remote_gpu1_stage2a_weaker_p100_v1` about 1.051 GiB.
- `phase3_remote_gpu1_stage2a_balanced_p100_v1` about 1.046 GiB.

Unconfirmed sources:

`gpu2`, `cpu2`, and `node001`-`node007` remain marked as
`needs_connection_info`. No host/port/path combination is currently confirmed
in the project records, so they should not be copied or counted until a
successful inventory proves that Nature_Emissions outputs exist there.

Current pull decision:

As of 2026-07-02, CPU1 and GPU1 should not be pulled to 311linux yet. They are
confirmed remote reproducibility sources, but the raw output volumes are
deferred to avoid unnecessary duplication while the immediate local disk crisis
has already been resolved.

Deferred source interpretation:

- CPU1 remains the authoritative remote source for the V5 policy-cost seed
  sweep, V5 B1/B2/B3 attribution, demand/mode guard tests, and outside-Mitte
  bridge/narrow-passage result until a later pull is explicitly requested.
- GPU1 remains the authoritative remote source for earlier Stage-2A,
  routeguard050, and five-candidate panel outputs until a later pull is
  explicitly requested.
- The 311linux central archive currently stores the inventory manifests for
  CPU1/GPU1, not the CPU1/GPU1 raw directories themselves.

Next migration priority:

1. Keep CPU1/GPU1 as `inventoried_deferred_not_pulled` in
   `experiment_registry_311linux.csv`.
2. Do not launch CPU1/GPU1 raw-data pull jobs unless the user explicitly asks
   for reproducibility packaging, final Nature data deposit preparation, or
   local/remote cleanup on those machines.
3. If later needed, pull CPU1 first, then GPU1, with the same count/byte
   verification process used for local raw archives.
4. GPU2/CPU2/node001-node007 still require concrete login/path discovery before
   any copy action.
