# Literature Notes

Status: first-pass evidence notes from local PDFs. These notes are designed to support the Introduction, Figure 1 mechanism sketch and Phase 1 metric choices. They should be treated as working notes, not final citation language.

## Extraction Caveat

Five PDFs had usable text layers and were summarized directly. `V18.pdf` required encoding repair and should be treated as an internal draft. The Chinese review PDF (`交通仿真模型融合微观车辆排放模型研究综述.pdf - Unknown - Unknown.pdf`) did not expose a readable text layer through `pdftotext` or PyMuPDF, so it is listed as pending OCR/manual review and is not used for substantive claims.

## Cross-Paper Synthesis

The current literature already gives the project a clean gap:

1. Adaptive signal and eco-driving studies show large apparent emission benefits when the problem is framed at the signal, intersection or fixed-demand city-simulation scale.
2. MATSim-style multimodal work shows that route, departure-time and mode adaptation can strongly reshape network outcomes, sometimes improving resilience and sometimes worsening congestion.
3. High-resolution emission estimation work shows that signals, speed variation and fleet composition materially change emission estimates, so a coarse macro emission proxy is not enough.
4. The internal V18 mechanism draft gives the missing physical hypothesis: smoothing can reduce vehicle-level emissions while expanding headways and reducing bottleneck discharge capacity.

That gives the paper's central gap:

Micro-level low-carbon control benefits are not guaranteed to add up at city scale because vehicle-level emission gains, bottleneck-level capacity penalties and city-level behavioral feedback are coupled.

## Evidence Chain Mapping

| Evidence chain | Strongest current support | What remains missing |
|---|---|---|
| 1. Coupling framework changes conclusions | Wu et al. show city-scale signal gains under fixed/synthetic demand; Li et al. show MATSim behavioral adaptation changes outcomes; Hu et al. shows policy/demand changes matter for emissions. | Direct A/B/C/D comparison of MATSim-only, MATSim-to-SUMO, outer-loop and online boundary coupling. |
| 2. Effectiveness domain and phase boundary | Jayawardana et al. covers adoption, demand and intersection diversity; V18 proposes low/critical/high saturation zones. | Controlled demand x smoothing x penetration phase diagram. |
| 3. Behavioral feedback decomposition | Li et al. provides route/mode/departure adaptation logic; Hu et al. observes policy-induced volume and speed changes. | MATSim ablation of route choice, departure-time choice and mode choice for low-carbon driving. |
| 4. Forensic traffic-flow physics | Jayawardana et al. tracks queue, waiting, throughput and safety; V18 proposes MFD, spillback and patient-zero diagnostics. | SUMO/MATSim evidence linking backfire cases to headway expansion, capacity loss, spillback and MFD breakdown. |
| 5. Constructive fix | V18 proposes discharge protection; Jayawardana et al. provides ordinary eco-driving benchmark logic and constraints against throughput harm. | Implementable discharge-protected eco-driving and comparison against ordinary/aggressive smoothing. |

## Paper Cards

### Wu et al. 2025

Use for: showing that adaptive signals are a prominent recent Nature Communications example of city-scale traffic decarbonization claims.

Key contribution: evaluates big-data-driven adaptive signals across China's 100 congested cities. Reports 11% peak-hour trip-time reduction, 8% off-peak reduction and 31.73 Mt annual CO2 reduction.

Method value: combines OSM networks, Gaode traffic data, synthetic OD/trips, CBEngine simulation and MOVES/VSP-style emission estimation.

Limit for our paper: induced demand and traveler behavioral adaptation are not closed-loop modeled. This makes it a useful foil for our "fixed-demand Improve strategy may overstate citywide benefit" argument.

### Jayawardana et al. 2025

Use for: state-of-the-art dynamic eco-driving benchmark.

Key contribution: simulates about one million scenarios at 6,011 signalized intersections across Atlanta, Los Angeles and San Francisco. Reports 11-22% city-wide intersection CO2 reductions without harming throughput or safety, and strong early benefits at 10% adoption.

Method value: SUMO microscopic simulation, calibrated IDM, deep RL eco-driving control, MOVES-derived neural surrogate emission models, queue/throughput/waiting constraints and SSAM safety checks.

Limit for our paper: the study is very strong on micro/intersection scale but does not model long-run route, departure-time, mode or induced-demand feedback. It protects against local spillback by constraints but is not a MATSim behavioral closure.

### Li et al. 2025

Use for: showing why MATSim behavior feedback matters.

Key contribution: uses MATSim for multimodal flood resilience in Nanjing, Hamburg and Los Angeles. Route switching and mode shift can both improve and harm functional resilience; in some cases PT-to-car shifts worsen congestion.

Method value: agent scoring/replanning, route choice, mode choice, departure-time adjustment, multimodal networks and controlled behavioral interventions.

Limit for our paper: no lane-level traffic physics, signals, acceleration trajectories or emission model. It gives the city behavior layer, not the vehicle/bottleneck layer.

### Hu et al. 2026

Use for: emission-estimation credibility and policy-observation context.

Key contribution: builds high-resolution Manhattan emissions from cameras and mobile phone OD data. Shows that omitting traffic signals, speed variation or fleet heterogeneity can produce -49% to +25% uncertainty; early Manhattan congestion pricing produced about 16-22% emission reductions after 8 weeks.

Method value: MOVES4/MOVES-Matrix, VSP/STP OpModes, camera-based signal inference, speed reconstruction and OD extrapolation.

Limit for our paper: observational/policy-evaluation framework rather than a prospective closed-loop behavior-control simulator. It estimates emissions well but does not answer how a new micro-control policy changes learned route/mode/departure behavior.

### V18 Internal Draft

Use for: core mechanism seed.

Key contribution: formulates capacity-smoothness trade-off and suggests discharge-protected control. The draft's reported patterns already match the planned three zones: low saturation near-zero benefit, critical seed-sensitive zone and oversaturated bifurcation/backfire zone.

Method value: introduces the theoretical objects we can formalize: `tau(S)`, bottleneck capacity loss, queue penalty, MFD hysteresis, spillback and patient-zero tracking.

Limit for our paper: not publication-ready evidence. It needs cleaner theoretical derivation, robust SUMO/MATSim diagnostics, and removal or explanation of simulation artifacts such as teleports.

### Chinese Review PDF

Use for: likely Methods background after OCR.

Current status: cannot be used yet. The file title suggests it reviews traffic simulation coupled with microscopic vehicle emission models, which may help justify VSP/MOVES or alternative micro-emission models. It needs OCR/manual review before inclusion.

## Implications For The Next Project Step

1. Figure 1 should explicitly separate vehicle layer, bottleneck layer and city behavior layer.
2. The vehicle layer should cite or align with Jayawardana et al., Hu et al. and Wu et al.: speed, acceleration, idling, VSP/OpMode and fuel/CO2.
3. The bottleneck layer should use V18 and Jayawardana et al.: headway, saturation flow, queue ratio, waiting time, throughput and spillback protection.
4. The city behavior layer should use Li et al. and Hu et al.: route switching, departure-time shift, mode shift, policy-induced volume changes and induced demand.
5. Phase 1 SUMO should not only output emissions. It must save acceleration, idle time, throughput, queue length, occupancy/spillback and headway proxies so that later MATSim coupling has physically interpretable feedback.
