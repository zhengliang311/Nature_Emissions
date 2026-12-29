# Tier-L Read-Only Forensic Audit — Commits `5954341` & `c9bcab0`

Perform a strict `read-only` forensic audit of `git diff c4d7fef..c9bcab0` across `scripts/stage11_v8_route_d/` and tests.

Check specifically for any **P0 (blocking)** or **P1 (material)** scientific integrity, leakage, or accounting flaws:
1. **`5954341` (`v8_2` + `v8_7` live bus CO2 bins)**:
   - Does `TimedLedger._record_movement` capture ALL live bus CO2 across `step`, `_finish_offroad_entries`, and `finish_trips` in exact agreement with `service_ledger["bus_co2_kg"]`?
   - Could `self.bin_15m` ever be stale or misaligned with `t` during `step`, `_finish_offroad_entries`, or `finish_trips`?
   - Does `cordon_bus_bins_kg` accurately split multi-lane `parts` crossing the cordon boundary without double-counting or sign errors?
2. **`c9bcab0` (`v8_5` + `v8_6` additional-file TLS & `cyc90` perturbation shadow)**:
   - Does `load_additional_tls_programs` preserve `catchment_sha256` 100% identically? Could it accidentally accept actuated programs in Bologna static mode?
   - Is `v8_6._shadow` strictly 100% untreated-baseline-only (ZERO treatment exposure or leakage)?
   - Are `phi_u`, `psi_v`, `out_scale_v`, and `_shadow_service_cycle90` mathematically sound, finite, non-negative, and identical on 1-lane synthetic chains?
   - Does `v8_5._shadow_service` preserve legacy Stage 2A behavior?
3. Classify findings strictly as `P0`, `P1`, or `P2`, and end with an explicit verdict (`P0 = 0` or list exact P0 blockers) in English.
