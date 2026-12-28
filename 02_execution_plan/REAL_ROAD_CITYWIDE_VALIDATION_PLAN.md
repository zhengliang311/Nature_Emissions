# Real-Road Citywide Validation Plan

Status: updated after the first Open Berlin citywide bottleneck census.

## 1. Nature-Level Research Target

The paper is not primarily a catalogue of eco-driving algorithms. The target question is:

> Under what physical and behavioral-feedback conditions are microscopic low-carbon driving benefits preserved, amplified, weakened, or reversed at city scale?

The central claim should remain:

> Microscopic low-carbon driving benefits cannot be linearly extrapolated to city-scale emissions. They are jointly controlled by vehicle-level smoothing benefits, bottleneck-level discharge/capacity effects, and city-level behavioral feedback. A city-scale benefit can be preserved only when bottleneck discharge is protected and induced-demand / route-side-effect boundaries are explicitly controlled.

This keeps the Nature-style story sharp: the contribution is a cross-scale mechanism and deployment boundary, not a tournament of all possible eco-driving strategies.

The V18-informed theoretical version is:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

The real-road validation plan is responsible for measuring each term rather than assuming it:

- SUMO fixed-route and micro-region gates measure `B_micro` and expose `R_queue` through outflow, time loss, waiting, queue and low-speed emissions.
- Multi-bottleneck panels measure transferability across bottleneck types, including positive signal/intersection evidence and adverse bridge/narrow-passage evidence.
- MATSim B1/B2/B3 tests measure `R_route` and `R_exposure` through route, departure-time and mode-choice behavior.
- Outside-intensity and policy-cost experiments measure `B_outside` and `G_policy`.
- MFD hysteresis and patient-zero tracing are the planned forensic layer for showing that reversals arise from traffic-flow mechanisms rather than simulation noise.

## 2. Hybrid Emissions Accounting

The final citywide emissions accounting should use replacement-style hybrid accounting:

```text
E_city =
E_SUMO(micro regions, selected time bins)
+
E_MATSim(all links/time bins outside those micro regions)
```

Operational interpretation:

- MATSim remains responsible for city behavior: route choice, departure-time choice, mode choice, full-network car-km, and generalized-cost feedback.
- SUMO replaces MATSim inside selected micro-regions and selected time bins with fine-grained trajectory/emissions evidence.
- Non-micro-region links remain in the MATSim link/time-bin emissions model.
- A micro-region must not be counted twice. If SUMO replaces a region/time bin, the corresponding MATSim emissions contribution is removed or masked for that region/time bin.

The current synthetic AMF and real-road smoke results are still proxy stages. They are useful for mechanism development, but the final emissions claim should move toward this hybrid accounting frame.

## 3. SUMO-MATSim Interface Alignment

SUMO and MATSim should not be forced to match vehicle trajectories point-by-point. They operate at different resolutions:

- SUMO is the microscopic car-following, lane-changing, queueing and trajectory/emissions model.
- MATSim is the city-scale behavioral-equilibrium and queue-based network model.

The models should be aligned through interface-level metrics:

- inflow and outflow at micro-region boundaries;
- travel time;
- time loss;
- bottleneck outflow / effective capacity;
- queue or spillback proxy;
- emissions proxy per vehicle-km or per crossed micro-region;
- time-windowed link-level cost and capacity correction.

SUMO supplies the micro-physical signal; MATSim propagates behavioral response. The paper should not claim that the two models produce identical micro-trajectories. It should claim that microscopic physical signals change city-scale outcomes once routed through behavioral feedback.

### Behavioral Input Versus Emissions Output

A key modeling distinction should be explicit in the Methods. MATSim can represent local traffic cost and capacity changes, but it does not generate the microscopic eco-driving mechanism by itself.

Current behavioral input to MATSim:

- link freespeed changes;
- link capacity or effective discharge changes;
- time-windowed `networkChangeEvents`;
- travel-time, time-loss, queue or generalized-cost corrections translated from SUMO outputs.

These signals affect route choice, departure-time choice and mode choice because they alter perceived travel time, reliability, congestion or generalized cost. In the current setup, travelers do not respond directly to micro-region CO2.

Current emissions and mechanism outputs:

- SUMO direct CO2 or VSP/high-VSP;
- acceleration, braking, idling and waiting decomposition;
- bottleneck outflow/discharge and queue metrics;
- city-scale MATSim tailpipe proxy or future replacement-style hybrid emissions total.

These outputs are used to evaluate whether a microscopic benefit is preserved, amplified, weakened or reversed after city feedback. They are not the current behavioral utility inputs. This separation keeps the causal chain clean:

```text
eco-driving strategy
    -> SUMO micro-physics and emissions signal
    -> traffic-cost/capacity feedback to MATSim
    -> route/departure/mode response
    -> city-scale emissions evaluation
```

MATSim-only experiments remain useful as controls: they can test how a hypothesized local capacity or cost perturbation propagates through city behavior. They cannot, by themselves, establish whether an eco-driving controller really reduces microscopic CO2 or preserves discharge, because MATSim lacks the second-by-second car-following, acceleration, queue-discharge and trajectory-emissions detail needed for that claim.

### Why SUMO Generates the Local Perturbation

MATSim can produce local traffic information in two important senses. First, its events and link statistics can identify where congestion occurs in the city, which is why the Open Berlin bottleneck census starts from MATSim network/events rather than from the existing Berlin-Mitte SUMO cutout. Second, MATSim can propagate an imposed local perturbation through city behavior: if a link becomes slower, less reliable or lower-capacity in a given time window, route choice, departure-time choice and mode choice can respond.

However, those two capabilities do not answer the micro-control question. The intervention is not an exogenous work zone or a policy-imposed link closure. It is an eco-driving or discharge-protected controller whose macroscopic consequence is unknown before simulating vehicle interactions. The sign and magnitude of the local perturbation must be measured because several competing mechanisms occur at the same time:

- smoother acceleration can lower high-power operation and direct emissions;
- slower discharge or larger effective headways can reduce bottleneck saturation flow;
- reduced speed variation can lower braking but increase low-speed crawling;
- queue growth can increase waiting and idling;
- protected discharge can preserve outflow while still changing upstream time loss;
- the same controller can reduce VSP exposure but fail the direct CO2 gate if waiting or low-speed operation rises.

These are trajectory-level and queue-discharge mechanisms. MATSim's aggregate link and queue representation can encode their result as a capacity or travel-time perturbation, but it cannot infer that result from the controller parameters. A MATSim-only design would therefore require the analyst to assume the key quantities in advance, such as a capacity multiplier, a travel-time correction or a CO2 benefit. That is useful for sensitivity analysis but too circular for the main claim, because the paper is precisely asking whether microscopic low-carbon benefits survive after bottleneck physics and behavioral feedback are included.

SUMO is used to break this circularity. For each selected micro-region or bottleneck, the same route slice is simulated under human driving and the eco-driving/control variant. SUMO then produces measured deltas:

- outflow / discharge;
- speed and travel time;
- time loss, waiting and queue proxy;
- speed and acceleration trajectories;
- VSP/high-VSP, idling and braking diagnostics;
- direct CO2 or emissions-model outputs when available.

Only the traffic-cost and capacity side of these deltas is fed back to MATSim. The emissions side remains an evaluation layer. This design also matches realistic behavioral assumptions: unless a carbon price, eco-information device or explicit emissions policy is modeled, travelers are expected to react to time, congestion, reliability, tolls, access constraints and generalized cost, not to the microscopic CO2 emitted on one bottleneck link.

The resulting interface is therefore:

```text
MATSim baseline events
    -> citywide bottleneck census and behavioral population

SUMO human/control comparison
    -> measured intervention-induced local traffic-cost/capacity deltas
    -> measured micro-emissions deltas

MATSim feedback run
    -> behavioral response to traffic-cost/capacity deltas

AMF / hybrid accounting
    -> compare SUMO micro-emissions benefit with city-scale outcome
```

## 4. Bottleneck Selection Strategy

The first Berlin-Mitte four-edge cluster is a single-bottleneck mechanism and engineering gate. It proves that the selected real SUMO road slice can be simulated, controlled, and summarized. It is not the final citywide bottleneck set.

After the Open Berlin citywide census, the formal manuscript single-bottleneck case should be reselected under a census-first rule. The previous four-edge cluster remains an early proof-of-runnability, but the canonical Layer 1 bottleneck should be chosen from the census and panel-QA candidates after fresh SUMO human/protected validation.

The scientifically stronger route has three layers.

### Layer 1: Single-Bottleneck Mechanism Validation

Select one high-quality bottleneck to prove that the mechanism can run on a real road network:

- good MATSim/SUMO spatial overlap;
- enough route flow through the selected cluster;
- small nearest-link matching distance;
- clear upstream/downstream route gates;
- coherent corridor shape rather than isolated edge selection.

This is the role of the current Berlin-Mitte SUMO-only smoke.

Formal Layer 1 reselection rule:

- candidate pool: `60333313`, `-24242882`, and `-159081775`;
- each anchor link must be expanded into a SUMO route-gated cluster;
- each cluster must rerun human/protected TraCI smoke;
- the canonical single-bottleneck case should be the cleanest, most interpretable candidate after comparing completion, teleports/collisions, time loss, waiting, peak outflow, VSP/high-VSP proxy, and queue proxy.

Decision marker: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/FORMAL_LAYER1_CANONICAL_BOTTLENECK_RESELECTION.md`.

Current smoke outcome:

- final panel report: `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/MULTI_BOTTLENECK_SUMO_SMOKE_REPORT.md`;
- all final panel summaries use 10 s FCD sampling for comparable VSP metrics;
- `60333313` / Molkenmarkt is the current census-first canonical Layer 1 candidate;
- `-24242882` is retained as low-volume bridge/narrow-passage panel evidence;
- `-159081775` is retained as a medium-volume capacity-smoothness trade-off panel case.

The next Layer 1 step is a focused validation package for `60333313`, followed by SUMO-to-MATSim interface metric export only if the canonical smoke remains clean.

Focused validation status:

- package: `05_experiment_runs/phase3_real_road_canonical_bottleneck_60333313_v1/`;
- report: `CANONICAL_BOTTLENECK_VALIDATION_REPORT.md`;
- interface table: `canonical_interface_correction_table.csv`;
- result: role-aware protected v1 remains clean and preserves the desired micro-physical sign pattern, but it also shows a small waiting/excess-proxy penalty.
- direct emissions gate: `CANONICAL_MICRO_EMISSIONS_GATE_REPORT.md`;
- emissions result: with SUMO `emissionClass="HBEFA3/PC_G_EU4"` and 1 s step-scaled emission output, protected v1 increases CO2 by `+2.91%` over the full route slice and `+2.33%` inside the canonical micro-region.

Therefore the canonical single-bottleneck gate is passed for micro-physical interface construction, but it is not passed as a direct micro-emissions-benefit case. The next step should either calibrate/compare real-road controller variants until one passes the direct emissions gate, or generate B1/B2/B3 MATSim feedback variants explicitly as a negative/adverse-signal propagation test. It should not be written as a positive citywide emissions AMF test yet.

Micro-emissions calibration status:

- script: `scripts/real_road_mapping/run_real_road_micro_emissions_calibration.py`;
- report: `05_experiment_runs/phase3_real_road_micro_emissions_calibration_v1/REAL_ROAD_MICRO_EMISSIONS_CALIBRATION_REPORT.md`;
- strategy ladder: human, ordinary, aggressive, protected static proxy, weaker/refined static protected variants, and refined TraCI protected variants;
- ordinary and aggressive fail the direct CO2 gate on the current real-road slice;
- current `protected_traci_v1` also fails the direct CO2 gate;
- strict-pass calibrated candidates:
  - `protected_static_weaker`: route-slice CO2 `-0.737%`, micro-region CO2 `-4.733%`, peak outflow unchanged;
  - `protected_static_weak_sigma_only`: route-slice CO2 `-0.215%`, micro-region CO2 `-0.297%`, peak outflow `+300 veh/h`;
  - `protected_static_balanced`: route-slice CO2 `-0.267%`, micro-region CO2 `-4.062%`, peak outflow `+360 veh/h`.

Interpretation: the real-road package now has direct micro-emissions benefit candidates. However, the best candidates are currently static calibrated parameter variants, not yet the state-dependent TraCI protected controller. The next positive AMF step should use one strict-pass candidate, while the controller-development track should refine TraCI so that state-dependent discharge protection can reproduce the static calibrated benefit.

Mechanism rule for the next stage:

```text
high-VSP / acceleration reduction
    -> mechanism signal only

direct CO2 reduction
    -> micro-emissions benefit

direct CO2 reduction + preserved outflow
    -> admissible micro-benefit signal for B1/B2/B3 AMF
```

The recent calibration pass shows why this rule is necessary. `ordinary`, `aggressive`, and current `protected_traci_v1` improve at least one smoothness or discharge diagnostic, but they do not reduce direct route-slice CO2. The likely counteracting channel is additional waiting, idling or low-speed exposure. The strict-pass variants are weaker/refined protected settings, not stronger smoothing settings. This supports the physical interpretation that useful eco-driving is a calibrated middle regime: reduce inefficient speed fluctuations, but do not increase headways, waiting or low-speed crawling.

High-VSP status for the strict-pass candidates:

- human baseline high-VSP share: `0.161648`;
- `protected_static_weaker`: `0.140574`, delta `-0.021074` or about `-13.0%`;
- `protected_static_weak_sigma_only`: `0.137708`, delta `-0.023940` or about `-14.8%`;
- `protected_static_balanced`: `0.132323`, delta `-0.029325` or about `-18.1%`.

All strict-pass candidates therefore show the expected high-VSP benefit signal. However, high-VSP reduction does not monotonically rank CO2 benefit: `protected_static_weaker` has the strongest route-slice CO2 reduction, while `protected_static_balanced` has the largest high-VSP reduction among the strict-pass set. For the next B1/B2/B3 AMF step, high-VSP should remain a mechanism diagnostic and direct CO2 plus discharge should remain the admissibility gate.

### Layer 2: Open Berlin Citywide Bottleneck Census

The citywide parent population of bottlenecks should come from Open Berlin, not only from Berlin-Mitte:

```text
Open Berlin full MATSim network/events
    -> citywide bottleneck census
    -> ranked bottleneck links/corridors/junctions/areas
```

The census should produce a ranked candidate table with:

- candidate bottleneck link / corridor / junction / area;
- volume, speed, delay, time loss, queue proxy and spillback risk;
- proximity to high-demand OD pairs or major activity centers;
- matchability to an available or generated SUMO micro-region;
- bottleneck type: signalized intersection, arterial corridor, merge/weaving area, bridge/narrow passage, commercial-center corridor;
- expected behavioral relevance: route-choice exposure, mode-choice exposure, peak-window exposure.

Then candidates are split into two groups:

```text
Candidates overlapping the existing Berlin-Mitte SUMO cutout
    -> can be simulated immediately with the current SUMO asset

Important candidates outside Berlin-Mitte
    -> require a new SUMO cutout, generated micro-network, or expanded SUMO coverage
```

Berlin-Mitte is therefore the current SUMO coverage area, not the citywide bottleneck universe.

Current first-pass implementation:

- script: `scripts/real_road_mapping/prepare_open_berlin_citywide_bottleneck_census.py`;
- output directory: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/`;
- Open Berlin run: `v6.4 / 1pct / 0it`;
- road-mode MATSim links parsed: 202,828;
- `left link` events streamed: 6,869,572;
- retained candidate links: 36,230 after requiring at least 20 observed traversals and 5 peak-hour traversals;
- exported products: top-500 candidate table, preliminary 10-link representative panel, method note and census report.

The first-pass score uses 1% sample-scaled flow and v/c proxies plus log-scaled flow, delay and activity-exposure terms. This is a screening index, not a final congestion truth. Its job is to create the citywide parent population for panel selection. The next refinement is to group high-ranking links into corridors, junctions, or areas; check geometry and topology; and label whether each candidate can be simulated with the existing Berlin-Mitte SUMO cutout or needs a new generated SUMO micro-region.

Current panel-QA implementation:

- script: `scripts/real_road_mapping/prepare_open_berlin_panel_qa.py`;
- report: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/OPEN_BERLIN_BOTTLENECK_PANEL_QA_REPORT.md`;
- preliminary panel: 10 link-level candidates;
- inside existing Berlin-Mitte cutout: 9/10;
- immediate SUMO candidates after route-gate tracing: 8/10;
- geometry-review candidate before SUMO use: 1/10;
- new-cutout candidate: 1/10;
- separate outside-Mitte expansion panel: generated with the SUMO-overlap component removed from the score.

This creates two different decision products. The immediate panel supports near-term engineering experiments with the existing Berlin-Mitte SUMO asset. The outside-Mitte panel protects external validity by marking high-scoring candidates that require new SUMO cutouts or expanded coverage. The paper should keep these roles separate.

### Layer 3: Representative Multi-Bottleneck Panel

The final external-validity step does not need to simulate every city bottleneck at once. It should select a representative weighted panel, for example 5-10 bottlenecks covering:

- signalized intersections;
- arterial corridors;
- merge/weaving sections;
- bridge or narrow-passage constraints;
- commercial-center congestion corridors.

Panel aggregation should weight bottlenecks by one or more defensible exposure metrics:

- flow;
- delay / time loss;
- car-km exposed;
- peak-window demand;
- share of affected OD or activity-center access.

This is stronger than a single-bottleneck smoke and more interpretable than blindly micro-simulating every road link.

## 5. Current Versus Final Bottleneck Screening

Current Berlin-Mitte screening used the available SUMO cutout first:

- identify SUMO edges inside the MATSim/SUMO overlap region;
- require enough SUMO route records crossing the candidate;
- require small nearest MATSim link matching distance;
- trace upstream/downstream route gates;
- prefer a continuous and interpretable corridor cluster.

The current citywide version has started to reverse the parent population:

- start from Open Berlin full-network MATSim events and link statistics;
- identify the citywide bottleneck census;
- intersect with existing or generatable SUMO coverage;
- choose a weighted representative panel.

The first-pass output is link-level. The Methods should state that final panel selection still requires corridor/junction grouping and manual/topological QA before any link is treated as a representative city bottleneck.

## 6. Real-Road B1/B2/B3 AMF Input Status

The `60333313` / Molkenmarkt canonical case now has a real-road AMF input package:

- script: `scripts/real_road_mapping/prepare_real_road_b1b2b3_amf_input.py`;
- report: `05_experiment_runs/phase3_real_road_b1b2b3_amf_input_v1/REAL_ROAD_B1B2B3_AMF_INPUT_PACKAGE_REPORT.md`;
- primary micro-benefit input: `protected_static_weaker`;
- robustness inputs: `protected_static_balanced` and `protected_static_weak_sigma_only`;
- outputs: strategy selection, edge and region time-bin metrics, emissions time-bin metrics, interface feedback, network-correction candidates, and B1/B2/B3 run manifest.

`protected_static_weak_sigma_only` is retained because it tests the smallest plausible intervention in the calibrated protected family: human acceleration, braking and headway are preserved, while only driver imperfection (`sigma`) is reduced. Its route-slice CO2 benefit is small, but it is scientifically useful as a minimal-change robustness case.

The next real-road coupling task is not another SUMO-only strategy screen. It is to implement an Open Berlin runtime wrapper or config path that can isolate:

- `B1`: route choice only;
- `B2`: route choice plus departure-time choice;
- `B3`: route choice plus departure-time plus mode choice.

The existing Open Berlin jar adds route, departure-time and subtour-mode-choice strategies inside Java code, so the B1/B2/B3 real-road AMF experiment requires a controlled wrapper before the prepared correction tables can be executed as behavior-attribution runs.

Wrapper status: the first wrapper is now implemented as a tracked Java subclass, `scripts/real_road_mapping/java/OpenBerlinB123Scenario.java`, with compile helper `scripts/real_road_mapping/compile_open_berlin_b123_wrapper.ps1`. It compiles against the local Open Berlin jar and provides `--behavior-variant B1|B2|B3`. This solves the behavior-isolation part of the real-road AMF gate. The remaining coupling step is to apply the prepared link/time-window correction candidates during wrapper runs and then compare B1/B2/B3 outputs.

Wrapper smoke status: the 0-iteration B1/B2/B3 smoke has passed using local Open Berlin `v6.4 / 1pct / 0it` outputs as inputs. Report: `05_experiment_runs/phase3_real_road_b123_wrapper_smoke_v1/OPEN_BERLIN_B123_WRAPPER_SMOKE_REPORT.md`. The emitted configs verify the intended passenger-agent ladder: B1 retains `ChangeExpBeta` and `ReRoute`, B2 additionally retains `TimeAllocationMutator`, and B3 additionally retains `SubtourModeChoice`. This is a runtime and behavior-ablation gate; it does not yet apply the SUMO-derived correction candidates and therefore is not a citywide AMF result.

Primary correction status: the first `protected_static_weaker` correction-application run now passes. Script: `scripts/real_road_mapping/run_open_berlin_b123_primary_correction.py`; report: `05_experiment_runs/phase3_real_road_b123_primary_correction_v1/OPEN_BERLIN_B123_PRIMARY_CORRECTION_REPORT.md`. Because Open Berlin is not yet injecting time-dependent link costs, the prepared SUMO time-bin signal is compressed into one static correction on anchor link `60333313`: freespeed `x1.020934`, capacity `x1.013568`. B1/B2/B3 all complete at 0 iterations and their output configs reference the corrected network. The identical `+0.007390%` city tailpipe-proxy response across B1/B2/B3 should be interpreted only as a QSim/static-network response, not as route/departure/mode feedback. The next real-road AMF run must use multi-iteration replanning, preferably B3 first as the full-behavior case and then B1/B2 for attribution.

B3 propagation status: paired B3 uncorrected/corrected runs have now been completed at 3 and 20 iterations. The 3-iteration pilot produces a temporary `benefit_preserved` result (`-0.093230%` city proxy), but the 20-iteration full-behavior result reverses: city proxy `+0.065324%`, car trips `+95`, car-km `+0.044029%`, mean car travel time `+2.94 s`, AMF proxy `-0.088661`. This is the first real-road Open Berlin evidence for the main cross-scale claim: a direct SUMO micro-region CO2 benefit can be reversed after city-scale behavioral feedback. It remains a provisional result because it uses a static network compression of the time-windowed SUMO signal and one stochastic realization. The next attribution step is B1/B2 paired 20-iteration runs.

B1/B2/B3 attribution status: the 20-iteration attribution ladder is now complete for `protected_static_weaker`. B1 route choice only preserves the benefit (`-0.059347%` city proxy); B2 route plus departure-time choice reverses it (`+0.074313%`); B3 full behavior remains reversed (`+0.065324%`). This differs from the earlier synthetic result where route choice alone already reversed the benefit and mode choice dominated the rebound magnitude. In the current Open Berlin static-correction run, departure-time choice is the sign-changing channel, while mode choice adds car trips but partly offsets the B2 proxy rebound through distance/time composition. This is a provisional attribution because each B level has a separate baseline equilibrium and the feedback operator is still static.

Time-windowed feedback status: the Open Berlin dynamic feedback operator now runs using MATSim `networkChangeEvents`. Script: `scripts/real_road_mapping/run_open_berlin_b3_time_windowed_feedback.py`; outputs: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/`. The operator preserves the 60 s SUMO timing instead of compressing it into one all-day correction. B3 at 0 iterations passes the runtime/config gate and yields only a tiny immediate city-proxy change (`-0.002076%`). B3 at 3 iterations becomes `benefit_reversed` (`+0.094285%`, `+43` car trips, `+0.088112%` car-km), while the previous static 3-iteration result had been `benefit_preserved`. This makes the operator choice a study object, not just implementation plumbing. Final real-road AMF should therefore be based on time-windowed/capacity-aware feedback, with static compression retained only as a reproducibility and diagnostic contrast.

Time-windowed attribution status: the 3-iteration B1/B2/B3 pilot is now complete. Report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B123_TIME_WINDOWED_ATTRIBUTION_3IT_REPORT.md`. Unlike the static 20-iteration diagnostic, dynamic B1 is already reversed (`+0.030685%`), B2 amplifies the reversal (`+0.110131%`), and B3 remains reversed but slightly lower than B2 (`+0.094285%`). The short-pilot mechanism is therefore route-triggered and departure-time-amplified, with mode choice partially offsetting the B2 proxy rebound. The next validation gate is a 20-iteration dynamic B3 run.

Time-windowed 20-iteration status: the B3 full-behavior validation gate is now complete. Report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B123_TIME_WINDOWED_ATTRIBUTION_20IT_REPORT.md`. The longer run remains `benefit_reversed`: city tailpipe proxy `+0.123807%`, AMF proxy `-0.168038`, car trips `-22`, car-km `+0.118530%`, mean car travel time `+4.725 s`, and mean moving excess time `+2.551 s`. This confirms that the dynamic B3 reversal is not merely a short-pilot artifact. It also narrows the mechanism because net car trips fall; the rebound arises from route-distance / network-cost composition and extra car-km. The next real-road validation step should check whether this B3 sign is robust to the other strict-pass micro-benefit inputs (`protected_static_balanced`, `protected_static_weak_sigma_only`) before spending long runtime on full dynamic B1/B2 attribution.

Manuscript interpretation: the real-road B3 check separates two rebound mechanisms that should not be conflated. Induced car demand is present when car trips or car share increase after the intervention. Route-distance / network-cost rebound is present when car demand does not increase but car-km, travel time, or moving excess time rise enough to erase the micro benefit. The Open Berlin time-windowed 20it result is the second type. This is why final deployment conditions should guard both demand-side induced car use and network-side route/cost side effects.

Robustness status: the same time-windowed B3 20it check has now been repeated for the two other strict-pass micro-benefit inputs. Report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_TIME_WINDOWED_B3_20IT_ROBUSTNESS_REPORT.md`. `protected_static_balanced` and `protected_static_weak_sigma_only` both remain `benefit_reversed`, so the single-bottleneck real-road sign is robust across the calibrated protected family. This does not prove final citywide external validity, but it does justify using the result as a manuscript bridge while moving to hybrid emissions accounting and multi-bottleneck panel validation.

Signal-sufficiency status: the single-bottleneck bridge has now been evaluated as a break-even problem. Report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B3_20IT_SIGNAL_SUFFICIENCY_BOUNDARY_REPORT.md`. The key identity is:

```text
Delta E_city =
Delta E_SUMO_micro_region
+
Delta E_MATSim_outside_micro_region
```

Preserved benefit requires:

```text
Delta E_SUMO_micro_region + Delta E_MATSim_outside_micro_region < 0
```

The current single bottleneck does not cross this boundary for any strict-pass strategy. This should be framed as a scientifically useful finding, not a failure: single-bottleneck evidence proves the micro-to-macro mechanism and reveals the exposure threshold, while city-level preserved benefit requires enough bottleneck coverage, penetration/effect size and side-effect control.

The real-road validation route should therefore proceed in this order:

1. upgrade replacement-style hybrid accounting from the current anchor-link v0 to a full corridor/micro-region mask;
2. build a boundary sweep over bottleneck coverage, penetration/effect size, route/cost guard and demand-management guard;
3. extend from the canonical bottleneck to the representative multi-bottleneck panel;
4. run B1/B2/B3 selectively to explain which behavior channel moves each boundary.

Replacement-accounting status: the first executable v0 has been run for the Open Berlin `60333313` anchor-link bridge. Report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_REPLACEMENT_HYBRID_ACCOUNTING_V0_REPORT.md`. The v0 computes:

```text
E_hybrid =
E_MATSim_city_proxy
-
E_MATSim(anchor link/time-window mask)
+
E_SUMO(micro-region CO2 per vehicle * MATSim mask traversals)
```

The v0 result remains `benefit_reversed` for `protected_static_weaker`, `protected_static_balanced`, and `protected_static_weak_sigma_only`. This should not be read as a final citywide emissions inventory because the mask is only one MATSim anchor link, and it captures only 3 baseline Open Berlin car traversals in the selected window. Its value is methodological: it proves the no-double-counting accounting path and shows that exposure changes matter. In the corrected B3 runs, the mapped mask receives more traversals, so the absolute SUMO replacement term can increase even when the per-vehicle micro-region CO2 is lower. This is the real-road analogue of the signal-sufficiency result: preserved city benefit requires not only cleaner vehicle trajectories but also enough covered exposure and limited route/cost redistribution.

Mechanism detail: per-vehicle CO2 reduction and bottleneck-capacity improvement are related but not identical. Per-vehicle CO2 reduction is an intensity metric. Bottleneck improvement must be established from separate traffic-flow metrics: discharge/outflow, time loss, travel time, queue proxy, speed and capacity factors. A strategy can lower high-VSP exposure or per-vehicle CO2 while still harming discharge through longer headways or more waiting. Conversely, the strict-pass protected variants are useful because they combine lower per-vehicle CO2 with discharge-preserving or discharge-positive signals. Only the traffic-cost/capacity part of this signal is passed to MATSim behavior; CO2 is retained for evaluation and hybrid accounting.

Metric role clarification: per-vehicle CO2 is not a new primary endpoint and does not replace the existing SUMO or MATSim metrics. It is a scaling device for replacement-style hybrid accounting. SUMO-only strategy evaluation should still report total route-slice CO2, total micro-region CO2, VSP/high-VSP, acceleration, idling, waiting, time loss and discharge/outflow. MATSim city evaluation should still report city proxy emissions, car trips, car-km, travel time, mode share and AMF. The per-vehicle CO2 term is only needed when a fixed SUMO route slice is inserted into a MATSim city mask whose exposure changes after B3 feedback. It prevents the 1029-vehicle SUMO slice from being treated as a raw citywide absolute quantity.

The B3 response should therefore be interpreted as a cost-mediated exposure response. MATSim travelers do not respond to the local CO2 benefit directly. They respond to a SUMO-derived change in travel cost and effective capacity. If that local cost falls, route choice can increase the number of car paths using the treated link, departure-time choice can move trips into the active window, and mode choice can change total car exposure. In accounting terms, the treated-region total is approximately `E_micro = N_mask * e_per_vehicle`. Even when `Delta e_per_vehicle < 0`, the local total can rise if `Delta N_mask > 0` is large enough.

Outside-network rebound is the residual city response outside the SUMO replacement mask. It includes extra car-km, longer routes, redistributed congestion, moving-excess time, stop-go delay, departure-time shifts into higher-pressure windows, and induced car demand when car becomes more attractive. The current Open Berlin B3 runs show that rebound does not require more car trips: in two of three strategies, car trips fall but car-km and moving-excess time rise. This is route-distance/network-cost rebound, and it can erase a local per-vehicle benefit even without mode-induced demand.

Final strict accounting route: the manuscript-grade version should eventually replace the current per-vehicle scaling approximation with an actual-demand SUMO rerun. The sequence is:

```text
MATSim B3 baseline/corrected equilibrium
-> extract vehicles, entry times and route fragments that actually enter the micro-region mask
-> regenerate SUMO route slices for those actual exposed vehicles and time windows
-> rerun SUMO human/control cases on the same micro-region
-> compute direct SUMO micro-region total CO2 for the actual MATSim-exposed demand
-> replace the corresponding MATSim micro-region/time-bin emissions
-> add MATSim non-micro-region emissions
```

This is the final quantitative accounting target, but it should not be the immediate next step. First, the replacement mask must be upgraded from one anchor MATSim link to a corridor/micro-region mask that covers the matched upstream, bottleneck-core and downstream links. Without that mask, actual-demand handoff would still be tied to a too-narrow accounting boundary.

Corridor-mask status: the T29 upgrade is complete for `60333313`. The selected corridor replacement mask contains 6 same-direction Open Berlin links over 615.67 m:

- upstream: `328426208#0`, `23851917#0`, `23851922`;
- bottleneck core: `60333313`;
- downstream: `60333311#0`, `289966097`.

The mask report is `04_simulation_assets/mapping/open_berlin_corridor_replacement_masks/60333313_CORRIDOR_REPLACEMENT_MASK_REPORT.md`. Near-miss QA preserves excluded opposite-direction or cross-direction links, which is important because the replacement should follow the SUMO route-gated direction rather than mask the whole bidirectional street corridor.

Hybrid accounting v1 using this mask is also complete. Report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_REPLACEMENT_HYBRID_ACCOUNTING_V1_REPORT.md`. Baseline mask exposure rises from the anchor-link v0 value of 3 traversals to 22 corridor traversals. Corrected exposure still rises to 32, 33 and 51 traversals for the three strict-pass strategies. The hybrid city proxy remains `benefit_reversed`: `protected_static_weaker` `+0.124546%`, `protected_static_balanced` `+0.070632%`, and `protected_static_weak_sigma_only` `+0.131166%`. This means the reversal is not simply an artifact of an overly narrow one-link accounting boundary. The next strict step is actual-demand SUMO rerun using this corridor mask.

T30a actual-demand extraction status: the first strict rerun prerequisite is now complete. `scripts/real_road_mapping/extract_open_berlin_corridor_actual_demand.py` extracts actual B3 vehicles and grouped corridor episodes from the baseline and corrected Open Berlin event streams. The extracted link-traversal counts match hybrid v1 exactly: baseline `22`, corrected `32`, `33`, and `51`. This is an important quality gate because it proves that the actual-demand handoff uses the same replacement boundary as the no-double-counting hybrid v1 accounting.

The extraction adds a finer distinction that should remain in the real-road validation plan. The full corridor mask is the accounting boundary, but not every vehicle touching that mask crosses the bottleneck core. Baseline has `6` corridor episodes, of which `3` cross the core and `3` are context-only. The corrected B3 runs have `8/11/12` episodes, with `6/5/8` core-crossing episodes. Therefore final SUMO replacement should be reported in two layers:

```text
full-corridor replacement:
  all vehicles touching the upstream/core/downstream replacement mask

core-crossing subset:
  vehicles whose actual MATSim episode crosses the bottleneck-core link
```

The full-corridor result is the no-double-counting city accounting boundary. The core-crossing subset is the cleaner mechanism attribution for discharge-protected control. If these diverge, the manuscript should state that context exposure and core intervention exposure are not the same object.

T30b route-regeneration status: a first actual-demand SUMO rerun bridge is complete. The bridge takes the T30a episodes, selects legal SUMO route-template fragments from the existing `60333313` route-slice library, writes route files with human or calibrated protected vehicle parameters, and reruns SUMO direct emissions. The run set has seven successful conditions: baseline human, corrected-demand human counterfactual, and corrected-demand strategy for `protected_static_weaker`, `protected_static_balanced`, and `protected_static_weak_sigma_only`.

The useful interpretation is an exposure-versus-intensity decomposition:

```text
corrected_strategy - baseline_human
  =
  corrected_human_counterfactual - baseline_human
  +
  corrected_strategy - corrected_human_counterfactual
```

For the stable full-corridor micro-region scope, the exposure term dominates. `protected_static_balanced` has total `+50.244%`, exposure-only `+50.478%`, strategy-intensity `-0.156%`; `protected_static_weaker` has total `+68.325%`, exposure-only `+73.932%`, strategy-intensity `-3.224%`; `protected_static_weak_sigma_only` has total `+125.758%`, exposure-only `+124.466%`, strategy-intensity `+0.576%`.

This is not yet the final inventory because the rerun uses only local route fragments and does not replay full Berlin-Mitte background traffic or upstream spillback pressure. It is nevertheless an important validation gate: actual-demand handoff, direct SUMO CO2 replacement, and full-corridor/core-crossing reporting are now executable. The next validation decision is whether to add background traffic to this single-bottleneck rerun or proceed to a multi-bottleneck weighted panel where the exposure term is distributed across a more representative set of Open Berlin bottlenecks.

## 7. Hybrid Deployment Workflow

The next real-road deployment experiments should follow the dedicated operating manual:

- `02_execution_plan/HYBRID_CITY_DEPLOYMENT_EXPERIMENT_FLOW.md`

This workflow prevents two common accounting mistakes. First, vehicles that pass through the SUMO micro-region are not assumed to be 100% eco-driving vehicles. The micro-region must be simulated as a mixed fleet whenever `penetration < 1.0`:

```text
E_SUMO_micro_mixed(p) =
sum(equipped vehicles under eco / queue-aware / hybrid control)
+
sum(non-equipped vehicles under human driving)
```

Second, the hybrid strategy's outside-region mild-eco effect is not produced automatically by MATSim. MATSim provides outside-region exposure: which cars travel where, when, how far and with what delay. The emissions benefit for eco-equipped vehicles must then be applied explicitly in the accounting layer:

```text
E_MATSim_outside_adjusted(p) =
sum(outside non-equipped exposure * EF_base)
+
sum(outside equipped exposure * EF_base * (1 - r_outside))
```

`r_outside` is the outside-region per-km emissions-intensity benefit:

```text
r_outside =
1 - (CO2/km)_eco_outside / (CO2/km)_human_outside
```

It should be constrained by three sources rather than chosen as a free modelling discount:

1. SUMO full-route or non-micro route-slice CO2/km evidence;
2. literature-reported eco-driving / connected-control benefit ranges;
3. break-even inversion under observed Open Berlin rebound.

The three constraints are used differently:

```text
SUMO evidence:
  supplies the empirical r_outside_observed for a given strategy,
  penetration, route slice and bottleneck type.

Literature range:
  supplies a plausibility guard. It prevents the accounting from using an
  outside benefit larger than what eco-driving or connected-control studies
  can reasonably support.

Break-even inversion:
  supplies r_outside_required, the minimum outside CO2/km benefit needed to
  offset the MATSim B3 city rebound under the current exposure pattern.
```

Current panel example:

```text
five-candidate panel Stage 2A city delta = +0.112405%
r_outside_required                       = +0.115810%
r_outside_observed_weighted              = +0.424788%
Stage 2B accounting delta if credited    = -0.299894%
```

This is a conditional boundary result. It should not be written as "MATSim applies a citywide eco-driving discount." The correct description is that measured or bounded CO2/km benefit is credited only to eligible outside-region exposure of eco-equipped vehicles. Detailed wording and formulas are recorded in `07_manuscript_materials/OUTSIDE_INTENSITY_BENEFIT_METHOD_NOTE.md`.

The real-road experiment sequence is therefore:

```text
Stage 1:
  SUMO-only mixed-fleet hybrid strategy gate
  -> safety, micro CO2, non-micro route-slice CO2, full route-slice CO2, discharge
  -> estimate r_micro and r_outside_observed

Stage 2A:
  MATSim micro-only injection
  -> feed only SUMO traffic-cost/capacity signal to B1/B2/B3
  -> no outside-region mild-eco credit

Stage 2B-1:
  full hybrid accounting boundary
  -> E_SUMO_micro_mixed + E_MATSim_outside_adjusted
  -> scan r_outside and penetration without changing behavior cost

Stage 2B-2:
  full hybrid behavior-coupled deployment
  -> if the strategy changes speed/capacity/travel time, feed those cost signals to MATSim
  -> recompute outside adjusted accounting after B3

Stage 3:
  route_guard / demand_guard / cost-neutrality boundary only if reversal remains

Stage 4:
  multi-bottleneck weighted panel from the Open Berlin citywide census
```

This sequence means that a positive Stage 2B accounting result is not automatically a final deployment claim. It is a boundary result showing that a given outside-intensity benefit and penetration level would be sufficient under the current exposure pattern. A behavior-coupled or multi-bottleneck result is needed before making a stronger city-deployment statement.

## 8. Marked Supplementary Experiment Pool

These experiments are marked for supplementary material or later robustness. They should not dilute the main story unless one becomes necessary for a reviewer-critical robustness check.

Low-carbon / eco-driving strategy extensions:

- signal-aware eco-driving;
- queue-aware eco-driving;
- V2I / connected eco-driving;
- ACC/CACC eco-driving;
- eco-routing;
- platooning.

Implementation note: signal-aware, queue-aware and ACC/CACC-inspired controllers have now moved from a marked extension to an executable SUMO package. The package is implemented in `scripts/real_road_mapping/literature_eco_controllers.py` and `scripts/real_road_mapping/run_real_road_literature_eco_controllers.py`, with dry-run outputs under `05_experiment_runs/phase3_real_road_literature_eco_controllers_v1/` and canonical gate v2 outputs under `05_experiment_runs/phase3_real_road_literature_eco_controllers_gate_v2/`. The gate adds two important rules for external-validity work. First, the controller must be spatially bounded to the micro-region/upstream control window; the failed v1 all-route SPaT run shows that unconstrained speed guidance can create a route-wide speed penalty rather than a bottleneck intervention. Second, collision/teleport QA is a hard gate: `acc_cacc_adaptive` currently shows apparent CO2 benefits but fails because it creates 1350 collision teleports. The only clean v2 literature-aligned candidate is `queue_aware_eco_approach`, but it is still only a partial micro benefit because route-slice CO2 rises while micro-region CO2 falls. The first queue-aware refinement pilots show the safety/benefit boundary: active upstream guidance improves micro-region CO2 but can cause collision teleports, while the gentler pilot v2 is clean and improves micro-region CO2 to `-3.134%` with outflow `+120 veh/h`, but still has route-slice CO2 `+0.802%`.

Mini-sweep update: the pilot-v2 queue-aware local calibration has now been tested over penetration and several `p = 0.25` command/guard variants. No strict-pass point was found. The best clean near-boundary point is `p = 0.25`: route-slice CO2 `+0.329%`, micro-region CO2 `-2.127%`, mean time loss `-1.523 s`, and outflow `+480 veh/h`. Lower penetration loses the micro-region emissions benefit; intermediate penetration can create collision teleports; simple weakening of speed guidance or expanding the signal close-zone guard does not make route-slice CO2 negative. Therefore literature-aligned queue-aware control should remain in the controller-development and supplementary sensitivity track for now. It should not be used for MATSim B1/B2/B3 reinjection until it passes route-slice CO2, safety and discharge gates together. V2I/connected extensions beyond SPaT, eco-routing and platooning remain supplementary or later-stage items.

Route-side-effect diagnostic update: the route-slice failure has been decomposed by edge role and 300 s time bin. Reports are available under:

- `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_penetration_p025_v1/route_side_effect_diagnostics/QUEUE_AWARE_ROUTE_SIDE_EFFECT_DIAGNOSTIC_REPORT.md`
- `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_pilot_v2/route_side_effect_diagnostics/QUEUE_AWARE_ROUTE_SIDE_EFFECT_DIAGNOSTIC_REPORT.md`

The decomposition shows that the treated micro-region is not the source of the route-positive sign. At `p = 0.25`, the micro-region reduces CO2 by `-3.117 kg`, but the non-micro route-slice remainder adds `+8.926 kg`, yielding a net route-slice increase of `+5.809 kg`. At `p = 1.00`, the micro-region reduces CO2 by `-4.593 kg`, but the non-micro remainder adds `+18.752 kg`, yielding a net route-slice increase of `+14.159 kg`. The next real-road controller-development step is therefore to diagnose and constrain top positive `other_route_slice` edges/time bins. This should happen before any MATSim B1/B2/B3 propagation of the literature-aligned queue-aware controller.

Sensitivity and external-validity extensions:

- penetration-rate sweep;
- emissions-model sensitivity: VSP proxy, HBEFA, PHEMlight, MOVES, VT-Micro;
- bottleneck-type sensitivity;
- representative multi-bottleneck weighted panel;
- full-background traffic sensitivity.

## 9. First Open Berlin Weighted Panel Gate Result

The real-road validation has now moved beyond the single `60333313` bottleneck. A first weighted panel was built from the Open Berlin census and the currently executable Berlin-Mitte SUMO cutout. The executable existing-cutout candidates are:

- `60333313`: high-volume arterial anchor;
- `-24242882`: bridge / narrow-passage supplementary case;
- `-159081775`: commercial / activity-center corridor and trade-off case.
- `4615457#0`: arterial expansion case;
- `-4399488`: local / collector corridor expansion case.

The first SUMO-only fixed-route strategy gate shows that controller transferability is limited:

| strategy | weighted route CO2 delta | weighted micro-region CO2 delta | clean candidates |
|---|---:|---:|---:|
| `trip_wide_mild_eco_weaker_p025` | `-0.408%` | `-0.867%` | `1/5` |
| `trip_wide_mild_eco_weaker_p100` | `-0.569%` | `-1.806%` | `1/5` |
| `trip_wide_mild_eco_balanced_p025` | `+0.510%` | `+0.310%` | `0/5` |
| `trip_wide_mild_eco_balanced_p100` | `+0.272%` | `-1.887%` | `2/5` |

This result changes how the external-validity route should be phrased. The panel is not just a larger sample size. It is a bottleneck-type transferability gate. A strategy that is clean on the arterial anchor can be partial or adverse on a bridge/narrow-passage or activity-center corridor. The next real-road step is therefore to expand the executable panel inside the existing Berlin-Mitte SUMO cutout by preparing `4615457#0` and `-4399488`. Only after the panel is large enough should a panel-level MATSim reinjection be attempted.

The existing-cutout expansion has now been completed. Therefore the next validation task is to translate the five-candidate panel into a preserved-benefit boundary input: coverage-weighted `r_micro`, `r_route`, `r_outside`, clean-candidate share and adverse-candidate share. Outside-Mitte new cutouts are still needed for stronger external validity, but the current five-candidate panel is enough to stop treating `60333313` as a standalone city proxy.

2026-06-10 outside-Mitte cutout update:

The first outside-Mitte candidate, `330951949#0` / Am Juliusturm, now has an executable MATSim-derived SUMO engineering cutout. This does not yet replace the need for an OSM-derived micro-network, but it proves that the Open Berlin census candidate can be moved through the immediate interface gates:

- geometry/interface: `1293` SUMO edges, `6005` lanes, target edge present;
- route exposure: `221` all-day selected-plan crossings after filtering anomalous >30h timing estimates and same-vehicle/same-depart duplicates;
- selected target-hour route slice: `22` behavior-realized route instances;
- SUMO human smoke: `22/22` arrived, `0` collisions, `0` teleports;
- baseline micro signal: mean time loss `77.430 s`, direct SUMO CO2 `27304.768 g`.

The important methodological lesson is that MATSim-derived and OSM-derived cutouts serve different roles. The MATSim-derived cutout is excellent for ID alignment, route slicing, behavior-to-micro handoff, and fast smoke testing because its edge ids are already Open Berlin link ids. It is weaker as a micro-physics asset because it does not recover OSM lane tags, signal plans, turn lanes, bus stops or detailed junction control. The route-slice generator must also read only MATSim selected plans; otherwise unselected plan alternatives can be mistaken for additional vehicles. Therefore, results from this cutout should be labeled as external-validity engineering evidence until OSM-derived parity is available.

OSM-derived parity update:

For `330951949#0`, OSM-derived parity has now been started and gives a sharper asset-quality picture:

- OSM source: direct Overpass QL download for the same 1,800 m bbox;
- OSM/SUMO net: `1297` ordinary edges, `1919` ordinary lanes, `1179` junctions, `82` traffic-light logics;
- geometry match: nearest OSM/SUMO edge `1319270528#1`, distance `0.000 m` to the MATSim target line;
- OSM selected-plan local-window route requests: `22/22` routed through the OSM target edge using `duarouter`;
- OSM local-window human smoke: `22/22` inserted and arrived, `0` collisions and `0` teleports;
- OSM local-window baseline: mean time loss `6.420 s`, direct SUMO CO2 `3623.778 g`.

This is exactly why the OSM-derived parity gate matters. The MATSim-derived skeleton proves the interface can run; the OSM-derived network is the preferred micro-physics asset, but it requires a clear route scope. Broad anchor-scope routes are useful diagnostics for larger-corridor modeling, but they can expose unrelated downstream roundabouts and should not be treated as the clean single-bottleneck baseline. For single-bottleneck mechanism validation, the current valid OSM gate is `local_target_window`: upstream gate `4453036#0`, target edge `1319270528#1`, downstream gate `1454229218#3`. Strategy experiments on this candidate should use this local-window gate first; broader anchor-scope strategy tests can be added later only after their own clean baseline criteria are satisfied.

OSM local-window strategy-gate update:

The first `330951949#0` OSM strategy gate has now been run on the clean local-window slice. This is still a fixed-route SUMO micro gate. It tests whether the OSM-derived micro-network can produce a safe, interpretable low-carbon driving signal before the candidate is added to a weighted panel or reinjected into MATSim.

| condition | route CO2 delta | micro-region CO2 delta | time-loss delta | safety / completion | interpretation |
|---|---:|---:|---:|---|---|
| `trip_wide_mild_eco_weaker_p025` | `-0.991%` | `-1.241%` | `-0.797 s` | `22/22`, `0` collisions, `0` teleports | useful low-penetration micro-benefit signal |
| `trip_wide_mild_eco_weaker_p100` | `-0.135%` | `-0.304%` | `-1.411 s` | `22/22`, `0` collisions, `0` teleports | directionally beneficial but weak |
| `trip_wide_mild_eco_balanced_p025` | `-0.831%` | `-1.283%` | `-0.834 s` | `22/22`, `0` collisions, `0` teleports | useful low-penetration micro-benefit signal |
| `trip_wide_mild_eco_balanced_p100` | `+1.462%` | `+0.967%` | `-1.563 s` | `22/22`, `0` collisions, `0` teleports | adverse full-penetration/intensity diagnostic |

The result has two implications for the real-road validation sequence. First, the OSM cutout is now usable as a micro-physics asset for this single-bottleneck local-window gate. Second, the strategy response is non-monotonic: full penetration or a stronger mild-eco profile is not automatically better. The next panel update should therefore carry the low-penetration candidates as partial external-validity evidence and keep the full-penetration balanced cell as an adverse diagnostic. In this local-window experiment, `outside-slice CO2` is only the short connector outside the target edge, not the Stage 2B citywide outside-region benefit. It should not be used as `r_outside` without a broader route-scope or full-route evidence sample.

Second outside-Mitte OSM candidate update:

The merge/ramp candidate `226972815` has now completed the same local-window gate sequence. The MATSim-derived engineering cutout produces `343` all-day matched selected-plan route crossings and `27` target-hour routes. The OSM-derived cutout was generated with a smaller `1200 m` local bbox after adding explicit Overpass request headers; geometry parity is strong, with nearest OSM edge `226972815` at `1.599 m` from the Open Berlin target line. Broad anchor routing fails (`0/27`) because nearest route anchors map to OSM edges that cannot reach the target through the local subnetwork, which is expected for a merge/ramp candidate. The valid route scope is the local window: upstream `81631740`, target `226972815`, downstream `81629710`. Human smoke is clean: `27/27` arrived, `0` collisions, `0` teleports.

The `226972815` strategy gate is an adverse external-validity signal, not a failed pipeline:

| condition | route CO2 delta | micro-region CO2 delta | time-loss delta | interpretation |
|---|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `+0.048%` | `+0.461%` | `-0.244 s` | safe but not emissions-beneficial |
| `trip_wide_mild_eco_weaker_p100` | `+0.871%` | `+0.443%` | `-0.815 s` | safe but adverse |
| `trip_wide_mild_eco_balanced_p025` | `+0.196%` | `+0.615%` | `-0.244 s` | safe but adverse |
| `trip_wide_mild_eco_balanced_p100` | `+1.384%` | `+1.141%` | `-0.833 s` | safe but adverse |

This should be retained in the panel because it is exactly the kind of bottleneck-type heterogeneity that a Nature-style external-validity design needs. The seven-candidate V3 panel still keeps `weaker` as the only route-benefit family, but the merge/ramp case reduces the weighted benefit: weaker p=0.25 route CO2 `-0.499%`, micro CO2 `-0.786%`; weaker p=1.00 route `-0.261%`, micro `-1.108%`. The next candidate should be `322543975`, adding commercial/activity-center OSM coverage before another panel-level MATSim reinjection.

Third outside-Mitte OSM candidate update:

The commercial/activity-center candidate `322543975` has now completed the local-window sequence. This candidate has stronger selected-plan exposure than the first two outside-Mitte candidates: `723` all-day matched selected-plan routes and `60` target-hour routes. The OSM target edge is `838573074#0`, with `0.000 m` nearest-edge distance to the Open Berlin target geometry. The valid local route window is upstream `4446499#1`, target `838573074#0`, and downstream `172889672#0/172889672#1`. Human smoke is clean: `60/60` arrived, `0` collisions and `0` teleports. Unlike the previous two local windows, the baseline has substantial local delay (`17.983 s` waiting, `26.301 s` time loss over a short 305 m route), so it is a stronger mechanism stress gate.

The strategy response is close to the sign boundary:

| condition | route CO2 delta | micro-region CO2 delta | time-loss delta | waiting delta | interpretation |
|---|---:|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `-0.039%` | `-0.036%` | `-0.222 s` | `+0.167 s` | near-neutral weak benefit |
| `trip_wide_mild_eco_weaker_p100` | `+0.022%` | `-0.174%` | `-0.669 s` | `+0.550 s` | partial micro benefit, route-neutral/adverse |
| `trip_wide_mild_eco_balanced_p025` | `+0.080%` | `+0.104%` | `-0.223 s` | `+0.183 s` | route-positive |
| `trip_wide_mild_eco_balanced_p100` | `+0.366%` | `+0.253%` | `-0.726 s` | `+0.500 s` | route-positive |

After adding `322543975`, the eight-candidate V4 panel gives weaker p=0.25 weighted route CO2 `-0.406%` and micro CO2 `-0.635%`; weaker p=1.00 gives route `-0.203%` and micro `-0.919%`; balanced remains route-positive. This confirms that outside-Mitte type coverage is narrowing the average benefit rather than inflating it. The next conservative step is to add the signal/intersection reserve candidate `462969550#0`, then decide whether the panel is sufficiently type-covered for a new MATSim B3 propagation.

Fourth outside-Mitte OSM candidate update:

The signal/intersection candidate `462969550#0` / Alt-Mahlsdorf has now completed the same gate sequence. The MATSim-derived engineering cutout contains `695` edges and `3199` lanes, with `184` all-day selected-plan crossings and `15` target-hour route instances. The engineering smoke is clean (`15/15` arrived, `0` collisions, `0` teleports). The OSM-derived cutout uses the recommended `1200 m` bbox and has exact geometry parity: nearest edge `462969550#0`, distance `0.000 m`.

The route-window decision is important. A very short immediate local window (`1324305434#1 -> 462969550#0 -> 462969550#1`) was runnable but had a mean route length of only about `24 m`, so it was rejected as a mechanism gate. The retained signal/intersection window is the extended approach:

```text
473757825
151465237
1324305434#0
1324305434#1
462969550#0
462969550#1
462969550#2
304980006#0
151465238#2
```

This gives a clean OSM human smoke with mean route length `611.72 m`, mean waiting `22.07 s`, and mean time loss `37.48 s`. It is therefore a better signalized-intersection stress gate than the short immediate-edge version.

The strategy response is the strongest outside-Mitte positive signal so far:

| condition | route CO2 delta | micro-region CO2 delta | time-loss delta | waiting delta | interpretation |
|---|---:|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `-0.071%` | `+0.318%` | `+0.017 s` | `+0.067 s` | partial route benefit, not micro clean |
| `trip_wide_mild_eco_weaker_p100` | `-5.176%` | `-5.085%` | `-4.887 s` | `-2.667 s` | clean fixed-route signal |
| `trip_wide_mild_eco_balanced_p025` | `-0.336%` | `-0.139%` | `-0.011 s` | `+0.067 s` | small clean signal |
| `trip_wide_mild_eco_balanced_p100` | `-4.593%` | `-4.164%` | `-4.960 s` | `-2.533 s` | clean fixed-route signal |

After adding `462969550#0`, the nine-candidate V5 panel gives:

| strategy | weighted route CO2 delta | weighted micro-region CO2 delta | clean candidates | interpretation |
|---|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `-0.374%` | `-0.542%` | `1/9` | route-benefit but heterogeneous |
| `trip_wide_mild_eco_weaker_p100` | `-0.687%` | `-1.324%` | `2/9` | strongest V5 panel candidate |
| `trip_wide_mild_eco_balanced_p025` | `+0.065%` | `-0.043%` | `1/9` | route not reduced |
| `trip_wide_mild_eco_balanced_p100` | `+0.150%` | `-0.884%` | `3/9` | route not reduced |

The manuscript-relevant interpretation is type-conditioned transferability. Signal/intersection and some arterial windows can show clear direct SUMO benefits, while merge/ramp and some commercial/activity-center windows are adverse or near-boundary. The next step is therefore not to keep tuning fixed-route gates indefinitely. The V5 panel is now sufficiently type-covered to justify a new behavior-coupled Open Berlin B3 propagation for `trip_wide_mild_eco_weaker_p100`, with `p=0.25` retained as a lower-penetration comparator. The remaining `-1079247911` bridge/narrow-passage cutout can be added later as supplementary external-validity coverage.

Post-V5 supplementary bridge/narrow-passage update:

The remaining reserve candidate `-1079247911` has now been added as a supplementary outside-Mitte local-window gate, after the V5 city-level runs. This timing matters: it should not be retroactively mixed into the completed V5 B3/policy-cost denominators. Instead it strengthens the external-validity narrative and defines a future V6 recomputation option.

The MATSim-derived engineering cutout produces `82` deduplicated matched routes and `11` selected target-window route instances. The OSM-derived cutout has good target parity: nearest SUMO edge `-1134445169#1` is `1.306 m` from the Open Berlin target geometry, with the opposite-direction edge `1079247911#0` at `1.555 m`. The retained local route window is deliberately short and type-specific:

```text
-1145125736 -> -1134445169#1 -> 9896647#5
```

This window is an interface success: `11/11` route requests are routed with duarouter, and all human/mild-eco SUMO strategy conditions exit with code `0` and no extra collisions or teleports. It is not an emissions success. Every tested trip-wide mild-eco condition increases direct SUMO CO2 relative to the human fixed-route baseline:

| condition | route CO2 delta | micro-region CO2 delta | time-loss delta | waiting delta | interpretation |
|---|---:|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `+0.348%` | `+0.182%` | `-0.586 s` | `+0.000 s` | adverse CO2 despite lower time loss |
| `trip_wide_mild_eco_weaker_p100` | `+1.642%` | `+1.482%` | `-1.524 s` | `+0.000 s` | adverse CO2, stronger at full penetration |
| `trip_wide_mild_eco_balanced_p025` | `+1.022%` | `+0.861%` | `-0.737 s` | `+0.000 s` | adverse CO2 |
| `trip_wide_mild_eco_balanced_p100` | `+3.326%` | `+3.094%` | `-1.961 s` | `+0.000 s` | strongest adverse response |

The scientific reading is not that the OSM cutout failed. It is a clean negative transferability case. The same calibrated mild-eco profiles that are useful on the signal/intersection reserve can be CO2-adverse on a bridge/narrow-passage local window. This supports the manuscript's boundary framing: fixed-route micro-emissions benefits are conditional on local geometry and operating regime. If a later V6 weighted panel is created, this candidate should enter as adverse bridge/narrow-passage evidence and all weighted route/micro denominators must be recomputed before any new MATSim B3 or AMF claim.

Nine-candidate V5 behavior-coupled update:

The V5 panel has now completed the behavior-coupled Open Berlin B3 test on CPU1. This is the first real-road panel run that combines the existing Berlin-Mitte candidates with multiple outside-Mitte OSM local-window candidates, including arterial, merge/ramp, commercial/activity-center and signal/intersection types. The selected strategy is `trip_wide_mild_eco_weaker_p100`, because it is the strongest V5 route-negative panel candidate.

Execution gates:

- V5 Stage-2 input package built from nine completed anchor links.
- B3 0it dynamic-coupling gate passed.
- Corrected B3 20it reached `it.20` and exited with code `0`.
- Matched uncorrected B3 20it baseline exited with code `0`.
- MATSim config confirms `network.inputChangeEventsFile` and `timeVariantNetwork=true`.
- Dynamic interface contains `414` time-bin network-change events and `9` reset events.
- CPU1 offline DTD/XSD issue was solved by localizing plans, facilities, transit schedule, counts, vehicle definitions and network-change-event schemas.

Result:

| scope | metric | value |
|---|---:|---:|
| SUMO weighted panel input | route-slice CO2 delta | `-0.686596%` |
| SUMO weighted panel input | micro-region CO2 delta | `-1.324006%` |
| Open Berlin B3 city proxy | tailpipe proxy delta | `+0.158806%` |
| Open Berlin B3 city proxy | AMF proxy | `-0.231294` |
| Open Berlin B3 behavior | car trips | `+178` |
| Open Berlin B3 behavior | car-km | `+0.146183%` |
| Open Berlin B3 behavior | mean car travel time | `-0.663 s` |
| Open Berlin B3 behavior | moving-excess time | `+1.471 s` |

Interpretation:

The V5 result is `benefit_reversed`. This is stronger evidence for the paper's central boundary claim than either a single-bottleneck result or the earlier five-candidate panel. The V5 fixed-route SUMO signal is more favorable than the five-candidate panel because the signal/intersection candidate contributes a strong direct CO2 benefit. Yet the B3 city proxy still increases after route, departure-time and mode-choice adaptation. The mechanism is mixed: the mean car travel time slightly decreases, but car trips and car-km increase and moving-excess time rises. Therefore the panel result should be written as a cross-scale rebound/exposure result, not as a pure congestion-delay penalty.

Next validation step:

Run V5 Stage 2B outside-intensity boundary analysis. The key question is how large the outside-route CO2/km benefit must be to offset the observed `+0.158806%` B3 rebound, and whether that required value is supported by the weighted/candidate-mean SUMO outside-route evidence. Only after that boundary is quantified should the workflow decide between adding the remaining `-1079247911` bridge/narrow-passage cutout or running panel B1/B2 attribution.

V5 Stage 2B outside-intensity boundary result:

This boundary analysis is now complete. It uses the already-completed V5 B3 20it behavior result and does not rerun MATSim. It asks whether a defensible outside-route CO2/km benefit can offset the observed city-scale rebound.

| metric | value |
|---|---:|
| Stage 2A B3 city proxy delta | `+0.158806%` |
| break-even outside-route benefit | `0.163555%` |
| observed weighted outside-route benefit | `-3.331814%` |
| candidate-mean outside-route benefit | `-0.322158%` |
| Stage 2B delta with observed weighted outside evidence | `+3.393871%` |
| Stage 2B delta with candidate-mean outside evidence | `+0.471609%` |
| direction | `benefit_reversed` |

This is a decisive boundary result. In the five-candidate panel, outside-route evidence could be interpreted as a conditional accounting path to preservation. In the nine-candidate V5 panel, the outside-route evidence is adverse. The reason is not an arithmetic artifact: several outside-Mitte local-window candidates have negative outside-route benefit, especially merge/ramp and commercial/activity-center cases. The weighted panel therefore cannot claim that full-trip mild eco automatically reduces non-micro-route CO2/km.

Manuscript implication:

The outside-intensity term must be presented as an empirical boundary variable, not a guaranteed deployment credit. A strategy can reduce CO2 on the treated route/micro-region while increasing CO2 on the non-micro route remainder. In V5, this outside-route side effect is large enough that Stage 2B accounting worsens rather than rescues the city-scale result. This strengthens the paper's central claim: preserved benefit requires a favorable combination of micro-region benefit, outside-route intensity benefit, treated exposure, bottleneck-type composition and bounded city behavioral rebound.

Next decision:

There are two scientifically defensible branches. If the priority is external validity, add the remaining `-1079247911` bridge/narrow-passage candidate and regenerate the panel evidence. If the priority is mechanism decomposition, run V5 B1/B2 attribution to separate route-choice, departure-time and mode-choice contributions to the observed B3 reversal.

V5 B1/B2/B3 behavior-channel attribution:

The mechanism-decomposition branch has now been executed on CPU1. B1 and B2 were run at 20 iterations with matched uncorrected baselines and the same V5 time-windowed correction source used by the B3 full-behavior run.

| behavior layer | active behavioral degrees of freedom | city proxy delta | AMF proxy | car trips | car-km delta | direction |
|---|---|---:|---:|---:|---:|---|
| `B1` | route choice | `-0.143970%` | `+0.209686` | `-132` | `-0.165811%` | `benefit_preserved` |
| `B2` | route choice + departure time | `-0.013446%` | `+0.019584` | `-96` | `-0.035745%` | `benefit_preserved`, near boundary |
| `B3` | route choice + departure time + mode choice | `+0.158806%` | `-0.231294` | `+178` | `+0.146183%` | `benefit_reversed` |

This attribution changes how the V5 mechanism should be written. The full V5 reversal is not simply a route-choice rebound. Route-only behavior suppresses car exposure enough to preserve the direct SUMO panel benefit. Adding departure-time choice weakens the preserved margin and moves the system close to break-even, but still does not reverse it. The sign flips only under full B3 behavior, where mode-choice exposure and citywide car-demand composition are allowed to change. In other words, V5 identifies a mode/exposure boundary: a microscopic route/micro-region CO2 benefit can survive route and departure-time adaptation, but not necessarily survive the full mode-choice layer.

This result should not be overstated as a universal mode-choice law. Each B level has its own paired baseline equilibrium and its own behavioral strategy set. The defensible claim is narrower and stronger: under the current V5 panel, the observed B3 rebound cannot be attributed to route choice alone; it emerges only when the complete behavioral adaptation layer is active. The next validation step is therefore a V5 demand/mode-guard or lower-penetration B3 sensitivity that asks whether bounding induced car exposure can move the system back from `benefit_reversed` to near break-even or `benefit_preserved`.

V5 lower-penetration B3 sensitivity:

The lower-penetration branch has now been run for `trip_wide_mild_eco_weaker_p025`. This is a clean sensitivity because it changes the equipped-fleet penetration in the SUMO-derived panel signal without first imposing any policy guard on MATSim. The p025 Stage-2 input was rebuilt from existing candidate-level strategy gates and contains `9` candidates and `2172` correction rows.

| strategy | route CO2 input | micro CO2 input | outside-route CO2 | city proxy delta | AMF proxy | car trips | car-km delta | direction |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `-0.373775%` | `-0.542078%` | `+1.746374%` | `+0.196092%` | `-0.524624` | `+35` | `+0.182111%` | `benefit_reversed` |
| `trip_wide_mild_eco_weaker_p100` | `-0.686596%` | `-1.324006%` | `+3.331814%` | `+0.158806%` | `-0.231294` | `+178` | `+0.146183%` | `benefit_reversed` |

The p025 result is important because it rejects a simple monotonic penetration story. Lower penetration reduces the induced car-trip increment, but it also weakens the microscopic benefit and produces larger car-km and moving-excess rebounds. The city result is therefore more reversed than p100. The preserved-benefit boundary must be treated as a multivariate envelope over penetration, microscopic benefit strength, outside-route intensity, route-cost redistribution and mode-demand exposure. The next experiment should directly bound the mode-demand channel through a demand/mode-guard B3 sensitivity.

V5 partial mode-choice guard sweep:

The first guard implementation scaled the `person` `SubtourModeChoice` strategy weight while keeping the B3 framework active. This was intended as a soft mode/demand guard. It does not work as a deployment fix.

| case | mode-choice scale | city proxy delta | AMF proxy | car trips | car-km delta | direction |
|---|---:|---:|---:|---:|---:|---|
| `B2` reference | `0.00` | `-0.013446%` | `+0.019584` | `-96` | `-0.035745%` | `benefit_preserved` |
| `modeguard025` | `0.25` | `+1.074541%` | `-1.565026` | `+1838` | `+1.022949%` | `benefit_reversed` |
| `modeguard050` | `0.50` | `+0.857691%` | `-1.249193` | `+1083` | `+0.794559%` | `benefit_reversed` |
| `modeguard075` | `0.75` | `+0.471270%` | `-0.686386` | `+469` | `+0.430386%` | `benefit_reversed` |
| `B3` unguarded | `1.00` | `+0.158806%` | `-0.231294` | `+178` | `+0.146183%` | `benefit_reversed` |

This shows that the mode/exposure boundary is not a smooth monotonic parameter in the SubtourModeChoice replanning weight. Removing mode choice entirely, as in B2, is near break-even, but allowing even partial mode choice can create much larger induced car exposure than unguarded B3. Therefore the next real deployment experiment must represent demand management explicitly: for example, a car-demand-neutral rule that prevents non-car baseline users from being newly attracted into car, or an accounting boundary that subtracts only the induced non-car-to-car component while preserving route and departure-time adaptation among existing car users.

V5 car-demand-neutral accounting boundary:

The explicit accounting boundary has now been computed from full `output_trips.csv.gz` files. It matches baseline and corrected trips by `person + trip_number`, identifies non-car-to-car transitions, and removes their corrected car proxy from the corrected city total. This is not yet a MATSim rerun; it is the minimum quantitative boundary needed before building a runtime demand-neutral deployment.

| boundary | induced car trips removed | induced car-km removed | induced proxy removed | city proxy delta | direction |
|---|---:|---:|---:|---:|---|
| observed B3 | `0` | `0` | `0 g` | `+0.158806%` | `benefit_reversed` |
| trip-level non-car-to-car neutral | `3592` | `17,206.235 km` | `3,341,187 g` | `-2.142282%` | `benefit_preserved` |
| person-level baseline-zero-car neutral | `2721` | `14,594.981 km` | `2,823,460 g` | `-1.785721%` | `benefit_preserved` |

The net car-trip increase of `+178` is therefore misleading if read alone. It is the balance of large bidirectional mode churn: `1007` ride-to-car, `995` walk-to-car, `862` bike-to-car and `727` pt-to-car transitions are partly offset by car-to-walk, car-to-ride, car-to-bike and car-to-pt transitions. Only `6.9-8.2%` of the induced car proxy needs to be removed to reach break-even.

This result gives the demand-management boundary a concrete interpretation. A realistic deployment package should not be described as "lower mode-choice weight." It should be described as induced-car-demand neutrality: non-car baseline exposure must not be newly converted to car exposure unless other policy instruments offset it. In the next runtime implementation, baseline car users should still be allowed to reroute, retime and leave car; the guard should target only newly induced car exposure from baseline non-car users.

V5 car-demand-neutral runtime deployment:

The accounting boundary has now been converted into a runnable MATSim B3 deployment package. The guarded input is generated from the V5 uncorrected B3 20it baseline plans and trips. Passenger persons who have zero baseline car trips are assigned a deployment guard (`carAvail=never`, `hasLicense=no`) and their car-containing alternative plans are removed; passenger persons with any baseline car trip are left unchanged, so they can still reroute, change departure time, remain in car, or leave car. This makes the guard closer to parking/access/pricing/eligibility management than to an arbitrary MATSim strategy weight.

Guarded input audit:

| metric | value |
|---|---:|
| population persons | `52,263` |
| passenger persons | `48,968` |
| baseline car users | `10,925` |
| guarded baseline-zero-car passenger persons | `40,335` |
| removed car-containing alternative plans | `3,805` |
| guarded persons without non-car plan | `0` |

The 0it runtime smoke passed, meaning Open Berlin accepted the guarded population and the time-windowed SUMO-derived network-change events. The full B3 20it runtime run also passed.

| case | city proxy delta | AMF proxy | car trips | car-km delta | direction |
|---|---:|---:|---:|---:|---|
| V5 B3 unguarded | `+0.158806%` | `-0.231294` | `+178` | `+0.146183%` | `benefit_reversed` |
| V5 B3 car-demand-neutral runtime | `-2.532640%` | `+3.688691` | `-3861` | `-2.365035%` | `benefit_preserved` |

Interpretation: the preserved result is not produced by weakening mode choice in a model-internal way. It is produced by an explicit induced-demand boundary. Scientifically, this strengthens the paper: single/multi-bottleneck eco-driving benefits can reverse under unrestricted city behavior, but they can be preserved when deployment prevents newly induced car exposure. The result should be framed as a strong-boundary proof of conditional preserved benefit. The next validation step is not to declare victory, but to relax and calibrate the guard: car-access-only guard, license unchanged, partial compliance, parking/access pricing proxy, route-cost guard composition, and possibly outside-intensity credit should be tested to identify the minimum policy-realistic preserved-benefit boundary.

First relaxation: car-availability guard with license unchanged.

The first milder calibration keeps the same baseline-zero-car target group but removes the strongest legal interpretation of the guard. Instead of setting both `carAvail=never` and `hasLicense=no`, it only sets `carAvail=never` and removes car-containing alternative plans; the original license attribute is left unchanged. This distinction matters for manuscript language. License removal would be unrealistic as an eco-driving deployment condition, whereas car availability can correspond to parking permits, workplace car-use eligibility, household car access, access-control zones, or pricing/service packages that keep baseline non-car users from being newly induced into car use.

| runtime guard | forced `carAvail=never` | forced `hasLicense=no` | removed car plans | city proxy delta | AMF proxy | car trips | car-km delta | direction |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| T62 car-demand-neutral strong guard | `40,335` | `40,335` | `3,805` | `-2.532640%` | `+3.688691` | `-3861` | `-2.365035%` | `benefit_preserved` |
| T63 carAvail-only / keep-license | `40,335` | `0` | `3,805` | `-2.532640%` | `+3.688691` | `-3861` | `-2.365035%` | `benefit_preserved` |

Interpretation: within this Open Berlin B3 configuration, the preserved sign is controlled by practical car availability and plan-choice exposure, not by license revocation. This gives a more realistic policy boundary: deployment must avoid creating new effective car access among baseline non-car users. The next relaxation should therefore test partial compliance or a cost/pricing proxy rather than focusing on license state.

Second relaxation: partial compliance with the car-availability guard.

The first partial-compliance boundary has now been run. The generator uses deterministic hash sampling to guard only a requested fraction of eligible baseline-zero-car passenger persons, while keeping the T63 semantics: `carAvail=never`, car-containing alternative plans removed, and license unchanged. This represents an early proxy for incomplete policy coverage or compliance, such as partial parking/access eligibility, employer-program participation, or partial geographic enforcement. It should not be interpreted as a finished policy design; it is a quantitative boundary instrument.

| case | requested guard fraction | actual guard fraction | guarded persons | city proxy delta | AMF proxy | car trips | car-km delta | direction |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| unguarded B3 | `0.000` | `0.000000` | `0` | `+0.158806%` | `-0.231294` | `+178` | `+0.146183%` | `benefit_reversed` |
| partial guard 1% | `0.010` | `0.010239` | `413` | `-1.085171%` | `+1.580509` | `-2057` | `-1.020209%` | `benefit_preserved` |
| partial guard 10% | `0.100` | `0.099269` | `4004` | `-1.196231%` | `+1.742264` | `-2468` | `-1.102834%` | `benefit_preserved` |
| carAvail-only full guard | `1.000` | `1.000000` | `40335` | `-2.532640%` | `+3.688691` | `-3861` | `-2.365035%` | `benefit_preserved` |

Manuscript interpretation:

The current V5 partial-compliance result initially appeared to suggest a nonlinear exposure boundary. That interpretation is now superseded by the T65 warm-start controls. The matched 0% warm-start control is already `benefit_preserved`, so the large sign change relative to the original unguarded V5 B3 result cannot be attributed to partial compliance alone.

Corrected interpretation:

| case | actual guard fraction | guarded persons | city proxy delta | incremental vs warm-start 0% | direction |
|---|---:|---:|---:|---:|---|
| original cold-start V5 B3 | `0.000000` | `0` | `+0.158806%` | n/a | `benefit_reversed` |
| raw warm-start 0% control | `0.000000` | `0` | `-0.907190%` | `0.000000 pp` | `benefit_preserved` |
| generated 0% control | `0.000000` | `0` | `-0.907190%` | `0.000000 pp` | `benefit_preserved` |
| partial guard 0.01% | `0.000149` | `6` | `-1.173745%` | `-0.266555 pp` | `benefit_preserved` |
| partial guard 0.1% | `0.001016` | `41` | `-1.336925%` | `-0.429735 pp` | `benefit_preserved` |
| partial guard 1% | `0.010239` | `413` | `-1.085171%` | `-0.177981 pp` | `benefit_preserved` |
| partial guard 10% | `0.099269` | `4004` | `-1.196231%` | `-0.289041 pp` | `benefit_preserved` |

The manuscript should therefore not claim that 1% compliance is sufficient. The safer and more interesting point is that car-demand boundary experiments are highly sensitive to the initial plans state and to the sampled guarded agents. Partial guards produce additional reductions relative to a matched warm-start control, but the current deterministic samples are non-monotonic. A stable policy threshold requires warm-start-matched controls, multiple guard seeds and preferably repeated MATSim seeds.

Third relaxation: policy-cost / generalized-cost proxy.

The next cleaner deployment boundary avoids editing population/plans files. The Open Berlin wrapper now supports a car generalized-cost offset:

```text
U_car' = U_car + car_mode_constant_offset
```

Negative offsets represent a policy package that makes car use less attractive, such as parking fees, access charges, congestion pricing, employer parking cash-out, or mobility-credit rules. This is closer to real demand management than reducing the mode-choice strategy weight, because mode choice remains active and agents respond endogenously to a changed car generalized cost.

| case | car utility offset | city proxy delta | AMF proxy | car trips | car-km delta | direction |
|---|---:|---:|---:|---:|---:|---|
| original V5 B3, no policy | `0.000` | `+0.158806%` | `-0.231294` | `+178` | `+0.146183%` | `benefit_reversed` |
| cost proxy | `-0.050` | `+0.089653%` | `-0.130576` | `-29` | `+0.074657%` | `benefit_reversed` |
| cost proxy | `-0.075` | `-0.005690%` | `+0.008287` | `-66` | `-0.017022%` | `benefit_preserved`, near break-even |
| cost proxy | `-0.100` | `-0.197232%` | `+0.287261` | `-574` | `-0.146631%` | `benefit_preserved` |
| cost proxy | `-0.500` | `-1.199329%` | `+1.746776` | `-2058` | `-1.111675%` | `benefit_preserved` |

The first break-even bracket is therefore between `-0.050` and `-0.075`, with a linear estimate near `-0.0735` utility. This should be reported as a utility-space deployment boundary, not a direct monetary policy number. Monetary translation requires the marginal utility of money and a concrete pricing or parking formulation.

Seeded policy-cost boundary:

The MVP bracket was refined with a narrow real-road seed sweep. The runner now exposes `--matsim-random-seed`, which is passed to MATSim as `global.randomSeed`, so the boundary can be reported as a stochastic deployment envelope rather than as a single deterministic threshold.

| offset | seeds preserved | mean city proxy delta | median city proxy delta | interpretation |
|---:|---:|---:|---:|---|
| `-0.0525` | `2/3` | `-0.088987%` | `-0.139654%` | majority-preserved, seed-unstable |
| `-0.05375` | `2/3` | `+0.011454%` | `-0.036853%` | majority-preserved, seed-unstable |
| `-0.0550` | `2/3` | `-0.040453%` | `-0.003265%` | majority-preserved, seed-unstable |
| `-0.0600` | `3/3` | `-0.052389%` | `-0.023637%` | all-tested-seed preserved |

Interpretation: the real-road V5 policy-cost boundary is locally non-monotonic and seed-sensitive near zero. The interval `-0.0525` to `-0.0550` should be treated as a transition band, not as a stable threshold. In the current three-seed panel, `-0.0600` is the first all-tested-seed preserved offset. The result strengthens the deployment-boundary claim: preserving microscopic low-carbon benefits at city scale requires enough generalized-cost support to suppress exposure rebound, and near the boundary the outcome is probabilistic.

## 8. 2026-06-30 Citywide Pipeline Reset

The next validation route should follow the dedicated reset file:

```text
02_execution_plan/CITYWIDE_MICRO_MACRO_EXECUTION_PIPELINE.md
```

The key correction is that the real-road target is not "simulate a few
Berlin-Mitte edges." The parent population is Open Berlin full-network
MATSim events. Berlin-Mitte is the current reusable SUMO coverage area. The
scientific route is:

```text
Open Berlin citywide bottleneck census
    -> grouped corridor/junction/area units
    -> representative weighted panel
    -> high-coverage exposure-weighted panel
    -> optional all-major-bottleneck sensitivity
```

The current V5 panel is a valid representative-panel stage and is already
strong enough to support the main cross-scale claim: fixed-route SUMO
micro-benefit can reverse under full MATSim B3 behavior. The next external-
validity improvement is not another single-bottleneck run. It is to group the
citywide census, compute coverage weights, and decide which missing high-weight
bottleneck units require new OSM/SUMO cutouts.

The current seed boundary is also sufficient for the main text. It should be
reported as a stochastic transition band rather than a deterministic threshold.
More seeds are useful only if the manuscript needs a precise policy number or
reviewer-facing uncertainty interval.

Figure-validity rule: the current temporal Fig. 5 evidence is an edgeData
production-accumulation / MFD-style proxy. A calibrated full-city MFD remains a
future hardening layer requiring region-level accumulation and production.

High-coverage panel v1 status:

```text
04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/high_coverage_panel_v1/
```

The top-500 link-level census has been grouped into `266` corridor/junction/area
bottleneck units. Exposure coverage is computed from raw peak-flow, total-delay,
activity-exposure and v/c-pressure shares. Current V5 plus supplementary
completed groups cover only `14.352%` of the grouped ranked exposure. This is a
useful correction to the manuscript logic: V5 is strong for mechanism and
representative heterogeneity, but it is not an all-city bottleneck deployment
coverage claim.

The 60/70/80% high-coverage targets require `67/95/128` grouped units, with
`67` new or mixed SUMO cutout groups inside the 80% target. Therefore the next
engineering step should be a Tier-3a high-priority batch selected from the
cutout queue, not a one-shot attempt to micro-simulate every high-coverage
group.

### Tier-3a Missing-Cutout Batch V1

The first practical Tier-3a missing-cutout batch has now been selected:

```text
04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/tier3a_missing_cutout_batch_v1/
```

| order | representative link | type | exposure weight |
|---:|---|---|---:|
| 1 | `463150094` | commercial/activity-center corridor | `1.462920%` |
| 2 | `-4906395#0` | arterial corridor | `1.459903%` |
| 3 | `192497995#0` | arterial corridor | `1.037239%` |
| 4 | `4764111` | commercial/activity-center corridor | `0.974686%` |
| 5 | `-679256467` | arterial corridor | `0.843657%` |

Combined, these five missing groups add `5.778%` of the top-500 grouped census
exposure. They are a first engineering batch, not the final high-coverage city
panel.

The first attempted OSM/SUMO generation for `463150094` exposed a data-source
gate. Direct Overpass QL for a 1200 m radius returned public endpoint failures
(`504 Gateway Timeout` on two endpoints and SSL EOF on another), and SUMO
`osmGet.py` returned `406 Not Acceptable`. Since local `netconvert` and
`duarouter` are available, this is not a SUMO capability failure. The next
asset step should use a stable Berlin/Brandenburg OSM PBF or a server-side
extract workflow, then convert local bbox cuts with `netconvert`.

The old outside-Mitte OSM results remain useful as bridge evidence. Candidates
such as `330951949#0`, `322543975`, `462969550#0`, `226972815` and
`-1079247911` are already counted as completed/supplementary groups in the
high-coverage census. They calibrate what a successful outside-Mitte OSM route
gate and SUMO strategy gate should look like, but they do not remove the need
to generate the new high-weight missing groups selected by Tier-3a.

### First Tier-3a PBF-Derived Cutout Success

The first Tier-3a target, `463150094`, has passed the OSM/PBF cutout and human
smoke gate. The workflow is now reproducible without public Overpass:

```text
Geofabrik Berlin PBF
    -> local bbox extraction
    -> SUMO netconvert
    -> geometry parity QA
    -> MATSim route-slice extraction
    -> OSM local-window route gate
    -> SUMO human smoke
```

Key asset results:

```text
Geofabrik Berlin PBF MD5: a046dbc7bc0aea02547e0afb57e904d7
extracted highway ways: 1918
written nodes: 7522
restriction relations: 3
SUMO ordinary edges: 248
SUMO lanes: 386
SUMO traffic-light logics: 10
nearest SUMO edge: 463150094
nearest distance to Open Berlin target: 2.605 m
```

MATSim-to-SUMO route-gate result:

```text
deduplicated matched MATSim routes: 769
selected target-window routes: 71
anchor-scope routed requests: 3/71
local-window routed requests: 71/71
local window: 463143005 -> 463150094 -> 463150093
```

The anchor/local contrast is methodologically important. A small OSM cutout is
not expected to preserve far-away MATSim route anchors. Therefore anchor-scope
failure should not be read as a candidate failure. The clean local window is
the correct gate for first micro-physics validation; broader route anchoring
requires a larger cutout or a different handoff.

Human-baseline SUMO smoke passes:

```text
arrived: 71/71
teleports: 0
collisions: 0
mean time loss: 5.696 s
mean waiting: 0.000 s
cluster peak outflow: 180 veh/h
tripinfo CO2_abs total: 10467.973 g
tripinfo CO2_abs per vehicle: 147.436 g/veh
```

This is not yet evidence that eco-driving reduces emissions at this bottleneck.
It establishes that the first high-weight missing Tier-3a bottleneck can be
simulated cleanly. The next validation step is the fixed-route canonical
strategy gate on the same local window.

### First Tier-3a strategy gate

The `463150094` canonical strategy gate has now been run on the same
PBF-derived local window. It passes all engineering and safety checks but does
not pass the direct CO2 benefit gate:

```text
arrivals/collisions/teleports: 71/71, 0, 0 in every condition
peak outflow: unchanged at 180 veh/h

trip_wide_mild_eco_weaker_p025:   route +0.074%, micro -0.076%
trip_wide_mild_eco_weaker_p100:   route +0.342%, micro +1.381%
trip_wide_mild_eco_balanced_p025: route +0.357%, micro +0.062%
trip_wide_mild_eco_balanced_p100: route +0.723%, micro +0.982%
```

The result is scientifically useful precisely because it is not a clean
benefit. Time loss and high-VSP share improve while CO2 does not. Therefore
`463150094` should be coded as a clean adverse/heterogeneous bottleneck rather
than as a positive added member of the weighted panel. The high-coverage panel
workflow should continue with the next Tier-3a missing group, `-4906395#0`.

### Second Tier-3a cutout and strategy gate

The next high-priority missing group, `-4906395#0`, has now passed both gates.
The PBF-derived SUMO cutout is spatially aligned with Open Berlin:

```text
nearest edge: -4906395#0
nearest distance: 3.639 m
ordinary SUMO edges: 767
lanes: 1021
traffic-light logics: 37
```

The selected local window is:

```text
-172431877#1 -> -4906395#0 -> -4474789#0
```

It routes `16/16` target-window vehicles and the human smoke completes with no
collisions or teleports. Unlike `463150094`, this candidate gives a clean p100
micro-benefit signal:

```text
trip_wide_mild_eco_weaker_p100:
  route CO2 -6.533%
  micro CO2 -6.668%
  waiting -7.188 s
  time loss -10.776 s

trip_wide_mild_eco_balanced_p100:
  route CO2 -5.798%
  micro CO2 -5.862%
  waiting -7.000 s
  time loss -10.898 s
```

Both p100 cases preserve peak outflow. The small route slice means p25 equips
only `1/16` vehicles and should not be used as a stable low-penetration
estimate. The manuscript value is the contrast: two newly generated Tier-3a
sites already show that bottleneck type and baseline traffic state govern
whether mild eco-driving becomes a direct CO2 benefit.

### Third Tier-3a cutout and strategy gate

`192497995#0` (`Alt-Biesdorf`) has also passed the full local-window gate. The
PBF-derived cutout is spatially precise:

```text
nearest edge: 192497995#0
nearest distance: 0.812 m
ordinary SUMO edges: 1401
lanes: 1809
traffic-light logics: 42
```

The selected local route window is:

```text
439101183 -> 192497995#0 -> 192497995#8
```

It routes `37/37` target-window vehicles. The human smoke is clean and uses an
extended `24000-68400 s` window because a few valid target-window vehicles
depart long before reaching the bottleneck.

The strategy gate is a non-monotonic condition-specific result:

```text
weaker_p025:   route -2.207%, micro -2.425%, outside +0.134%
weaker_p100:   route -1.831%, micro -2.061%, outside +0.637%
balanced_p025: route -2.074%, micro -2.231%, outside -0.396%
balanced_p100: route +1.170%, micro +0.922%, outside +3.820%
```

`balanced_p025` is the strict clean fixed-route candidate. `weaker_p025/p100`
are partial candidates because their direct micro and route CO2 improve but the
outside-slice diagnostic worsens. `balanced_p100` is adverse. This site should
therefore be carried forward as a conditional panel member, not collapsed into
a single positive/negative label.

### Fourth Tier-3a cutout and strategy gate

`4764111` adds a motorway/free-flow adverse case. The PBF-derived cutout is
large and executable:

```text
ordinary SUMO edges: 1991
lanes: 2969
traffic-light logics: 101
selected route-window vehicles: 70
```

The geometry match has a dual-carriageway caveat. The nearest edge is
`328440042` at `0.000 m`, but the directionally correct target `4764111` is
present and retained. The local window is:

```text
460608297 -> 4764111 -> 460614422
```

Human smoke is clean and weakly congested:

```text
arrived: 70/70
teleports/collisions: 0/0
waiting: 0.000 s
time loss: 7.068 s
peak outflow: 240 veh/h
```

The strategy gate is adverse in direct CO2 even though traffic-quality proxies
improve:

```text
weaker_p025:   route +0.235%, micro +0.242%
weaker_p100:   route +0.664%, micro +0.475%
balanced_p025: route +0.308%, micro +0.455%
balanced_p100: route +1.208%, micro +0.973%
```

This should be treated as evidence that high-speed/free-flow corridors can sit
outside the useful domain of the mild eco-driving proxy. It is a valid
heterogeneity sample, not a failed simulation.
