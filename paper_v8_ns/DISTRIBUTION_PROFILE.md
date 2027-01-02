# Distribution Profile — *Nature Sustainability* (Analysis, `tier_s`)

## 1. Anchor Set (`2` Expert + `6` Offline Data = `8` Anchors)

### Expert Anchors (`--expert-anchor`)
1. **Wang, Z., Liu, C., Xin, Y. et al. (2026)** — *"Urban energy and transport impacts of autonomous robotaxi deployment"*, *Nature Sustainability* 9 (`10.1038/s41893-026-01944-2`; Author Correction `10.1038/s41893-026-01976-8`). Exact *Analysis* format: 8-word title, ~160-word 5-sentence Abstract, 3-paragraph Introduction ending with linked questions, 4 progressive Results subsections, 5–6 multi-panel figures (culminating in a synthesis governance framework), concise Discussion with one calm non-defensive limitations paragraph, ~55–60 references.
2. **Hu, S., Santi, P., Benson, T. et al. (2026)** — *"Ubiquitous data-driven framework for traffic emission estimation and policy evaluation"*, *Nature Sustainability* 9, 818–829 (`10.1038/s41893-026-01797-9`). High-resolution multi-scale urban emissions accounting; demonstrates how omitting signal dynamics and micro-kinematics biases inventories (`−49%` to `+25%`); crisp, quantitative main prose paired with clean Methods equations and 70+ references.

### Offline Data Anchors (`--offline-anchor`)
3. **Xia, Y., Liao, C., Chen, X. et al. (2023)** — *"Future reductions of China's transport emissions impacted by changing driving behaviour"*, *Nature Sustainability* 6, 1228–1236 (`10.1038/s41893-023-01173-x`). Direct empirical/sustainability foil: connects trajectory smoothness to 2050 national CO₂ projections (`400.5 Mt`) without signal-actuation feedback or queue spillback.
4. **Jayawardana, V., Freydt, B., Qu, A. et al. (2025)** — *"Mitigating Metropolitan Carbon Emissions with Dynamic Eco-driving at Scale"*, *Transportation Research Part C* 179, 105146 (`10.1016/j.trc.2025.105146`). Direct eco-driving benchmark across 6,011 U.S. intersections under isolated-intersection evaluation.
5. **Wu, Q. et al. (2025)** — *"Carbon emission reduction from adaptive traffic signal control across 100 Chinese cities"*, *Nature Communications* 16, 2013 (`10.1038/s41467-025-56701-4`). Infrastructure-side signal control counterpoint.
6. **Loder, A., Ambühl, L., Menendez, M. & Axhausen, K. W. (2019)** — *"Understanding traffic capacity of urban networks"*, *Scientific Reports* 9, 16283 (`10.1038/s41598-019-51539-5`). Multi-city urban MFD capacity and saturation benchmark.
7. **Altan, O. D., Wu, G., Barth, M. J. et al. (2017)** — *"GlidePath: Eco-Friendly Automated Approach and Departure at Signalized Intersections"*, *IEEE Trans. Intelligent Vehicles* 2(4), 266–277 (`10.1109/TIV.2017.2767289`). Canonical FHWA EAD reference controller (`glidepath_ead`).
8. **Yang, H., Rakha, H. & Ala, M. V. (2017)** — *"Eco-Cooperative Automated Driving at Signalized Intersections Considering Queue Effects"*, *IEEE Trans. Intelligent Transportation Systems* 18(6), 1575–1585 (`10.1109/TITS.2016.2613740`). Queue-aware EAD controller benchmark.

---

## 2. Canonical Community Backbone (*Nature Sustainability* Analysis)

- **Title**: 6–12 words, crisp sustainability paradox without colons or engineering acronyms: ***When eco-driving increases urban carbon emissions***.
- **Abstract**: Strictly ~150–180 words (unreferenced single paragraph), 5-part Farquhar arc: (1) broad urban climate stake & eco-driving promise, (2) why local vehicle smoothing interacts with signalized capacity and storage, (3) empirical + multi-scale analytical protocol across Berlin, Munich, Bologna, Hamburg, and U.S./European sensor archives, (4) **2–3 most memorable anchor numbers** (e.g., `95%` delayed post-advice carbon accumulation, `−11.2 kt` per billion activated vkm paired redesign swing through 2050, simultaneous-vs-isolated non-additivity in Munich), (5) sustainability evaluation standard.
- **Main Text**: ~3,000–3,500 words (Introduction ~450–550 words, 4 cohesive Results sections ~2,000–2,300 words, Discussion ~650–800 words).
- **Display Items**: 6 multi-panel figures (`Fig1`–`Fig6`, all built & 6/6 visually verified) + 6 matching Source Data Excel workbooks.
- **Methods**: Clean, self-contained physical equations & experimental design (~2,200–2,800 words), zero code-walkthrough prose.
- **References**: ~45–55 DBLP/CrossRef-verified citations in Nature numbered style.
- **Supplementary Information**: Structured Supplementary Notes 1–7, Supplementary Tables 1–10, and Formal Algebraic Verification Summary (Lean 4) — all zero-jargon, cleanly cross-referenced.

---

## 3. Common-Support Gap Checklist

| Recurring Component in NS Anchors | Our V8 Status | Location |
|---|---|---|
| Real-world empirical multi-city sensor/trajectory grounding | **COVERED** (Hamburg 8d signal stream, NGSIM 250 audited crossings, Zurich/Berlin/Paris/NYC 4-city exposure) | Results R2, R4; Fig. 1g, 5b, 5h |
| Multi-controller literature benchmarking + ablations | **COVERED** (19-arm Berlin tournament, 1,235 runs, matched random withholding & storage ablations) | Results R1, R3; Fig. 4a–d |
| Causal mechanism identification + alternative car-following check | **COVERED** (2×2 native/replay factorial, 1-cycle interventions + sham, Krauss & IDM) | Results R2; Fig. 2 |
| Out-of-sample / unseen-city prospective transfer test | **COVERED** (Preregistered GitHub-sealed Munich-24 + Bologna-12 fixed-time control) | Results R1, R3, R4; Fig. 3e–f, 6b–c |
| Metropolitan behavioral coupling + uncertainty/sham bounds | **COVERED** (135-arm Berlin-Mitte Cordon-in-MATSim 10% + duplicate-identity sham) | Results R1, R4; Fig. 1a–b, 5a, 5g |
| Fleet electrification + 2025–2050 climate/grid scenarios + drive-cycle validation | **COVERED** (Clean Berlin-4 960 runs, FASTSim 3.1.0 10/10 concordant, 10,000-draw 2025–2050 pathways) | Results R4; Fig. 5c–f, 6a, 6d |
| Actionable governance / evaluation synthesis diagram | **COVERED** (4-scale network evaluation & verification framework) | Discussion; Fig. 6e–f |

---

## 4. Out-of-Distribution (OOD) Forbidden Zone (STRICTLY BANNED IN MANUSCRIPT & SI)

- **ZERO internal code/engineering tokens** (enforced automatically by `v8_8 audit-manuscript-claims`): `v8_*`, `t12345`, `run-shard`, `pytest`, `slurm_node`, `within_0_2_percent`, `cohort_conservation_ok`, `INTEGRITY_HOLD`, `CENSORED_HOLD`, `ACCOUNTING_V1/V2`, `tripinfo_conservation`, `catchment_sha256`, `grg_v8`, `grg_h_v8`, `pure_red_v8`, `glidepath_ead_v8`, `batch_003`, `.py` filenames, git SHAs (except one clean repository release link in Code Availability).
- **ZERO prohibited overclaim phrases** (enforced automatically by `v8_8 audit-manuscript-claims`): `strictly dominates`, `permanent gridlock`, `validated universal threshold`, `successful prospective prediction`, `all outcomes within sham noise`, `certification eliminated collapse`.
- **ZERO particulate mislabeling**: HBEFA4 / SUMO `PMx` is strictly **`PM₁₀`** (never `PM₂.₅`).
- **ZERO defensive lab-diary disclaimers scattered through Results**: state exact conditions concisely at point of use; consolidate broader study boundaries into ONE calm, authoritative Limitations paragraph in Discussion (Wang et al. 2026 style).
- **ZERO AI clichés**: no `delve`, `pivotal`, `tapestry`, `underscores`, `nuanced`, `holistic`, `meticulous`, `seamlessly`, `it is worth noting that`, `importantly`.
