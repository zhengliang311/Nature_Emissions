"""Stage 4 functional fixtures. Numerical experiments below are synthetic."""
import ast
import itertools
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from openpyxl import load_workbook
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.stage11_v8_route_d import v8_8_stage4_sustainability_and_figures as s
from scripts.stage11_v8_route_d.v8_1_controllers_and_qualification import V8_STRATEGIES

FOCAL = "glidepath_ead_v8"
ARMS = [FOCAL, "pure_red_v8", "grg_v8", "grg_h_v8"]
SITES = ["s1", "s2", "v1", "v2"]
OUTLIER = 8123.75
UNCHECKED = dict(status="NOT_CHECKED", n_distinct_native_runs=0, n_pairs_checked=0, root=None)


def cli(name, **kwargs):
    return s.main([name, *(part for k, v in kwargs.items() for part in ("--" + k.replace("_", "-"), str(v)))])


def put(root, name, data):
    path = root / name
    if path.suffix == ".csv":
        s.write_table(path, data)
    else:
        path.write_text(json.dumps(data), encoding="utf-8")
    return path


def exposure():
    def units(values):
        return dict(units=[dict(q90_over_q995=x) for x in values])
    return dict(zurich=units([.6, .9, None]), berlin=units([.91, .92]),
                paris=dict(arc_share=dict(ge_25_pct=.25), arc_median_occupancy_pct=dict(n=4),
                           record_share=dict(ge_25_pct=.8)),
                nyc=dict(units=[dict(q90_over_q995=.5 + i / 8, borough=b)
                                for i, b in enumerate(s.BOROUGHS)]))


def stage1():
    corridors, seeds = [f"c{i}" for i in range(13)], list(range(5))
    summary = dict(gate_verdict="FORK2_ELIGIBLE", focal_arm=FOCAL, arms=list(V8_STRATEGIES), corridors=corridors, seeds=seeds,
                   n_runs=len(corridors)*len(seeds)*len(V8_STRATEGIES), pairwise={})
    rows = []
    for j, a in enumerate(V8_STRATEGIES):
        changes = []
        for i, seed in itertools.product(range(13), seeds):
            delta = (i - 5)*j + seed if j else 0
            if a == "queue_di_v7" and (i, seed) == (9, 3):
                delta = OUTLIER
            changes.append(delta)
            row = dict(strategy=a, corridor_id=corridors[i], seed=seed, catchment_sha256=corridors[i],
                       cohort_due_count=500, accounting_integrity_ok=True, completed_demand_ratio=1-j/500,
                       total_travel_time_s=10000 + j, fixed_window_catchment_total_co2_kg=500+delta/2)
            for key, mass in zip(("core", "catchment_ring", "catchment_total", "outside", "system_total"),
                                 (200+delta/4, 400+.75*delta, 600+delta, 600-delta/50, 1200+.98*delta)):
                row[f"complete_clearance_{key}_co2_kg"] = mass
            rows.append(row)
        if j:
            summary["pairwise"][a] = dict(no_eco=dict(n_pairs=len(changes), max_paired_delta_kg=max(changes),
                                                      catchment_complete=dict(equal_corridor_mean=np.mean(changes))))
    return summary, rows


def stage3b(root):
    # Each fleet uses its own matched untreated km. Effects are deliberately signed.
    design, cells, conditions = [], [], []
    for i, site in enumerate(SITES):
        for k in range(2):
            design.append(dict(corridor_id=site, seed=k, regime=s.REGIMES[i//2], ice_vkt_km=100, bev_vkt_km=200))
    for j, a in enumerate([s.BASE, *ARMS]):
        for profile, f in (("default", 0), ("bev_only", 1), ("berlin_2022_official", .0165)):
            changes = []
            for unit in design:
                c, seed = unit["corridor_id"], unit["seed"]
                ice = (-2 if c.startswith("s") else 6) * j
                if a == "grg_h_v8":
                    ice = -3
                if a == "pure_red_v8":
                    ice += (1 if c.endswith("1") else -1) + seed
                d, w = ice/10*(1-f), -j*f*2
                row = dict(strategy=a, fleet_profile=profile, bev_share=f, corridor_id=c, seed=seed,
                           safety_ok=True, catchment_sha256=c, cohort_due_count=10,
                           co2_kg=20+d, gross_elec_kwh=20+w, regen_elec_kwh=3, net_elec_kwh=17+w,
                           delta_co2_kg=d, delta_net_elec_kwh=w)
                changes.append((d, w))
                cells.append(row)
            d, w = np.mean(changes, axis=0)
            conditions.append(dict(strategy=a, fleet_profile=profile, compliance=1., cmd_latency_s=.5,
                                   speed_noise_std=0., mean_delta_co2_kg=d, mean_delta_net_elec_kwh=w,
                                   n_pairs=len(design)))
    put(root, "STAGE3B_ELECTRIFICATION_TABLE.csv", cells)
    put(root, "STAGE3B_EXPOSURE.csv", design)
    return dict(status="PASS", conditions=conditions, safety_ok=True,
                nominal_passenger_bev_shares=dict(default=0., bev_only=1., berlin_2022_official=.0165),
                activity=[dict(vkt_km=1e9, activation=.5, exposure="berlin"),
                          dict(vkt_km=2e9, activation=.25, exposure="zurich")])


def stage2c():
    rows, policies = [], {}
    for arm in ARMS[1:]:
        for i, c in enumerate(SITES):
            rows.append(dict(city="Munich" if i % 2 else "Bologna", corridor_id=c, strategy=arm,
                             certified=i % 2 == 0, R_upper95=.75+.13*i, scalar_upper95=.7 if i < 2 else .91,
                             cdr=1-i/80, supported=True, system_complete=i-3,
                             catchment_complete=i*7-8, catchment_complete_scalar=i*2-1,
                             catchment_complete_zero=0, catchment_complete_physical=i*6-7))
        if arm.startswith("grg"):
            policies["certified_" + arm] = dict(n_deployed=2, n_eligible=4, covered_vkt_share=.45,
                                                certified_ids=SITES[::2], catchment_co2_delta_kg=-.5,
                                                system_co2_delta_kg=-1)
    policies["no_eco"] = dict(n_deployed=0, n_eligible=4, covered_vkt_share=0,
                              catchment_co2_delta_kg=0, system_co2_delta_kg=0)
    return dict(verdict="PREDICTION_GATES_NOT_MET", policies=policies, overlap_clusters=[SITES]), rows


@pytest.fixture
def inputs(tmp_path):
    one, runs = stage1()
    prospective, table = stage2c()
    put(tmp_path, "runs.csv", runs)
    return dict(stage0b_exposure=put(tmp_path, "exposure.json", exposure()),
                stage1b_summary=put(tmp_path, "one.json", one),
                stage2c_summary=put(tmp_path, "two.json", prospective),
                stage2c_table=put(tmp_path, "decisions.csv", table),
                stage3b_summary=put(tmp_path, "fleet.json", stage3b(tmp_path)), out_dir=tmp_path)


def test_grammar_and_optional_stages(inputs, tmp_path):
    for file in (s.__file__, __file__):
        ast.parse(Path(file).read_text(encoding="utf-8"), feature_version=(3, 10))
    del inputs["stage2c_summary"], inputs["stage2c_table"]
    d = exposure()
    del d["nyc"]["units"][-1]
    put(tmp_path, "exposure.json", d)
    fleet = s.read_json(inputs["stage3b_summary"])
    del fleet["activity"]
    put(tmp_path, "fleet.json", fleet)
    assert cli("compute-sustainability-ledger", **inputs, n_draws=50) == 0
    out = s.ledger(tmp_path / s.SUSTAINABILITY)
    assert out["missing_exposures"] == ["nyc/Staten Island"]
    assert out["native_verification"] == dict(stage1b=UNCHECKED, stage2c=UNCHECKED,
                                               stage3b="VERIFIED_SUMMARY_ONLY")
    assert set(out["effects"]) == set(ARMS)
    assert sum(r["vkt_km"] for r in out["activity"]) == pytest.approx(1e9)


def test_full_pathways_bounds_signed_energy_and_omega(inputs, tmp_path):
    assert cli("compute-sustainability-ledger", **inputs) == 0
    out = s.ledger(tmp_path / s.SUSTAINABILITY)
    rows = s.ledger(tmp_path / s.PATHWAYS)
    assert (out["seed"], out["n_draws"]) == (20261229, 10000)
    assert len(rows) == 26*9*6 and not out["missing_exposures"]
    assert out["exposure_vertices"]["paris"]["omega_obs"] == .25
    assert out["exposure_vertices"]["zurich"]["n"] == 2
    assert out["effects"]["certified_grg_v8"]["stable"]["ice_g_km"] == pytest.approx(-3)
    for r in rows:
        assert float(r["exposure_min_mt"]) <= float(r["operational_mt"]) + 1e-12
        assert float(r["exposure_max_mt"]) >= float(r["operational_mt"]) - 1e-12
        if r["strategy"] != FOCAL:
            continue
        f, eta, intensity = [float(r[k]) for k in ("bev_fraction", "eta", "intensity_g_co2e_kwh")]
        power = (-.01)*f/eta
        assert float(r["tailpipe_mt"]) == pytest.approx(.004*(1-f))
        assert float(r["grid_twh"]) == pytest.approx(power)
        for field, delta in (("operational_mt", 4), ("exposure_min_mt", -2), ("exposure_max_mt", 6)):
            assert float(r[field]) == pytest.approx(.001*((1-f)*delta + power*intensity))
    assert min(float(r["intensity_g_co2e_kwh"]) for r in rows) < 0
    roots = s.indexed(s.ledger(tmp_path / s.OMEGA), "strategy", "exposure")
    assert len(roots) == 6*8
    r = roots[FOCAL, "paris"]
    assert float(r["omega_star_median"]) == .25 and int(r["n_exceed"]) == 0
    assert float(roots[FOCAL, "berlin"]["probability_exceed"]) == 1
    assert roots["grg_h_v8", "berlin"]["probability_exceed"] == ""
    r = roots["pure_red_v8", "paris"]
    assert 0 < float(r["probability_exceed"]) < 1
    assert float(r["probability_exceed"]) == int(r["n_exceed"]) / 10000
    assert float(r["omega_star_ci025"]) < float(r["omega_star_ci975"])
    estimates = s.indexed(out["breakeven"], "strategy", "exposure")
    assert estimates[FOCAL, "berlin"]["plug_in_omega_star"] == pytest.approx(.25)
    assert estimates["grg_h_v8", "berlin"]["plug_in_omega_star"] is None
    for r in estimates.values():
        assert r["identified_fraction"] == r["n_identified"] / out["n_draws"]
    contrasts = s.indexed(out["paired_contrasts"], "treatment", "grid", "ev")
    totals = {(r["strategy"], r["grid"], r["ev"]): float(r["cumulative_mt"])
              for r in rows if r["year"] == "2050"}
    assert contrasts.keys() == {key for key in totals if key[0] != FOCAL}
    for (arm, grid, ev), r in contrasts.items():
        delta = totals[arm, grid, ev] - totals[FOCAL, grid, ev]
        assert r["comparator"] == FOCAL and r["delta_cumulative_2050_mt"] == pytest.approx(delta)
        if arm == "grg_h_v8":  # Both strategies have constant responses within each regime.
            assert [r["ci025_mt"], r["ci975_mt"]] == pytest.approx([delta, delta])
            assert r["prob_favorable"] == 1 and r["favorable_point_and_ci"] is True


@pytest.mark.parametrize("key,field,hold", [
    ("stage0b_exposure", "status", "INTEGRITY_HOLD"),
    ("stage1b_summary", "gate_verdict", "INTEGRITY_HOLD"),
    ("stage2c_summary", "verdict", "CENSORED_HOLD"),
    ("stage3a_summary", "status", "INTEGRITY_HOLD"),
    ("stage3b_summary", "status", "CENSORED_HOLD")])
def test_upstream_holds(inputs, tmp_path, key, field, hold):
    inputs[key] = put(tmp_path, "held.json", {field: hold})
    assert cli("compute-sustainability-ledger", **inputs) != 0
    out = s.read_json(tmp_path / s.SUSTAINABILITY)
    assert out["verdict"] == "INTEGRITY_HOLD" and hold in out["reason"]
    assert not (tmp_path / s.PATHWAYS).exists() and not (tmp_path / s.OMEGA).exists()


def unsafe_fleet(root):
    fleet = s.read_json(root / "fleet.json")
    path = root / "STAGE3B_ELECTRIFICATION_TABLE.csv"
    rows = s.ledger(path)
    # Three profiles share a site and seed. A fourth unsafe run is compliance-only.
    for row in rows:
        if (row["strategy"], row["corridor_id"], row["seed"]) == (FOCAL, "s1", "0"):
            row["safety_ok"] = False
    put(root, path.name, rows)
    for condition in fleet["conditions"]:
        condition.update(n_unsafe_pairs=int(condition["strategy"] == FOCAL), safety_ok=condition["strategy"] != FOCAL)
    fleet["conditions"].extend(dict(r, compliance=.5) for r in list(fleet["conditions"])
                               if r["fleet_profile"] == "berlin_2022_official")
    events = {a: dict(n_unsafe_runs=0, collisions_total=0, teleports_total=0) for a in (s.BASE, *ARMS)}
    events[FOCAL] = dict(n_unsafe_runs=4, collisions_total=4, teleports_total=4)
    fleet.update(safety_ok=False, safety_events_by_arm=events)
    put(root, "fleet.json", fleet)
    return fleet


def test_unsafe_treatment_preserves_effects_and_distinct_fleet_counts(inputs, tmp_path):
    fleet = unsafe_fleet(tmp_path)
    effects = s.paired_effects(fleet, tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv",
                               tmp_path / "STAGE3B_EXPOSURE.csv", [])
    unsafe = [r for r in effects if not r["safety_ok"]]
    assert len(unsafe) == 1 and set(unsafe[0]["unsafe_profiles"]) == set(fleet["nominal_passenger_bev_shares"])
    assert cli("compute-sustainability-ledger", **inputs, n_draws=25) == 0
    out = s.ledger(tmp_path / s.SUSTAINABILITY)
    assert out["verdict"] == "PASS" and out["safety_ok"] is False
    assert out["safety_events_by_arm"] == fleet["safety_events_by_arm"]
    assert out["electrification_unsafe_runs_by_arm"] == {a: 3 if a == FOCAL else 0 for a in (s.BASE, *ARMS)}
    assert out["effects"][FOCAL]["stable"]["pairs"] == 4
    assert out["effects"][FOCAL]["stable"]["ice_g_km"] == pytest.approx(-2.)
    for table in (s.PATHWAYS, s.OMEGA):
        rows = s.ledger(tmp_path / table)
        assert {r["safety_ok"] for r in rows if r["strategy"] == FOCAL} == {"False"}
        assert {r["safety_ok"] for r in rows if r["strategy"] == "grg_v8"} == {"True"}


@pytest.mark.parametrize("arm,field,value,reason", [
    (s.BASE, "safety_ok", False, "Unsafe no_eco"),
    (FOCAL, "safety_ok", "unknown", "Invalid indicator"),
    (FOCAL, "bev_share", .9, "Wrong fleet share"),
])
def test_stage3b_safety_and_fleet_integrity_holds(inputs, tmp_path, arm, field, value, reason):
    unsafe_fleet(tmp_path)
    path = tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv"
    rows = s.ledger(path)
    next(r for r in rows if r["strategy"] == arm)[field] = value
    put(tmp_path, path.name, rows)
    assert cli("compute-sustainability-ledger", **inputs, n_draws=10) == 1
    out = s.read_json(tmp_path / s.SUSTAINABILITY)
    assert out["verdict"] == "INTEGRITY_HOLD" and reason in out["reason"]


@pytest.mark.parametrize("change", [dict(status="CENSORED_HOLD"), dict(ambiguous_pairs=[{"strategy": FOCAL}])])
def test_paired_effects_rejects_unresolved_stage3b(tmp_path, change):
    fleet = dict(stage3b(tmp_path), **change)
    with pytest.raises(ValueError, match="Unresolved Stage 3B"):
        s.paired_effects(fleet, tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv", tmp_path / "STAGE3B_EXPOSURE.csv", [])


def test_missing_distance_is_not_a_zero_effect(inputs, tmp_path):
    design = s.ledger(tmp_path / "STAGE3B_EXPOSURE.csv")
    design[0]["ice_vkt_km"] = ""
    put(tmp_path, "STAGE3B_EXPOSURE.csv", design)
    assert cli("compute-sustainability-ledger", **inputs) != 0
    hold = s.read_json(tmp_path / s.SUSTAINABILITY)
    assert hold["verdict"] == "INTEGRITY_HOLD" and "distance ice_vkt_km for s1/0" in hold["reason"]


def test_real_fastsim(tmp_path):
    fs = pytest.importorskip("fastsim")
    assert cli("verify-fastsim-drive-cycles", out_dir=tmp_path) == 0
    out = s.ledger(tmp_path / "STAGE4_FASTSIM_VERIFICATION.json")
    assert out["fastsim_version"] == fs.__version__ and fs.__version__.startswith("3.")
    assert len(out["cycles"]) == 3 and len({r["distance_m"] for r in out["cycles"]}) == 1
    for cycle in out["cycles"]:
        for method in ("fastsim", "sumo"):
            r = cycle[method]
            assert r["bev_net_wh"] == pytest.approx(r["bev_gross_wh"] - r["bev_regen_wh"])
            assert r["bev_regen_wh"] > 0
    for comparison in out["comparisons"]:
        for key in ("ice_co2_g", "ice_fuel_g", "bev_gross_wh", "bev_regen_wh", "bev_net_wh"):
            pair = comparison[key]
            assert pair["sign_concordant"]
            assert pair["spread"] == abs(pair["fastsim_delta"] - pair["sumo_delta"])


@pytest.mark.parametrize("prose,hold,ok", [
    ("[claim:C1] −4.2% per completed trip. SUMO PMx_abs measures PM₁₀.", False, True),
    ("−4.2001% [C1] per completed trip.", False, True),
    ("[claim:C1] −4.2% per completed trip.", True, False),
    ("[claim:C1] −4.2% per vehicle.", False, False),
    ("[claim:C1] +4.2% per completed trip.", False, False),
    ("[claim:C1] −4.2% per completed trip. HBEFA4 PM₂.₅.", False, False),
    ("[claim:C1] −4.2% per completed trip. SUMO PMx_abs measures PM2.5.", False, False),
    ("[claim:C1] −4.2% per completed trip. pytest run-shard t503 v8_1.", False, False),
    ("[claim:C1] −4.2% per completed trip.\n[claim:C1] 5% per completed trip.", False, False),
    ("[claim:unmapped] −4.2% per completed trip.", False, False)])
def test_auditor(tmp_path, prose, hold, ok):
    put(tmp_path, "data.json", dict(rate=[-.042], status="INTEGRITY_HOLD" if hold else "PASS"))
    path = put(tmp_path, "claim.json", dict(C1=["data.json", "rate.0", 100, .001, 0, "per completed trip"]))
    md = tmp_path / "paper.md"
    md.write_text(prose, encoding="utf-8")
    result = tmp_path / "audit.json"
    assert cli("audit-manuscript-claims", manuscript_md=md, ledger_map_json=path, out_json=result) == int(not ok)
    report = s.read_json(result)
    assert report["verdict"] == ("AUDIT_PASS" if ok else "AUDIT_FAIL")
    if not ok:
        assert report["issues"][0]["line"] == (2 if "\n" in prose else 1)
        assert report["issues"][0]["reason"]


def audit_result(tmp_path, prose, expected=-4.2):
    put(tmp_path, "result.json", dict(rate=expected))
    claims = put(tmp_path, "claims.json", dict(C1=["result.json", "rate", 1, .001, 0, "per completed trip"]))
    paper, output = tmp_path / "results.md", tmp_path / "audit.json"
    paper.write_text(prose, encoding="utf-8")
    code = cli("audit-manuscript-claims", manuscript_md=paper, ledger_map_json=claims, out_json=output)
    report = s.read_json(output)
    assert report["verdict"] == ("AUDIT_FAIL" if report["issues"] else "AUDIT_PASS")
    assert code == int(bool(report["issues"]))
    return report["issues"]


@pytest.mark.parametrize("negation", ["not", "rather than", "instead of", "except", "**not**"])
def test_auditor_negated_denominator(tmp_path, negation):
    issues = audit_result(tmp_path, f"[claim:C1] −4.2% per vehicle, {negation} per completed trip.")
    assert "Negated denominator" in issues[0]["reason"]


@pytest.mark.parametrize("literal", ["−4.2 × 10²", "-4.2e2", "-4.2 * 10^2"])
def test_auditor_scientific_notation(tmp_path, literal):
    prose = f"[claim:C1] {literal}% per completed trip."
    assert "Value -420.0 differs" in audit_result(tmp_path, prose)[0]["reason"]
    assert not audit_result(tmp_path, prose, -420)


@pytest.mark.parametrize("extra,reason", [
    ("The headline reduction was 87.6%.", "Unmapped quantitative claim"),
    ("The headline reduction was __87.6%__.", "Unmapped quantitative claim"),
    ("Savings reached 12.5 Mt CO₂e.", "Unmapped quantitative claim"),
    ("<!-- claim:C9 --> 87.6% per completed trip.", "Unknown claim ID")])
def test_auditor_unmapped_results(tmp_path, extra, reason):
    mapped = "<!-- claim:C1 --> −4.2% per completed trip, not per vehicle."
    assert not audit_result(tmp_path, mapped)
    issues = audit_result(tmp_path, mapped + "\n" + extra)
    assert issues[0]["line"] == 2 and reason in issues[0]["reason"]
    assert audit_result(tmp_path, mapped + " " + extra)


@pytest.mark.parametrize("label", ["PM2.5", "**PM**_2.5", "*PM*₂.₅", "`PM`<sub>2.5</sub>", "PM\n₂.₅",
                                   r"$\mathrm{PM}_{2.5}$", "$PM_{2.5}$", "$PM_2.5$"])
def test_auditor_wrapped_particulate_labels(tmp_path, label):
    source = "[claim:C1] −4.2% per completed trip. HBEFA4 emissions include\n"
    issues = audit_result(tmp_path, source + label)
    assert issues[0]["line"] == 2 and "Incorrect PM2.5" in issues[0]["reason"]
    assert not audit_result(tmp_path, source + "SUMO PMx_abs as **PM**<sub>10</sub>.")


def test_auditor_tex_pm10_and_ambient_measurement(tmp_path):
    prose = (r"[claim:C1] −4.2% per completed trip. SUMO PMx_abs as $\mathrm{PM}_{10}$."
             "\n\n" r"Ambient concentration of $\mathrm{PM}_{2.5}$.")
    assert not audit_result(tmp_path, prose)


def test_auditor_distinguishes_explicit_ambient_contrast_from_mislabelling(tmp_path):
    prefix = r"[claim:C1] −4.2% per completed trip. HBEFA4 mass is $\mathrm{PM}_{10}$ "
    contrast = prefix + r"and is never equated with ambient $\mathrm{PM}_{2.5}$."
    assert not audit_result(tmp_path, contrast)
    wrong = prefix + r"and includes a separate $\mathrm{PM}_{2.5}$ output."
    assert any("Incorrect PM2.5" in i["reason"] for i in audit_result(tmp_path, wrong))


def test_auditor_mapped_headlines_and_separate_ambient_measurement(tmp_path):
    prose = ("__−4.2%__ [C1] per completed trip. SUMO reports PMx_abs as\n"
             "**PM**<sub>10</sub>.\n\nThe ambient monitor reports PM₂.₅.")
    assert not audit_result(tmp_path, prose)


@pytest.mark.parametrize("literal", [
    "+999 kg", "4/120 events", "7/120", "18/24", "3,729/10,000", "−190×", "19.8x", "0.999 AUROC",
    "+123.2 g/km", "5 g km^-1", "4 g km⁻¹", "666 kWh", "7 Wh/km", "0.63 TWh", "3 MtCO₂e", "5 tons",
    "6 veh-s", "5 veh s", "2 vehicle-seconds", "0.9 Spearman", "42 MAE", "10 RMSE", "100 vkm",
    "p = 0.0014", "p<.05", "p > 0.6", "AUROC=0.999", "MAE = 5.4"])
def test_auditor_unmapped_units_fractions_and_statistics(tmp_path, literal):
    issues = audit_result(tmp_path, "[claim:C1] −4.2% per completed trip.\n" + literal)
    assert issues[0]["line"] == 2 and "Unmapped quantitative claim" in issues[0]["reason"]


@pytest.mark.parametrize("phrase", [
    "Strictly dominates", "permanent gridlock", "validated universal threshold",
    "successful prospective prediction", "all outcomes within sham noise", "certification eliminated collapse"])
def test_auditor_prohibited_phrases(tmp_path, phrase):
    issues = audit_result(tmp_path, "[claim:C1] −4.2% per completed trip.\n" + phrase)
    assert issues == [dict(claim_id=None, line=2, reason=f"Prohibited overclaim phrase {phrase!r}")]


def test_auditor_mapped_statistics_and_non_results(tmp_path):
    prose = ("[claim:C1] −4.2 kg per completed trip. HBEFA4 emissions include PM10 and PM₁₀.\n\n"
             "Ambient PM₂.₅ and PM2.5 in 2025–2050 or 2025/2050. "
             "See https://example.org/4/120, https://example.org/?page=7/120, results/7/120.csv and 18/24/summary.json.")
    assert not audit_result(tmp_path, prose)
    for text in ("p = 0.0014 [claim:C1]", "AUROC = [claim:C1] 0.0014", "MAE = 0.0014 [C1]"):
        assert not audit_result(tmp_path, text + " per completed trip.", .0014)
    assert not audit_result(tmp_path, "[claim:C1] 4/120 events per completed trip.", 4)


def metropolitan_inputs(converged):
    horizons, series, failures = [], [], []
    for seed in (1, 2, 3):
        case = dict(seed=seed, strategy=FOCAL, behavior="A", pt_g_pkm=0, coupling_mode="two_way_closed_loop")
        effect = seed if converged else 10_000*seed
        row = dict(**case, horizon="full_day", paired_loop_converged=converged, delta_i_kg=-2*effect,
                   delta_f_kg=3*effect, delta_r_kg=2*effect, delta_a_kg=effect, AMF=-.5,
                   network_kg=5*effect, rerouting_kg=-effect, departure_mode_kg=-effect)
        if not converged:
            failures.append(dict(strategy=FOCAL, behavior="A", seed=seed))
            row.update(sham_limit_kg=294_000, exceeds_sham_noise=False)
        horizons.append(row)
        for t in range(144):
            series.append(dict(**case, bin_15m=t, delta_kg=effect if t == 32 else 0, sham_limit_kg=.1))
    macro = dict(status="COMPLETE" if converged else "NONCONVERGED", nonconverged=failures,
                 seeds=[1, 2, 3], horizons=horizons, fixed_window_bins=[28, 29, 30, 31])
    return dict(stage3a_summary=macro, stage3a_series=series)


@pytest.mark.parametrize("status,converged", [("COMPLETE", False), ("NONCONVERGED", False), ("UNKNOWN", True)])
def test_metropolitan_rejects_inconsistent_status(status, converged):
    data = metropolitan_inputs(converged)
    data["stage3a_summary"].update(status=status, nonconverged=[])
    with pytest.raises(ValueError):
        s.metropolitan(data, FOCAL)


def test_metropolitan_rejects_complete_with_failures():
    data = metropolitan_inputs(True)
    data["stage3a_summary"]["nonconverged"].append(dict(strategy="pure_red_v8", behavior="R", seed=1))
    with pytest.raises(ValueError, match="status"):
        s.metropolitan(data, FOCAL)


def test_metropolitan_rejects_converged_pair_after_focal_r_failure():
    data = metropolitan_inputs(True)
    failure = dict(strategy=FOCAL, behavior="R", seed="2")
    data["stage3a_summary"].update(status="NONCONVERGED", nonconverged=[failure])
    with pytest.raises(ValueError, match="full-day.*seed 2"):
        s.metropolitan(data, FOCAL)


@pytest.mark.parametrize("converged", [True, False])
def test_metropolitan_rejects_contradictory_trajectory_flag(converged):
    data = metropolitan_inputs(converged)
    data["stage3a_series"][-1]["paired_loop_converged"] = str(not converged)
    with pytest.raises(ValueError, match="trajectory.*seed 3"):
        s.metropolitan(data, FOCAL)


def test_metropolitan_accepts_nonfocal_failure():
    data = metropolitan_inputs(True)
    failure = dict(strategy="pure_red_v8", behavior="R", seed=1)
    data["stage3a_summary"].update(status="NONCONVERGED", nonconverged=[failure])
    data["stage3a_series"][0]["paired_loop_converged"] = "1"
    data["stage3a_series"][1]["paired_loop_converged"] = ""
    rows, series = s.metropolitan(data, FOCAL)
    assert len(rows) == 3 and all(r["paired_loop_converged"] is True for r in rows)
    assert len(series) == 3 * 144 and all(s.flag(r["paired_loop_converged"]) for r in series)


def test_nonconverged_metropolitan_reconciliation():
    data = metropolitan_inputs(False)
    rows, series = s.metropolitan(data, FOCAL)
    assert len(rows) == 3 and all(r["paired_loop_converged"] is False for r in rows)
    assert len(series) == 3 * 144
    row = data["stage3a_summary"]["horizons"][0]
    for field, error in (("network_kg", 1e-5), ("AMF", 2e-10)):
        original = row[field]
        row[field] += error
        with pytest.raises(ValueError):
            s.metropolitan(data, FOCAL)
        row[field] = original
    data["stage3a_series"][0]["delta_kg"] += 5e-6
    with pytest.raises(ValueError):
        s.metropolitan(data, FOCAL)
    data["stage3a_series"].pop(0)
    with pytest.raises(ValueError):
        s.metropolitan(data, FOCAL)


def figure_inputs(root, args, converged=True):
    sites = {}
    for j, site in enumerate(SITES):
        cells = {}
        for seed in range(5):
            cells[seed] = {f"cell{i:02}_fixture": dict(catchment_complete_co2_kg=500+(j-1)*i*(seed+1),
                                                        total_travel_time_s=2000+i*i*seed,
                                                        queue_veh_s=1000+i*i*(j-1)*seed)
                           for i in range(1, 14)}
        sites[site] = dict(cells_by_seed=cells, n_pairs=5, temporal_counts=dict(
            gap_out_events=j, slot_loss_events=j+1, precedence_signal_before_queue=j,
            precedence_slot_before_queue=j))
    slices = []
    for mode, axis, k in itertools.product(("static", "actuated"), ("penetration", "epsilon"), range(1, 6)):
        slices.append(dict(mode=mode, axis=axis, strategy=FOCAL if axis == "penetration" else s.BASE,
                           p=k/5, epsilon=k/25, corridor_id="c1", demand=[.7, .85, 1., 1.15],
                           delta_co2_kg=[-4, -k, k, k*3], collapse_probability=[0, 0, k/5, 1],
                           d_crit_anal=1.2-.08*k, d_crit_emp=1.1-.04*k, d_zero_CO2=1.14-.03*k, supported=True))
    data = metropolitan_inputs(converged)
    args["stage3a_summary"] = put(root, "macro.json", data["stage3a_summary"])
    assert cli("compute-sustainability-ledger", **args, n_draws=100) == 0
    # A portable synthetic comparison fixture keeps plotting independent of FASTSim installation.
    check = dict(comparisons=[dict(cycle=cycle, **{m: dict(fastsim_delta=k*sign, sumo_delta=(k+.2)*sign)
                                                    for k, m in enumerate(("ice_fuel_g", "ice_co2_g", "bev_gross_wh",
                                                                           "bev_regen_wh", "bev_net_wh"), 1)})
                              for cycle, sign in (("glide", -1), ("stop", 1))])
    # Retain an ICE disagreement while all BEV directions agree.
    check["comparisons"][0]["ice_co2_g"]["fastsim_delta"] = 2
    check["verdict"] = "DIRECTIONAL_DISAGREEMENT"
    files = dict(stage1b_runs="runs.csv", stage4_ledger=s.SUSTAINABILITY, stage4_pathways=s.PATHWAYS,
                 stage1c_summary=put(root, "causal.json", dict(focal_arm=FOCAL, per_site=sites)).name,
                 stage2ab_summary=put(root, "phase.json", dict(boundary_gate=dict(slices=slices))).name,
                 stage3a_series=put(root, "series.csv", data["stage3a_series"]).name,
                 fastsim=put(root, "cycles.json", check).name)
    ramps = [dict(cycle=t, initial=init, valid=True, queue=30 + j*max(0, 60-t) + seed,
                  strategy=FOCAL, seed=seed) for j, init in enumerate(("free", "pre_congested"))
             for seed in (1, 2) for t in range(1, 91)]
    files["stage2a_hysteresis"] = put(root, "ramps.csv", ramps).name
    grid = [dict(**{k: line[k] for k in ("mode", "axis", "strategy", "p", "epsilon", "corridor_id")},
                 d=d, seed=seed, delta_co2_kg=carbon, collapse=seed < 5*prob, valid_pair=True)
            for line in slices for seed in range(5) for d, carbon, prob in
            zip(line["demand"], line["delta_co2_kg"], line["collapse_probability"])]
    put(root, "STAGE2A_SURFACE_GRID.csv", grid)
    files.update({k: v.name for k, v in args.items() if k != "out_dir"})
    return put(root, "figures.json", files)


def empirical_panels(root, manifest):
    files = s.read_json(manifest)
    tracks = [dict(vehicle_id="car", location="Lankershim", eligible=ok, all_checks_passed=True,
                   pre_frame=20, post_frame=21, pre_m=9, post_m=11 if ok else 9999, stop_line_m=10,
                   crossing_time_s=2.05) for ok in (True, False)]
    simulated = [dict(vehicle_id="sim", corridor_id="s1", seed=1, strategy=arm, t_s=t, crossing_time_s=2.,
                      distance_m=(t-2)*speed, previously_queued=True)
                 for arm, speed in ((s.BASE, 10), (FOCAL, 8)) for t in (1., 2., 3.)]
    mfd = [dict(strategy=arm, seed=seed, corridor_id="c1", t_s=t*30, N_running=x, P_veh_km_h=y*seed)
           for arm in (FOCAL, "grg_v8") for seed in (1, 2)
           for t, (x, y) in enumerate(((0, 0), (4, 6), (7, 4), (4, 2), (0, 0)), 1)]
    phases = [dict(tl_id="tl", phase_index=0, end_s=30+i*90, detector_source="native_inductloop",
                   termination=cause, termination_evidence={"loop": dict(time_since_last_detection=4-i*2, max_gap_s=3)})
              for i, cause in enumerate(("GAP_OUT_CONFIRMED", "MAX_OUT"))]
    bins = {"[0,1)": dict(n_risk=100, n_events=1), "[1,2)": dict(n_risk=25, n_events=5)}
    bins.update({label: dict(n_risk=50, n_events=3) for label in ("[2,3)", "[3,4)", "[4,5)", "[5,10)", ">=10")})
    model = dict(bins=bins, n_risk=375, n_events=21)
    hamburg = dict(covered_days=14, hazard_sensitivity=dict(nonlinear_bins_0_10s=model))
    links = [dict(strategy=arm, x0=0, y0=0, x1=2, y1=1, delta_kg=kg)
             for arm, kg in ((FOCAL, 3), ("grg_h_v8", 9999))]
    for name, value in dict(stage0b_ngsim=tracks, stage1c_trajectories=simulated, stage1b_mfd=mfd,
                            stage1c_detectors=dict(phases=phases), stage0b_hamburg=hamburg, links=links,
                            basemap=[dict(layer="Cordon", x0=0, y0=0, x1=3, y1=1)]).items():
        files[name] = put(root, name + (".csv" if isinstance(value, list) else ".json"), value).name
    put(root, manifest.name, files)


def assert_rendered_text_fits(fig, monkeypatch):
    from matplotlib.backends.backend_agg import RendererAgg

    rendered = set()
    draw_text = RendererAgg.draw_text

    def capture(renderer, gc, x, y, text, prop, angle, ismath=False, mtext=None):
        if mtext is not None:
            rendered.add(mtext)
        return draw_text(renderer, gc, x, y, text, prop, angle, ismath, mtext)

    with monkeypatch.context() as context:
        context.setattr(RendererAgg, "draw_text", capture)
        fig.fig.canvas.draw()
    renderer = fig.fig.canvas.get_renderer()
    boxes = []
    assert rendered
    for t in rendered:
        box = t.get_window_extent(renderer)
        if not box.width or not box.height:
            continue
        assert box.x0 >= 0 and box.y0 >= 0 and box.x1 <= fig.fig.bbox.x1 and box.y1 <= fig.fig.bbox.y1
        for previous, other in boxes:
            assert not box.overlaps(other), (fig.i, previous, t.get_text())
        boxes.append((t.get_text(), box))
    for ax in fig.fig.axes:
        if ax.axison:
            for bounds, limits in ((ax.dataLim.intervalx, ax.get_xlim()), (ax.dataLim.intervaly, ax.get_ylim())):
                assert min(limits) <= bounds[0] and max(limits) >= bounds[1], (fig.i, bounds, limits)
    return renderer


def render_both_dpis(fig, monkeypatch):
    fig.fig.set_dpi(300)
    assert_rendered_text_fits(fig, monkeypatch)
    fig.fig.set_dpi(100)
    return assert_rendered_text_fits(fig, monkeypatch)


@pytest.mark.filterwarnings("error::UserWarning")
@pytest.mark.parametrize("converged", [True, False], ids=["complete", "nonconverged"])
def test_figures_and_source_data(inputs, tmp_path, monkeypatch, capsys, converged):
    from matplotlib.colors import to_rgb
    unsafe_fleet(tmp_path)
    manifest = figure_inputs(tmp_path, inputs, converged)
    empirical_panels(tmp_path, manifest)
    dest = tmp_path / "art"
    save = s.Figure.save
    verified = []
    titles = {1: "Matched metropolitan effects", 5: "Additive contributions"}

    def inspect(fig, root):
        renderer = render_both_dpis(fig, monkeypatch)
        if fig.i in titles:
            title = titles[fig.i] + ("" if converged else " (nonconverged)")
            ax = next(a for a in fig.fig.axes if " ".join(a.get_title(loc="left").split()).endswith(title))
            if not converged:
                band, = [p for p in ax.patches if p.get_alpha() == .08]
                span = band.get_window_extent(renderer).transformed(ax.transData.inverted())
                assert span.intervaly == pytest.approx([-294_000, 294_000])
                if fig.i == 1:
                    lines = [line for line in ax.lines if line.get_marker() == "o"]
                    assert len(lines) == 3
                    assert all(line.get_linestyle() == "--" and to_rgb(line.get_markerfacecolor()) == (1, 1, 1)
                               and to_rgb(line.get_markeredgecolor()) == to_rgb(s.BLUE) for line in lines)
                else:
                    assert sum(len(c.get_offsets()) for c in ax.collections) == 12
                    assert all(np.allclose(c.get_facecolors()[:, :3], 1)
                               and np.allclose(c.get_edgecolors()[:, :3], to_rgb(s.INK)) for c in ax.collections)
        if fig.i == 4:
            ax = fig.fig.axes[0]
            actual = [float(v) for artist in ax.collections for v in artist.get_offsets()[:, 0]]
            assert len(actual) == 19*13*5 and len(ax.get_yticklabels()) == 19
            assert ax.get_xlim()[1] > max(actual) == OUTLIER
            assert ax.get_xlim()[0] < min(actual)
        if fig.i == 1:
            assert len(fig.fig.axes[-1].lines) == 2  # One MFD for each focal seed.
            assert len(fig.fig.axes[-1].texts) == 2  # Time arrows.
        if fig.i == 5:
            assert len(fig.fig.axes[5].get_yticklabels()) == 6
            assert len(fig.fig.axes[2].collections) == 3
            for ax in (fig.fig.axes[2], fig.fig.axes[4]):
                legend = ax.get_legend()
                assert [t.get_text() for t in legend.texts] == ["Low EV", "Central EV", "Rapid EV"]
                assert [line.get_color() for line in legend.get_lines()] == list(s.COLORS[:3])
                assert [line.get_linestyle() for line in ax.lines[1:]] == ["--", "-", ":"]
            assert [t.get_text() for t in fig.fig.axes[3].get_legend().texts] == ["Catchment"]
            assert fig.fig.axes[-1].get_xticklabels()[-1].get_text() == "≥10"
            assert fig.fig.axes[-1].lines[0].get_ydata() == pytest.approx([1, 20, 6, 6, 6, 6, 6])
        if fig.i == 6:
            points = {c.get_label(): c.get_offsets() for c in fig.fig.axes[0].collections}
            assert set(points) == {"ICE fuel", "ICE CO₂", "BEV gross", "BEV regen", "BEV net"}
            assert np.prod(points["ICE CO₂"][0]) < 0 < np.prod(points["BEV net"][0])
        save(fig, root)
        verified.append(fig.i)

    monkeypatch.setattr(s.Figure, "save", inspect)
    assert cli("build-source-data-and-figures", inputs_json=manifest, out_dir=dest) == 0
    assert "FIGURES_BUILT" in capsys.readouterr().out
    assert verified == list(range(1, 7))
    assert len(list(dest.iterdir())) == 18
    for i, name in enumerate(s.FIGURES, 1):
        book = load_workbook(dest / f"Source_Data_Fig{i}.xlsx", read_only=True)
        try:
            assert len(book.sheetnames) >= 5
            for j, sheet in enumerate(w for w in book if w.title.startswith("Fig ")):
                assert sheet.title == f"Fig {i}{chr(97+j)}" and sheet.max_row >= 3
            def panel(title):
                sheet = next(w for w in book if title in w["A1"].value)
                fields, *rows = sheet.iter_rows(min_row=2, values_only=True)
                return [dict(zip(fields, r)) for r in rows]

            if i in titles:
                macro = panel(titles[i])
                assert len(macro) == 3 and all(r["paired_loop_converged"] is converged for r in macro)
                if not converged:
                    assert all(r["sham_limit_kg"] == 294_000 for r in macro)
            if i == 1:
                for title in ("Street-level", "Transport service", "MFD trajectories"):
                    assert {r["strategy"] for r in panel(title)} == {FOCAL}
                tracks = panel("Queued stop-line")
                assert {r["source"] for r in tracks} == {s.BASE, FOCAL, "NGSIM"}
                assert [r["distance_m"] for r in tracks if r["source"] == "NGSIM"] == [-1, 1]
            if i == 2:
                for row in panel("Factorial contributions"):
                    total = sum(row[k] for k in ("direct_kg", "signal_kg", "storage_kg", "interaction_kg"))
                    assert total == pytest.approx(row["total_kg"])
                detectors = panel("Detector evidence")
                assert [r["gap_s"] - r["max_gap_s"] for r in detectors] == [1, -1]
                assert {r["termination"] for r in detectors} == {"GAP_OUT_CONFIRMED", "MAX_OUT"}
            if i == 5:
                assert {r["safety_ok"] for r in panel("Annual operational") if r["strategy"] == FOCAL} == {False}
                time_course = panel("Metropolitan time course")
                assert len(time_course) == 3 * 144
                assert all(r["paired_loop_converged"] is converged for r in time_course)
                assert [r["hour"] for r in time_course if r["intervention"]] == [7, 7.25, 7.5, 7.75] * 3
                assert [r["hazard"] for r in panel("Hamburg")] == pytest.approx([.01, .2] + [.06]*5)
            if i == 6:
                assert [r["metric"] for r in panel("drive-cycle") if not r["sign_concordant"]] == ["ice_co2_g"]
            if i == 4:
                focal = next(r for r in panel("Human tracking") if r["strategy"] == FOCAL)
                assert focal["safety_ok"] is False and focal["n_unsafe_pairs"] == 1
                fields, *rows = book.worksheets[0].iter_rows(min_row=2, values_only=True)
                assert len(rows) == 19*13*5
                assert set(r[fields.index("strategy")] for r in rows) == set(V8_STRATEGIES)
                assert max(r[fields.index("delta_kg")] for r in rows) == OUTLIER
        finally:
            book.close()
        pdf = (dest / f"Fig{i}_{name}.pdf").read_bytes()
        assert pdf.startswith(b"%PDF") and pdf.rstrip().endswith(b"%%EOF")
        with Image.open(dest / f"Fig{i}_{name}.png") as image:
            assert image.info["dpi"][0] == pytest.approx(300, abs=.1)
            assert image.size == (2160, 2700)
            image.load()


def source_rows(fig, letter):
    fields, *rows = fig.book[f"Fig {fig.i}{letter}"].iter_rows(min_row=2, values_only=True)
    return [dict(zip(fields, row)) for row in rows]


def test_detector_sentinel_is_not_a_measured_gap():
    def phase(end, *gaps):
        return dict(tl_id="tl", phase_index=0, end_s=end, detector_source="native_inductloop",
                    termination="GAP_OUT_CONFIRMED",
                    termination_evidence={str(i): dict(time_since_last_detection=x, max_gap_s=3)
                                          for i, x in enumerate(gaps)})

    trace = dict(phases=[phase(30, 3630.0005, 4), phase(130, 3730), phase(230, 3829.998)])
    raw, counts = s.detector_observations(trace)
    assert counts == dict(raw_rows=4, observed_rows=2, sentinel_rows=2, gap_out_sentinel_rows=2,
                          gap_out_endings=3, affected_gap_out_endings=2, sentinel_only_gap_out_endings=1)
    assert [r["gap_s"] for r in raw if not r["initialization"]] == [4, 3829.998]
    fig = s.Figure(2, "Observed detector evidence")
    s.detector_panel(fig, 0, trace)
    assert [r["gap_s"] for r in source_rows(fig, "a")] == [4, 3829.998]
    assert fig.fig.axes[0].collections[0].get_offsets()[:, 1].data == pytest.approx([1, 3826.998])


def check_upgraded_panels(fig, *, real):
    if fig.i == 1:
        ax = fig.fig.axes[0]
        assert ax.get_title(loc="left").endswith("Delayed cordon accumulation (07:00–10:00)")
        tracks = [line for line in ax.lines if line.get_linestyle() == "-"]
        assert [line.get_color() for line in tracks] == [s.RED]*3 + [s.BLUE]*3
        stop, = [line for line in ax.lines if line.get_label() == "Advice ends 08:00"]
        assert stop.get_linestyle() == "--" and list(stop.get_xdata()) == [8, 8]
        rows = source_rows(fig, "a")
        assert len(rows) == 6*13
        key = "cumulative_delta_micro_cordon_co2_kg"
        for line, start in zip(tracks, range(0, len(rows), 13)):
            series = rows[start:start+13]
            assert line.get_xdata() == pytest.approx(np.arange(7, 10.25, .25))
            assert line.get_ydata() == pytest.approx(s.values(series, key))
            increments = s.values(series[1:], "delta_micro_cordon_co2_kg")
            assert line.get_ydata() == pytest.approx(np.r_[0, np.cumsum(increments)])
        if real:
            totals = [sum(r[key] for r in rows if r["strategy"] == FOCAL and r["hour"] == h) for h in (8, 10)]
            assert 1 - totals[0]/totals[1] == pytest.approx(.95, abs=.00005)
            mfd = source_rows(fig, "h")
            assert {r["corridor_id"] for r in mfd} == {"berlin_mitte_c01"}
            assert {r["strategy"] for r in mfd} == {FOCAL}
            tracks = s.groupby(mfd, "seed")
            assert len(tracks) == 5
            assert all(len(track) == 180 and max(s.values(track, "t_s")) == 30600 for track in tracks.values())
            title = fig.fig.axes[-1].get_title(loc="left")
            assert "5 GlidePath" in title and "Through 08:30 clearance cap" in title
            assert "Capped follow-up CO₂" in fig.fig.axes[2].get_title(loc="left")
        else:
            assert tracks[0].get_ydata()[-1] == 12 and tracks[-1].get_ydata()[-1] == -36
    if fig.i == 2:
        rows = source_rows(fig, "f")
        assert {r["cell"] for r in rows} == set(range(9, 14))
        for r in rows:
            assert r["conditional_phase_ext_rescue"] == pytest.approx(.375282, abs=1e-6)
            assert r["unrestricted_phase_ext_rescue"] == pytest.approx(-.890616, abs=1e-6)
            assert r["idm_consistent"] is False
        if real:
            assert rows[0]["unrestricted_pooled_phase_ext_rescue"] == pytest.approx(-.26531742)
            header, counts = fig.book["Detector audit"].iter_rows(min_row=2, values_only=True)
            assert dict(zip(header, counts)) == dict(raw_rows=3830, observed_rows=3613, sentinel_rows=217,
                gap_out_sentinel_rows=34, gap_out_endings=371, affected_gap_out_endings=34,
                sentinel_only_gap_out_endings=0)
            shown = source_rows(fig, "g")
            assert len(shown) == sum(len(c.get_offsets()) for c in fig.fig.axes[6].collections) == 3613
            assert all(abs(r["gap_s"] - (3600 + r["end_s"])) >= .001 for r in shown)
            assert len({(r["tl_id"], r["phase_index"], r["end_s"]) for r in shown
                        if r["termination"] == "GAP_OUT_CONFIRMED" and r["gap_s"] >= r["max_gap_s"]}) == 371
            assert np.all(np.diff(fig.fig.axes[6].get_xticks()) == 2000)
            for i in (0, 2, 5):
                ax = fig.fig.axes[i]
                assert "× 10⁶" in ax.get_xlabel() + ax.get_ylabel()
    if fig.i == 3 and real:
        b = next(ax for ax in fig.fig.axes if ax.get_title(loc="left").startswith("b "))
        assert " ".join(b.texts[0].get_text().split()) == "0 collapses observed (d ≤ 1.30)"
    if fig.i == 4 and real:
        for ax in (fig.fig.axes[0], fig.fig.axes[2]):
            assert {"−1,000", "0", "1,000"} <= {t.get_text() for t in ax.get_xticklabels()}
    if fig.i == 5:
        if real:
            contrasts = source_rows(fig, "d")
            assert len(contrasts) == 54
            for name in ("catchment", "system"):
                subset = [r for r in contrasts if r["boundary"] == name and r["displayed"]]
                assert len(subset) == 9
                markers, = [c for c in fig.fig.axes[3].collections if c.get_label() == name.capitalize()]
                assert sorted(markers.get_offsets()[:, 1].data) == pytest.approx(sorted(s.values(subset, "delta_kt")))
        ax = fig.fig.axes[5]
        labels = [label.get_text() for label in ax.get_yticklabels()]
        assert ("GRG-H (37% id.)" if real else s.arm_name(FOCAL) + " (100% id.)") in labels
        assert [t.get_text() for t in ax.get_legend().texts] == ["Cond. median", "Plug-in"]
        diamonds = [line for line in ax.lines if line.get_marker() == "D"]
        assert diamonds and all(d.get_markerfacecolor() == "white" and d.get_markeredgecolor() == s.BLUE
                                and d.get_zorder() == 4 for d in diamonds)
        assert diamonds[0].get_xdata()[0] == pytest.approx(10.66 if real else 25., abs=.001)
    if fig.i == 6:
        ax = fig.fig.axes[2]
        trials = source_rows(fig, "c")
        assert len(trials) == (8 if real else 2)
        assert ax.get_yscale() == "asinh"
        sum_key = f"isolated_sum_{trials[0]['n_eligible']}_kg"
        for row in trials:
            assert row[sum_key] == pytest.approx(row["isolated_mean_kg"] * row["n_eligible"])
            assert row["non_additivity_gap_kg"] == pytest.approx(row["simultaneous_total_kg"] - row[sum_key])
            assert json.loads(row["non_additivity_gap_ci95_kg"]) == [
                row["non_additivity_gap_ci025_kg"], row["non_additivity_gap_ci975_kg"]]
        assert all(row["covered_vkt_share"] == 1 for row in trials if row["configuration"] == "unconditional_all")
        certified = {row["strategy"]: row["covered_vkt_share"] for row in trials
                     if row["configuration"] == "certified_simultaneous"}
        assert certified["grg_h_v8"] == pytest.approx(.66454934 if real else .45)
        if real:
            assert certified[FOCAL] is certified["pure_red_v8"] is None
            assert [t.get_text() for t in ax.get_xticklabels()] == ["GlidePath", "GRG-H", "GRG", "Plain red"]
            gp = next(r for r in trials if r["policy"] == FOCAL + "_everywhere")
            assert [gp[sum_key], gp["simultaneous_total_kg"], gp["non_additivity_gap_ci025_kg"],
                    gp["non_additivity_gap_ci975_kg"]] == pytest.approx([6615.2455, -120.8289, -20287.04, 3336.48],
                                                                      abs=.005)
        assert {t.get_text() for t in ax.get_legend().texts} == {
            "Certified (isol.)", "All sites, isolated", "Simultaneous"}
        assert source_rows(fig, "e")[0]["action"] == "Verify for deployment"
        for label, subset, key in (("All sites, isolated", trials[::2], sum_key),
                                   ("Certified (isol.)", trials[1::2], sum_key),
                                   ("Simultaneous", trials, "simultaneous_total_kg")):
            points, = [artist for artist in ax.collections if artist.get_label() == label]
            assert points.get_offsets()[:, 1].data == pytest.approx(s.values(subset, key))
        intervals = [c.get_segments() for c in ax.collections if hasattr(c, "get_segments")]
        for segments, subset, prefix in zip(intervals, [trials[::2], trials[1::2], trials],
                                          ["isolated_sum", "isolated_sum", "simultaneous_total"], strict=True):
            expected = np.array([[r[prefix + "_ci025_kg"], r[prefix + "_ci975_kg"]] for r in subset])
            assert np.asarray(segments)[:, :, 1] == pytest.approx(expected)


@pytest.mark.filterwarnings("error::UserWarning")
def test_upgraded_figure_inputs(inputs, tmp_path, monkeypatch):
    manifest = figure_inputs(tmp_path, inputs)
    series = [dict(r, delta_micro_cordon_co2_kg=None) for r in s.ledger(tmp_path / "series.csv")]
    for r in list(reversed(series)):
        if 28 <= int(r["bin_15m"]) < 40:
            for arm, sign in ((FOCAL, 1), ("grg_h_v8", -1)):
                series.append(dict(r, strategy=arm, behavior="F", delta_micro_cordon_co2_kg=sign*int(r["seed"])))
    put(tmp_path, "series.csv", series)
    causal = s.read_json(tmp_path / "causal.json")
    causal["rescue_gate"] = dict(mechanisms=dict(signal_gap_out=dict(rho_m=.375282, idm_consistent=False)))
    causal["overall"] = dict(metrics=dict(queue_veh_s=dict(phase_extension_rescue_fraction=-.890616)))
    put(tmp_path, "causal.json", causal)
    two = s.read_json(inputs["stage2c_summary"])
    two["policies"]["grg_h_v8_everywhere"] = dict(n_deployed=4, n_eligible=4, covered_vkt_share=1,
                                                   system_co2_delta_kg=150)

    def trial(n, total, isolated):
        metrics = dict(system_co2_delta_kg=total, sum_isolated_deltas_kg=isolated,
                       non_additivity_gap_kg=total-isolated)
        return dict(n_deployed=n, **metrics, paired_seed_ci95={k: [v-15, v+25] for k, v in metrics.items()})

    two["simultaneous"] = dict(grg_h_v8=dict(unconditional_all=trial(4, 51, 600),
                                             certified_simultaneous=trial(2, -15, -4)))
    put(tmp_path, "two.json", two)

    def inspect(fig, root):
        render_both_dpis(fig, monkeypatch)
        check_upgraded_panels(fig, real=False)
        fig.fig.clear()

    monkeypatch.setattr(s.Figure, "save", inspect)
    receipt = s.build_figures(SimpleNamespace(inputs_json=manifest, out_dir=tmp_path / "art"))
    assert receipt == dict(verdict="FIGURES_BUILT", native_verification=dict(stage1b=UNCHECKED, stage2c=UNCHECKED))


@pytest.mark.filterwarnings("error::UserWarning")
def test_real_berlin_contrasts_and_figure_manifest(tmp_path, monkeypatch):
    import matplotlib as mpl
    manifest = (Path(__file__).resolve().parents[3] / "workflow/03_diagnosis"
                / "batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_results/STAGE4_FIGURE_INPUTS.json")
    paths = {k: manifest.parent / v for k, v in s.read_json(manifest).items()}
    if not paths["stage0b_exposure"].exists():
        pytest.skip("The local Stage 0B observation archive is unavailable")
    # The Munich decision panel has different sites from the four Berlin fleet corridors.
    berlin = {k: paths[k] for k in ("stage0b_exposure", "stage1b_summary", "stage1b_runs",
                                    "stage1c_summary", "stage3b_summary")}
    assert cli("compute-sustainability-ledger", out_dir=tmp_path, **berlin) == 0
    stage = s.ledger(tmp_path / s.SUSTAINABILITY)
    assert stage["native_verification"]["stage3b"] == "VERIFIED_SUMMARY_ONLY"
    assert len(stage["paired_contrasts"]) == 27
    paired = [r for r in stage["paired_contrasts"] if r["treatment"] == "grg_h_v8"]
    assert len(paired) == 9 and all(r["comparator"] == FOCAL and r["favorable_point_and_ci"] for r in paired)
    aps, = [r for r in paired if r["grid"] == "APS_announced" and r["ev"] == "central_ev"]
    assert [aps[k] for k in ("delta_cumulative_2050_mt", "ci025_mt", "ci975_mt", "prob_favorable")] == pytest.approx(
        [-.01118, -.02158, -.00185, .9939], abs=5e-6)
    grg = next(r for r in stage["breakeven"] if r["strategy"] == "grg_h_v8")
    assert grg["plug_in_omega_star"] == pytest.approx(.1066, abs=1e-6)
    assert grg["identified_fraction"] == 3729/10000
    system = stage["system_boundary_sensitivity"]
    assert (system["seed"], system["n_draws"], system["endpoint_runs"]) == (20261229, 10000, 120)
    assert len(system["site_seed_counts"]) == 4 and set(system["site_seed_counts"].values()) == {3}
    annual = s.ledger(tmp_path / s.PATHWAYS)
    assert len(annual) == 2 * 4 * 26 * 9
    for name in ("system", "catchment"):
        assert sum(r["boundary"] == name for r in annual) == 936
    for arm, values in ((FOCAL, [11.68, -1.43, 23.01]), ("grg_h_v8", [.30, -8.08, 6.82])):
        end, = [r for r in annual if r["boundary"] == "system" and r["year"] == "2050"
                and r["strategy"] == arm and r["ev"] == "central_ev" and r["grid"] == "APS_announced"]
        assert [1000*float(end[k]) for k in ("cumulative_mt", "cumulative_ci025_mt", "cumulative_ci975_mt")
                ] == pytest.approx(values, abs=.005)
    paired_system = [r for r in system["paired_contrasts"] if r["treatment"] == "grg_h_v8"]
    assert len(paired_system) == 9 and all(r["ci025_mt"] < 0 < r["ci975_mt"] for r in paired_system)
    central, = [r for r in paired_system if r["ev"] == "central_ev" and r["grid"] == "APS_announced"]
    assert central["prob_favorable"] == .9485
    assert [1000*central[k] for k in ("delta_cumulative_2050_mt", "ci025_mt", "ci975_mt")
            ] == pytest.approx([-11.38, -22.18, 2.49], abs=.005)

    def inspect(fig, root):
        import fitz

        render_both_dpis(fig, monkeypatch)
        check_upgraded_panels(fig, real=True)
        # PDF font metrics can extend past the canvas even when both Agg renders fit.
        pdf = root / f"Fig{fig.i}.pdf"
        fig.fig.savefig(pdf, dpi=300)
        with fitz.open(pdf) as doc:
            page = doc[0]
            words = page.get_text("words", clip=fitz.INFINITE_RECT())
            for word in words:
                assert page.rect.contains(fitz.Rect(word[:4])), (fig.i, word)
            for a, b in itertools.combinations(words, 2):
                assert not fitz.Rect(a[:4]).intersects(fitz.Rect(b[:4])), (fig.i, a, b)
        fig.fig.clear()

    monkeypatch.setattr(s.Figure, "save", inspect)
    receipt = s.build_figures(SimpleNamespace(inputs_json=manifest, out_dir=tmp_path / "art"))
    assert receipt["native_verification"] == dict(stage1b=UNCHECKED, stage2c=UNCHECKED)
    # Cross-check the stored deltas against the underlying fixed-route cordon masses.
    data = {k: s.ledger(v) for k, v in paths.items() if k not in ("stage4_ledger", "stage4_pathways")}
    data.update(stage4_ledger=stage, stage4_pathways=s.ledger(tmp_path / s.PATHWAYS))
    fixed = [r for r in data["stage3a_series"] if r["behavior"] == "F" and r["coupling_mode"] == "two_way_closed_loop"
             and float(r["pt_g_pkm"]) == 0 and 28 <= int(r["bin_15m"]) < 40]
    baseline = s.indexed([r for r in fixed if r["strategy"] == s.BASE], "seed", "bin_15m")
    for r in fixed:
        untreated = baseline[r["seed"], r["bin_15m"]]
        assert float(r["delta_micro_cordon_co2_kg"]) == pytest.approx(
            float(r["cordon_car_co2_kg"]) - float(untreated["cordon_car_co2_kg"]))
        del r["delta_micro_cordon_co2_kg"]
    for row in stage["breakeven"]:
        del row["plug_in_omega_star"]
    macro, series = s.metropolitan(data, FOCAL)
    pairs = s.tournament(data["stage1b_summary"], data["stage1b_runs"])
    with mpl.rc_context(s.STYLE):
        for fig in (s.cross_scale(data, pairs, FOCAL, macro, series), s.climate(data, FOCAL, macro, series)):
            render_both_dpis(fig, monkeypatch)
            if fig.i == 1:
                assert fig.fig.axes[0].get_title(loc="left").endswith("Effect of clearance")
            if fig.i == 5:
                assert fig.fig.axes[5].get_legend() is None
            fig.fig.clear()


def test_omission_and_held_figure_input(inputs, tmp_path):
    manifest = figure_inputs(tmp_path, inputs)
    dest = tmp_path / "art"
    summary = s.read_json(inputs["stage1b_summary"])
    runs = s.ledger(tmp_path / "runs.csv")
    with pytest.raises(ValueError, match="19-arm"):
        s.tournament(dict(summary, arms=summary["arms"][:-1]), runs)
    with pytest.raises(ValueError, match="missing"):
        s.tournament(summary, runs[:-1])
    put(tmp_path, "causal.json", dict(gate_verdict="CENSORED_HOLD"))
    assert cli("build-source-data-and-figures", inputs_json=manifest, out_dir=dest) != 0
    assert not dest.exists()


def test_figure1_preserves_queued_trajectory_and_excludes_unqueued():
    rows = [dict(vehicle_id=vid, crossing_time_s=10., t_s=t, distance_m=5*(t-10), previously_queued=queued)
            for vid, queued in (("queued", True), ("moving", False)) for t in (8, 9, 10, 11)]
    tracks = s.crossing_tracks(rows, [], FOCAL)
    assert [r["relative_s"] for r in tracks] == [-2., -1., 0., 1.]
    assert {r["vehicle_id"] for r in tracks} == {"queued"}


def test_figure2_averages_paired_seeds_then_sites():
    sites = {}
    for cid, n, delta in (("a", 10, 8.5), ("b", 5, -12.5)):
        cells = {seed: {f"cell{i:02}_fixture": dict(catchment_complete_co2_kg=100+(delta if i == 5 else 0),
                                                   total_travel_time_s=500, queue_veh_s=300)
                        for i in range(1, 14)} for seed in range(n)}
        sites[cid] = dict(cells_by_seed=cells, n_pairs=n, temporal_counts=dict(
            gap_out_events=0, slot_loss_events=0, precedence_signal_before_queue=0, precedence_slot_before_queue=0))
    fig = s.mechanism(dict(per_site=sites))
    ax = fig.fig.axes[1]
    assert np.mean(ax.collections[0].get_offsets()[:, 1]) == pytest.approx(1.5)
    assert ax.lines[0].get_ydata()[0] == pytest.approx(-2.)
    fields, *rows = fig.book.worksheets[1].iter_rows(min_row=2, values_only=True)
    assert {r[fields.index("equal_site_mean_catchment_complete_co2_kg")]
            for r in rows if r[fields.index("cell")] == 5} == {-2.}


@pytest.mark.filterwarnings("error::UserWarning")
def test_figure3_no_observed_onset(tmp_path, monkeypatch):
    import matplotlib as mpl
    from matplotlib.colors import to_rgb

    demand = [.75, 1., 1.25]
    common = dict(demand=demand, collapse_probability=[0, 0, 0], d_crit_anal=None, d_crit_emp=None,
                  supported=False, unsupported_reason="no_observed_onset")
    slices = [dict(common, axis="epsilon", strategy=s.BASE, mode="static", corridor_id="chain3_static",
                   epsilon=e, p=0., d_zero_CO2=None, delta_co2_kg=[0, 0, 0]) for e in (.05, .1)]
    # The chain without a reversal still contributes to the high-penetration mean.
    for mode, length, low, high in (("actuated", 3, 1., .875), ("actuated", 6, 1.125, 1.),
                                    ("static", 3, .875, 1.125), ("static", 6, 1., None)):
        for p, zero in ((.25, low), (.75, high)):
            carbon = [8*(d-zero) for d in demand] if zero is not None else [-5, -3, -1]
            slices.append(dict(common, axis="penetration", strategy=FOCAL, mode=mode, p=p, epsilon=0.,
                               corridor_id=f"chain{length}_{mode}", d_zero_CO2=zero, delta_co2_kg=carbon))
    data = dict(stage2ab_summary=dict(boundary_gate=dict(slices=slices)), stage2c_table=stage2c()[1])
    with mpl.rc_context(s.STYLE):
        fig = s.boundary(data, FOCAL)
        assert_rendered_text_fits(fig, monkeypatch)
        fig.fig.set_dpi(300)
        assert_rendered_text_fits(fig, monkeypatch)
        b, c, d = (ax for ax in fig.fig.axes if ax.get_title(loc="left").startswith(("b ", "c ", "d ")))
        assert b.collections[0].colorbar.ax.get_ylim() == (0., 1.)
        assert c.get_title(loc="left").endswith("Carbon reversal by signal mode")
        assert d.get_title(loc="left").endswith("High-penetration carbon response")
        expected = []
        for mode, color, means in (("actuated", s.RED, [-1.5, .5, 2.5]), ("static", s.BLUE, [-4, -2, 0])):
            points = sorted(tuple(xy) for artist in c.collections
                            if np.allclose(artist.get_facecolors()[0, :3], to_rgb(color))
                            for xy in artist.get_offsets())
            assert points == sorted((100*r["p"], r["d_zero_CO2"]) for r in slices
                                    if r["mode"] == mode and r["d_zero_CO2"] is not None)
            line, = [line for line in d.lines if line.get_color() == color]
            assert line.get_xdata() == pytest.approx(demand)
            assert line.get_ydata() == pytest.approx(means)
            expected.extend((mode, .75, x, y) for x, y in zip(demand, means))
        fields, *rows = fig.book["Fig 3d"].iter_rows(min_row=2, values_only=True)
        columns = [fields.index(k) for k in ("mode", "p", "demand", "mean_delta_co2_kg")]
        assert sorted(tuple(row[j] for j in columns) for row in rows) == sorted(expected)
        fig.save(tmp_path)  # Includes the plotted-range checks.


@pytest.mark.parametrize("source", ["summary", "slice", "csv"])
def test_figure3_rejects_invalid_9999_kg_observation(source):
    line = dict(axis="penetration", strategy=FOCAL, corridor_id="c1", mode="actuated", p=1., epsilon=0.,
                demand=[1.], delta_co2_kg=[9999.], collapse_probability=[0])
    data = dict(stage2ab_summary=dict(boundary_gate=dict(slices=[line])))
    if source == "summary":
        line.update(supported=False, unsupported_reason="invalid_pair")
    elif source == "slice":
        line["valid_pair"] = False
    else:
        data["stage2a_surface_grid"] = [dict(valid_pair="False", delta_co2_kg="9999")]
    with pytest.raises(ValueError, match="Invalid Stage 2A/B surface pair"):
        s.boundary(data, FOCAL)


def test_figure3_incomplete_slice_requires_pair_evidence():
    summary = dict(boundary_gate=dict(slices=[dict(unsupported_reason="incomplete_demand_grid")]))
    with pytest.raises(ValueError, match="verify pairs"):
        s.surface_slices(summary)


def test_declared_effects_need_complete_controller_site_and_seed_panel(inputs, tmp_path):
    fleet = s.read_json(inputs["stage3b_summary"])
    rows = s.paired_effects(fleet, tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv",
                            tmp_path / "STAGE3B_EXPOSURE.csv", [])
    separate = tmp_path / "summary_only"
    separate.mkdir()
    inputs["stage3b_summary"] = put(separate, "fleet.json", dict(fleet, corridors=SITES, regime_effects=rows))
    assert cli("compute-sustainability-ledger", **inputs, n_draws=12) == 0
    for altered, reason in (
            ([r for r in rows if r["strategy"] == FOCAL], "controller families"),
            ([r for r in rows if r["strategy"] != "grg_h_v8"], "grg_h_v8"),
            (rows[:-1], "site or seed"),
            ([dict(r, corridor_id="foreign") if r["corridor_id"] == "s1" else r for r in rows], "catchment IDs")):
        put(separate, "fleet.json", dict(fleet, corridors=SITES, regime_effects=altered))
        assert cli("compute-sustainability-ledger", **inputs, n_draws=12) != 0
        assert reason in s.read_json(tmp_path / s.SUSTAINABILITY)["reason"]


def test_stage2c_predictions_require_exact_deployment_identities(inputs, tmp_path):
    summary, table = stage2c()
    for r in table:
        if r["strategy"] == "grg_v8":
            r["certified"] = r["corridor_id"].startswith("s")
    summary["policies"]["certified_grg_v8"].update(catchment_co2_delta_kg=-2.25, system_co2_delta_kg=-1.25)
    put(tmp_path, "decisions.csv", table)
    predictions = {"predictions_sha256": "upstream", "arms": {}}
    summary["locked_predictions_sha256"] = "upstream"
    for arm in s.CERTIFIED_ARMS:
        info = summary["policies"]["certified_" + arm]
        info.pop("certified_ids")
        predictions["arms"][arm] = dict(predictions={r["corridor_id"]: dict(certified=r["certified"])
                                                     for r in table if r["strategy"] == arm})
    put(tmp_path, "two.json", summary)
    inputs["stage2c_predictions"] = put(tmp_path, "predictions.json", predictions)
    assert cli("compute-sustainability-ledger", **inputs, n_draws=12) == 0
    effects = s.ledger(tmp_path / s.SUSTAINABILITY)["effects"]["certified_grg_v8"]
    assert [effects[r]["ice_g_km"] for r in s.REGIMES] == pytest.approx([-6., 0.])
    for r in table:
        if r["strategy"] == "grg_v8":
            r["certified"] = r["corridor_id"].startswith("v")
    assert sum(r["certified"] for r in table if r["strategy"] == "grg_v8") == 2
    # Even matching the aggregate carbon contrasts cannot validate a different set of sites.
    summary["policies"]["certified_grg_v8"].update(catchment_co2_delta_kg=4.75, system_co2_delta_kg=-.25)
    put(tmp_path, "two.json", summary)
    put(tmp_path, "decisions.csv", table)
    assert cli("compute-sustainability-ledger", **inputs, n_draws=12) != 0
    assert "certified site identities" in s.read_json(tmp_path / s.SUSTAINABILITY)["reason"]


def test_missing_stage2c_policy_and_counts_only_are_rejected():
    summary, table = stage2c()
    info = summary["policies"].pop("certified_grg_h_v8")
    with pytest.raises(ValueError, match="Missing Stage 2C policy"):
        s.certified_masks(summary, table, {})
    del info["certified_ids"]
    summary["policies"]["certified_grg_h_v8"] = info
    with pytest.raises(ValueError, match="predictions"):
        s.certified_masks(summary, table, {})


def test_selected_focal_controller_must_be_present(inputs, tmp_path):
    one = s.ledger(inputs["stage1b_summary"])
    del one["focal_arm"]
    put(tmp_path, "one.json", one)
    # The fixture's largest Stage 1B original is eco_mpc_v8, absent from the fleet panel.
    assert cli("compute-sustainability-ledger", **inputs, n_draws=12) != 0
    assert "eco_mpc_v8" in s.read_json(tmp_path / s.SUSTAINABILITY)["reason"]
    inputs["stage1c_summary"] = put(tmp_path, "causal.json", dict(focal_arm=FOCAL))
    assert cli("compute-sustainability-ledger", **inputs, n_draws=12) == 0
    assert s.ledger(tmp_path / s.SUSTAINABILITY)["focal_arm"] == FOCAL


def test_figure5_rejects_corrupt_cumulative_and_exposure_even_if_ordered(inputs, tmp_path):
    assert cli("compute-sustainability-ledger", **inputs, n_draws=25) == 0
    stage, rows = s.ledger(tmp_path / s.SUSTAINABILITY), s.ledger(tmp_path / s.PATHWAYS)
    rows.reverse()
    s.reconcile_pathways(stage, s.indexed(rows, "strategy", "grid", "ev", "year"))
    row = next(r for r in rows if r["year"] == "2044" and r["strategy"] == FOCAL)
    for field, shift in (("cumulative_mt", 1.), ("exposure_min_mt", -.1), ("exposure_max_mt", .1)):
        old = row[field]
        row[field] = float(old) + shift
        with pytest.raises(ValueError, match=field):
            s.climate(dict(stage4_ledger=stage, stage4_pathways=rows), FOCAL, [])
        row[field] = old


def native_fleet(tmp_path, *, include_ice=True, residual=0.):
    root = tmp_path / "original"
    root.mkdir()
    fleet = stage3b(tmp_path)
    rows = s.ledger(tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv")
    if not include_ice:
        del fleet["nominal_passenger_bev_shares"]["default"]
        rows = [r for r in rows if r["fleet_profile"] != "default"]
        fleet["conditions"] = [r for r in fleet["conditions"] if r["fleet_profile"] != "default"]
    for condition in fleet["conditions"]:
        if condition["strategy"] != s.BASE:
            condition["mean_delta_co2_kg"] += residual
    for row in rows:
        if row["strategy"] != s.BASE:
            for field in ("co2_kg", "delta_co2_kg"):
                row[field] = float(row[field]) + residual
        local = {k: float(row[k]) for k in ("co2_kg", "gross_elec_kwh", "regen_elec_kwh", "net_elec_kwh")}
        totals = {k: v*2 for k, v in local.items()}
        row.update({"system_" + k: v for k, v in totals.items()})
        profile, arm = row["fleet_profile"], row["strategy"]
        folder = "ice_only" if profile == "default" else profile
        path = root / "runs" / row["corridor_id"] / f"{folder}_c1.0_l0.5_n0.0"
        path.mkdir(parents=True, exist_ok=True)
        window = dict(start_s=0, end_s=45, reconciliation=dict(within_0_2_percent_v2=True),
                      service_ledger=dict(cohort_conservation_ok=True),
                      emissions_live=dict(catchment_total=local, system_total=totals),
                      mfd_anomalies_count=0, mfd_30s_series=[
                          dict(begin_s=a, t_s=b, P_veh_km_h=8000) for a, b in ((0, 30), (30, 45))])
        put(path, arm + "_seed" + row["seed"] + ".json", dict(strategy=arm, fleet_profile=profile,
            catchment_sha256=row["catchment_sha256"], seed=int(row["seed"]), complete_clearance=window))
    return fleet, put(root, "STAGE3B_ELECTRIFICATION_TABLE.csv", rows)


def test_system_numerators_reuse_catchment_distances_and_draws(inputs, tmp_path):
    # System contrasts double the catchment changes in this fixture. The two
    # untreated catchment distances differ, and native system distances are a third design.
    fleet, path = native_fleet(tmp_path, include_ice=False, residual=.075)
    inputs["stage3b_summary"] = put(path.parent, "fleet.json", fleet)
    inputs["stage3b_exposure"] = tmp_path / "STAGE3B_EXPOSURE.csv"
    assert cli("compute-sustainability-ledger", **inputs, n_draws=80) == 0
    stage = s.ledger(tmp_path / s.SUSTAINABILITY)
    system = stage["system_boundary_sensitivity"]
    assert system["effects"][FOCAL]["stable"]["ice_nonpc_g_km"] == pytest.approx(.75)
    fields = ("operational_mt", "cumulative_mt", "cumulative_ci025_mt", "cumulative_ci975_mt", "grid_twh")
    paths = s.indexed(s.ledger(tmp_path / s.PATHWAYS), "boundary", "strategy", "grid", "ev", "year")
    for (name, *key), row in paths.items():
        if name == "system":
            primary = paths[("catchment", *key)]
            for field in fields:
                assert float(row[field]) == pytest.approx(2 * float(primary[field]))
    for local, total in zip(stage["paired_contrasts"], system["paired_contrasts"], strict=True):
        for field in ("delta_cumulative_2050_mt", "ci025_mt", "ci975_mt"):
            assert total[field] == pytest.approx(2 * local[field])


def test_native_system_denominators(tmp_path):
    fleet, path = native_fleet(tmp_path)
    decisions = [dict(corridor_id=c, scalar_upper95=.7 if c.startswith("s") else .91) for c in SITES]
    effects = s.paired_effects(fleet, path, None, decisions)
    assert len(effects) == 4*2*4
    obs = next(r for r in effects if r["strategy"] == FOCAL and r["regime"] == "stable")
    assert obs["ice_g_km"] == pytest.approx(-4.)
    assert obs["bev_kwh_km"] == pytest.approx(-.04)
    with pytest.raises(ValueError, match="baseline pressure"):
        s.paired_effects(fleet, path, None, decisions[:-1])


@pytest.mark.parametrize("arm,zone", [(FOCAL, "system_total"), (FOCAL, "catchment_total"), (s.BASE, "system_total")])
def test_tampered_native_emissions_rejected(inputs, tmp_path, arm, zone):
    fleet, path = native_fleet(tmp_path)
    inputs["stage3b_summary"] = put(path.parent, "fleet.json", fleet)
    target = path.parent / "runs" / "s1" / "ice_only_c1.0_l0.5_n0.0" / f"{arm}_seed0.json"
    run = s.ledger(target)
    run["complete_clearance"]["emissions_live"][zone]["co2_kg"] = 130.
    put(target.parent, target.name, run)
    assert cli("compute-sustainability-ledger", **inputs, n_draws=10) != 0
    hold = s.read_json(tmp_path / s.SUSTAINABILITY)
    assert hold["verdict"] == "INTEGRITY_HOLD" and f"Native {zone} co2_kg mismatch" in hold["reason"]


def test_catchment_delta_tampering_with_unchanged_mean(inputs, tmp_path):
    path = tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv"
    rows = s.ledger(path)
    for r, delta in zip([r for r in rows if r["strategy"] == FOCAL][:2], (31, -31)):
        r["delta_co2_kg"] = float(r["delta_co2_kg"]) + delta
    put(tmp_path, path.name, rows)
    assert cli("compute-sustainability-ledger", **inputs, n_draws=10) != 0
    assert "Paired delta mismatch" in s.read_json(tmp_path / s.SUSTAINABILITY)["reason"]


def test_native_treatment_checked_even_with_external_distance(tmp_path):
    fleet, path = native_fleet(tmp_path)
    exposure_path = tmp_path / "STAGE3B_EXPOSURE.csv"
    folder = path.parent / "runs" / "s1" / "bev_only_c1.0_l0.5_n0.0"
    target = folder / "grg_h_v8_seed0.json"
    run = s.ledger(target)
    run["complete_clearance"]["emissions_live"]["system_total"]["co2_kg"] = 130.
    put(folder, target.name, run)
    with pytest.raises(ValueError, match="Native system_total co2_kg mismatch"):
        s.paired_effects(fleet, path, exposure_path, [])


@pytest.mark.parametrize("include_ice,residual", [(True, .075), (False, .075), (False, 0.)])
def test_native_berlin_interpolation_and_nonpassenger_tailpipe(inputs, tmp_path, include_ice, residual):
    fleet, path = native_fleet(tmp_path, include_ice=include_ice, residual=residual)
    fleet["activity"] = [dict(vkt_km=1e9, exposure="berlin", activation=1.,
                              bev_fraction=dict(low_ev=0., central_ev=.4, rapid_ev=1.))]
    inputs["stage3b_summary"] = put(path.parent, "fleet.json", fleet)
    assert cli("compute-sustainability-ledger", **inputs, n_draws=32) == 0
    output = s.ledger(tmp_path / s.SUSTAINABILITY)
    assert output["native_verification"]["stage3b"] == "VERIFIED_NATIVE"
    nonpc = 1000 * (2*residual) / 100
    for kind, pc in (("stable", -4.), ("vulnerable", 12.)):
        r = output["effects"][FOCAL][kind]
        assert r["ice_nonpc_g_km"] == pytest.approx(nonpc)
        assert r["ice_pc_g_km"] == pytest.approx(pc)
        assert r["ice_g_km"] == pytest.approx(pc + nonpc)
    for row in s.ledger(tmp_path / s.PATHWAYS):
        if row["strategy"] == FOCAL:
            f = float(row["bev_fraction"])
            assert float(row["tailpipe_mt"]) == pytest.approx(.001*(12*(1-f) + nonpc))
    assert {"certified_grg_v8", "certified_grg_h_v8"} <= output["effects"].keys()


def test_native_without_ice_or_stage2c(inputs, tmp_path):
    fleet, path = native_fleet(tmp_path, include_ice=False)
    inputs["stage3b_summary"] = put(path.parent, "fleet.json", fleet)
    del inputs["stage2c_summary"], inputs["stage2c_table"]
    assert cli("compute-sustainability-ledger", **inputs, n_draws=32) == 0
    result = s.ledger(tmp_path / s.SUSTAINABILITY)
    assert set(result["effects"]) == set(ARMS)
    assert result["effects"][FOCAL]["pooled"]["ice_pc_g_km"] == pytest.approx(4.)
    assert all(r["n_identified"] == 0 and r["omega_star_median"] is None for r in result["breakeven"])
    s.reconcile_pathways(result, s.indexed(s.ledger(tmp_path / s.PATHWAYS), "strategy", "grid", "ev", "year"))


def test_nonpositive_draws_remain_in_probability_bounds():
    samples = [np.array([[-1., 0, 0], [1., 0, 0], [-1., 0, 0]]), np.array([[1., 0, 0], [2., 0, 0], [0., 0, 0]])]
    result, = s.breakeven("example", samples, {"city": dict(n=3, omega_obs=.75)})
    assert result["n_draws"] == 3 and result["n_identified"] == 1
    assert result["identified_fraction"] == 1/3 and result["plug_in_omega_star"] is None
    assert result["probability_lower"] == 1/3 and result["probability_upper"] == 1
    assert result["n_exceed"] == 1


def test_region_specific_weights_and_bounds():
    vertices = {"A": dict(omega_obs=.2), "B": dict(omega_obs=.9)}
    fleet = dict(activity=[
        dict(exposure="A", vkt_km=1e9, activation=dict(stable=.5, vulnerable=1), eta=.85,
             bev_fraction=dict(central_ev=.1)),
        dict(exposure="B", vkt_km=3e9, activation=.4, eta=.95, bev_fraction=dict(central_ev=.9))])
    activity, _ = s.activity_table(fleet, vertices)
    effects = np.array([[-3., .01, 0], [6., -.02, 0]])
    draws = np.repeat(effects[:, None, :], 3, axis=1)
    specs = [dict(year=2025, grids={"grid": 100.}, fleets={"central_ev": .2})]
    row, = s.pathways("arm", effects, draws, vertices, activity, specs)
    tail = .001 * (.9*(-3*.4 + 6*.2) + .1*1.2*(-3*.1 + 6*.9))
    power = .1*(.4*.01 - .2*.02)/.85 + .9*1.2*(.1*.01 - .9*.02)/.95
    assert row["operational_mt"] == pytest.approx(tail + .1*power)
    assert row["exposure_min_mt"] == pytest.approx(row["operational_mt"])
    assert row["exposure_max_mt"] > row["operational_mt"]


def test_opposite_regional_energy_signs_do_not_cancel_the_charging_interval():
    vertices = {"A": dict(omega_obs=0.), "B": dict(omega_obs=1.)}
    fleet = dict(activity=[dict(exposure=c, vkt_km=1e9, activation=1., eta=eta)
                           for c, eta in (("A", .85), ("B", .95))])
    activity, _ = s.activity_table(fleet, vertices)
    effects = np.array([[0., .005, 0.], [0., -.005, 0.]])
    draws = effects[:, None, :] * np.linspace(.5, 1.5, 10000)[None, :, None]
    specs = [dict(year=2025, grids={"grid": 100.}, intensity_range=[-200., 150.], fleets={"ev": 1.})]
    row, = s.pathways("arm", effects, draws, vertices, activity, specs)
    extreme = .005*(1/.85 - 1/.95)*.1
    assert row["operational_mt"] == pytest.approx(.00006192, abs=1e-9)
    assert row["charging_min_mt"] == pytest.approx(-extreme)
    assert row["charging_max_mt"] == pytest.approx(extreme)
    assert row["operational_low_mt"] < row["operational_mt"] < row["operational_high_mt"]
    assert row["operational_low_mt"] == pytest.approx(-2*extreme*1.475)
    assert row["operational_high_mt"] == pytest.approx(2*extreme*1.475)


def test_signed_energy_exposure_and_cumulative_percentiles_use_joint_draws():
    vertices = {"A": dict(omega_obs=.2), "B": dict(omega_obs=.9)}
    fleet = dict(activity=[dict(exposure="A", vkt_km=1e9, activation=1., eta=.9)])
    activity, _ = s.activity_table(fleet, vertices)
    x = np.linspace(-1., 1., 10000)
    samples = np.array([[4*x, .03*x, .1+x], [-2*x, -.02*x, .3-x]]).transpose(0, 2, 1)
    specs = [dict(year=y, grids={"grid": g}, fleets={"ev": .5}) for y, g in ((2025, 100.), (2026, -100.))]
    rows = list(s.pathways("arm", samples.mean(axis=1), samples, vertices, activity, specs))
    cumulative = 0.
    for row, intensity in zip(rows, (100., -100.)):
        w = .5*(.8*.03*x - .2*.02*x)/.9
        stable = .001*(2*x + .1+x + intensity*.5*.03*x/.9)
        vulnerable = .001*(-x + .3-x - intensity*.5*.02*x/.9)
        observed = .8*stable + .2*vulnerable
        other = .1*stable + .9*vulnerable
        cumulative += observed
        for key, unit, draws in (("grid", "twh", w), ("bootstrap", "mt", observed),
                                 ("cumulative", "mt", cumulative), ("exposure_min", "mt", np.minimum(observed, other)),
                                 ("exposure_max", "mt", np.maximum(observed, other))):
            pair = [row[f"{key}_ci{q}_{unit}"] for q in ("025", "975")]
            assert pair == pytest.approx(np.percentile(draws, [2.5, 97.5]))
        assert row["grid_ci025_twh"] < 0 < row["grid_ci975_twh"]


def test_ice_disagreement_returns_failure_and_keeps_comparisons(tmp_path, monkeypatch):
    # Exercise the real comparison and CLI. Only the ICE direction differs.
    monkeypatch.setitem(sys.modules, "fastsim", type("Fixture", (), {"__version__": "3.fixture"}))
    monkeypatch.setattr(s, "_urban_cycles", lambda: {"baseline": [0.], "variant": [1.]})
    monkeypatch.setattr(s, "_fastsim_totals", lambda fs, v: dict(ice_co2_g=2+v[0], bev_net_wh=v[0]))
    monkeypatch.setattr(s, "_hbefa_totals", lambda v, lookup: dict(ice_co2_g=2-v[0], bev_net_wh=v[0]))
    assert cli("verify-fastsim-drive-cycles", out_dir=tmp_path) != 0
    result = s.read_json(tmp_path / "STAGE4_FASTSIM_VERIFICATION.json")
    assert result["verdict"] == "DIRECTIONAL_DISAGREEMENT"
    pair, = result["comparisons"]
    assert pair["bev_net_wh"]["sign_concordant"] and not pair["ice_co2_g"]["sign_concordant"]


def test_exact_hbefa_map_matches_standalone(tmp_path):
    pytest.importorskip("fastsim")
    classes = {}
    for car in s._HBEFA_CARS:
        output = tmp_path / "map.csv"
        subprocess.run(["emissionsMap", "-e", car, "--v-min", "0", "--v-max", "12", "--v-step", "2",
                        "--a-min", "-2", "--a-max", "2", "--a-step", "2",
                        "--s-min", "0", "--s-max", "0", "--s-step", "1", "-o", str(output)],
                       check=True, capture_output=True)
        grid = {}
        for line in output.read_text(encoding="ascii").splitlines():
            v, a, _, field, value = line.split(";")
            grid.setdefault(f"{float(v):.1f},{float(a):.1f}", {})[field] = float(value)
        classes[car] = dict(status="ok", grid=grid)
    path = put(tmp_path, "hbefa42_exact_emissions_map.json", dict(classes=classes))
    assert cli("verify-fastsim-drive-cycles", out_dir=tmp_path, hbefa_map=path) == 0
    result = s.ledger(tmp_path / "STAGE4_FASTSIM_VERIFICATION.json")
    for cycle in result["cycles"]:
        assert cycle["sumo"] == pytest.approx(s._hbefa_totals(cycle["speed_mps"], None))


@pytest.mark.parametrize("stage", ["1B", "1B with runs", "2C"])
@pytest.mark.parametrize("zone", ["catchment_total", "system_total"])
def test_native_stage1b_stage2c_treatment_reconciliation(tmp_path, stage, zone):
    site, arm = "site", "grg_v8"
    folder = tmp_path / "runs" / site
    folder.mkdir(parents=True)
    seeds = list(range(2001, 2006))
    target = dict(n_pairs=5, max_paired_delta_kg=-1, catchment_complete=dict(equal_corridor_mean=-1),
                  system_complete=dict(equal_corridor_mean=2))
    summary = dict(arms=[s.BASE, arm], corridors=[site], seeds=seeds, pairwise={arm: {s.BASE: target}})
    rows = []
    for strategy, seed in itertools.product(summary["arms"], seeds):
        identity = dict(strategy=strategy, corridor_id=site, seed=seed, catchment_sha256=site)
        c, sys_mass = (100, 150) if strategy == s.BASE else (99, 152)
        totals = dict(catchment_total=dict(co2_kg=c), system_total=dict(co2_kg=sys_mass))
        put(folder, f"{strategy}_seed{seed}.json", dict(identity, complete_clearance=dict(emissions_live=totals)))
        rows.append(dict(identity, complete_clearance_catchment_total_co2_kg=c,
                         complete_clearance_system_total_co2_kg=sys_mass))
    args = {}
    if stage == "2C":
        args["decisions"] = [dict(strategy=arm, corridor_id=site, catchment_complete=-1, system_complete=2)]
    elif stage == "1B with runs":
        args["runs"] = rows
    assert s.verify_native_co2(None, summary, **args) == UNCHECKED
    receipt = s.verify_native_co2(tmp_path, summary, **args)
    assert receipt == dict(status="VERIFIED_NATIVE", n_distinct_native_runs=10, n_pairs_checked=5, root=str(tmp_path))
    if stage == "2C":
        for seed in seeds:
            other = s.ledger(folder / f"{arm}_seed{seed}.json")
            put(folder, f"grg_h_v8_seed{seed}.json", dict(other, strategy="grg_h_v8"))
        decisions = args["decisions"] + [dict(args["decisions"][0], strategy="grg_h_v8")]
        shared = s.verify_native_co2(tmp_path, summary, decisions)
        assert shared["n_pairs_checked"] == 10 and shared["n_distinct_native_runs"] == 15
    path = folder / f"{arm}_seed2001.json"
    run = s.ledger(path)
    run["complete_clearance"]["emissions_live"][zone]["co2_kg"] = 130
    put(folder, path.name, run)
    with pytest.raises(ValueError, match="CO2 mismatch|pairwise ledger mismatch"):
        s.verify_native_co2(tmp_path, summary, **args)


def test_tournament_checks_stored_pair_and_frozen_catchment():
    summary, rows = stage1()
    row = next(r for r in rows if r["strategy"] == FOCAL)
    row["delta_co2_kg"] = 130
    with pytest.raises(ValueError, match="CO2 delta mismatch"):
        s.tournament(summary, rows)
    del row["delta_co2_kg"]
    summary["catchment_sha256_by_corridor"] = {row["corridor_id"]: "wrong"}
    with pytest.raises(ValueError, match="Unmatched Stage 1B"):
        s.tournament(summary, rows)

