**All 12 audit findings are fixed.** Only the three whitelisted files were modified.

| Findings | Implementation |
|---|---|
| P0-1, P0-2 | Fractional traversal accounting, matched substitution windows, explicit Mitte approaches and car-only emissions. [Java L219–227](scripts/stage11_v8_route_d/java/CoupledV8CordonScenario.java#L219-L227) · [Python L395–426](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L395-L426) · [L525–591](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L525-L591) |
| P0-3, P0-4 | Undamped zonal convergence, finite residuals, clearance qualification and symmetric emission bounds. [L628–715](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L628-L715) · [L1334–1360](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1334-L1360) |
| P0-5, P0-6 | Independent numeric reconciliation and paired worker/input fingerprint verification. [L1188–1318](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1188-L1318) |
| P1-1–P1-6 | Readback coverage, duplicate rejection, trajectory reconciliation, sham qualification, atomic clearing, offline identity and negative edge IDs. [L258](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L258) · [L332](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L332) · [L726](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L726) · [L874–1043](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L874-L1043) · [L1458](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1458) |

**Verification**

- Python 3.10 AST grammar — **PASS**
- Java 21.0.9 compilation against Berlin 6.4 JAR — **PASS**
- [Regression suite](scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py#L34) — **61 passed, 0 failed, 0 skipped** in 14.60 seconds. Three SWIG deprecation warnings.
- `git diff --check` — **PASS**

Stage 3A requires clearance caps aligned to 15-minute boundaries. Stage 3B returns `CENSORED_HOLD` when unfinished-demand bounds can reverse the observed sign.

Verification included live SUMO fixtures and JVM boundary events. No production experiment was launched.

