# Cover Letter — Submission to *Nature Sustainability*

**Date:** 2026-12-27  
**To:** The Editors, *Nature Sustainability*  
**Manuscript Type:** Article  
**Title:** Discharge-invariant eco-driving prevents urban emission backfires  
**Corresponding Author:** [Full Name, Department, Institution, Email, ORCID]  
**Co-authors:** [List Co-authors & Affiliations]

---

Dear Editors,

We are pleased to submit our Article, **"Discharge-invariant eco-driving prevents urban emission backfires,"** for consideration in *Nature Sustainability*.

Connected-vehicle speed advisories (eco-driving) are widely promoted as zero-infrastructure climate software capable of cutting urban traffic $\mathrm{CO}_2$ emissions by 7–22%. Yet almost all supporting assessments test isolated signal approaches or single heuristics without traffic-actuated loop feedback, network-wide spillback, realistic human compliance, metropolitan travel adaptation or fleet electrification. Extending recent *Nature Sustainability* studies of driving behaviour (Xia *et al.*, 2023), street-level traffic emissions (Hu *et al.*, 2026) and urban mobility systems (Wang *et al.*, 2026), our study establishes four verified advances grounded strictly in open-access multi-city sensor and trajectory data:

1. **Empirical grounding and cross-family urban emission inversion:** Analyzing 369,438 real 10-Hz signalized arterial trajectory frames from Los Angeles and Atlanta confirms that 82.6% of drivers experience full stops (+24.6% to +30.7% $\mathrm{CO}_2$ intensity penalty), while 29.3% of real queued intersection discharges ($n = 2,701$) sit inside the 2.0–3.0 s knife-edge zone immediately below standard 3.0 s actuated termination thresholds. Benchmarking four certified peer-reviewed architectures (SPaT-GLOSA, FHWA GlidePath EAD, queue-aware EAD and receding-horizon eco-MPC—each verified to cut isolated-signal $\mathrm{CO}_2$ by 7.1–10.4%) across 32 Berlin corridors, the 23,000-vehicle Berlin-Mitte district, full-city Ingolstadt and full-city Luxembourg reveals systematic network-wide emission inversion (+0.37% to +1.28% in Berlin-Mitte; up to +0.97% in actuated Luxembourg).
2. **Two-channel physical causality and a dimensionless criticality law:** Direct per-cycle actuated-detector telemetry and paired static-signal counterfactuals isolate two distinct mechanisms—actuated green truncation and green-phase departure throttling—and show that realistic human lag and speed noise escalate naive backfires up to +6.45%. Our five-channel, sign-constrained criticality law achieves strong blind intra-city skill in Berlin (AUROC 0.833; Spearman $r = +0.560, p = 0.013$; 22.4% lower MAE than a zero baseline) with exact Shapley attribution, while strict zero-shot testing on 28 external Ingolstadt and Luxembourg corridor-modes demonstrates both strong macro-load separation ($M_{\mathrm{cap}}$ AUROC 0.836, $r = +0.613, p = 0.00053$) and cross-city domain-shift limits that make selective siting fragile.
3. **Machine-checked smooth discharge-invariant eco-control (DI-Eco):** We derive and formally verify in Lean 4 (10 theorems, zero unproved lemmas, zero custom axioms) a universal, locally computable smooth $C^1$ raised-cosine discharge-invariant barrier. Wrapped onto all four controller families without city-specific tuning, DI-Eco recovers 99.99% of native green discharge rate on critical arterials, flips all four families to net corridor-median savings, eliminates >97% of human-imperfection backfires, and cuts $\mathrm{CO}_2$, $\mathrm{NO}_x$ and $\mathrm{PM}_{2.5}$ simultaneously across Berlin-Mitte, Ingolstadt and Luxembourg.
4. **Converged metropolitan equilibrium, empirical urban exposure and 2025–2050 electrification:** Strictly converged 10%-scale Open Berlin MATSim coupling across all 18 treated regime–controller arms (fixed demand F, dynamic rerouting R and full multimodal adaptation A; $r_{\mathrm{fp}} = 0.0017\text{–}0.0082 < 0.01$, evaluated against exact code-path-matched identity baselines) confirms that naive advisories increase peak-hour metropolitan $\mathrm{CO}_2$ across every regime (+2.47 to +13.46 $\mathrm{t\,h^{-1}}$), whereas DI-Eco outperforms its naive counterpart across 9/9 regime–family pairs (−5.01 to −11.06 $\mathrm{t\,h^{-1}}$) and delivers net peak savings on 7/9 arms (reaching −6.02 to −6.75 $\mathrm{t\,h^{-1}}$ and −26.55 to −42.36 $\mathrm{t\,day^{-1}}$ under full adaptation). Empirical loop-detector datasets from Zurich (1.79 million hourly records, 2024) and Berlin (2023) show 62.6–64.7% of arterial sensors operating daily in the critical zone ($M_{\mathrm{cap}} \ge 0.75$). Crucially, 2025–2050 electrification pathways prove that passenger fleet electrification does not eliminate eco-driving backfires: in Berlin-Mitte, naive advisories continue wasting +0.34% to +0.64% of urban EV traction electricity even at 100% passenger BEV share, whereas DI-Eco sustains simultaneous carbon, air-pollutant and electricity savings through 2050.

This manuscript is original, not under consideration elsewhere, and represents the first study of a two-part research programme (isolating local longitudinal speed control under fixed infrastructure and policy; road pricing and equal-resource siting are deferred to a companion study). All data, Lean 4 formal proofs, Source Data workbooks and code are open-access and fully reproducible.

Thank you for your consideration.

Sincerely,  
[Corresponding Author Name]  
On behalf of all co-authors
