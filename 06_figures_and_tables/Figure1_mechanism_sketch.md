# Figure 1 Mechanism Sketch

Status: A2 draft. This is a design brief for the first main-text figure, not a final graphic.

## Purpose

Figure 1 should make the paper's claim visible before any experiment appears:

**Micro-level low-carbon driving benefits cannot be linearly extrapolated to city scale because vehicle-level emission benefits, bottleneck-level capacity penalties and city-level behavioral feedback jointly determine final emissions.**

The figure should establish three things:

1. The conventional linear extrapolation assumption.
2. The proposed three-layer closed-loop mechanism.
3. The five evidence chains used to test the mechanism.

## Panel Layout

### Panel A. Conventional Linear Extrapolation

Message: many studies implicitly move from local micro benefit to citywide benefit.

```text
isolated SUMO / intersection test
  -> smoother speed, less idling, lower local CO2
  -> assumed citywide CO2 reduction
```

Visual idea: a single clean arrow from "micro benefit" to "citywide reduction", with a warning label: "assumes additive scaling".

### Panel B. Three-Layer Closed Loop

Message: the citywide result is produced by three interacting layers.

```mermaid
flowchart LR
    S["Smoothing intensity S"] --> V1["Vehicle layer\nless acceleration variance\nless braking / idling"]
    V1 --> V2["Vehicle-level emission benefit\nDelta E_vehicle(S) < 0"]

    S --> B1["Bottleneck layer\nslower discharge / larger headway"]
    B1 --> B2["tau(S) = tau_0 + f(S)"]
    B2 --> B3["C(S) = 1 / tau(S)"]
    B3 --> B4["capacity loss"]
    B4 --> Q["queue growth / spillback\nP_queue = g(max(0, D - C(S)))"]

    V2 --> T["local travel time / cost / reliability"]
    Q --> T
    T --> C1["City behavior layer\nroute choice"]
    T --> C2["departure-time choice"]
    T --> C3["mode choice / induced car demand"]
    C1 --> E["citywide emissions"]
    C2 --> E
    C3 --> E
    V2 --> E
    Q --> E
```

Compact equation to place beside the diagram:

```text
Delta E_total =
  Delta E_vehicle(S)
  + P_queue(D, C(S))
  + P_behavior(route, departure, mode, induced demand)
```

### Panel C. Cross-Scale Amplification Metric

Message: AMF is the bridge between local micro evaluation and closed-loop city evaluation.

```text
AMF = citywide emission change under closed-loop coupling
      / local micro emission change under isolated SUMO evaluation
```

Interpretation:

- `0 < AMF < 1`: micro benefit is weakened by city feedback.
- `AMF > 1`: micro benefit is amplified.
- `AMF < 0`: local micro reduction backfires into citywide emission increase.

Visual idea: show three small bars or arrows: weakened, amplified, reversed.

### Panel D. Five Evidence Chains

Message: each evidence chain tests one necessary part of the story.

| Evidence chain | Question | Main figure |
|---|---|---|
| C1. Coupling changes the conclusion | Does MATSim-SUMO coupling change CO2/VHT/mode-share conclusions? | Fig. 2 |
| C2. Effective domain and phase boundary | Where are the low-saturation, critical and backfire regions? | Fig. 3-4 |
| C3. Behavior feedback decomposition | Which part of MATSim feedback moves the city result? | Fig. 4 |
| C4. Traffic-flow forensic mechanism | Is backfire caused by capacity loss, spillback and MFD hysteresis? | Fig. 5 |
| C5. Discharge-protected solution | Can a capacity-aware low-carbon strategy avoid backfire? | Fig. 6 |

## Variable Dictionary

| Symbol / variable | Meaning | Measured in |
|---|---|---|
| `S` | smoothing intensity | SUMO control variant |
| `tau(S)` | saturation headway under smoothing | SUMO lane/edge discharge traces |
| `C(S)` | effective bottleneck capacity | SUMO throughput proxy |
| `D` | demand approaching bottleneck | MATSim demand or SUMO demand scale |
| `Delta E_vehicle(S)` | vehicle-level emission benefit | VSP/MOVES proxy or surrogate emissions |
| `P_queue` | nonlinear queue penalty | queue length, spillback duration, delay |
| `P_behavior` | behavior feedback penalty/benefit | route, departure-time, mode replanning |
| `Delta E_total` | final citywide emission change | coupled MATSim-SUMO result |
| `AMF` | micro-to-macro amplification factor | Fig. 2 metric |

## Falsifiable Predictions

1. Isolated SUMO evaluation should overestimate or misclassify at least one citywide low-carbon-driving benefit because it lacks city behavior feedback.
2. As demand scale, smoothing intensity or penetration increases, citywide CO2 should become non-monotonic and reveal low-saturation, critical and backfire regions.
3. Backfire cases should coincide with saturation-flow loss, queue growth, spillback cascade, MFD hysteresis or a patient-zero bottleneck.
4. Discharge-protected eco-driving should retain part of the vehicle-layer benefit while reducing the bottleneck-layer capacity penalty.

## Required Inputs From Later Experiments

- Local micro emissions under isolated SUMO.
- Closed-loop citywide emissions under outer-loop or online boundary coupling.
- Queue length, spillback duration and throughput around selected bottlenecks.
- Route/departure/mode changes from MATSim replanning.
- MFD flow-density traces and hysteresis area.
- AMF by scenario.

## Draft Caption

**Figure 1 | Cross-scale mechanism and evidence-chain design.** Local low-carbon driving control can reduce vehicle-level emissions by smoothing speed and reducing idling, but the same smoothing can reduce bottleneck discharge capacity by increasing saturation headways. Near capacity, small discharge losses can produce nonlinear queue growth and spillback; city travelers then adapt routes, departure times and modes, changing VKT, VHT and final citywide emissions. The study tests this three-layer closed loop through five evidence chains: coupling necessity, effective-domain phase boundaries, behavioral feedback decomposition, traffic-flow forensic evidence and discharge-protected mitigation.
