# V5 Preservation-Inequality Decomposition

This package turns the V5 real-road panel into the paper's core
theory-to-results bridge:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

It uses already completed SUMO, MATSim, outside-intensity, policy-cost and
lane/FCD outputs. No new simulation was run.

## Main Result

The V5 fixed-route SUMO signal is beneficial:

- weighted route-slice CO2 benefit: `0.686596%`;
- weighted micro-region CO2 benefit: `1.324006%`.

But the full MATSim B3 city response is reversed:

- B3 city tailpipe-proxy delta: `+0.158806%`.

The additive city waterfall is:

- `B_micro_fixed_route`: `-0.686596%`, running city delta `-0.686596%`
- `R_route_city_absorption`: `+0.542626%`, running city delta `-0.143970%`
- `R_departure_increment`: `+0.130524%`, running city delta `-0.013446%`
- `R_mode_full_behavior_increment`: `+0.172252%`, running city delta `+0.158806%`
- `B3_final_city_proxy`: `+0.158806%`, running city delta `+0.158806%`

This means the micro benefit is present, but the city transforms it through
behavior and exposure into a positive city emissions proxy.

## Physical Mechanism

The V5 lane/FCD forensics show that the trajectory-intensity signal and
queue-risk signal coexist:

- lane queue-front candidates: `4/9`;
- maximum lane-level queue proxy increase: `226.99 s`;
- weighted cluster high-VSP change: `-8.459` percentage points;
- weighted cluster idle/low-speed change: `+0.081` percentage points.

This is the physical reason the paper should not claim that smoother
trajectories scale linearly to city emissions. `B_micro` and `R_queue` can move
in opposite directions at the same time.

## Outside-Intensity Boundary

The outside-route condition is not satisfied in V5:

- required outside-route CO2/km benefit: `+0.163555%`;
- observed weighted outside-route benefit: `-3.331814%`.

The observed value is negative, so the outside-region term behaves as a penalty
rather than as a deployment benefit in the current V5 panel.

## Policy-Cost Boundary

The policy-cost seed panel should be written as a stochastic stability
boundary:

- first all-tested-seed preserved offset: `-0.0600`;
- preserved seed fraction at that offset: `3/3`;
- mean city delta at that offset: `-0.052389%`.

This is `G_policy`: the deployment support needed to bound exposure rebound. It
is not a claim that eco-driving automatically succeeds.

## Term Register

- `B_micro`: route benefit 0.686596 pct; micro benefit 1.324006 pct (benefit_present_but_not_sufficient)
- `R_route + R_exposure`: fixed-route -0.686596 pct -> B3 0.158806 pct (dominates_and_flips_sign)
- `R_queue`: 4/9 queue-front candidates; max lane queue delta 226.99 s; high-VSP -8.459 pp (physical_rebound_risk_detected)
- `B_outside`: observed -3.331814 pct vs required 0.163555 pct (observed_outside_benefit_below_required)
- `G_policy`: first all-tested-seed preserved offset -0.0600; transition band remains seed-sensitive below this level (seed_sensitive_boundary_detected)

## Manuscript Use

Use this package as the bridge between the theory figure and the empirical
V5/Fig. 5/Fig. 6 results. It supports the statement:

> The V5 panel contains a real fixed-route microscopic emissions benefit, but
> city behavior turns it into a reversed B3 outcome unless outside intensity and
> deployment support are strong enough to overcome queue, route and exposure
> rebound.

## Outputs

- `v5_weighted_micro_terms.csv`
- `v5_city_feedback_waterfall.csv`
- `v5_policy_seed_boundary_summary.csv`
- `v5_physical_rebound_terms.csv`
- `v5_preservation_term_register.csv`
- `fig5_preservation_inequality_decomposition.png`
- `fig5_preservation_inequality_decomposition.svg`
