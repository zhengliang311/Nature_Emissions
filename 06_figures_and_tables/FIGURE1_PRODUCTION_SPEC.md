# Figure 1 Production Specification

Generated from the 311linux lightweight manuscript audit.

## Figure Job

Figure 1 should make the paper's central claim visible before the empirical
figures appear:

```text
microscopic low-carbon driving benefits cannot be linearly extrapolated to
city-scale emissions benefits.
```

The figure should show the difference between the conventional one-way
assumption and the paper's closed-loop preservation-boundary theory.

## Recommended Layout

Use four panels arranged left-to-right or as a 2 x 2 grid.

### Panel A: Linear-Extrapolation Fallacy

Visual message:

```text
SUMO-only local smoothing
  -> lower local CO2
  -> assumed citywide reduction
```

Design:

- one clean but crossed or questioned arrow;
- label the hidden assumption: "additive scaling";
- use small icons or labels for "trajectory", "bottleneck", and "city".

Caption point:

This is the assumption the paper tests and rejects.

### Panel B: Three-Layer Closed Loop

Layers:

1. Vehicle layer:
   - speed smoothing;
   - lower acceleration variance;
   - lower high-VSP/idling where successful;
   - measured by SUMO trajectory and CO2 outputs.
2. Bottleneck layer:
   - headway/discharge;
   - capacity-smoothness trade-off;
   - queue, waiting, spillback risk;
   - measured by SUMO edgeData, lane/FCD and outflow proxies.
3. City behavior layer:
   - route choice;
   - departure-time choice;
   - mode choice / induced car exposure;
   - measured by MATSim trips, car-km, mode share and travel-time changes.

Core visual:

```text
low-carbon control S
  -> B_micro benefit
  -> bottleneck cost signal
  -> MATSim behavior response
  -> city emissions sign
```

### Panel C: Preservation Inequality

Place the central inequality as a visual balance:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

Left side:

- micro intensity benefit;
- outside-route intensity benefit;
- policy/demand-management support.

Right side:

- queue/discharge penalty;
- route redistribution;
- exposure and mode-choice rebound.

Use this panel to define the terms used in Fig.5 and Fig.6.

### Panel D: Evidence Chain Roadmap

Show the five evidence chains and their figure anchors:

| Evidence chain | Manuscript question | Figure anchor |
|---|---|---|
| Coupling changes conclusions | Does city feedback change the sign? | Fig. 2 / Fig. 5A |
| Effective domain and phase boundary | Where does preservation become unstable? | Fig. 6 |
| Behavior feedback source | Which behavioral channel flips the sign? | Fig. 5A |
| Traffic-flow physical mechanism | What physical bottleneck signal explains rebound? | Fig. 5B-C |
| Deployment boundary | What support is needed to preserve the benefit? | Fig. 6 |

## Style Requirements

- Keep the figure mechanistic, not decorative.
- Use one consistent color for benefits and one for rebound/penalty terms.
- Label MATSim and SUMO roles explicitly:
  - SUMO: local physics and direct micro emissions;
  - MATSim: city behavior and exposure.
- Avoid claiming all city bottlenecks are already simulated.
- Avoid "full-city MFD" language in Figure 1; reserve MFD-style evidence for
  Fig.5 with proxy caveats.

## Draft Caption

**Figure 1 | Cross-scale benefit preservation in low-carbon driving.**
Conventional microscopic evaluation assumes that smoother low-carbon driving
scales from local trajectory benefits to citywide emissions reductions. We
instead test a closed-loop preservation problem. SUMO measures vehicle- and
bottleneck-level effects, including CO2, acceleration, waiting, discharge and
queue-front signatures. MATSim propagates the resulting cost and capacity
signals through citywide route, departure-time and mode-choice feedback. A
city-scale benefit is preserved only when micro-region and outside-route
intensity gains, together with deployment support, exceed queue, route and
exposure rebound.

