# Cross-scale emissions accounting and traffic-flow mechanisms

## Study question

The study examines how changes in vehicle operation propagate through bottleneck traffic flow and urban travel adaptation. The principal outcome is the difference in operational tailpipe CO2 over a common urban area and evaluation period. Emission intensity, vehicle activity, discharge and queues describe the mechanisms underlying this difference.

## Regional replacement accounting

Let Omega denote the urban road network and evaluation period, and M the union of the space-time cells represented microscopically. For scenario z,

```text
E(z) = E_micro(M; z, D_z) + E_outside(Omega \ M; z, D_z).
```

D_z contains the vehicles, routes, arrival times and vehicle classes produced under scenario z. Each element of road activity is assigned to one emissions calculation. Simulation buffers provide boundary conditions but contribute emissions only through their assigned accounting region. Vehicle travel through multiple disjoint regions is included at each distinct location and time.

Baseline and treatment use their respective adapted demand when estimating total effects. Fixed-demand comparisons instead use common departure times, routes, modes and vehicle identities. Reporting both contrasts distinguishes changes in vehicle operation and local traffic interactions from changes associated with travel adaptation.

The spatial boundary is territorial: travel inside Omega is included, including external trips while inside the study area. Emissions outside Omega can be reported separately to test displacement across the boundary. The evaluation period and treatment of residual queues are identical between scenarios.

The vehicle and mode boundary is also specified. A car-emissions inventory supports a claim about car emissions. A transport-system policy comparison additionally accounts for changes in bus operation and travel by other affected modes, with compatible operational energy and emissions boundaries. Mode substitution is not assumed to have zero emissions outside the car model.

Person trips, road-vehicle movements and public-transport services are distinct accounting units. Shared-ride passenger activity is associated with a modeled driving vehicle or an explicitly estimated occupancy relation. Expansion factors follow the sampling of each vehicle or service category, rather than applying the person-sample factor to every mode. Planned mode proportions describe travel choices; completed vehicle activity determines the inventory.

Vehicle and service identity determine the accounting category. In the simulated reference, some bus and rail services emit events with the network-mode label car. This label alone does not identify a road passenger car. Public-transport vehicle definitions separate these services from road-car activity; their operational emissions remain in the corresponding service category when a transport-system inventory is evaluated.

## Fixed-demand benefit and adaptation effect

Let F denote fixed travel plans and A denote adaptive travel plans. Strategy s=0 represents human driving and g=0 represents the absence of an additional policy. All E terms below are obtained with the same accounting method and expressed in kg CO2 per evaluation period.

```text
B_s = E_F(0,0) - E_F(s,0)
R_s = [E_A(s,0)-E_F(s,0)] - [E_A(0,0)-E_F(0,0)]
Delta_s = E_A(s,0)-E_A(0,0) = -B_s + R_s.
```

B_s includes the net effect of trajectory changes and the local traffic interactions that occur under fixed travel plans. It already includes idling, queueing and acceleration emissions represented in the simulations. R_s is a difference-in-differences measuring the change in the treatment effect when adaptation is enabled. The baseline adaptation term removes drift associated with permitting replanning in the absence of eco-driving.

Each paired contrast holds the preference parameters, initial population and admissible choices common between human driving and control. Denote the preference specification by theta. Comparing E(s,theta) with E(0,theta_ref) gives the sum of the control effect at theta and E(0,theta)-E(0,theta_ref), rather than a control effect alone. Matching initial aggregate mode shares does not establish that theta equals theta_ref.

R_s can be negative: adaptation may reinforce rather than offset a fixed-demand benefit. Where B_s is positive and sufficiently separated from zero,

```text
AMF_s = Delta_s / (-B_s) = 1 - R_s/B_s.
```

AMF>1 indicates amplification, 0<AMF<1 attenuation with preservation, and AMF<0 reversal. Absolute effects and uncertainty accompany the ratio. A near-zero or sign-uncertain fixed-demand effect makes the ratio uninformative. Microscopic percentage changes with a different denominator are reported separately.

For trip-wide or hybrid deployment, B_s includes the validated fixed-demand outside-region driving effect over the same deployment extent and equipment share. Crediting an outside-region reduction only in the adaptive numerator while using a microscopic-only denominator does not estimate amplification of the complete deployment's fixed-demand benefit.

## Policy effects and interactions

For policy g,

```text
G_s(g) = E_A(s,0)-E_A(s,g)
Delta_package = E_A(s,g)-E_A(0,0) = -B_s + R_s - G_s(g)
Delta_eco_given_policy = E_A(s,g)-E_A(0,g)
I_sg = E_A(s,g)-E_A(0,g)-E_A(s,0)+E_A(0,0).
```

The four scenarios distinguish the overall package effect, the policy-only effect and the incremental effect of eco-driving under the policy. A negative I_sg denotes a combined reduction exceeding the sum of the two separate reductions on this additive scale. Policy benefits are estimated as emissions differences, not by adding utility offsets or monetary costs to emissions.

## Activity and emission intensity

Within matched vehicle-class, road and time strata, let X denote vehicle-kilometres and e emission intensity. The identity E=Xe gives

```text
E_1-E_0 = e_0*(X_1-X_0) + X_0*(e_1-e_0)
          + (X_1-X_0)*(e_1-e_0).
```

The interaction is retained explicitly or split symmetrically. Newly occupied strata are reported as additional activity where a baseline intensity is not identified. This accounting decomposition differs from causal attribution to route, departure-time and mode choices.

Distance-only intensity is undefined for a time cell containing stopped, emitting vehicles but no movement. A state-resolved alternative is

```text
E = X_moving*e_moving + H_low*r_low
Delta E = e_moving,0*Delta X_moving + X_moving,0*Delta e_moving
          + Delta X_moving*Delta e_moving
          + r_low,0*Delta H_low + H_low,0*Delta r_low
          + Delta H_low*Delta r_low.
```

H_low is active stopped/creeping vehicle-hours and r_low is kg CO2 per vehicle-hour in that state. Moving and low-speed emissions are mutually exclusive components of the integrated total. Parked vehicles with no active engine are not assigned queue-idling emissions. These terms are not added again to a trajectory inventory that already includes them. Emission factors represent the declared vehicle and engine operating conditions; additional engine-start effects require their own compatible estimates when included in the outcome.

Virtual source waiting is distinguished from active queuing within the study area. When requested vehicles cannot yet enter a simulation, their insertion delay contributes to requested-to-arrival travel time but has no trajectory-based emissions. Let H_pending be the sum of these delays in vehicle-hours. A source-boundary sensitivity, with a common emitting-time fraction f and stationary emission rate r_idle, is

```text
Delta E_augmented(f) = Delta E_simulated + f*r_idle*Delta H_pending
f_break = -Delta E_simulated/(r_idle*Delta H_pending).
```

The second expression applies when the simulated difference is negative and additional source waiting is positive; a crossing within [0,1] depends on the specified rate. This is not a measured upstream emissions inventory. Waiting before an engine-off trip begins and an already-active upstream queue represent different physical boundaries. Active queues inside the accounting area must be modeled or included using observed engine states; queues outside a territorial area are reported as displacement. Modeled in-route waiting is not added again. Scenario-specific engine operation requires separate waiting-emissions terms rather than one common f. The fraction f describes emission-boundary uncertainty, not equipment penetration or demand-management intensity.

For mixed traffic, strategy effects depend on the equipment share and its distribution. Equipped and unequipped vehicles are both included. The observed fleet-average change already incorporates the equipment mix and should not be multiplied by penetration again. Transfers of outside-region intensity use matched traffic states and vehicle classes; measured intensity changes may be positive or negative.

## Information lost in emissions aggregation

For the fixed-route development comparison, define E_mean from one constant trip-mean speed, E_two from separate stopped/creeping and moving states, and E_hist from the full recorded speed distribution with acceleration set to zero in each emissions query. All use the same vehicle model, trip duration and units. The ordered identity is

```text
E_trajectory - E_mean = (E_trajectory - E_hist)
                         + (E_hist - E_two)
                         + (E_two - E_mean).
```

The first term describes the acceleration-associated model increment conditional on recorded speeds; it includes both acceleration demand and deceleration-related changes in emissions. The second describes within-state speed-distribution information and the difference between sampled-speed integration and recorded trip distance. The third describes separating low-speed and moving operation in the specified approximation. Their signed differences between strategies sum to the error in a strategy contrast. These are ordered model-information substitutions, not feasible zero-acceleration driving cycles or causal traffic interventions.

## Bottleneck service and capacity margin

For continuously queued discharge with downstream receiving space, saturation flow per lane can be approximated by

```text
s_sat = 3600 / h                      [veh/h/lane]
C = n_lane*s_sat*g_eff/T_cycle        [veh/h].
```

h is the mean stable discharge headway in seconds. Start-up loss is measured separately and incorporated consistently into effective green g_eff. Observed outflow under low demand identifies delivered service, not necessarily maximum capacity. Downstream blocking is distinguished from changes in saturated headway.

Queued demand can continue discharging after vehicles cease to be stopped. Stable-service identification therefore tracks the queue present at green onset, subsequent arrivals, lane changes and downstream reception, rather than requiring a stopped vehicle at every instant. A short observation lane can miss an upstream queue and requires an extended observation boundary. Population-scaled mesoscopic service intervals are not microscopic saturation headways; the comparison uses consistent traffic scaling and shared spatial boundaries.

Startup exclusion counts discharged vehicles from the initially stopped cohort, not every moving vehicle passing after green onset. Downstream reception distinguishes a stopped queue tail reaching the entry from normal moving-platoon occupancy. A moving vehicle near the receiving-lane entrance does not by itself establish spillback. The stated stopped-tail observation remains a proxy rather than a complete assessment of every source of restricted reception.

The observation range for stable headway is determined from human-driving development data and held common across treatments. A treatment that prolongs startup or does not attain stable discharge in that range is reported with its complete passage sequence rather than assigned a separately optimized exclusion. Repeated headways within a green episode are not independent replicates; episode-specific estimates and seed-level contrasts retain the dependence of vehicles discharged from a common queue. Controlled red and green durations provide measurement conditions, while actual demand, signal operation and downstream reception determine applicability to urban service.

For an initial stopped cohort, define a startup excess relative to a common late-discharge window as L_k=(t_k-t_G)-k*h_late, where t_k is its kth front passage and t_G is the beginning of the first green movement interval. In the controlled comparison k=12, and h_late averages the initial-cohort intervals for passages 13-28. The complete initial prefix must precede moving arrivals, and green and receiving conditions must hold. L_k is a signed finite-cohort measure; equivalence to a classical calibrated startup lost time requires further validation.

Because L_k uses a scenario-specific late headway within the common passage window, Delta L_k=Delta(t_k-t_G)-k*Delta h_late. A reduction in this relative measure need not mean earlier passage of the kth vehicle. The actual prefix elapsed time and reference-headway change are therefore reported together on the same eligible episodes.

With sustained queued demand and open reception, delivered service over a green interval is approximately (G-L)/h. Its change depends on startup as well as subsequent headways. A shorter late headway alone therefore does not imply more vehicles served during green. Actual front counts, complete passage sequences, startup and receiving conditions accompany any capacity estimate; short or empty queues remain in the full episode record.

The expression above assumes equivalent lanes. With different lane headways and variable cycle lengths, service over complete cycles in an observation period T_obs is approximated by

```text
C = 3600 * sum_l [sum_j g_eff(l,j)/(T_obs*h_l)]   [veh/h].
```

Green durations and T_obs are in seconds. The effective green share is formed from total green time divided by total observation time, rather than an unweighted average of cycle ratios. Simultaneous passages across lanes do not form a single headway sequence. Permissive movements, start-up discharge and receiving blockage require their respective service conditions to be recorded.

For an unchanged lane configuration, let phi=g_eff/T_cycle. The service approximation implies

```text
C_s/C_0 = (h_0/h_s)*(phi_s/phi_0).
```

With actuated signals, phi can respond to the arrival and occupancy patterns generated by driving control. A change in service therefore need not originate solely from headway. Mechanism experiments will compare responsive signal operation with a common recorded signal sequence, distinguishing the driving response from its mediation through signal timing. Actual signal states, start-up loss and downstream receiving conditions are measured together with front-to-front passage intervals. Detector clearance gaps measure a different quantity from discharge headway.

Let C_0 and C_s denote baseline and treatment capacity and D the arrival demand. Define

```text
rho_0 = D/C_0
ell = (C_0-C_s)/C_0.
```

For a constant-demand point queue with no downstream blockage, positive queue growth is

```text
a_s = max(D-C_s,0) = C_0*max(rho_0-1+ell,0).
```

Thus, for an initially undersaturated system, control creates persistent queue growth when ell>1-rho_0. The ratio chi=ell/(1-rho_0) summarizes capacity loss relative to the available margin where the denominator is positive and identifiable. This relation is a restricted physical prediction to test, not a fitted universal law.

For a rectangular overloaded arrival pulse of duration T, initially empty queue, growth a>0 and post-pulse clearance rate d=C_post-D_off>0,

```text
Q_peak = a*T
T_clear = a*T/d
A_Q = integral Q(t) dt = a*T^2/2 + (a*T)^2/(2*d).
```

A_Q has units vehicle-seconds if rates use vehicles/second and T uses seconds. Compare A_Q between baseline and treatment. This model predicts greater delay sensitivity as the clearance margin d shrinks. An approximate queue-related emissions predictor can use calibrated stopped/creeping emission rates and A_Q, but this estimate is not added again to an already integrated emissions total.

Finite-storage networks require sending and receiving constraints:

```text
dQ/dt = arrivals - departures
departures = min(sending ability, service capacity, downstream receiving ability).
```

Queue spillback changes upstream receiving space and introduces interactions between bottlenecks. For paired deployments i and j, the interaction in total emissions is E_ij-E_i-E_j+E_0 under common demand and behavior assumptions. Joint and separate simulations test whether independent-cutout aggregation is adequate.

## Behavioral attribution

Let A be a subset of the three adaptive choices N={route, departure, mode}. Define v(A)=E_s(A)-E_0(A) from paired human and eco-driving runs with the same admissible choices. The Shapley contribution of j is

```text
phi_j = sum over A subset N\{j}:
        |A|!*(3-|A|-1)!/3! * [v(A union {j})-v(A)].
sum_j phi_j = v(N)-v(empty).
```

Contributions distribute interactions across choice dimensions, so they are not separate physical emissions sources. Report pairwise interaction contrasts alongside them. The interpretation is an intervention within the specified simulation model; empirical behavioral elasticities require separate calibration.

Route adaptation denotes revision of the road-link sequence conditional on a trip's mode. When it is disabled, the initial-mode path is retained, including after a return from another mode. First adoption of a new mode generates a feasible path using the native router and traffic costs available at that iteration; subsequent adoption of that mode reuses its road geometry. Expected travel times are updated along the retained geometry using current mode-specific travel times, departure times and vehicle speeds. This necessary first path generation belongs to the mode intervention. Time-dependent timetable and generic transit routing remain available, so the restriction concerns road-route adaptation rather than freezing public-transport services. Departure-time adaptation acts on intended main-activity time constraints; realized event times may change in every configuration.

## Effective domains and physical transitions

Define F(c,p,s,rho,g) as the city emissions difference, where c is baseline activity or emissions coverage and p is the equipment share. The benefit-preservation domain is the subset with F<0. F=0 describes an environmental effect boundary, irrespective of whether a traffic instability occurs.

Because capacity, intensity and adapted activity depend on both c and p, their critical values are generally implicit. Where a single differentiable branch exists and F_p is nonzero, dp*/dg=-F_g/F_p describes local substitution between equipment share and policy support. Multiple branches and non-monotonic regions are retained.

Traffic instability is assessed separately through loading/unloading experiments, controlled perturbations, recovery times and alternative initial conditions at common demand. A bifurcation claim additionally requires an explicit dynamical model and a change in equilibrium stability consistent with simulated states. Variation in the emissions sign across random seeds alone is not evidence of multiple stable traffic states.

## Macroscopic fundamental diagram

For a connected region observed over duration Delta t, let T_v be total vehicle-hours, D_v total vehicle-kilometres and L the region's lane-kilometres:

```text
N = T_v/Delta t             [veh]
P = D_v/Delta t             [veh-km/h]
K = N/L                    [veh/lane-km]
q = P/L                    [veh/h/lane].
```

Boundary throughput and trip completions are distinct observables. Compare loading and unloading production at common N and report spatial density heterogeneity. Disconnected cutouts observed at different times provide local traffic summaries, not a single urban reservoir. Trajectory time and distance are preferred for aggregation; output-specific overlap conventions are documented when aggregate lane data are used.

## Theoretical evaluation

The working hypothesis is that local emissions-intensity changes, spare traffic capacity and travel adaptation jointly determine the urban value of eco-driving. Its scientific value depends on whether these quantities predict outcomes under new conditions and inform deployment choices.

For strategies a and b, compare D_F=E_F(a)-E_F(b) with D_A=E_A(a)-E_A(b) under common fleet, spatial scope and equipment assumptions. Opposite signs supported by paired uncertainty intervals indicate a reversal in the ranking after travel adaptation. Local-region rankings are reported separately from fixed-demand city rankings; percentages with different denominators are not subtracted. A comparison of human driving with only one control strategy establishes a treatment effect, not a ranking among alternative controllers.

The central predictive test compares a physically informed explanation using capacity margin, headway changes, queue storage and activity adaptation against simpler explanations based only on smoothness, equipment share or strategy identity. Fit on development sites and evaluate entire held-out sites and bottleneck types. Report prediction error, sign discrimination away from near-zero effects and interval calibration.

A useful theoretical contribution would explain the observed heterogeneity and predict previously unobserved deployment outcomes. Accounting identities, a new ratio name or post hoc partitioning of a response plot are not sufficient evidence of that contribution.

Two prediction settings are distinguished. Transfer-only prediction uses baseline traffic, independently calibrated behavioral parameters and control-response relationships estimated at other sites. Micro-informed prediction additionally uses fixed-demand microscopic responses at the evaluation site to predict its unobserved urban adaptive response. The latter assesses cross-scale prediction rather than prediction without local treatment simulation. Observed adaptive traffic activity and urban emissions are outcomes, not inputs to either prospective prediction.

Evaluation separates entire sites or connected corridors; stochastic replications quantify simulation variation within these units. Predictions are compared with linear extrapolation and simpler empirical models using the same available information. Emissions error, interval coverage, boundary error and the frequency of unresolved near-zero effects are reported. Failure to outperform simpler models limits the proposed explanatory reduction.

Deployment value is evaluated by comparing uniform and state- or location-targeted control under a common baseline equipment budget. Baseline equipped distance, realized controlled distance and implementation costs are also reported. Targeting uses information available before the evaluation outcomes; selecting the best observed sites after simulation describes an idealized upper bound. Policy-only and joint interventions separate the additional contribution of eco-driving from the policy effect. Ranking stability, limited predictive transfer and absence of a targeting advantage remain possible outcomes.

## Limitations

Point-queue predictions assume specified demand, service and clearance rates. Network interactions, signal changes and endogenous arrivals require the coupled model. Traffic state transitions, emissions sign changes and resilience are distinct concepts. Tailpipe CO2 excludes unmodelled lifecycle and upstream energy emissions. The inferential scope is determined by calibrated traffic, behavioral and emissions models and by the sampled urban regions.

## References

- Geroliminis, N. and Daganzo, C. F. (2008), Existence of urban-scale macroscopic fundamental diagrams: Some experimental findings. [DOI](https://doi.org/10.1016/j.trb.2008.02.002).
- Gayah, V. V. and Daganzo, C. F. (2011), Clockwise hysteresis loops in the Macroscopic Fundamental Diagram: An effect of network instability. [DOI](https://doi.org/10.1016/j.trb.2010.11.006).
- SUMO documentation: [lane and edge traffic measures](https://sumo.dlr.de/docs/Simulation/Output/Lane-_or_Edge-based_Traffic_Measures.html), [emissions output](https://sumo.dlr.de/docs/Simulation/Output/EmissionOutput.html).
