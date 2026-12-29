Implemented Stage 3A/3B in exactly the three whitelisted files. All frozen V8 files and running jobs remain untouched.

| Implementation | Source |
|---|---|
| Cordon mapping, absolute NCE and readback verification | [Python L134–263](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L134) |
| Emissions accounting, two-way coupling and convergence | [Python L264–704](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L264) |
| Decomposition, AMF and sham-noise evaluation | [Python L705–830](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L705) |
| Fleet and compliance manifests and evaluation | [Python L831–1139](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L831) |
| MATSim readback, 36-hour metrics and service ledger | [Java L97–390](scripts/stage11_v8_route_d/java/CoupledV8CordonScenario.java#L97) |

**Verification — 21 passed, 0 failed, 3 SWIG deprecation warnings, 9.01 seconds.** [Test suite](scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py#L34)

Python 3.10 grammar, Java 21 compilation against the actual Berlin 6.4 JAR, live MATSim event readback, and a small live SUMO fixture all passed.

Full Berlin experiments were not launched. The 10% network and HBEFA map are absent locally. AMF evaluation requires exposure-matched isolated emissions inputs.

