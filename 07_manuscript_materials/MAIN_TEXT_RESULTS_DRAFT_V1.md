# Results

## Regional emissions depend on the trajectory and evaluation boundary

We compared human driving with a mild trip-wide car-following parametrization under fixed vehicle demand and routes in a Berlin network. Two paired stochastic realizations each included 1,029 vehicles per driving condition. All 4,116 simulated vehicle trips completed without collisions or teleports. Tailpipe CO2 was calculated with the same HBEFA3 passenger-car emissions class, at one-second resolution and zero road grade. Aligning the insertion and arrival motion intervals reconciled trajectory-integrated and cumulative trip emissions to their recording precision. The microscopic region and its spatial complement formed mutually exclusive parts of each complete simulated route.

Whole-route emissions decreased by 12.085 and 13.464 kg CO2, equivalent to 0.682% and 0.763% of the respective human-driving totals. The local effects differed between realizations: emissions within the microscopic region increased by 6.517 kg in one and decreased by 5.213 kg in the other. Emissions in the remainder of the simulated routes decreased in both realizations. Consequently, the direction of the complete-route effect did not identify the direction of the local effect.

| Realization | Human whole-route CO2 (kg) | Mild whole-route CO2 (kg) | Whole-route difference (kg) | Microscopic-region difference (kg) | Route-complement difference (kg) |
|---|---:|---:|---:|---:|---:|
| 1 | 1,772.691 | 1,760.606 | -12.085 | +6.517 | -18.602 |
| 2 | 1,763.938 | 1,750.475 | -13.464 | -5.213 | -8.251 |

Replacing the trajectories with a constant trip-mean speed, while retaining the emissions class and complete travel duration, underestimated total emissions by 15.53-16.65%. The corresponding paired differences were -28.162 and -28.560 kg, overestimating the emissions reductions by 16.077 and 15.097 kg. Thus, omitted trajectory information did not cancel in the treatment contrast. An ordered information decomposition attributed positive changes of 18.442 and 17.494 kg to the combined acceleration-associated model increment. The acceleration-state increment decreased, whereas the negative deceleration-state increment became less negative. The combined increase therefore did not indicate more aggressive acceleration.

## Discharge response is not determined by late headway alone

To distinguish driving dynamics from signal and receiving conditions, we compared an acceleration limit of 1.50 m s^-2 with a limit of 1.30 m s^-2 and with a locally protected condition. The latter restored the 1.50 m s^-2 limit within 90 m of the stop line during the applicable protected green. Vehicle dimensions, the remaining driver parameters, requested arrivals, lane assignments, signal sequence and downstream exit were common across conditions. Three paired stochastic realizations produced nine completed simulations, each serving all 1,600 requested vehicles without collisions, teleports or terminal residual vehicles.

Late-discharge headways were measured at the stop line for passages 13-28 of the cohort stopped before green onset. Forty-eight eligible lane-green periods were matched within each realization. With uniform acceleration limitation, mean late headways decreased by 0.006-0.017 s, but passage of the first 12 cohort vehicles took an additional 0.585-0.860 s. Mean front crossings during the matched protected-green periods fell by 0.208-0.438 vehicles. Shorter late headways therefore coexisted with slower initial service and fewer vehicles served during green.

Local acceleration restoration mitigated the initial-service penalty relative to uniform limitation. Relative to human driving, the changes in elapsed time to the twelfth cohort passage were -0.150, +0.081 and -0.080 s. Late headways instead increased by 0.021-0.039 s, and matched green-period crossings remained lower by 0.021-0.333 vehicles. These responses separate initial discharge, subsequent headways and delivered service rather than treating any one measure as capacity.

The distinction also affects startup-loss interpretation. For a finite initial cohort, let $L_{12}=(t_{12}-t_G)-12h_{late}$. Across driving conditions, $\Delta L_{12}=\Delta(t_{12}-t_G)-12\Delta h_{late}$. A decrease in this relative excess can therefore result partly from a changed reference headway, without earlier passage of the twelfth vehicle. Elapsed prefix time and reference-headway changes were reported together.

## Source waiting changes the emissions interpretation

Uniform acceleration limitation reduced emissions accumulated while vehicles were in the simulated network by 2.933-6.274 kg CO2, or 0.568-1.218%. Local protection reduced them by 7.196-9.507 kg, or 1.394-1.845%. Nevertheless, mean requested-departure-to-arrival time increased by 12.429-14.874 s with uniform limitation and by 6.831-10.753 s with local protection. Time spent awaiting insertion increased by 5.514-6.914 and 3.538-5.444 vehicle-hours, respectively. Complete arrivals therefore concealed a transfer of waiting to the simulation source boundary.

We evaluated the conditional emissions contribution of that unmodelled waiting as $\Delta E_{augmented}(f)=\Delta E_{simulated}+f r_{idle}\Delta H_{pending}$. Here, $f$ is a common engine-running fraction of source waiting in the two conditions, and $r_{idle}$ is the stationary rate of the specified emissions class, 9.448992 kg CO2 per vehicle-hour. Under this representation, additional source emissions offset the simulated savings at $f=0.056-0.096$ for uniform limitation and $f=0.185-0.220$ for local protection. These values describe sensitivity to the source boundary; $f$ is distinct from equipment penetration or policy compliance. Waiting already represented by in-network trajectories was included in the accumulated emissions and was not added a second time.

## Discharge protection attenuates the finite-cohort emissions penalty

In a separate experiment with 1,600 vehicles initially present in the network, all vehicles completed their trips under human driving, acceleration limitation and acceleration limitation with discharge protection. The three paired simulation seeds yielded nine complete realizations, with no source insertion waiting or terminal residual vehicles. Relative to human driving, mean whole-cohort modeled hot CO2 increased by 1.347940% (range 1.052667-1.693839%; 44.252169 kg) under acceleration limitation and by 0.335500% (range 0.262628-0.443532%; 11.011565 kg) with discharge protection. Both interventions increased emissions in every paired realization.

Protection reduced the emissions penalty in each paired seed. Mean additional travel time declined from 18,197.333 to 3,875.500 vehicle-seconds, while the increase in time to the 95th-percentile cumulative stopline passage declined from 8.419157 to 2.086057 seconds. Thus, protecting discharge attenuated the emissions and service penalties without producing a net reduction relative to human driving.

## Limitations

These comparisons concern fixed-route and controlled signal experiments in one network, with a single emissions class and stochastic driver replications rather than independent urban sites. The controlled red and green intervals provide discharge measurement conditions, not a calibrated Berlin signal deployment. The simulated route complement is not the MATSim complement of a city emissions inventory. Complete background demand, traffic scaling, fleet composition and the common physical interface remain to be calibrated. Constant-speed and zero-acceleration substitutions diagnose information loss in the specified model, not feasible alternative trajectories or separable engine-emissions causes. Source engine states were not observed, and the stationary model rate was not calibrated to the Berlin fleet. Urban benefit retention, independent predictive performance and deployment advantages have not yet been established on a calibrated common emissions boundary.

The initially on-network cohort is distinct from the continuous-arrival source-waiting experiment. Its three paired seeds provide descriptive mechanism evidence; discharge protection changes trajectories as well as service, and cumulative passage times do not identify saturated capacity.
