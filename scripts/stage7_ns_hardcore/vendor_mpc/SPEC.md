# Causal Local Ecological MPC

## Prospective Candidate Pair: Green-Service Handoff

This is a new, prespecified mechanism contrast between two local MPC candidates.
It is neither reproduction of the original literature controller nor tuning to
remove an observed adverse effect. Neither candidate has been engine-tested here.

- Baseline: LocalAdvisor applies the causal ecological MPC within the declared
  region, including when the current signal is green or no local signal is ahead.
- Green-service handoff: GreenServiceProtectedAdvisor uses the same MPC, objective,
  parameters, native limits, information, region and equipped identities. Within
  that region, find the nearest currently observable forward signal at0-100m.
  If it is G/g, release any existing speed advice with setSpeed(-1) and return
  native driving. If none exists in that range, also release and return native
  driving, including after the local junction has been passed. A farther signal
  outside100m does not continue the local intervention.
- On current r/y/Y, call the identical MPC through the shared baseline update.
  A farther green must not bypass a nearer red/yellow. No future phase duration
  is used, and no signal rule is changed.

The100m information boundary is unchanged and is not a new adjustable radius.
Outside the declared region and for unequipped vehicles, both definitions retain
the baseline behavior. A release is issued only for a vehicle with an outstanding
command; red/yellow re-entry can issue fresh advice. The pair isolates the policy
of suppressing ecological speed advice during observed green service and after
the local signal, not a guaranteed physical discharge improvement.
Nondecreasing discharge, positive CO2 benefit and independent validity are not
assumed or imposed as inclusion conditions.

## Definition and Primary Basis

Candidate: causal local ecological model-predictive speed advice, adapted from
Kamal, Mukai, Murata and Kawabe, *Influence of Eco-driving on Fuel Consumption
of Vehicles in the Following Traffic*, International Journal of Automotive
Engineering 4(3), 55-61 (2013), DOI:10.20485/jsaeijae.4.3_55.
Primary article: https://www.jstage.jst.go.jp/article/jsaeijae/4/3/4_20134103/_article
Primary equations: https://www.jstage.jst.go.jp/article/jsaeijae/4/3/4_20134103/_pdf
Section 2.1 supplies the current red/yellow stationary dummy-vehicle construction;
Eq. (8) and Section 3 supply the ecological objective and coefficients.

This is a specified adaptation, not a reproduction of the published controller.
The executable objective is

    dt sum_k [110 (f_cruise(v_k)/max(v_k,0.5))^2
              + 7.70/2 (a_k + 9.81 theta)^2
              + 0.30/2 (v_k - v_allowed)^2
              + sum_i w_ik/2 (1.8 v_k + clearance_i - gap_ik)^2]
    f_cruise(v) = 0.1569 + 0.0245 v - 7.415e-4 v^2 + 5.975e-5 v^3
    w_ik = 0.016 exp[-2.954 ((gap_ik-clearance_i)/max(v_k,0.5)-1.8)]

Fuel is a reference-CVT cruising curve in mL/s. The cost is not total fuel,
SUMO hot CO2, empirical fleet calibration or a guaranteed emissions reduction.
The acceleration penalty is only one part of the ecological objective.

## Available Information

At each observation: ego speed, current slope, allowed speed, native comfortable
acceleration/deceleration, minimum gap; current immediate-leader gap/speed; current
next-signal state/distance within100m; explicit lane/position membership.
No future phase duration, nominal phase schedule, future realized vehicle motion,
adapted city outcome, discharge prediction, training data or queue estimator.
Green supplies no promised green window. Red/yellow supplies a stationary obstacle
through the prediction horizon, re-observed every step. Native gneJ7 rules are
unchanged. Constant-speed leader extrapolation is a forecast, not an observation.

## Executable Adaptations

- Net-acceleration kinematics replace traction-force/drag dynamics; native accel
  and comfortable decel define bounds. No invented drag/mass parameters.
- Instantaneous leader speed is held constant. The original fitted prediction
  function is not reproduced; its complete empirical data/parameters are absent.
- Use both the immediate leader and observed red/yellow stop line when present,
  rather than allowing a moving leader to hide a stopping signal.
- The published50s/100-step horizon uses0.5s observations. Use SLSQP, analytic
  objective gradients and linear sampled velocity/clearance constraints, rather
  than C/GMRES. No global-optimum claim. Tests also use smaller mathematical cases.
- The singular fuel-per-distance/headway terms use a declared0.5m/s denominator
  floor. This is a stop-state numerical definition, not a measured fuel model.
  Exponents saturate at +/-60 only to bound infeasible optimizer iterates.
- R0 uses the live minimum-gap value, not an invented literature parameter.
  For signals, placing the dummy rear minGap past the line means ego front
  clearance is exactly the stop-line distance.
- The implementation is limited to reference passenger vehicles. Other vehicle
  classes are rejected, not silently assigned passenger fuel objectives.

## Interface and Locality

A caller supplies the declared lane/position region and equipped identities.
No network-specific region is inferred or changed here. Observe every0.5s;
the adapter rejects a different observation interval rather than changing the engine.
Only setSpeed is issued. Require existing speedMode31; do not set speedMode,
car-following parameters, speedFactor, vehicle class, route, lane or signal.
The next speed is the first MPC action; native safety remains active.
At first observed exit, setSpeed(-1) releases the command exactly once.
Unequipped/never-controlled vehicles are untouched. There is no slowDown timeline.

SUMO1.25 primary API source:
https://raw.githubusercontent.com/eclipse-sumo/sumo/v1_25_0/tools/traci/_vehicle.py
getLeader excludes ego minGap; getNextTLS returns current state and distance.
Official command semantics:
https://sumo.dlr.de/docs/TraCI/Change_Vehicle_State.html#speed_mode_0xb3
https://sumo.dlr.de/docs/TraCI/Change_Vehicle_State.html
setSpeed(-1) returns control to native driving.

If comfortable braking cannot satisfy the forecast, return explicit native_yield
without ecological advice. Optimization failure releases any prior command and
raises; it is not silently counted as successful control. Yield incidence must
be reported in any future check. Realized native safety overrides also need recording.

## Limitations and Next Step

Pure numerical and mocked-interface tests do not establish traffic validity,
real-time feasibility, exact published reproduction or CO2 effects. Sampled
forecast constraints are not a continuous collision-avoidance proof.
Only current lane grade is held across the horizon. Current red persistence can
be conservative; unknown green changes and cut-ins remain native-safety concerns.
No engine, training, seed, baseline, human or closed control branch is run here.

After the common physical reference is executable, separately define one bounded
implementation/locality check including realized commands/native overrides,
solver failures/yields, boundary release, terminal activity and traffic anomalies.
No scientific benefit-sign requirement. Two pure candidate definitions do not
establish the two traffic-valid local controls required by T107.

## Execution

Run only via the scheduled entrypoint:
analysis_20261015/bin/python run_tests.py ATTEMPT
Each attempt has its own tests/attempt_N/result.json and unittest.log.
The original23 tests and task t4694's tests/attempt_1 remain preserved. Run only the added
pair-interface cases with run_pair_tests.py; their independent output is
tests/attempt_2/result.json and unittest.log. Do not rediscover the original suite.
No local source/result mirror. All files remain inside this controller directory.
