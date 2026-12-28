# Cover Letter — Submission to *Nature Sustainability*

**Date:** [Insert Submission Date]  
**To:** The Editors, *Nature Sustainability*  
**Manuscript Type:** Article  
**Title:** Local and network emission effects of eco-driving can diverge  
**Corresponding Author:** [Full Name, Department, Institution, Email, ORCID]  
**Co-authors:** [List Co-authors & Affiliations]

---

Dear Editors,

We are pleased to submit our manuscript, **"Local and network emission effects of eco-driving can diverge,"** for consideration as an Article in *Nature Sustainability*.

Connected-vehicle speed advisories are widely promoted as low-cost software measures capable of reducing urban intersection CO₂ emissions by 10–22%. Most supporting assessments, however, evaluate isolated approaches under fixed arrivals or judge performance by site win rates alone. Anchored on Berlin as a unified experimental battleground (32 traffic-actuated corridors across development, held-out and prospective mid-saturation panels, coupled to a 10%-scale metropolitan model) and tested for cross-city generalization across full-city Ingolstadt and Luxembourg plus urban-form sensitivity in Leipzig and Los Angeles, our study uncovers two general scaling traps governing connected urban driving: **spatial boundary inversion** and **tail-risk dominance over site win rates**.

Our study extends recent *Nature Sustainability* analyses of driving behaviour and road decarbonization (Xia *et al.*, 2023), street-level emission estimation (Hu *et al.*, 2026) and emerging urban mobility systems (Wang *et al.*, 2026) through four verified advances:

1. **Bidirectional spatial boundary inversion and complete-boundary accounting:** Measuring emissions exclusively along controlled intersection approaches misstates both the magnitude and sign of wider traffic emissions at 7 of 32 Berlin corridors under original eco-driving (3 where local savings mask wider surges; 4 where local penalties accompany wider metering relief). On focal arterial M-01 ($n = 20$ paired seeds, four-stratum boundary reconciled within 0.19% against live 0.5-s trajectories), original eco-driving lowers controlled-zone CO₂ by −76.9 kg h⁻¹ while raising subnetwork CO₂ by +1,711.3 kg h⁻¹ and expanding simultaneously halted on-road queues eightfold (108.6 to 864.5 vehicles) and peak-end uninserted entry backlog fortyfold (10.4 to 426.6 vehicles), corroborated independently by US EPA MOVESTAR 1-Hz rescoring.
2. **Actuated-signal interaction and cross-family controller generality:** Common-seed five-seed-calibrated fixed-time counterfactuals across all 14 inner-Berlin corridors confirm that native signal actuation compresses effective green durations (−1.52 s versus −0.03 s fixed) and amplifies original eco-driving's penalty by a median +10.86 kg h⁻¹ (mean +70.27 kg h⁻¹, 12 of 14 positive, $p = 0.0086$), corroborated under dynamic rerouting in Luxembourg (+272.2 kg h⁻¹, 8 of 8 positive, $p = 0.0078$). Across all 13 held-out Berlin corridors, matched 100-m nonlinear receding-horizon Eco-MPC (solved via SLSQP with 99.983% live solve rate across 4.13 million solves) induces severe collapse (+2,079.2 kg h⁻¹, 13 of 13 adverse, $p = 0.00024$), which green-phase suspension cuts by +2,064.7 kg h⁻¹.
3. **Negative pre-registered predictability result near congestion thresholds:** Across six pre-registered saturated outer-ring Berlin corridors, frozen structural and statistical point forecasts fail to outperform a zero-change baseline (per-corridor MAE 306.2 and 307.6 versus 274.4 kg h⁻¹) and match the training-set constant collapse rate on exact seed-level binary composite events (within-corridor Brier 0.180 and 0.178 versus 0.180; McNemar exact $p = 1.0$). A second prospective six-corridor mid-saturation wave ($\max\rho_0 \in [0.491, 0.630]$) confirms that scalar baseline saturation cannot isolate local queue bifurcations.
4. **Tail-risk dominance, electrification spillover and explicit applicability boundaries:** Evaluating discharge protection separately by improvement over original advice ($I$) and net benefit over driving without advice ($N$) yields positive net savings at 11 of 13 held-out corridors (mean $+7.3\text{ kg h}^{-1}$, median $+1.6\text{ kg h}^{-1}$, $p = 0.0266$) and 5 of 6 prospective mid-saturation corridors—16 of 19 independent test corridors overall (15 of 19 site medians positive; 15 of 19 jointly winning on both $I > 0$ and $N > 0$). Yet rare congestion collapses—notably baseline-gridlocked S-04 ($N = -589.1\text{ kg h}^{-1}$) and a single-seed pure-flow bifurcation at B-01 (seed 1004: +10,583 kg h⁻¹, with 3 of 5 seeds saving carbon)—turn the 19-corridor equal-weight mean adverse ($N = -69.2\text{ kg h}^{-1}$). Under 100% passenger electrification on M-01, discharge protection reverses +830.2 kWh of wasted traction electricity, +1,412.7 kW of 95th-percentile aggregate on-board traction power, +26.6% residual diesel urban-bus CO₂ and +13.1 vehicle-hours of mixed-lane bus delay. Cross-city replication in Ingolstadt and Luxembourg and 40-iteration 10%-scale Berlin metropolitan coupling (where discharge protection converges at pass 3 with $r_{\text{fp}} = 0.025$ while original advice remains unconverged at pass 6 with $r_{\text{fp}} = 0.069$) establish both the safeguard value of discharge protection and why backfire-safe speed software must complement rather than replace structural capacity and demand management.

**Originality and companion scope:** This manuscript has not been published elsewhere and is not under consideration by any other journal. It represents the first study of a two-part research program: this paper isolates local longitudinal speed control under fixed infrastructure, pricing, nominal signal timing and transit supply, whereas a separate companion study will examine road pricing and equal-resource deployment optimization. All benchmarks are publicly accessible open-access datasets; complete relative-path Source Data workbooks, pre-registration locks, Lean 4 formal proofs and reproducibility scripts are included for peer review.

**Suggested Referees (verify institutional conflicts prior to portal entry):**
1. [e.g., Prof. Cathy Wu — MIT LIDS / CEE (dynamic eco-driving at urban scale)]
2. [e.g., Prof. Felix Creutzig — TU Berlin / MCC (urban transport decarbonization)]
3. [e.g., Dr. Paolo Santi / Prof. Carlo Ratti — MIT Senseable City Lab (street-level traffic emissions)]
4. [e.g., Prof. Kai Nagel — TU Berlin VSP (Open Berlin MATSim multimodal simulation)]
5. [e.g., Prof. Nikolas Geroliminis — EPFL (macroscopic urban traffic dynamics)]

**Excluded Referees:** [None / Insert if applicable]

Thank you for your time and consideration.

Sincerely,  
[Corresponding Author Name]  
On behalf of all co-authors
