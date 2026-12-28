# 311linux Lightweight Manuscript Work Package

Generated: 2026-07-02 17:39:27 +0800

## Purpose

This package records the first lightweight manuscript/figure audit run
after moving the project workflow to 311linux. It intentionally avoids
large raw-data pulls from CPU1/GPU1 and uses only the synchronized
lightweight repository, figure inputs, manuscript notes and execution
manuals.

## Current Manuscript Spine

The paper is now sharp enough to be written around one central claim:

```text
microscopic low-carbon driving benefits cannot be linearly extrapolated
to city-scale emissions benefits.

City-scale benefit is preserved only when:

B_micro + B_outside + G_policy > R_queue + R_route + R_exposure
```

The strongest current contribution is not a universal positive result.
It is a boundary theory: the same microscopic eco-driving signal can be
preserved, attenuated, or reversed by discharge physics, route
redistribution, exposure rebound and mode-choice feedback.

## Figure Readiness Snapshot

- Paper-input-ready figure packages: 6
- Conceptual drafts: 1
- Audited figure packages: 7

Main ready packages:

- `Fig.5A`: Preservation inequality and city feedback waterfall (main theory-to-results bridge).
- `Fig.5B`: MFD-style temporal forensics (physical forensic evidence).
- `Fig.5C`: Lane/FCD full-panel queue-front and patient-zero forensics (trajectory-level mechanism hardening).
- `Fig.6A`: Real-road policy-cost seed boundary (main deployment-boundary result).
- `Fig.6B`: Synthetic deployment-boundary panel (supplementary/mechanism support).
- `Supplementary`: Summary-level physical-forensics register (supplementary synthesis table).

## Evidence Chain Map

- coupling framework changes conclusions: Fig.1.
- effective domain and phase boundary: Fig.1; Fig.5A; Fig.6A; Fig.6B.
- behavior feedback source: Fig.1; Fig.5A; Supplementary.
- traffic-flow physical mechanism: Fig.1; Fig.5B; Fig.5C; Supplementary.
- discharge-protected / policy-supported deployment boundary: Fig.1; Fig.6A.

## Immediate Lightweight Work On 311linux

1. Write a main-text Results skeleton around Fig.5 and Fig.6:
   first the preservation inequality and feedback waterfall, then
   physical forensics, then deployment boundary.
2. Convert `Figure1_mechanism_sketch.md` into a polished figure spec:
   vehicle layer, bottleneck layer, city behavior layer, measured
   variables, and falsifiable predictions.
3. Keep the MFD language conservative:
   use "MFD-style temporal forensic proxy" until a calibrated full-city
   MFD is computed.
4. Do not continue random-seed boundary sweeps now. The current result
   is already manuscript-useful as a seed-sensitive transition band.
5. Do not pull CPU1/GPU1 raw data unless final reproducibility packaging
   or reviewer-facing raw regeneration requires it.

## Manuscript Risk Flags

- Avoid claiming all city bottlenecks have been micro-simulated.
  The current citywide plan is tiered: single bottleneck, V5 weighted
  panel, high-coverage census panel, then optional all-major-bottleneck
  sensitivity.
- Avoid calling the current temporal loop a calibrated classical MFD.
- Avoid presenting policy-cost offsets as literal policy prices until
  translated into parking/access/pricing/generalized-cost units.
- Keep CPU1/GPU1 inventories as deferred reproducibility sources, not
  as data already resident on 311linux.
