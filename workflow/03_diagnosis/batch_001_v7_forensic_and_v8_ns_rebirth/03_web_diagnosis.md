01_handoff(20261228-103548).md文档02_codex_audit(4).md文档NS_3PAPER_EXEMPLAR_ANATOMY(1).md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Nature_Emissions](https://github.com/zhengliang311/Nature_Emissions) | branch: main | commit: 5f798932323be2249b9240b802006411a9e7a81c | verified: https://github.com/zhengliang311/Nature_Emissions/commit/5f798932323be2249b9240b802006411a9e7a81c]

You are acting as a senior *Nature Sustainability* handling editor, theoretical traffic physicist, and critical research architect. Reply strictly in English in structured Markdown (do not create external sandbox files).

We attached 3 self-contained documents for Paper 1 of `Nature_Emissions` (V7 -> V8 *Nature Sustainability* breakthrough; public `main` branch also holds `workflow/ROADMAP.md`, `workflow/00_genesis/ORIGIN_GENESIS.md`, `00_stage0_server_forensics.json`, and `scripts/stage10_v7_rebirth/`):
1. `01_handoff.md`: Project genesis (`V18.pdf` -> `2026-05-25` MATSim-SUMO vision -> 2026-12-04 two-paper scope split -> V7), **Stage 0 zero-compute HPC forensics (Section 5B)**, open-access empirical/simulation assets (including verified zero-exposure 4th city `TUMFTM/munich-sumo-scenario`, 164 signalized intersections, $R^2=0.986$), prior-work contrasts, and Routes A/B/C.
2. `02_codex_audit.md`: Line-cited read-only forensic code & ledger audit by local Codex (`gpt-6.3-astra @ ultra`) exposing 6 P0 and 3 P1 genuine bugs/defects inside V7.
3. `NS_3PAPER_EXEMPLAR_ANATOMY.md`: Deep narrative, figure, and sustainability-framing anatomy of 3 benchmark *Nature Sustainability* papers (Xia et al. 2023; Hu et al. 2026; Wang et al. 2026).

Please deliver a concise, ruthless, high-ceiling V8 Research & Execution Architecture answering all 5 items below:

1. **Highest-Ceiling *Nature Sustainability* Scientific Story & Critique of Codex + Stage 0 Forensics**:
   - Synthesize our original spark (`V18` capacity-smoothness trade-off & 3-regime bifurcation + `2026-05-25` MATSim-SUMO AMF & 2D phase diagram), Codex's 9 P0/P1 findings, Stage 0's 4 cracked mysteries (8-s knife-edge metastable nucleation in `berlin_mid_c01/c02`; 94% of collisions native to `InTAS`/`LuST` with `0` on Berlin-Mitte DI; identical-seed static vs actuated dual-mechanism where static `glidepath_ead` still hits `+101.2 kg`; and `Pure-red` beating `DI-Eco` by 2.5-3x on Mitte by never touching green discharge), and the Xia/Hu/Wang NS exemplars.
   - Where do you agree or disagree with Codex? What is the single sharpest *Nature Sustainability* story Paper 1 can own under the locked scope (R1 cross-scale effects -> R2 physical mechanism, phase transition & transferable prediction -> R3 mechanism-guided local control redesign & applicability under fixed infrastructure/signals/policy; siting/pricing stay in Paper 2)?

2. **Route Decision (Route A vs B vs C, or superior Route D) & Top 3 Referee Kill-Shots**:
   - Compare Routes A, B, and C ruthlessly and choose the optimal route (with explicit pre-specified publication forks).
   - Name the 3 deadliest *Nature Sustainability* referee kill-shots still lurking and give the exact *experimental design* (not prose hedging) that neutralizes each one.

3. **Concrete Mathematical & Experimental Designs for the 3 Core Technical Bottlenecks**:
   - **(a) R3 Minimal Physical Control Law vs Pure-Red**: Given Stage 0's proof that `Pure-red` beats `DI-Eco` on Berlin-Mitte (`-107/-133 kg`) because it preserves 100% of green discharge, while failing on short links (`berlin_sat_c04`) for lack of storage guarding, specify the exact minimal local control law (e.g., pure-red gliding + lane-specific queue & downstream receiving-storage guard + strict non-acceleration-into-red + movement-specific TTG vs full storage-aware DI-Eco v4) to test head-to-head under a strict Full-Baseline Dominance Gate (must beat original, no-control, AND plain pure-red).
   - **(b) R2 Matched-Catchment Dimensionless Criticality Law + 2D Phase Diagram**: Specify the exact matched physical catchment $\mathcal{C}$ (fixing citywide `buffer_all` leakage & external denominator mismatch), exact 4 Buckingham-Pi dimensionless observables (fixing static-LuST `-6.26 sigma` extrapolation & capturing BOTH saturation-wave/short-link spillover AND actuated gap-out amplification!), exact 2D Phase Diagram sweep (`demand scale x penetration` / `headway-expansion`), and zero-exposure validation protocol on `TUMFTM/munich-sumo-scenario` (+ Bologna/MoST if helpful).
   - **(c) Metropolitan MATSim-SUMO Coupling & Global 2025-2050 Sustainability Scaling**: Specify the exact fix for the MATSim 60-min vs 150-min mismatch, multi-seed replication ($n=3$), and genuine closed-loop capacity/travel-time feedback (justifying why MATSim + SUMO together are indispensable!), plus the cleanest 100%-open-data methodology to elevate NGSIM queued stop-line discharge + Zurich 2024 + Berlin 2023 + Paris (+ zero-key NYC/Helsinki/Madrid if valuable) into a rigorous *Nature Sustainability* 2025-2050 urban climate & EV-energy impact ledger.

4. **Stage-Gated V8 Slurm-Lease Execution Pipeline (Stages 0–4)**:
   - Give exact stages, quantitative pass/fail gates, falsification triggers, and Slurm-lease shard budgets (up to 288 physical cores on `slurm_node001`–`slurm_node006`, 1-item canary first).

5. **6-Figure *Nature Sustainability* Visual Blueprint (Anchored on Xia/Hu/Wang)**:
   - Panel-by-panel design for Figures 1–6 (especially an iconic macro Fig. 1 and conceptual governance synthesis Fig. 6 modeled on Wang et al. 2026 Fig. 5 and Hu et al. 2026 Fig. 1).

# V8 Research & Execution Architecture

**Editorial verdict — pursue Route D, a mechanism-first refinement of Route C.** V7 is not submission-ready for *Nature Sustainability*. The underlying scientific opportunity remains considerably stronger than the current manuscript.

The breakthrough is to establish **when vehicle-level decarbonization survives the finite capacity of an urban transport system**, derive a prospectively testable physical boundary, and establish whether a simple local intervention can preserve that benefit.

I reviewed all three attachments and inspected the [pinned GitHub revision](https://github.com/zhengliang311/Nature_Emissions/commit/5f798932323be2249b9240b802006411a9e7a81c), including the genesis, roadmap, Stage 0 JSONs, controllers, simulation runner, manifests and coupling code. I independently recalculated the Stage 0 summaries below. The canonical V7 master ledgers were unavailable through GitHub at their advertised paths, so their remaining results rely on the attached forensic audit.

All numerical V8 acceptance thresholds below are **proposed prospective requirements**, not achieved results.

---

# 1. Highest-ceiling scientific story

## 1.1 The manuscript I would commission

**Proposed title**

> **When eco-driving increases urban carbon emissions**

**Central scientific proposition**

> The carbon benefit of smoother driving depends on whether the intervention consumes scarce intersection service and road-storage capacity. Near a critical traffic state, a small disturbance to vehicle discharge can generate network-wide emissions that exceed the original savings. This reversal may be predictable from local physical conditions and preventable within a measurable operating envelope.

The manuscript should recover three ideas from the original conception.

| Original insight | V8 scientific contribution |
| --- | --- |
| V18 capacity–smoothness trade-off | A measurable relationship between smoothing, service loss and queue instability |
| May MATSim–SUMO vision | A quantitative decomposition of isolated savings, network externalities and metropolitan adaptation |
| December two-paper split | A vehicle-side intervention with fixed infrastructure, signal logic and policy, accompanied by a falsifiable applicability boundary |

Retain all three research questions. Eliminate the separate ambition to establish a universal controller theorem.

### The novelty problem is more serious than the dossier recognizes

Earlier research already simulated 72 combinations of road type, demand and eco-driving penetration, identifying congestion-induced aggregate emission increases associated with larger headways. A 2013 GLOSA study also documented adverse emissions for unequipped vehicles in dense traffic. [tandfonline.com](https://www.tandfonline.com/doi/full/10.1080/15568318.2016.1252972?utm_source=chatgpt.com)

Consequently, **demonstrating backfire and producing a demand–penetration heatmap are insufficient contributions**.

V8 must establish four things together.

1. **Identification** — which physical event initiates a reversal?
2. **Prediction** — can its occurrence and magnitude be predicted before deployment in an unseen city?
3. **Intervention** — can a readily implementable change prevent it while preserving transport service?
4. **Consequences** — how much carbon and electricity exposure remains after network and behavioral adaptation?

That combination has a credible flagship-journal ceiling.

## 1.2 Codex and Stage 0 — my independent ruling

I sustain all six P0 and three P1 findings. I disagree with several stronger causal interpretations subsequently added in Section 5B.

### Four important corrections to Stage 0

| Finding | Independent reconstruction | Scientific ruling |
| --- | --- | --- |
| **Eight-second nucleation** | mid_c01, seed 1001, has +10,081.98 kg, including +9,661.50 kg outside the controlled area. Insertions fall by 2,093 and waiting-for-insertion rises by precisely 2,093. Reported mean green **increases** from 8.646 to 27.949 s. | Compelling treatment-specific instability. The initiating movement, first lost discharge and gap-out remain unidentified. |
| **94% native collisions** | The Stage 0 JSON contains 2,952 runs, 1,597 collision events and 68,826 teleports. Explicit InTAS/LuST panels account for 1,267 collisions, or **79.3%**. Another 279 belong to a mixed-city BEV panel. | The 94% attribution remains unverified. The missing 492 runs match the penetration and human-compliance manifest counts. Native collisions establish background risk, not controller innocence. |
| **Static versus actuated** | Static GlidePath averages +101.21 kg, actuated +41.52 kg. But berlin_mitte_c01 contributes +1,369.30 kg static. The other 13 average **+3.66 kg static versus +7.13 kg actuated**. | Static backfire is credible. A universal positive actuation amplifier is unproved. One corridor determines the aggregate ordering. |
| **Pure-red dominance** | Mitte F and R average −106.91 and −132.94 kg. Pure-red beats each DI variant in every corresponding district seed. However, the adverse-seed archive contains **at least 13 Pure-red penalties above 150 kg across eight corridors**, including +4,196.60 and +2,952.40 kg at mid_c05. | Pure-red is the strongest mandatory comparator. Its failure distribution is substantially broader than Section 5B suggests. |

Sources: [Stage 0 server JSON](https://github.com/zhengliang311/Nature_Emissions/blob/5f798932323be2249b9240b802006411a9e7a81c/workflow/03_diagnosis/batch_001_v7_forensic_and_v8_ns_rebirth/00_stage0_server_forensics.json) · [penetration and compliance manifests](https://github.com/zhengliang311/Nature_Emissions/blob/5f798932323be2249b9240b802006411a9e7a81c/scripts/stage10_v7_rebirth/v7_2_build_manifests.py#L351-L427).

**Two additional findings matter particularly.**

First, the proposed explanation for Pure-red's superiority is incomplete. V7 DI also returns native control on green. Legacy Pure-red accepts yellow and can request acceleration towards red. Both implementations can inherit modified arrival states and delayed commands.

The actual hypothesis is that **the intervention history before green determines the subsequent distribution of usable service**, even when advisory commands cease at green onset.

Second, the coupling defect is a **three-window mismatch**.

- SUMO allows advisory operation from 06:30 to 08:00.
- MATSim's inherited network-change writer defaults to 06:30–09:00.
- The primary emissions scoring window is 07:00–08:00.

The [Stage 0 MATSim receipt](https://github.com/zhengliang311/Nature_Emissions/blob/5f798932323be2249b9240b802006411a9e7a81c/workflow/03_diagnosis/batch_001_v7_forensic_and_v8_ns_rebirth/00_stage0_matsim_forensics.json) records a failed HPC retrieval and no recovered hourly or network-change files elsewhere. Historical executed timing therefore remains unverified.

### Disposition of the nine audit findings

| Finding | V8 disposition |
| --- | --- |
| P0-1 | Replace claimed physical invariance with measured discharge preservation and intervention tests. |
| P0-2 | Retire any-seed absolute-kg classification as the primary prediction endpoint. |
| P0-3 | Recompute every spatial outcome using identical frozen masks. |
| P0-4 | Rebuild coupling around simultaneous microscopic response and metropolitan demand feedback. |
| P0-5 | Preserve the 13-site development set. Reclassify all previously inspected cities and corridors as historical evidence. |
| P0-6 | Require an independent numerical manuscript-to-ledger audit. |
| P1-1 | Retain every adverse observation and metropolitan arm in figures or explicitly linked source panels. |
| P1-2 | Repair emissions species, signed electricity, service, detector, collision and empirical measurements. |
| P1-3 | Reconstruct the bibliography and explicitly verify baseline implementation fidelity. |

The failed external AUROC has a straightforward mathematical explanation. The **negative continuous transfer performance remains the more damaging scientific failure**.

---

# 2. Route decision and the three deadliest referee objections

## 2.1 Choose Route D

| Route | Ceiling | Principal weakness | Decision |
| --- | --- | --- | --- |
| A — universal physics and correction | Very high | Requires simultaneous success of several independent hypotheses. Encourages retrospective threshold adjustment. | Reject as the primary commitment |
| B — causal diagnostic | High | Already-adjacent literature makes a descriptive backfire finding vulnerable. | Preserve as a publication fork |
| C — conditional flagship | Very high | Controller dominance determines too much of the publication strategy. Prediction and scaling can fail independently. | Strong starting point |
| **D — physical boundary and benefit preservation** | **Highest credible** | Requires genuine counterfactual identification and prospective validation. | **Adopt** |

Route D makes the physical boundary the principal discovery. Controller success, metropolitan persistence and geographical scaling receive independent decisions.

### Preregistered publication forks

| Outcomes | Publication strategy |
| --- | --- |
| Mechanism + external prediction + full controller dominance + credible metropolitan and exposure estimates | Flagship *Nature Sustainability* Article |
| Mechanism + external prediction succeed, correction has a bounded applicability envelope or adverse tails | *Nature Sustainability* Analysis centred on network-level certification and physical limits |
| Mechanism succeeds, continuous external prediction fails, independent physical thresholds still replicate | Narrow mechanism paper. Consider NS only with unusually strong empirical and metropolitan evidence. |
| Correction succeeds but mechanism or geographical prediction fails | *Transportation Research Part C* / IEEE T-ITS engineering paper |
| Mechanism disappears under corrected timing, accounting or independent traffic modelling | Withdraw the reversal mechanism claim and publish only the defensible methodological finding |

Failure of absolute global scaling independently triggers regional or normalized reporting under every fork.

## 2.2 Three referee kill-shots

### Kill-shot 1 — “This is a SUMO implementation artefact dressed as a phase transition.”

**Decisive experiment**

At six prespecified adverse and stable sites, execute a factorial intervention.

- Advisory on/off.
- Native actuated logic versus replay of the paired untreated signal-state sequence.
- Finite receiving storage versus a diagnostic virtual reservoir preserving junction service and free-flow travel time.

This gives eight cells per site-seed. Add four targeted replays:

1. Inject the first candidate disturbance for one cycle only.
2. Remove that disturbance from the otherwise treated trajectory.
3. Restore the lost detector request without changing the advisory.
4. Restore the lost discharge opportunity without changing the earlier trajectory.

Log exact crossing, detector, blocking and queue-front events. Repeat representative cases using an alternative calibrated car-following specification and an independent cumulative-flow queue model.

**Acceptance:** establish temporal precedence and a reproducible rescue of at least 50% of the excess queue-time in the implicated mechanism class. Otherwise abandon that causal attribution.

### Kill-shot 2 — “Your apparent carbon benefit comes from suppressing or postponing trips.”

Freeze the requested trip population and departure schedule. Include upstream insertion queues, unfinished vehicles, teleports and post-intervention clearance.

Report both fixed-clock and common-demand completion outcomes.

$$
\Delta E_{\mathrm{complete}}
=
E_{\mathrm{treated,through\ clearance}}
-
E_{\mathrm{baseline,through\ clearance}}.
$$

No superiority claim survives a material service deficit, unreconciled emissions or unaccounted vehicle disappearance. Runs that fail to clear remain adverse or censored outcomes with explicit bounds.

### Kill-shot 3 — “Your generalization and global carbon numbers are fitted extrapolations from a few German simulations.”

Use prospective Munich predictions, a second independent geographical replication where necessary, empirical discharge reconstruction, real signal-request observations and independently weighted vehicle-kilometres.

Freeze predictions before treatment execution. Evaluate within-city performance and publish failed transfers.

A global point estimate is prohibited when plausible exposure weights reverse its sign.

---

# 3. Concrete mathematical and experimental architecture

## 3A. R3 — the minimal physical controller

### Recommendation: guarded red-only gliding

I would develop **one primary controller**, provisionally called **Guarded Red Gliding (GRG)**. Keep storage-aware DI-Eco v4 as a challenger.

Pure-red likely succeeds in Mitte because it avoids unnecessary intervention near discharge and reduces approach energy. The competing explanation is simply lower intervention intensity. The experiment must distinguish those mechanisms.

### A1. Control law

At every simulation step $\Delta t=0.5$ s, identify the actual lane-to-lane movement $m$.

Let:

- $d$ be remaining stop-line distance.
- $v$ be current speed.
- $T_m^-$ be the earliest feasible movement-specific green onset, relative to the current time.
- $n_m$ be the number of queued vehicles ahead in the same discharge lane.
- $\ell_m$ be estimated startup lost time.
- $h_m$ be estimated queued discharge headway.

Define the target arrival time and speed:

$$
T_i=T_m^-+\ell_m+n_m h_m,
\qquad
v_i^*=\frac{d}{T_i}.
$$

The advisory command is

$$
\boxed{
v_i^{\mathrm{cmd}}=
\begin{cases}
\min\{v,v_{\lim},\max(v_i^*,v-b_c\Delta t)\},
&\mathcal G_i=1,\quad 0<v_i^*<v,\\
\text{native},&\text{otherwise}.
\end{cases}}
$$

Use $b_c=1.5\,\mathrm{m\,s^{-2}}$ initially, with prespecified sensitivity at 1.0 and 2.0.

This establishes non-acceleration of the advisory command. Native vehicle safety and car-following remain active.

### A2. Four conjunctive guards

| Guard | Exact operational condition |
| --- | --- |
| **Signal** | Unambiguous solid red. Traverse the actual movement's phase sequence. For actuated signals use admissible earliest/latest green windows. Abstain when unsupported or when a delayed command may survive into green. |
| **Discharge** | A lane-level native-versus-advised trajectory forecast through the next green must predict no loss of available service slots under admissible timing uncertainty. |
| **Storage** | Forecast upstream and receiving-lane vehicle stocks remain at least one physical vehicle slot below their respective usable capacities throughout the forecast horizon. |
| **Detector** | Under configured detector locations and lane-specific extension rules, predicted advice must preserve required calls, latches and extension opportunities. |

For a relevant extension opportunity, a sufficient robust check is

$$
\widehat h_{\mathrm{det}}^{\,a}
+u_h
\leq \tau_{\mathrm{gap},m},
$$

whenever the native counterfactual would preserve that extension. Here $u_h$ is forecast uncertainty calibrated on development data.

Use the actual multi-detector logic where individual headway comparisons are insufficient. SUMO supports lane-specific maximum gaps and phase-dependent detector eligibility. [SUMO Documentation](https://eclipse.dev/sumo/docs/Simulation/Traffic_Lights.html?utm_source=chatgpt.com)

**Execution requirements**

- Revalidate every guard after simulated latency and tracking error.
- Clear pending commands immediately on phase, lane, movement or eligibility changes.
- Release vehicles even when the controlled-edge collection becomes empty.
- Retain solver failures and unsupported sensing as explicit abstentions.
- Compare ideal sensing with practically observable local inputs.
- Record advisory coverage and actual commanded speed changes.

The [existing Pure-red implementation](https://github.com/zhengliang311/Nature_Emissions/blob/5f798932323be2249b9240b802006411a9e7a81c/scripts/stage10_v7_rebirth/v7_2_complete_mfd_runner.py#L162-L175) must remain frozen as a historical comparator.

### A3. Development tournament

Use these 18 arms on the frozen 13 development corridors.

| Arm group | Count |
| --- | --- |
| No control | 1 |
| Timing-corrected original literature families | 4 |
| Historical V7 DI variants | 4 |
| Frozen legacy Pure-red | 1 |
| Corrected plain red-only | 1 |
| Corrected red-only plus storage guard | 1 |
| GRG with all guards | 1 |
| Random withholding matched to GRG's intervention frequency | 1 |
| Storage-aware DI-Eco v4 variants | 4 |
| **Total** | **18** |

The withholding comparator is essential. A sophisticated controller that intervenes less often must demonstrate that its information improves decisions.

### A4. Strict Full-Baseline Dominance Gate

For controller $a$, comparator $b$, corridor $i$, seed $s$, define

$$
D_i^{a,b}
=
\frac1{n_s}\sum_s
(E_{ias}^{\mathrm{complete}}-E_{ibs}^{\mathrm{complete}}).
$$

Require jointly:

- Negative equal-corridor mean and median against **every** original family, no-control, legacy Pure-red, corrected plain red and V7 DI comparator.
- Simultaneous one-sided 95% upper confidence limits below zero for both primary summaries, using paired geographical-block resampling.
- Completed demand at least 99% of baseline and total travel time no more than 1% above baseline.
- No treatment-only persistent collapse, collision or unexplained teleport.
- No new adverse paired tail exceeding the historical 150 kg criterion in Berlin. Also report dimensionless tails and worst-case conditional mean.
- Benefits survive matched-frequency withholding and realistic execution error.

Apply the gate on development data before confirmation and repeat it on independent geographical evidence.

Report abstention explicitly. An almost-always-inactive controller receives no claim of broad applicability.

**Do not weaken the gate after observing results.** Failure routes the paper to the physical-boundary fork.

---

## 3B. R2 — matched catchment, four dimensionless groups and the phase diagram

### B1. Freeze the physical catchment

Define $\mathcal C_j$ on the directed lane graph for each treated junction or connected treated corridor.

Include:

1. All controlled approaches and competing cross-street approaches.
2. Internal junction and turning connectors.
3. Each upstream feeding branch through the first upstream signal, extended to at least two baseline cycles of backward-wave travel where the network permits.
4. Each downstream receiving branch through the next signal.
5. Explicit entry and exit boundaries, including externally waiting demand.

Use the baseline wave-speed estimate, with 4 m/s as the prespecified fallback. Flag truncated boundaries.

Freeze lane identifiers and spatial membership before treatment. Compute emissions from vehicle-position/time intersections with the mask.

$$
Y_{\mathcal C}
=
100\frac{E_{\mathcal C}^{a}-E_{\mathcal C}^{0}}
{E_{\mathcal C}^{0}}.
$$

Use separate outcomes for the controlled core, surrounding catchment, exterior network and complete system.

$$
\Delta E_{\mathrm{system}}
=
\Delta E_{\mathrm{core}}
+\Delta E_{\mathcal C\setminus\mathrm{core}}
+\Delta E_{\mathrm{outside}}.
$$

Never reconstruct a corridor denominator from ALL_SIGNALIZED. Never include citywide buffer_all in a local predictor.

Repeat with one- and three-cycle upstream reach. Merge overlapping catchments into geographical inference blocks.

### B2. Four physically interpretable dimensionless groups

Use a common baseline cycle or analysis horizon $H$. All prediction inputs come from untreated observations, network geometry and frozen isolated controller-response functions.

Let $A$ denote offered arrivals, $G_0$ usable green time, $h_0$ queued discharge headway, $p$ penetration and $\epsilon$ relative headway expansion.

For the controlled physical perturbation,

$$
S_H=\frac{G_0}{h_0(1+p\epsilon)}.
$$

For real controllers, estimate service and startup changes using development-only isolated and platoon experiments.

| Group | Definition | Physical meaning |
| --- | --- | --- |
| **Service load** | $\displaystyle \Pi_1=\frac{A}{S_H}$ | Demand relative to available discharge |
| **Upstream storage** | $\displaystyle \Pi_2=\max_{t\le H}\frac{N_u(0)+A_u(t)-D_u^*(t)}{K_u}$ | Predicted upstream storage exhaustion |
| **Receiving storage** | $\displaystyle \Pi_3=\max_{t\le H}\frac{N_d(0)+D_{u\to d}^*(t)+A_d^{o}(t)-D_d^*(t)}{K_d}$ | Downstream blocking potential |
| **Signal feedback** | $\displaystyle \Pi_4=\frac{S_H-S_{\mathrm{logic}}}{S_H}$ | Fractional service change caused by detector-responsive signal operation |

Here $K_u,K_d$ are usable lane-specific jam-storage slots. The $D^*$ quantities come from an unconstrained cumulative-flow forecast, preventing observed storage clipping from concealing potential overflow.

$S_{\mathrm{logic}}$ comes from a shadow execution of the actual signal program using forecast detector calls. It allows both lost and extended green.

**Static signals have $\Pi_4=0$ by construction.** Missing detector information produces an unsupported prediction, never an invented stress value.

These are four dimensionally valid candidate groups. Buckingham's theorem alone cannot establish their sufficiency.

### B3. Analytical boundary

Effective service load becomes

$$
\boxed{
X_{\mathrm{eff}}
=
\frac{\Pi_1}{1-\Pi_4}
=
\frac{X_0\,d(1+p\epsilon)}{1-\Pi_4}
}
$$

where $d$ is the demand multiplier and $X_0$ baseline saturation at unit demand.

The predicted service boundary is

$$
\boxed{
d_{\mathrm{crit}}
=
\frac{1-\Pi_4}{X_0(1+p\epsilon)}
}
$$

when the signal-response term is held fixed. Otherwise solve the boundary implicitly.

Finite-storage failure can occur earlier:

$$
\mathcal R=\max\{X_{\mathrm{eff}},\Pi_2,\Pi_3\}.
$$

The strongest theoretical contribution is demonstrating why the boundary $\mathcal R=1$ predicts **service instability**, then independently testing how that instability translates into carbon reversal.

Do not equate those two boundaries.

For the emission model, fit a parsimonious development-only response using isolated expected savings plus incremental positive-part overloads:

$$
\widehat Y_{\mathcal C}
=
\widehat Y_{\mathrm{iso}}
+
\sum_{k=1}^{3}\beta_k
\left(
[z_k^a-1]_+-[z_k^0-1]_+
\right),
$$

with $z=(X_{\mathrm{eff}},\Pi_2,\Pi_3)$, $\beta_k\geq0$.

Calculate movement-level overload before aggregation. Aggregate using frozen baseline exposure weights. Compare against zero, scalar saturation, isolated-only and archived V7 predictions.

### B4. Exact two-dimensional experiment

| Dimension | Values |
| --- | --- |
| Demand multiplier | 0.70, 0.80, 0.90, 0.95, 1.00, 1.05, 1.10, 1.20, 1.30 |
| Advisory penetration | 0, 0.20, 0.40, 0.60, 0.80, 1.00 |
| Imposed headway expansion | 0, 2.5%, 5%, 10%, 15%, 20% |
| Geometry | Three-, six- and twelve-signal arterial chains plus Berlin-Mitte |
| Signals | Native actuated and matched untreated signal replay |
| Initial replication | Eight matched seeds |

Produce two coordinated surfaces:

- **Demand × penetration**, using an original GlidePath implementation.
- **Demand × imposed headway expansion**, with full participation, isolating the physical mechanism.

Each geometry–signal–seed combination requires 99 cells, sharing untreated baselines.

Measure throughput, discharge headways, queue-front propagation, blocked-green time, accumulated excess vehicle-hours, production, emissions and recovery time.

### B5. Earn the phase-transition language

Define persistent collapse prospectively as connected spillback across at least two junctions for three consecutive cycles, accompanied by a 10% or greater production deficit relative to the matched baseline.

Use upward/downward demand ramps, free/congested initial conditions, temporary single-cycle disturbances and at least 30 subsequent cycles of observation.

| Regime | Required evidence |
| --- | --- |
| I — stable | Disturbances decay, service remains available and collapse probability is below 5% after sufficient replication. |
| II — metastable | Identical macroscopic conditions permit both recovery and persistent collapse, with reproducible sensitivity to a small intervention. |
| III — overloaded | Persistent overload, limited recovery and collapse probability above 95% after sufficient replication. |

Require that the predicted transition location is within one local demand-grid interval in at least 80% of supported validation slices. Test whether increasing network size sharpens the boundary and whether hysteresis survives slower ramps.

If these tests fail, describe a **finite-network nonlinear crossover**. A heatmap with an abrupt colour gradient cannot establish a bifurcation.

### B6. Munich as the genuine prospective test

Munich is an excellent opportunity, with an important qualification.

The scenario reports 200,046 vehicles and $R^2=0.986$ against 15-minute traffic counts on 293 road segments. This validates a particular demand calibration. It does not independently validate queue discharge, controller response or emissions. [GitHub](https://github.com/TUMFTM/munich-sumo-scenario?utm_source=chatgpt.com)

My inspection of the [Munich network](https://github.com/TUMFTM/munich-sumo-scenario/blob/3504e14e43895a7f13c72b4d0a5461885c259607/network/munich_scenario.net.xml#L32545-L33742) finds **154 signal programs covering 164 signalized junctions**, comprising 150 actuated, three static and one NEMA program.

Therefore:

1. Preserve the [original Munich configuration](https://github.com/TUMFTM/munich-sumo-scenario/blob/3504e14e43895a7f13c72b4d0a5461885c259607/munich_scenario.sumocfg), including its native one-second reference. Check half-second sensitivity.
2. Select 24 candidate catchments by geometry and signal metadata only. Group shared controllers and overlapping catchments.
3. Freeze controller, coefficients, support rules, thresholds, seeds, masks, evaluation code and publication forks before accessing treatment outcomes.
4. Generate untreated feature inputs and commit all predictions before launching treatment.
5. Reserve Bologna or MoST prospectively for independent fixed-time validation or inadequate geographical replication. Never substitute a new city after disappointing results.

**Primary transfer gate**

- Positive within-city Spearman correlation with a block-bootstrap lower 95% bound above zero.
- At least 35% lower continuous MAE than both zero and scalar saturation forecasts.
- At least 80% supported exposure coverage, with all unsupported cases disclosed.
- AUROC ≥0.85 for the independently defined physical collapse endpoint where both classes have adequate representation.
- No claim based solely on pooled between-city separation.

With insufficient event diversity, classify binary validation as inconclusive. Preserve the continuous test.

---

## 3C. MATSim–SUMO coupling and the sustainability ledger

### C1. Rebuild around a physically mapped metropolitan intervention

The [V7 coupler](https://github.com/zhengliang311/Nature_Emissions/blob/5f798932323be2249b9240b802006411a9e7a81c/scripts/stage10_v7_rebirth/v7_5_citywide_matsim_coupler.py#L312-L404) relies on regime-level transfer factors and a damped traversal response. I would replace that architecture.

Start with a **geometrically mapped Berlin-Mitte SUMO cordon embedded within Open Berlin MATSim**. Only expand to citywide signalized arterials after the mapping and response tests succeed.

| Component | Required implementation |
| --- | --- |
| Initialization | Untreated microscopic warm-up from 06:00 or earlier |
| Advisory window | Exactly 07:00–08:00, half-open interval |
| Network changes | Same interval, explicit absolute restoration at 08:00, executed-state readback |
| Accounting | 15-minute bins, actual traversal-time overlap, 24-hour total and separate post-midnight clearance |
| Baseline | Explicit identity time-variant network, identical event schedule, same behavioral settings |
| Sampling | Expand 10% metropolitan demand to physical microscopic density exactly once |
| Replication | Three independent paired metropolitan seeds |

Replace the [inherited event writer](https://github.com/zhengliang311/Nature_Emissions/blob/5f798932323be2249b9240b802006411a9e7a81c/scripts/stage2_breakthrough/stage2_1_berlin_outer_loop_coupler.py#L157-L192), which suppresses identity events and rounds multiplicative restoration factors.

### C2. Genuine two-way feedback

At outer iteration $k$:

$$
\text{MATSim}
\xrightarrow{\text{OD, turns, arrivals, receiving supply}}
\text{SUMO}
\xrightarrow{\text{service, travel times, emissions}}
\text{MATSim}.
$$

Exchange 15-minute boundary demand, fleet composition and turn distributions.

SUMO returns movement-specific unblocked saturation discharge, effective capacity, experienced travel time and vehicle-level emissions. Update MATSim capacity and routing costs while avoiding double-counting queue delay already represented by its traffic model.

Use under-relaxation for numerical stability.

$$
x^{k+1}=x^k+\lambda_k[\mathcal F(x^k)-x^k].
$$

Evaluate convergence on the **undamped** residual $\mathcal F(x^k)-x^k$.

Require:

- At least three and at most eight outer passes, including fixed-route arms.
- Demand, travel-time and service-capacity weighted relative residuals below 2% for two consecutive passes.
- Aggregate demand residual below 1%.
- Stable daily contrasts within the paired sham-noise envelope.
- Explicit inner behavioral stationarity checks.

Failure at eight passes means non-convergence.

SUMO supplies the physical mechanism. MATSim supplies behavioral redistribution outside the microscopic cordon. Demonstrate their individual contributions through one-way-transfer and feedback-disabled ablations.

### C3. Exact cross-scale emissions decomposition

For each arm and time interval, replace the overlapping metropolitan footprint exactly once:

$$
E_{\mathrm{coupled}}
=
E_{\mathrm{macro,all}}
-E_{\mathrm{macro,cordon}}
+E_{\mathrm{micro,cordon}}.
$$

Apply the same accounting to signed electricity. Preserve fixed scheduled transit service emissions unless vehicle operations actually change.

Define:

- $I$: exposure-matched isolated effect.
- $F$: fixed routes, departure times and modes.
- $R$: route adaptation.
- $A$: route, departure-time and mode adaptation.

Then

$$
\boxed{
\Delta E_A=
\Delta E_I+
(\Delta E_F-\Delta E_I)+
(\Delta E_R-\Delta E_F)+
(\Delta E_A-\Delta E_R)
}
$$

This is arguably the paper's most valuable accounting equation.

$$
\mathrm{AMF}=\frac{\Delta E_A}{\Delta E_I}.
$$

Calculate AMF only when the isolated denominator represents the same eligible population and is distinguishable from zero. For isolated savings, negative AMF indicates reversal.

Report the additive decomposition regardless of denominator stability.

**Three metropolitan seeds constitute directional replication.** Even three concordant signs give a minimum one-sided exact sign-test probability of 0.125. Require agreement beyond sham variation for a directional claim. Reserve additional seeds for formal inference.

The historical +36.67 and +53.22 t/day findings remain motivation for this experiment. Their attribution to behavioral rebound is unresolved.

---

## 3D. Build an empirical 2025–2050 climate and EV-energy ledger

### D1. Prioritize observations that identify the mechanism

| Dataset | V8 use | Forbidden interpretation |
| --- | --- | --- |
| NGSIM Lankershim and Peachtree | Queued stop-line service, startup loss and wave-speed distributions | Direct observation of eco-driving treatment effects |
| Zurich 2024 and Berlin 2023 | Directional hourly demand distributions and recurrent pressure | $q_{90}/q_{99.5}$ as measured physical capacity |
| Paris | Full-year flow–occupancy joint distributions and spatial variation | Record percentages as percentages of affected roads |
| Hamburg signal streams | Real movement-specific signal and detector-request dynamics | Definitive termination-cause labels without controller logs |
| ETH UTD19 | International exposure and traffic-state diversity | Forty independent validations of the eco-driving response |

The US DOT provides the NGSIM trajectories and supporting material. Zurich, Berlin and Paris maintain public detector datasets. [Department of Transportation - Data Portal](https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Vehicle-Trajector/8ect-6jqj?utm_source=chatgpt.com)

**NGSIM reconstruction protocol**

1. Map-match trajectories to lane and movement.
2. Recover authenticated green intervals from supporting timing records or synchronized video.
3. Identify queued vehicles stopped below 0.5 m/s for at least two seconds before green.
4. Interpolate each vehicle's front-bumper stop-line crossing.
5. Separate startup positions 1–4 from subsequent saturated discharge.
6. Exclude lane-changing, censored and downstream-blocked observations from the unblocked service estimate, retaining them in separate strata.
7. Bootstrap by intersection and cycle. Manually verify at least 200 crossings.

The original 2,701 moving frames cannot serve as the discharge sample.

### A particularly valuable new empirical asset

Hamburg's public traffic-light system supplies lane connections, signal states, car requests, bus requests, signal programs and cycle seconds. Its documentation explicitly discusses timestamp inconsistencies. [daten-hamburg.de](https://www.daten-hamburg.de/tlf_public/TLD_UsageGuide_V1.2.pdf?utm_source=chatgpt.com)

I would prioritize this over adding three more hourly-volume cities.

Preselect at least 20 usable movements and collect 14 days of valid request/signal observations. Test whether green-ending hazard increases with time since the last eligible request, conditional on program, elapsed green and transit priority.

This provides independent empirical evidence about the proposed feedback channel.

### D2. International exposure

ETH's UTD19 archive provides over 20,000 detectors across 40 cities, including downloadable detector and link information under its stated research-use licence. [research-collection.ethz.ch](https://www.research-collection.ethz.ch/entities/researchdata/bfb14ee7-82c8-4357-a293-3bf18d8f93f9?utm_source=chatgpt.com)

Use it to estimate distributions of supported traffic regimes. Report geographical and seasonal coverage.

Berlin's official 2023 DTVw road-network data provide an especially useful absolute activity denominator. Their weekday definition requires separate weekend and holiday adjustment. [Berlin Open Data](https://daten.berlin.de/datensaetze/verkehrsmengen-dtvw-2023-wfs-9fc4ea36?utm_source=chatgpt.com)

For every participating city, estimate annual baseline vehicle-kilometres by road class, time, traffic regime and fleet. Add NYC, Helsinki or Madrid only when they materially expand physical support.

### D3. Annual emissions and electricity equations

Let $V_{crt}$ denote eligible baseline vehicle-kilometres in city $c$, regime $r$, year $t$. Let $a_{crt}$ denote deployment coverage and $f_{ct}$ the BEV share of travel.

Estimate network-inclusive incremental emissions and energy per eligible baseline kilometre at the relevant penetration.

$$
\Delta C_t^{\mathrm{tailpipe}}
=
10^{-12}\sum_{c,r}
V_{crt}a_{crt}(1-f_{ct})\Delta e^{ICE}_{crt},
$$

where $\Delta e^{ICE}$ is in g CO₂/km and the result is Mt CO₂/year.

$$
\Delta W_t^{\mathrm{grid}}
=
10^{-9}\sum_{c,r}
V_{crt}a_{crt}f_{ct}
\frac{\Delta w^{BEV}_{crt}}{\eta_{ct}},
$$

where $\Delta w^{BEV}$ is signed battery kWh/km and the result is TWh/year.

$$
\Delta C_t^{\mathrm{operational}}
=
\Delta C_t^{\mathrm{tailpipe}}
+10^{-3}\Delta W_t^{\mathrm{grid}}I_t,
$$

for an appropriately energy-weighted electricity intensity $I_t$ in g CO₂e/kWh. Report operational CO₂e and tailpipe CO₂ separately.

Estimate mixed-fleet effects directly where vehicle interactions make linear fleet decomposition inaccurate. Include unequipped vehicles and commercial vehicles in the network response.

**Open inputs**

- Eurostat fleet composition and IEA EV pathways through 2035, followed by explicit high, central and low electrification scenarios through 2050. [Eurostat](https://ec.europa.eu/eurostat/databrowser/product/page/ROAD_EQS_CARPDA?utm_source=chatgpt.com)
- EEA electricity-intensity observations, with transparent grid-decarbonization scenarios. [European Environment Agency (EEA)](https://www.eea.europa.eu/en/analysis/indicators/greenhouse-gas-emission-intensity-of-1?utm_source=chatgpt.com)
- EDGAR road-transport CO₂ grids as an independent geographical inventory check. [edgar.jrc.ec.europa.eu](https://edgar.jrc.ec.europa.eu/gallery?release=v2024ghg&sector=TRO&substance=CO2&utm_source=chatgpt.com)
- Independent drive-cycle energy recalculation using FASTSim for representative ICE and BEV trajectories. [nrel.gov](https://www.nrel.gov/docs/fy18osti/71126.pdf?utm_source=chatgpt.com#page=1)

Retain signed regenerative energy. SUMO describes its HBEFA4 PMx output as usually PM₁₀ including exhaust and non-exhaust components. Use the documented species definition and remove unsupported PM₂.₅ claims. [SUMO Documentation](https://eclipse.dev/sumo/docs/Models/Emissions/HBEFA4-based.html?utm_source=chatgpt.com)

### D4. The sustainability result that could make this paper memorable

Suppose supported low-risk exposure saves $b$ grams per kilometre and high-risk exposure costs $l$ grams per kilometre.

The break-even share of high-risk exposure is

$$
\boxed{\omega^*=\frac{b}{b+l}}.
$$

This answers a powerful question:

> How little exposure to vulnerable traffic conditions is sufficient to eliminate the climate benefit of widespread eco-driving?

Estimate $\omega^*$ by controller, fleet year and adaptation regime.

Where only marginal traffic distributions are observed, bound the aggregate effect by optimizing over all joint exposure weights consistent with observed activity, geometry and traffic margins.

$$
\Delta C_t^{\min/\max}
=
\min/\max_{w\in\mathcal W_t}
\sum_r w_r\Delta e_{rt}.
$$

Use 10,000 hierarchical uncertainty draws. Report annual and cumulative 2025–2050 results, supported activity share and unsupported-exposure bounds.

**If the bounds cross zero, the headline is the break-even exposure and conditional risk.** Do not manufacture a global Mt saving by multiplying Berlin's percentage by world transport emissions.

---

# 4. Stage-gated Slurm-lease execution pipeline

## 4.1 Proposed compute architecture

All new simulation work remains under Scheduleurm leases on slurm_node001–`slurm_node006`, with no direct SSH bypass, no cpu1 or cpu2, and no interference with other projects.

The following are **maximum initial allocations**, subject to measured canary performance and available memory.

| Stage | Experiment | Shard budget | Maximum concurrent physical cores |
| --- | --- | --- | --- |
| **0 — forensic closure** | Archive and manifest reconciliation | 0 new simulation runs | 0 |
| **1A — qualification** | 18 arms × 18 offsets × 2 signal modes | 648 | 48 |
| **1B — development** | 13 corridors × 18 arms × 10 seeds | 2,340 | 144 |
| **1C — mechanism** | 6 sites × 12 counterfactuals × 10 seeds | 720 | 144 |
| **2A — phase surface** | 4 geometries × 2 modes × 99 cells × 8 seeds | 6,336 | 288 |
| **2B — transition refinement** | Boundary replication, ramps, recovery and model sensitivity | ≤3,000 | 288 |
| **2C — transfer** | 19 historical Berlin + 28 external corridor-modes + 24 Munich candidates × 12 arms × 10 seeds | 8,520 | 288 |
| **2D — district replication** | 3 district/routing settings × 12 arms × 10 seeds | 360 | 144 |
| **2E — independent reserve** | 12 additional sites × 12 arms × 10 seeds | ≤1,440 | 144 |
| **3A — metropolitan** | 3 behaviors × 3 seeds × 6 arms × ≤8 passes | ≤432 coupled passes | 288 |
| **3B — fleet and compliance** | 2 districts × 4 arms × 3 execution profiles × 5 fleet levels × 4 seeds | 480 | 144 |
| **4 — synthesis** | Independent reconstruction and uncertainty analysis | 10,000 bootstrap/scenario draws | 48 |

**Maximum proposed initial budget:** 23,844 standalone simulation runs and 432 coupled passes, excluding explicitly authorized extensions.

Confirmatory controller arms are no-control, four original families, four historical DI variants, legacy Pure-red, corrected plain red and the single locked candidate. If R3 fails development, retain the failure as diagnostic evidence and remove the corresponding superiority claim.

For metropolitan runs, use identity, duplicate identity sham, original GlidePath, DI-GlidePath, Pure-red and the locked candidate. Allocate initially 12 physical cores per coupled chain, with up to 24 concurrently subject to memory.

### Mandatory canary sequence

For every new workload class:

**1 item → 12 items → 48 cores → authorized stage ceiling.**

Validate runtime, memory, output completeness, numerical stability and restartability before promotion.

Use approximately 192–256 cores in routine SUMO production, with 288 as the maximum lease ceiling.

Calculate the actual core-hour authorization from the measured workload classes:

$$
B_{\mathrm{CPUh}}
=
1.25\sum_j N_jc_jt_{95,j}.
$$

Here $t_{95,j}$ is the measured 95th-percentile runtime in hours after pilot expansion. Avoid promising an unsupported calendar duration.

## 4.2 Quantitative stage gates

| Stage | Pass requirements | Failure action |
| --- | --- | --- |
| **0** | Reconcile 3,444 historical job keys, 1,607 reported collision events, missing panel membership and historical timing evidence where recoverable. | Mark irrecoverable historical claims as unverified. Require fresh V8 evidence for them. |
| **1** | Zero prohibited commands in deterministic edge-case tests. Exact vehicle conservation. XML/live CO₂ and net-kWh reconciliation ≤0.2%, with paired accounting error below 10% of claimed effect. No invalid MFD production. Controller passes development dominance before confirmation. | Repair measurement failures. Controller failure closes the universal-fix fork. |
| **2** | Counterfactual mechanism rescue ≥50%. Boundary accuracy ≥80%. External prediction passes specified MAE, rank and support tests. Full-baseline confirmation where eligible. | Remove unsupported causal channel, transition claim, transferable-law claim or controller claim individually. |
| **3** | Identical 60-minute operation, exact restoration, validated geographical mapping, three paired seeds, genuine convergence, activity and emissions reconciliation. | No metropolitan-sign claim where results are unstable. No absolute extrapolation outside supported exposure. |
| **4** | 100% numeric claim-to-source joins, zero omitted tails or arms, zero unlabelled estimator changes, complete reproducibility package and verified references. | Block submission. |

### Two additional safeguards

**Development firewall.** Retain the existing 13 development corridors in the [V7 predictor source](https://github.com/zhengliang311/Nature_Emissions/blob/5f798932323be2249b9240b802006411a9e7a81c/scripts/stage10_v7_rebirth/v7_3_universal_criticality_law.py#L44-L49). Forensic examination of other sites must never become an alternative controller-tuning dataset.

**Rare-event honesty.** Zero observed collapses across 24 independent blocks still implies a one-sided 95% upper risk bound of approximately 11.7%. Approximately 299 independent zero-event observations are needed to bound risk below 1%. Repeated seeds and correlated intersections cannot automatically supply that independence.

Use the term *no observed treatment-induced collapse in the tested domain*.

---

# 5. Six-figure *Nature Sustainability* visual blueprint

The three exemplars provide complementary lessons. Xia connects individual behavior to long-term consequences. Hu connects fine-scale observations to geographically explicit inventory estimates. Wang connects operational mechanisms to a wider urban decision framework. [nature.com](https://www.nature.com/articles/s41893-023-01173-x?utm_source=chatgpt.com)

Use Wang's corrected methodological and numerical record, including its entropy definition. [nature.com](https://www.nature.com/articles/s41893-026-01976-8?utm_source=chatgpt.com)

## Figure 1 — Vehicle savings and urban carbon losses

**The iconic opening figure.** A full-width geographical composition, with the map occupying approximately half the figure.

| Panel | Design |
| --- | --- |
| **a** | Berlin metropolitan basemap with the actual intervention footprint, Berlin-Mitte enlargement, arterial network and surrounding affected areas. |
| **b** | Large street-level map of signed link CO₂ changes, with unchanged roads muted and selected reversal locations annotated. |
| **c** | Observed queued crossing trajectories from NGSIM beside simulated untreated and advised trajectories on matching axes. |
| **d** | Same-population emission contrasts from isolated vehicle to approach, catchment, district and adaptive metropolis. |
| **e** | Spatial carbon decomposition showing whether the controlled core or the exterior generates the penalty. |
| **f** | Seed-resolved network production–accumulation trajectories with time arrows and recovery. |
| **g** | Compact summary of matched cross-city results, uncertainty and transport-service changes. |

**Editorial instruction:** lead with one defensible, exposure-weighted reversal magnitude. Avoid selecting a spectacular seed as the representative city outcome.

## Figure 2 — How a lost discharge opportunity propagates

- **a.** Physical schematic of smoothing, available green services and finite road storage.
- **b.** Paired time–space trajectories with observed stop-line crossings.
- **c.** Detector activations, valid extension windows, actual phase termination and the first divergent vehicle.
- **d.** Space–time queue propagation across successive intersections.
- **e.** Factorial decomposition of signal feedback, storage and their interaction.
- **f.** Single-cycle perturbation, removal and rescue trajectories.

This figure must establish causal ordering. It is the scientific centre of the manuscript.

## Figure 3 — A physical boundary for emission reversal

- **a.** Demand × penetration heatmap of complete-system CO₂ change.
- **b.** Demand × imposed headway expansion heatmap of collapse probability.
- **c.** Native-actuated and fixed-replay boundary comparison.
- **d.** Analytical service and storage contours, with independently measured onset points.
- **e.** Loading–unloading hysteresis and recovery-time distributions.
- **f.** Predicted versus observed catchment effects, faceted by city and signal mode.
- **g.** Prospective Munich prediction errors compared with zero, scalar and V7 baselines.

Use visual distinctions between the **service-instability contour** and the **zero-carbon-effect contour**. Their separation is scientifically informative.

## Figure 4 — Can local control preserve network benefits?

- **a.** Red-only advisory geometry with four physical eligibility conditions.
- **b.** Paired Pareto plot of emissions versus completed transport service.
- **c.** All-corridor paired contrasts, including Pure-red and every historical DI family.
- **d.** Full adverse-tail survival curves with worst-event annotations.
- **e.** Component ablations and intervention-frequency-matched withholding.
- **f.** Human compliance, delay and tracking-error envelopes.
- **g.** Observed applicability and abstention across traffic regimes.

If the dominance gate fails, title the figure **“The limits of vehicle-side intervention”**. Preserve the same panels.

## Figure 5 — Metropolitan adaptation and the 2050 carbon balance

- **a.** Paired additive decomposition of isolated, network, rerouting and full adaptation effects.
- **b.** Time-resolved metropolitan emissions with the common 07:00–08:00 intervention shaded and subsequent recovery visible.
- **c.** International map distinguishing empirical measurements, simulation validations and supported extrapolation.
- **d.** Exposure-weighted distributions of physical traffic regimes.
- **e.** Annual and cumulative operational carbon pathways through 2050.
- **f.** Signed EV grid-electricity consequences under alternative electrification and grid scenarios.
- **g.** Break-even vulnerable-exposure share $\omega^*$, compared with observed or bounded exposure.

The final panel could become the most policy-relevant quantitative result in the paper.

## Figure 6 — A network-level framework for eco-driving certification

Model this on the systems-level synthesis of Wang Fig. 5 and the integrated evidence architecture of Hu Fig. 1.

**Central visual:** an illustrated urban intersection embedded within four interacting systems.

| Panel | Visual content |
| --- | --- |
| **a. Vehicle system** | Advisory, smoothing, compliance, propulsion and regenerative energy |
| **b. Infrastructure system** | Existing signal logic, detectors, discharge and receiving storage |
| **c. Metropolitan system** | Queue propagation, route choice, departure-time shifts and mode adaptation |
| **d. Climate and energy system** | Tailpipe carbon, electricity demand, grid intensity and externalities |
| **e. Certification decision** | Three traffic regimes and corresponding evidence-based operational decisions |
| **f. Verification cycle** | Measure → predict → intervene → verify complete-system outcomes → update certification |

The governance conclusions should distinguish three operating conditions.

| Traffic state | Implication |
| --- | --- |
| Stable and supported | Permit smoothing where demonstrated benefits survive service checks. |
| Metastable | Require storage and discharge protection with active monitoring. |
| Overloaded or unsupported | Withhold uncertified advisory operation and report the physical limitation. |

Keep signal redesign, strategic corridor allocation, pricing and transit-policy optimization entirely within Paper 2.

---

# Final editorial recommendation

The strongest V8 manuscript has four results chapters.

1. **Individual carbon savings can reverse across urban transport networks.**
2. **Finite discharge and road storage determine the conditions for reversal.**
3. **Local protection can preserve benefits within a measurable operating envelope.**
4. **Metropolitan adaptation and electrification determine the remaining climate stakes.**

I would authorize **Stage 0 reconciliation and Stage 1 qualification first**, with the remaining compute released by the prospective gates.

The highest-value discovery is the **break-even boundary between vehicle efficiency and network sustainability**. A universally successful GRG controller would strengthen the paper considerably. A rigorously identified physical limit, independently predicted in an unseen city and connected to credible climate exposure, could support an equally consequential scientific contribution.

**Preserve that discovery even if the controller loses.**

ChatGPT 可能会出错。请核查重要信息。
