# Tier-L forensic audit

**P0 = 0 (PASS)**  
**P1 = 1 · P2 = 2**

The four-file diff against `HEAD` (`9c12d15`, 255 insertions, 38 deletions) is suitable for HPC synchronization and production evaluation. I found no blocking regression when using correctly matched Stage 3 outputs.

## Findings

### P1-01 — Stage 4 accepts contradictory convergence evidence

[v8_8_stage4_sustainability_and_figures.py, lines 1174–1206](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1174)

`metropolitan()` accepts three inconsistent combinations.

- `COMPLETE` with a nonempty `nonconverged` list.
- `NONCONVERGED` with a documented focal R failure but `paired_loop_converged=True` for that seed.
- Explicit trajectory CSV convergence flags contradicting the corresponding full-day JSON flags.

**Reproduced in memory.** I constructed two valid 54-arm panels differing only in an R failure at seed 1001. Swapping their trajectory CSVs produced the following results.

| Summary | Full-day flag | CSV flag | Stage 4 |
|---|---|---|---|
| COMPLETE | True | False | Accepted |
| NONCONVERGED | False | True | Accepted |

The A emission totals remain identical when only R fails, so numerical reconciliation cannot detect this mismatch.

**Recommendation:** Reconcile status with the failure list, derive expected convergence by `(strategy, seed)` across R/A failures, and compare supplied trajectory flags using `flag()`. Preserve legitimate cases where only another strategy failed.

This is P1 because the current Stage 3 writer generates internally consistent matched outputs.

### P2-01 — The new qualification guard lacks a discriminating regression test

[test_v8_7_stage3.py, lines 592–655](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py#L592)

The new test checks the failing behavior, which the previous strict-convergence condition already disqualified. The unaffected F and one-way F fixtures have zero effects.

Removing `converged is not False` could therefore escape these assertions.

Add above-sham effects for cleared F, one-way F and the converged R/A partner, with an unaffected seed as a positive control.

### P2-02 — The sham band needs explicit interpretation

[v8_8_stage4_sustainability_and_figures.py, lines 1294–1306 and 1685–1693](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1294)

Both metropolitan panels display the full-day A sham envelope across every effect or additive component. This follows the rendering specification, but Stage 3 computes behavior-specific envelopes.

Identify the shading explicitly as the **full-day adapted-demand sham envelope** in the figure caption. It cannot establish component-specific significance.

## Verified integrity checks

| Audit item | Verdict |
|---|---|
| Unscaled untreated clearance, including rounded `0.99996` | PASS |
| `no_eco`, SHAM, F, one-way and first-pass untreated holds | PASS |
| Non-final `base_cleared=False` rejection | PASS |
| Terminal scaled-baseline collapse with cleared treatment | PASS |
| Terminal scaled-baseline and treatment collapse together | PASS |
| Safety events, warmup events and cohort conservation | PASS |
| NCE readback, undamped residuals and 0.002 reconciliation | PASS |
| Python 3.10 syntax across all four files | PASS |

### Collapse accounting

[v8_7_stage3_matsim_and_bev.py, lines 1109–1147 and 1185–1217](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1109)

The exception correctly requires a closed-loop R/A treatment, at least two passes, a nonunit rounded final alpha, explicit baseline and paired clearance failure, and strict nonconvergence.

A simultaneous baseline and treatment collapse contributes once to each respective ledger and once to `n_both_uncleared_arms`. This overlap is intentional. The aggregate `sumo_all_cleared` uses the correct logical OR. Safety accounting remains independent and includes all passes.

### Qualification and sham noise

[v8_7_stage3_matsim_and_bev.py, lines 1242–1258](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1242)

The added guard **does change F and one-way F eligibility**, consistently with the paired convergence requirement.

An in-memory probe with a cleared +6 kg effect and zero sham limit confirmed:

| Row | Both loops converge | Matched R fails |
|---|---|---|
| Closed F | True | False |
| One-way F | True | False |
| One-way R/A | False | False |

The table reports `exceeds_sham_noise`. The failed pair also suppresses its converged partner. Other seeds retain their eligibility.

**Zero false-positive sham exceedances** were observed among nonconverged pairs across both horizon and trajectory outputs.

### Stage 4 rendering

- Boolean `False` and string `"False"` are correctly interpreted.
- Missing horizon sham limits safely omit the band. Missing trajectory sham limits trigger rejection.
- Empty metropolitan inputs cannot produce an empty published panel because `Figure.panel()` rejects them.
- Mixed-convergence rendering preserved dashed/hollow and solid markers.
- The ±294,000 kg sham band rendered within ±352,800 kg axes, with no clipping, text overlaps or user warnings in the in-memory rendering probe.

## Verification scope

All four files passed Python 3.10 grammar parsing under Python 3.13. Twenty-three targeted test cases passed through direct invocation with file operations redirected to memory. Additional mixed-panel and rendering probes used the actual evaluation functions.

The full filesystem-producing pytest suite and HPC evaluation were not run. No files were edited, and no server jobs were launched.

**Recommendation — Proceed with HPC synchronization. Address P1-01 before releasing the final source-data workbooks.**

