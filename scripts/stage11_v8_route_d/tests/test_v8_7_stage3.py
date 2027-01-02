"""Stage 3A scored safety events, legacy records and metropolitan reporting."""
import gzip
import hashlib
import itertools
import json
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.stage11_v8_route_d import v8_7_stage3_matsim_and_bev as s
from scripts.stage11_v8_route_d import v8_8_stage4_sustainability_and_figures as stage4
from scripts.stage11_v8_route_d.tests.test_v8_7_matsim_and_bev import (
    LINKS, city, cli, csv_rows, fleet_result, micro_totals, readback,
)

FOCAL = "glidepath_ead_v8"
EVENTS = dict(collisions_total=1, teleports_total=1)
ZERO = dict(collisions_total=0, teleports_total=0)
CFG = dict(scoring_start_s=s.START, scoring_end_s=s.END, clearance_end_s=30600, step_length=.5,
           expected_catchment_sha256="matched", fleet_profile=s.FLEET, compliance=1., speed_noise_mps=0.,
           accounting_version=s.runner.ACCOUNTING_VERSION)


@pytest.fixture
def scored_run():
    cfg = dict(CFG, strategy=FOCAL, seed=1001)
    run = fleet_result(cfg, due=100, co2=13.)
    run["clearance_actual_end_s"] = 29900
    run["fixed_window"]["Q_x"] = {"in": 100}
    for part in (run, run["fixed_window"], run["complete_clearance"]):
        part["service_ledger"].update(EVENTS, bus_co2_kg=0.)
    return cfg, run


@pytest.mark.parametrize("fault,reason", [
    ("no_eco", "Unsafe no_eco baseline"), ("warmup", "warmup_collisions_total"),
    ("cohort", "cohort conservation"), ("tripinfo", "live vehicle accounting"),
    ("version", "ACCOUNTING_V2"), ("error", "excessive fixed_window relative error"),
])
def test_live_integrity_holds(scored_run, fault, reason):
    cfg, run = scored_run
    if fault == "no_eco":
        cfg["strategy"] = run["strategy"] = "no_eco"
    elif fault == "warmup":
        run["service_ledger"]["warmup_collisions_total"] = 1
    elif fault == "cohort":
        run["service_ledger"]["cohort_conservation_ok"] = False
    elif fault == "tripinfo":
        run["tripinfo_conservation"]["missing_tripinfo"] = 1
    elif fault == "version":
        run["fixed_window"]["reconciliation"]["within_0_2_percent_v2"] = False
    else:
        run["fixed_window"]["reconciliation"]["co2_rel_error_v2"] = .0021
    with patch.object(s, "importlib") as imports, pytest.raises(ValueError, match=reason):
        imports.util.module_from_spec.return_value.run_v8_simulation.return_value = run
        s._live_bins(cfg)


@pytest.fixture
def no_eco_micro(scored_run):
    cfg, run = scored_run
    cfg["strategy"] = run["strategy"] = "no_eco"
    lanes = {"in_0"}
    mask = dict(core_lanes=lanes, core_internal_lanes=set(), catchment_ring_lanes=set(),
                catchment_1c_lanes=lanes, catchment_2c_lanes=lanes, catchment_3c_lanes=lanes,
                catchment_2c_edges={"in"}, lane_edges={"in_0": "in"}, split_edges=[])

    def simulate(config):
        ledger = worker.LiveLedger(config, mask, Mock())
        names = ledger.windows(27612.5)
        ledger._record_movement(names, [("in_0", 1.)], (13e6, 100., 200., 300., 250.), 5.)
        ledger._record_movement(names, [("in_0", 1.)], (0., 0., 0., 0., -500.), 5.)
        traffic = Path(config["extra_additional_files"][0]).with_name("lane.xml")
        traffic.write_text('<data><lane id="in_0" sampledSeconds="10" speed="5" left="100" arrived="0"/></data>')
        return run

    with patch.object(s, "importlib") as imports, patch.object(s, "scaled_schedule"):
        worker = imports.util.module_from_spec.return_value
        worker.run_v8_simulation.side_effect = simulate
        yield run, lambda alpha: s.run_micro(cfg, mask, alpha)


def test_no_eco_scored_events_follow_rounded_demand(no_eco_micro):
    _, observe = no_eco_micro
    for alpha in (1., .99996):
        with pytest.raises(ValueError, match="Unsafe no_eco baseline"):
            observe(alpha)
    result = observe(.991)
    assert result["cleared"] is True and result["safety_ok"] is False
    assert result["safety_events"] == EVENTS


@pytest.mark.parametrize("section,key,value,reason", [
    ("service_ledger", "warmup_collisions_total", 1, "warmup_collisions_total"),
    ("service_ledger", "warmup_teleports_total", 1, "warmup_teleports_total"),
    ("service_ledger", "cohort_conservation_ok", False, "cohort conservation"),
    ("tripinfo_conservation", "missing_tripinfo", 1, "live vehicle accounting"),
    ("fixed_window.reconciliation", "within_0_2_percent_v2", False, "ACCOUNTING_V2"),
    ("complete_clearance.reconciliation", "co2_rel_error_v2", .0021, "excessive complete_clearance"),
    ("fixed_window.emissions_live.catchment_total", "co2_kg", 14., "time series mismatch"),
    ("complete_clearance.service_ledger", "bus_co2_kg", 1., "Bus CO2 disagrees"),
])
def test_scaled_no_eco_integrity_holds(no_eco_micro, section, key, value, reason):
    record, observe = no_eco_micro
    for part in section.split("."):
        record = record[part]
    record[key] = value
    with pytest.raises(ValueError, match=reason):
        observe(.991)


@pytest.mark.parametrize("strategy,mode", [("no_eco", s.CLOSED), (s.SHAM, s.SHAM), (FOCAL, s.CLOSED)])
def test_untreated_and_first_pass_reject_cached_events(strategy, mode):
    legacy = micro_totals()
    legacy["service"].update(EVENTS)
    with pytest.raises(ValueError, match="Unsafe Stage 3A no_eco"):
        s.couple("R", strategy, mode, 1002, city()["demand"], lambda *_: legacy, lambda *_: city())


def test_scaled_reference_panel(tmp_path):
    strategy = "grg_v8"
    cache = s.MicroCache(CFG, tmp_path / "micro")
    for arm, seed, alpha in itertools.product(("no_eco", strategy), s.SEEDS, (1., .991, .9874)):
        result = dict(micro_totals(), alpha=alpha)
        if arm == "no_eco" and alpha != 1.:
            result["service"].update(EVENTS)
        s._write(cache.folder / f"{arm}_{alpha:.4f}_{seed}.json",
                 dict(config=dict(CFG, strategy=arm, seed=seed), result=result))

    cases = [(s.CLOSED, "no_eco"), (s.SHAM, s.SHAM), (s.DISABLED, "no_eco"),
             (s.CLOSED, strategy), (s.ONE_WAY, strategy), (s.DISABLED, strategy)]
    for (mode, arm), beh, seed in itertools.product(cases, s.BEHAVIORS, s.SEEDS):
        target = (mode, arm, seed) == (s.CLOSED, strategy, 1002) and beh in ("R", "A")

        def macro(k, *_):
            if target:
                return city(98.74 if beh == "A" else (99.1 if k == 0 else 100))
            return city()

        item = s.couple(beh, arm, mode, seed, city()["demand"], cache, macro)
        if target:
            trace = item["trace"]
            assert item["converged_strict"] and all(p["sumo_safety_ok"] for p in trace)
            assert [p["base_safety_events"] for p in trace] == [ZERO, EVENTS, EVENTS if beh == "A" else ZERO]
            assert [p["base_safety_ok"] for p in trace] == [True, False, beh == "R"]
        else:
            for point in item["trace"]:
                point.pop("base_safety_ok", None)
                point.pop("base_safety_events", None)
        s._write(s._arm_path(tmp_path, beh, mode, arm, seed),
                 dict(item, identity=dict(micro_cfg=CFG), metro_seed=seed + (1000000 if mode == s.SHAM else 0)))

    isolated = tmp_path / "isolated.csv"
    s._csv(isolated, [dict(strategy=strategy, seed=seed, bin_15m=i, delta_i_kg=-1.)
                      for seed, i in itertools.product(s.SEEDS, s.PEAK)])
    args = ("evaluate-stage3a", "--out-root", tmp_path, "--strategies", strategy, "--isolated-deltas", isolated)
    report = tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json"
    assert cli(*args) == 0
    summary = s._read(report)
    assert summary["status"] == "COMPLETE" and summary["safety_ok"] is False
    assert all(r["sumo_safety_ok"] and r["sumo_safety_events"] == ZERO for r in summary["service"])
    unsafe = {r["behavior"]: r["base_safety_events"] for r in summary["service"] if not r["base_safety_ok"]}
    assert unsafe == {"R": EVENTS, "A": dict(collisions_total=2, teleports_total=2)}
    for r in summary["horizons"]:
        if r["strategy"] == strategy and r["coupling_mode"] == s.CLOSED and r["seed"] == 1002:
            assert r["sham_comparison_eligible"] is (r["behavior"] not in unsafe)
    assert all(r["base_safety_events"] == ZERO for r in summary["service"] if r["base_safety_ok"])
    assert summary["scaled_base_safety_events_by_arm"] == {
        "no_eco": dict(ZERO, n_unsafe_arms=0), s.SHAM: dict(ZERO, n_unsafe_arms=0),
        strategy: dict(collisions_total=3, teleports_total=3, n_unsafe_arms=2)}

    baseline = s._arm_path(tmp_path, "R", s.CLOSED, "no_eco", 1002)
    item = s._read(baseline)
    item["trace"][0].update(base_safety_events=EVENTS, base_safety_ok=False)
    s._write(baseline, item)
    assert cli(*args) == 1
    assert s._read(report)["status"] == "INTEGRITY_HOLD"


def test_scored_treatment_and_legacy_panel(tmp_path, scored_run):
    cfg, run = scored_run
    lanes = {"in_0", "out_0"}
    mask = dict(core_lanes={"in_0"}, core_internal_lanes=set(), catchment_ring_lanes={"out_0"},
                catchment_1c_lanes=lanes, catchment_2c_lanes=lanes, catchment_3c_lanes=lanes,
                catchment_2c_edges={"in", "out"}, lane_edges={"in_0": "in", "out_0": "out"}, split_edges=[])

    def simulate(config):
        # Post the fixture's signed energy and CO2 through the actual timed ledger.
        ledger = worker.LiveLedger(config, mask, Mock())
        names = ledger.windows(27612.5)
        ledger._record_movement(names, [("in_0", 1.)], (13e6, 100., 200., 300., 250.), 5.)
        ledger._record_movement(names, [("in_0", 1.)], (0., 0., 0., 0., -500.), 5.)
        traffic = Path(config["extra_additional_files"][0]).with_name("lane.xml")
        traffic.write_text("<data>" + "".join(
            f'<lane id="{lane}" sampledSeconds="10" speed="5" left="100" arrived="0"/>' for lane in lanes
        ) + "</data>")
        return run

    with patch.object(s, "importlib") as imports, patch.object(s, "scaled_schedule"):
        worker = imports.util.module_from_spec.return_value
        worker.run_v8_simulation.side_effect = simulate
        observed = s.run_micro(cfg, mask, 1.005)
    assert observed["safety_ok"] is False and observed["safety_events"] == EVENTS

    # Only the final A pass at the changed demand has a new treatment record.
    cache = s.MicroCache(CFG, tmp_path / "micro")
    for arm, seed, alpha in itertools.product(("no_eco", FOCAL), s.SEEDS, (1., 1.005)):
        result = dict(micro_totals(), alpha=alpha)
        result["service"].update(ZERO)
        if (arm, seed, alpha) == (FOCAL, 1001, 1.005):
            result = observed
        s._write(cache.folder / f"{arm}_{alpha:.4f}_{seed}.json",
                 dict(config=dict(CFG, strategy=arm, seed=seed), result=result))
    cases = [(s.CLOSED, "no_eco"), (s.SHAM, s.SHAM), (s.DISABLED, "no_eco"),
             (s.CLOSED, FOCAL), (s.ONE_WAY, FOCAL), (s.DISABLED, FOCAL)]
    for (mode, arm), beh, seed in itertools.product(cases, s.BEHAVIORS, s.SEEDS):
        target = (mode, arm, beh, seed) == (s.CLOSED, FOCAL, "A", 1001)
        item = s.couple(beh, arm, mode, seed, city()["demand"], cache,
                        lambda k, *_: city(100.5 if target and k else 100))
        if target:
            assert item["micro_metrics"]["safety_ok"] is False
            assert item["micro_metrics"]["safety_events"] == EVENTS
            assert [p["sumo_safety_ok"] for p in item["trace"]] == [True, True, False]
            assert [p["sumo_safety_events"] for p in item["trace"]] == [ZERO, ZERO, EVENTS]
        else:
            for point in item["trace"]:
                del point["sumo_safety_ok"], point["sumo_safety_events"]
        s._write(s._arm_path(tmp_path, beh, mode, arm, seed),
                 dict(item, identity=dict(micro_cfg=CFG), metro_seed=seed + (1000000 if mode == s.SHAM else 0)))
    isolated = tmp_path / "isolated.csv"
    s._csv(isolated, [dict(strategy=FOCAL, seed=seed, bin_15m=i, delta_i_kg=-1.)
                      for seed, i in itertools.product(s.SEEDS, s.PEAK)])
    args = ("evaluate-stage3a", "--out-root", tmp_path, "--strategies", FOCAL, "--isolated-deltas", isolated)
    assert cli(*args) == 0
    summary = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
    assert summary["status"] == "COMPLETE" and summary["safety_ok"] is False
    unsafe = [r for r in summary["service"] if not r["sumo_safety_ok"]]
    assert len(unsafe) == 1 and unsafe[0]["sumo_safety_events"] == EVENTS
    peak, = [r for r in summary["horizons"] if r["strategy"] == FOCAL and r["coupling_mode"] == s.CLOSED
             and r["behavior"] == "A" and r["seed"] == 1001 and r["horizon"] == "peak" and r["pt_g_pkm"] == 0]
    assert peak["exceeds_sham_noise"] is peak["raw_exceeds_sham_limit"] is True
    assert peak["sham_comparison_eligible"] is False and peak["sham_decision"] is None
    assert summary["safety_events_by_arm"] == {
        "no_eco": dict(ZERO, n_unsafe_arms=0), s.SHAM: dict(ZERO, n_unsafe_arms=0),
        FOCAL: dict(EVENTS, n_unsafe_arms=1)}
    series = csv_rows(tmp_path / "STAGE3A_15MIN_TRAJECTORIES.csv")
    rows, _ = stage4.metropolitan(dict(stage3a_summary=summary, stage3a_series=series), FOCAL)
    assert next(r for r in rows if r["seed"] == 1001)["delta_a_kg"] == 1.

    baseline = s._arm_path(tmp_path, "F", s.CLOSED, "no_eco", 1001)
    item = s._read(baseline)
    item["micro_metrics"]["service"]["collisions_total"] = 1
    s._write(baseline, item)
    assert cli(*args) == 1
    held = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
    assert held["status"] == "INTEGRITY_HOLD" and "Unsafe Stage 3A no_eco" in held["reason"]


def test_legacy_service_and_pass_totals():
    legacy = micro_totals()
    legacy["service"].update(EVENTS)
    item = s.couple("R", FOCAL, s.CLOSED, 1001, city()["demand"],
                    lambda arm, *_: legacy if arm == FOCAL else micro_totals(), lambda *_: city())
    assert s._arm_safety_events(item) == dict(collisions_total=3, teleports_total=3)
    for point in item["trace"]:
        del point["sumo_safety_events"], point["sumo_safety_ok"]
    assert s._arm_safety_events(item) == EVENTS


WARMUP = dict(warmup_collisions_total=1, warmup_teleports_total=1)
NO_WARMUP = dict(warmup_collisions_total=0, warmup_teleports_total=0)


def test_warmup_audit_requires_separate_opt_in(scored_run):
    cfg, run = scored_run
    for part in (run, run["fixed_window"], run["complete_clearance"]):
        part["service_ledger"]["warmup_collisions_total"] = 1
    with pytest.raises(ValueError, match="warmup_collisions_total"):
        s.audit_v8_run(run, cfg)
    with pytest.raises(ValueError, match="warmup_collisions_total"):
        s.audit_v8_run(run, cfg, allow_scaled_no_eco_events=True)
    assert s.audit_v8_run(run, cfg, allow_scaled_warmup_events=True) == dict(EVENTS, warmup_collisions_total=1)
    cfg["strategy"] = run["strategy"] = "no_eco"
    with pytest.raises(ValueError, match="Unsafe no_eco baseline"):
        s.audit_v8_run(run, cfg, allow_scaled_warmup_events=True)


@pytest.mark.parametrize("count", [-1, True, 1.0])
def test_scaled_warmup_requires_nonnegative_integers(scored_run, count):
    cfg, run = scored_run
    run["service_ledger"]["warmup_teleports_total"] = count
    with pytest.raises(ValueError, match="warmup_teleports_total"):
        s.audit_v8_run(run, cfg, allow_scaled_warmup_events=True)


@pytest.mark.parametrize("strategy", ["no_eco", "grg_v8"])
def test_micro_warmup_follows_rounded_demand(scored_run, no_eco_micro, strategy):
    cfg, run = scored_run
    _, observe = no_eco_micro
    cfg["strategy"] = run["strategy"] = strategy
    run["service_ledger"].update(ZERO, **WARMUP)
    for name in s.runner.WINDOWS:
        ledger = run[name]["service_ledger"]
        ledger.update(ZERO)
        for k in WARMUP:
            del ledger[k]  # The live runner stores the pre-scoring snapshot on the system only.
    for alpha in (1., .99996, 1.00004):
        with pytest.raises(ValueError, match="warmup_collisions_total"):
            observe(alpha)
    for alpha in (1.0019, .991):
        result = observe(alpha)
        assert result["safety_events"] == ZERO and result["warmup_safety_events"] == WARMUP
        assert result["safety_ok"] is False


@pytest.mark.parametrize("strategy,mode", [("no_eco", s.CLOSED), (s.SHAM, s.SHAM), (FOCAL, s.CLOSED)])
def test_unscaled_warmup_rejected_in_cache_and_trace(strategy, mode):
    def micro(arm, *_):
        result = micro_totals()
        if arm == ("no_eco" if mode == s.SHAM else strategy):
            result["warmup_safety_events"] = WARMUP
        return result

    with pytest.raises(ValueError, match="Unsafe Stage 3A"):
        s.couple("R", strategy, mode, 1001, city()["demand"], micro, lambda *_: city())
    item = s.couple("R", strategy, mode, 1001, city()["demand"], lambda *_: micro_totals(), lambda *_: city())
    for key in ("sumo_warmup_safety_events", "base_warmup_safety_events"):
        item["trace"][0][key] = WARMUP
        source = strategy if key == "sumo_warmup_safety_events" else "no_eco"
        with pytest.raises(ValueError, match=f"Unsafe Stage 3A {source}"):
            s._arm_safety_events(item)
        item["trace"][0][key] = NO_WARMUP


def test_scaled_warmup_and_legacy_panel(tmp_path):
    strategy = "grg_v8"
    cache = s.MicroCache(CFG, tmp_path / "micro")
    reference = dict(NO_WARMUP, warmup_teleports_total=1)
    for arm, seed, alpha in itertools.product(("no_eco", strategy), s.SEEDS, (1., 1.0019)):
        result = dict(micro_totals(), alpha=alpha)
        if alpha != 1.:
            result["warmup_safety_events"] = reference if arm == "no_eco" else WARMUP
        s._write(cache.folder / f"{arm}_{alpha:.4f}_{seed}.json",
                 dict(config=dict(CFG, strategy=arm, seed=seed), result=result))
    assert cache("no_eco", 1., 1001)["warmup_safety_events"] == NO_WARMUP

    cases = [(s.CLOSED, "no_eco"), (s.SHAM, s.SHAM), (s.DISABLED, "no_eco"),
             (s.CLOSED, strategy), (s.ONE_WAY, strategy), (s.DISABLED, strategy)]
    for (mode, arm), beh, seed in itertools.product(cases, s.BEHAVIORS, s.SEEDS):
        target = (mode, arm, beh, seed) == (s.CLOSED, strategy, "A", 1001)
        item = s.couple(beh, arm, mode, seed, city()["demand"], cache,
                        lambda k, *_: city(100.19 if target and k == 0 else 100))
        if target:
            first, second, last = item["trace"]
            assert second["alpha_sumo"] == 1.0019
            assert second["sumo_warmup_safety_events"] == WARMUP
            assert second["base_warmup_safety_events"] == reference
            for side in ("sumo", "base"):
                assert [p[f"{side}_safety_ok"] for p in (first, second, last)] == [True, False, True]
        else:
            for point in item["trace"]:
                point.pop("sumo_warmup_safety_events")
                point.pop("base_warmup_safety_events", None)
            if item["micro_metrics"]:
                del item["micro_metrics"]["warmup_safety_events"]
        s._write(s._arm_path(tmp_path, beh, mode, arm, seed),
                 dict(item, identity=dict(micro_cfg=CFG), metro_seed=seed + (1000000 if mode == s.SHAM else 0)))

    isolated = tmp_path / "isolated.csv"
    s._csv(isolated, [dict(strategy=strategy, seed=seed, bin_15m=i, delta_i_kg=-1.)
                      for seed, i in itertools.product(s.SEEDS, s.PEAK)])
    assert cli("evaluate-stage3a", "--out-root", tmp_path, "--strategies", strategy, "--isolated-deltas", isolated) == 0
    summary = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
    assert summary["status"] == "COMPLETE" and summary["safety_ok"] is False
    row, = [r for r in summary["service"] if not r["sumo_safety_ok"] or not r["base_safety_ok"]]
    assert row["sumo_safety_ok"] is False and row["base_safety_ok"] is False
    assert row["sumo_warmup_safety_events"] == WARMUP and row["base_warmup_safety_events"] == reference
    assert row["sumo_safety_events"] == row["base_safety_events"] == ZERO
    assert summary["scaled_warmup_safety_events_by_arm"] == {
        "no_eco": dict(NO_WARMUP, n_unsafe_arms=0), s.SHAM: dict(NO_WARMUP, n_unsafe_arms=0),
        strategy: dict(warmup_collisions_total=1, warmup_teleports_total=2, n_unsafe_arms=1)}


def collapsed_micro(unfinished=3):
    sim = micro_totals(mass=13., flow=80)
    sim["cleared"] = False
    sim["service"].update(cohort_arrived=100 - unfinished, unfinished_running_end=unfinished)
    return sim


@pytest.fixture
def macro_case(tmp_path, monkeypatch):
    args = s.argparse.Namespace(behavior="R", coupling_mode=s.CLOSED, iterations=20, threads=1,
                                java_bin="java", xmx_gb=1, matsim_jar=tmp_path / "berlin.jar")
    offline = dict(source_config="config.xml", inputs={"network.inputNetworkFile": str(tmp_path / "net.xml")})
    identity = dict(cordon_map_sha256="map", micro_cfg=CFG, iterations=20, hbefa_map="hbefa.json", inputs=offline)
    accountant = s.argparse.Namespace(emissions=lambda df: [df.sum_tt_s.to_numpy()] * 4)

    def java(cmd, **kwargs):
        out = Path(cmd[cmd.index("--output") + 1])
        out.mkdir()
        data = readback()
        xml = out.parent / "networkChangeEvents.xml"
        if xml.is_file():
            event = s.ET.parse(xml).getroot()[0]
            for node, field in zip(event[1:], ("capacity_veh_h", "freespeed_mps")):
                data["links"]["L"][field][1:3] = [float(node.get("value"))] * 2
        else:
            data.update(links={}, time_variant_network=False)
        s._write(out / "nce_readback_verification.json", data)
        s._write(out / "final_system_metrics.json",
                 dict(iteration=int(cmd[cmd.index("--iterations") + 1]),
                      behavior_combination=cmd[cmd.index("--behavior-combination") + 1],
                      n_link_15min_records=1, n_link_hour_records=1, pt_pkm_15min=[0.] * 144))
        for kind, column, index in (("15min", "bin_15m", 28), ("hourly", "hour", 7)):
            with gzip.open(out / f"final_link_{kind}_car.csv.gz", "wt") as stream:
                stream.write(f"link_id,{column},count,sum_tt_s\nL,{index},10,100\n")

    monkeypatch.setattr(s.subprocess, "run", Mock(side_effect=java))
    return dict(args=args, offline=offline, classes=tmp_path, links=LINKS, accountant=accountant,
                directory=tmp_path / "pass_1", seed=1001, fc=.5, fv=.75, identity=identity)


def test_macro_pass_cache_hit(macro_case):
    first = s._macro_pass(**macro_case)
    cached = s._read(macro_case["directory"] / "macro_pass_cache.json")
    payload = dict(identity=macro_case["identity"], behavior="R", coupling_mode=s.CLOSED, metro_seed=1001,
                   fc="0.5", fv="0.75", expected_nce={"L": dict(capacity=1800., freespeed=12., fc=.5, fv=.75)})
    key = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert cached == dict(pass_key=key, city=first)
    macro_case["identity"] = dict(reversed(macro_case["identity"].items()))
    with patch.object(s, "macro_totals") as totals:
        assert s._macro_pass(**macro_case) == first
        totals.assert_not_called()
    s.subprocess.run.assert_called_once()


@pytest.mark.parametrize("field", ["fc", "fv", "seed", "identity"])
def test_macro_pass_key_mismatch_reruns_even_with_complete_outputs(macro_case, field):
    s._macro_pass(**macro_case)
    marker = macro_case["directory"] / "stale"
    marker.touch()
    if field == "identity":
        macro_case[field]["micro_cfg"] = dict(CFG, warmup_s=1200)
    else:
        # A change within NCE readback tolerance must still invalidate the exact key.
        macro_case[field] += 1 if field == "seed" else 1e-9
    s._macro_pass(**macro_case)
    assert s.subprocess.run.call_count == 2 and not marker.exists()


@pytest.mark.parametrize("behavior,mode", [("R", s.CLOSED), ("F", s.DISABLED), ("A", s.SHAM)])
def test_macro_pass_recovers_completed_simulation(macro_case, behavior, mode):
    macro_case["args"].behavior = behavior
    macro_case["args"].coupling_mode = mode
    identity = macro_case.pop("identity")
    original = s._macro_pass(**macro_case)
    cache = macro_case["directory"] / "macro_pass_cache.json"
    assert not cache.exists()
    s.subprocess.run.reset_mock()
    recovered = s._macro_pass(**macro_case, identity=identity)
    s.subprocess.run.assert_not_called()
    assert recovered == original == s._read(cache)["city"]
    assert recovered["service"]["iteration"] == (0 if behavior == "F" else 20)
    assert recovered["demand"] == {"core": 100.}


@pytest.mark.parametrize("fault", ["unreadable", "readback", "iteration", "behavior", "hourly"])
def test_invalid_macro_cache_forces_fresh_pass(macro_case, fault):
    original = s._macro_pass(**macro_case)
    cache = macro_case["directory"] / "macro_pass_cache.json"
    data = s._read(cache)
    metrics = data["city"]["service"]
    if fault == "readback":
        data["city"]["nce_readback_ok"] = False
    elif fault == "iteration":
        metrics["iteration"] -= 1
    elif fault == "behavior":
        metrics["behavior_combination"] = s.BEHAVIORS["F"]
    elif fault == "hourly":
        del metrics["n_link_hour_records"]
    cache.write_text("{" if fault == "unreadable" else json.dumps(data), encoding="utf-8")
    assert s._macro_pass(**macro_case) == original
    assert s.subprocess.run.call_count == 2


def test_requeue_reuses_only_completed_pass(tmp_path, monkeypatch, macro_case):
    mapping = dict(links=LINKS, controlled_edges=["in"], sumo_net_xml="net.xml", catchment_sha256="matched")
    mapping["cordon_map_sha256"] = s._map_sha(mapping)
    s._write(tmp_path / "map.json", mapping)
    monkeypatch.setattr(s, "_berlin_inputs", lambda *_: macro_case["offline"])
    monkeypatch.setattr(s, "compile_cordon", lambda *_: None)
    monkeypatch.setattr(s, "HBEFA42", lambda *_: macro_case["accountant"])
    monkeypatch.setattr(s, "MicroCache", lambda *_: lambda *_: micro_totals())
    args = macro_case["args"]
    vars(args).update(out_root=tmp_path, cordon_map=tmp_path / "map.json", strategy="no_eco", seeds=[1001],
                      hbefa_map=tmp_path / "map.json", sumocfg=tmp_path / "sumo.cfg", sumo_bin=None,
                      clearance_end_s=30600, warmup_s=1800)
    s.run_cordon_arm(args)
    args.strategy = FOCAL
    target = s._arm_path(tmp_path, "R", s.CLOSED, FOCAL, 1001)
    first, second = (target.parent / name for name in ("pass_1", "pass_2"))
    java = s.subprocess.run.side_effect
    launches = []

    def interrupted(cmd, **kwargs):
        out = Path(cmd[cmd.index("--output") + 1])
        launches.append(out.parent.name)
        if out.parent == second and launches.count("pass_2") == 1:
            out.mkdir()
            (out / "nce_readback_verification.json").write_text("{", encoding="utf-8")
            raise OSError(12, "Cannot allocate memory")
        java(cmd, **kwargs)

    s.subprocess.run.side_effect = interrupted
    with pytest.raises(OSError, match="Cannot allocate memory"):
        s.run_cordon_arm(args)
    assert (first / "macro_pass_cache.json").is_file()
    assert not target.exists() and not (second / "macro_pass_cache.json").exists()
    assert s.run_cordon_arm(args)["status"] == "COMPLETE"
    assert launches == ["pass_1", "pass_2", "pass_2", "pass_3"]
    assert (second / "macro_pass_cache.json").is_file()
    assert s._read(target)["converged_strict"]
    with pytest.raises(FileExistsError, match="Completed arm already present"):
        s.run_cordon_arm(args)


@pytest.mark.parametrize("behavior,mode,exit_code", [
    ("F", s.CLOSED, 0), ("R", s.ONE_WAY, 0), ("A", s.CLOSED, 1),
])
def test_requeued_cordon_arm(tmp_path, monkeypatch, capsys, behavior, mode, exit_code):
    mapping = dict(links=LINKS, controlled_edges=["in"], sumo_net_xml="net.xml", catchment_sha256="matched")
    mapping["cordon_map_sha256"] = s._map_sha(mapping)
    s._write(tmp_path / "map.json", mapping)
    monkeypatch.setattr(s, "_berlin_inputs", lambda *_: {})
    monkeypatch.setattr(s, "compile_cordon", lambda *_: None)
    monkeypatch.setattr(s, "HBEFA42", lambda *_: None)

    def micro(arm, alpha, seed):
        return collapsed_micro() if arm == FOCAL else micro_totals()

    metrics = dict(iteration=0 if behavior == "F" else 20, behavior_combination=s.BEHAVIORS[behavior],
                   n_link_hour_records=1)
    monkeypatch.setattr(s, "MicroCache", Mock(return_value=micro))
    monkeypatch.setattr(s, "_run_matsim", Mock())
    monkeypatch.setattr(s, "verify_nce_readback", Mock(return_value=True))
    monkeypatch.setattr(s, "macro_totals", lambda *_: dict(city(), service=metrics))
    monkeypatch.setattr(s, "_macro_pass", Mock(wraps=s._macro_pass))
    args = ("run-cordon-arm", "--out-root", tmp_path, "--cordon-map", tmp_path / "map.json",
            "--behavior", behavior, "--seeds", 1001, "--iterations", 20, "--clearance-end-s", 36000)
    assert cli(*args) == 0
    capsys.readouterr()
    target = s._arm_path(tmp_path, behavior, mode, FOCAL, 1001)
    partial = target.parent / "pass_1" / "simulation"
    partial.mkdir(parents=True)
    (target.parent / "pass_2").mkdir()
    (target.parent / "pass_notes.txt").touch()
    assert cli(*args, "--strategy", FOCAL, "--coupling-mode", mode) == exit_code
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == ("NONCONVERGED" if exit_code else "COMPLETE")
    assert output["arms"][0]["sumo_cleared"] is False
    assert output["arms"][0]["treatment_unfinished_veh"] == 3
    assert not partial.exists() and not (target.parent / "pass_2").exists()
    assert (target.parent / "pass_notes.txt").is_file()
    original = target.read_bytes()
    with pytest.raises(FileExistsError, match="Completed arm already present"):
        s.run_cordon_arm(s._macro_pass.call_args.args[0])
    assert target.read_bytes() == original and partial.parent.is_dir()


def test_treatment_collapse_and_adapted_clearance():
    def micro(arm, alpha, seed):
        return collapsed_micro() if arm == FOCAL and alpha == 1. else micro_totals()

    result = s.couple("R", FOCAL, s.CLOSED, 1001, city()["demand"], micro, lambda *_: city(90))
    trace = result["trace"]
    assert [p["alpha_prev"] for p in trace] == [1., .9, .9, .9]
    assert all(p["base_cleared"] is True for p in trace)
    assert [p["treatment_cleared"] for p in trace] == [False, True, True, True]
    assert [p["treatment_unfinished_veh"] for p in trace] == [3, 0, 0, 0]
    assert [p["sumo_cleared"] for p in trace] == [False, True, True, True]
    assert result["converged_strict"] and not s.strict_convergence(trace[:3])
    assert not s.strict_convergence([dict(trace[0], base_cleared=False), *trace[1:]])
    assert not s.strict_convergence([trace[0], dict(trace[-2], sumo_cleared=False), trace[-1]])


@pytest.mark.parametrize("uncleared,passes", [(FOCAL, 8), ("no_eco", 1)])
def test_persistent_cordon_collapse(uncleared, passes):
    result = s.couple("A", FOCAL, s.CLOSED, 1001, city()["demand"],
                      lambda arm, *_: collapsed_micro() if arm == uncleared else micro_totals(),
                      lambda k, *_: city(90 - .1 * k))
    assert len(result["trace"]) == passes and not result["converged_strict"]
    assert result["trace"][-1]["sumo_cleared"] is False


def scaled_base_panel(tmp_path, behavior="A", demand=99.42, unfinished=0):
    def micro(arm, alpha, seed):
        if round(alpha, 4) == 1.:
            return micro_totals(mass=16.) if arm == FOCAL else micro_totals()
        if arm == "no_eco":
            return collapsed_micro()
        return collapsed_micro(unfinished) if unfinished else micro_totals(mass=14.)

    cases = [(s.CLOSED, "no_eco"), (s.SHAM, s.SHAM), (s.DISABLED, "no_eco"),
             (s.CLOSED, FOCAL), (s.ONE_WAY, FOCAL), (s.DISABLED, FOCAL)]
    for (mode, arm), beh, seed in itertools.product(cases, s.BEHAVIORS, s.SEEDS):
        target = (mode, arm, beh, seed) == (s.CLOSED, FOCAL, behavior, 1001)
        # Demand changes again on pass 2, so a stationary treatment collapse cannot explain the stop.
        item = s.couple(beh, arm, mode, seed, city()["demand"], micro,
                        lambda k, *_: city(demand if k == 0 else 100, shift=2.) if target else city())
        s._write(s._arm_path(tmp_path, beh, mode, arm, seed),
                 dict(item, identity=dict(micro_cfg=CFG), metro_seed=seed + (1000000 if mode == s.SHAM else 0)))
    isolated = tmp_path / "isolated.csv"
    s._csv(isolated, [dict(strategy=FOCAL, seed=seed, bin_15m=i, delta_i_kg=-1.)
                      for seed, i in itertools.product(s.SEEDS, s.PEAK)])
    return "evaluate-stage3a", "--out-root", tmp_path, "--strategies", FOCAL, "--isolated-deltas", isolated


def test_sham_decisions_and_cordon_substitution(tmp_path):
    args = scaled_base_panel(tmp_path)
    # The sham maximum is 1 kg, but the three-seed decision limit is about 2.48 kg.
    for seed, shift in zip(s.SEEDS, (-1., 0., 1.)):
        baseline = micro_totals(mass=14., tail=5.) if seed == 1003 else micro_totals()
        for mode, arm, offset in ((s.CLOSED, "no_eco", 0.), (s.SHAM, s.SHAM, shift)):
            path = s._arm_path(tmp_path, "F", mode, arm, seed)
            item = s._read(path)
            item["accounting"] = s.account_cordon(city(shift=offset), baseline)
            s._write(path, item)

    assert cli(*args) == 1
    summary = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
    assert summary["status"] == "NONCONVERGED"
    disclosure = summary["coupling_scope_disclosure"]
    assert disclosure["classification"] == "hybrid_metropolitan_sensitivity"
    assert "frozen 07:00-08:00 departure cohort" in disclosure["note"]
    for window, total in (("peak", 34.), ("peak_complete_clearance", 43.)):
        assert disclosure["untreated_F_substitution"][window] == pytest.approx(
            dict(macro_cordon_mean_kg=12., micro_cordon_mean_kg=total / 3, macro_over_micro_ratio=36. / total))

    peak = {r["seed"]: r for r in summary["horizons"] if r["strategy"] == FOCAL and r["behavior"] == "F"
            and r["coupling_mode"] == s.CLOSED and r["pt_g_pkm"] == 0 and r["horizon"] == "peak"}
    bins = {(int(r["seed"]), int(r["bin_15m"])): r for r in csv_rows(tmp_path / "STAGE3A_15MIN_TRAJECTORIES.csv")
            if r["strategy"] == FOCAL and r["behavior"] == "F" and r["coupling_mode"] == s.CLOSED
            and r["pt_g_pkm"] == "0"}
    for seed, decision in ((1001, None), (1002, True), (1003, False)):
        row = peak[seed]
        assert row["raw_exceeds_max_abs_sham"] is True
        assert row["raw_exceeds_sham_limit"] is (seed != 1003)
        assert row["sham_comparison_eligible"] is (seed != 1001)
        assert row["sham_decision"] is decision
        assert row["exceeds_sham_noise"] is (decision is True)
        for field in ("raw_exceeds_max_abs_sham", "raw_exceeds_sham_limit", "sham_comparison_eligible",
                      "sham_decision", "exceeds_sham_noise"):
            assert bins[seed, 28][field] == ("" if row[field] is None else str(row[field]))
    assert float(bins[1003, 28]["micro_cordon_co2_kg"]) == 16.
    assert float(bins[1003, 28]["delta_micro_cordon_co2_kg"]) == 2.
    assert float(bins[1003, 32]["micro_cordon_co2_kg"]) == 2.
    assert float(bins[1003, 32]["delta_micro_cordon_co2_kg"]) == -3.


@pytest.mark.parametrize("behavior,demand,unfinished", [("A", 99.42, 0), ("R", 100.13, 5)])
def test_scaled_base_collapse_panel(tmp_path, behavior, demand, unfinished):
    assert cli(*scaled_base_panel(tmp_path, behavior, demand, unfinished)) == 1
    summary = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
    assert summary["status"] == "NONCONVERGED" and summary["sumo_all_cleared"] is False
    assert summary["nonconverged"] == [dict(strategy=FOCAL, behavior=behavior, seed=1001)]
    cleared = unfinished == 0
    assert summary["scaled_base_cordon_collapse_by_arm"][FOCAL] == dict(
        n_uncleared_arms=1, n_treatment_cleared_arms=int(cleared), n_both_uncleared_arms=int(not cleared))
    assert summary["cordon_collapse_by_arm"][FOCAL] == dict(
        n_uncleared_arms=int(not cleared), total_unfinished_veh=unfinished, max_unfinished_veh=unfinished)
    service, = [r for r in summary["service"] if r["scaled_base_collapsed"]]
    assert service["passes"] == 2 and service["converged_strict"] is False
    assert service["base_cleared"] is service["sumo_cleared"] is False
    assert service["treatment_cleared"] is cleared and service["cordon_collapsed"] is (not cleared)
    assert service["treatment_unfinished_veh"] == unfinished
    assert summary["paired_arms"] == 54

    partner = "R" if behavior == "A" else "A"
    controls = {(s.CLOSED, "F"), (s.ONE_WAY, "F"), (s.CLOSED, partner)}
    for r in summary["service"]:
        if r["strategy"] == FOCAL and (r["coupling_mode"], r["behavior"]) in controls:
            assert r["sumo_cleared"] is True
            if r["behavior"] == partner:
                assert r["converged_strict"] is True

    def affected_rows(rows, count, field, value):
        assert len(rows) == 54 * count * 2
        # These cleared arms exceed the sham limit in both seeds. Only the paired failure differs.
        for seed, expected in (("1001", "False"), ("1002", "True")):
            matched = {(r["coupling_mode"], r["behavior"]): r for r in rows
                       if r["strategy"] == FOCAL and r["seed"] == seed and r["pt_g_pkm"] == "0"
                       and r[field] == value}
            for key in controls:
                row = matched[key]
                assert abs(float(row["delta_kg"])) > float(row["sham_limit_kg"])
                assert row["paired_loop_converged"] == row["exceeds_sham_noise"] == expected
        affected = [r for r in rows if (r["strategy"], r["coupling_mode"], r["behavior"], r["seed"])
                    == (FOCAL, s.CLOSED, behavior, "1001")]
        assert len(affected) == count * 2
        assert all(r["paired_loop_converged"] == r["exceeds_sham_noise"] == "False" for r in affected)
        return affected

    series = csv_rows(tmp_path / "STAGE3A_15MIN_TRAJECTORIES.csv")
    affected_rows(series, 144, "bin_15m", "28")
    horizons = affected_rows(csv_rows(tmp_path / "STAGE3A_CROSS_SCALE_DECOMPOSITION.csv"), 6, "horizon", "peak")
    peak, = [r for r in horizons if r["horizon"] == "peak" and r["pt_g_pkm"] == "0"]
    assert peak["base_cleared"] == "False" and peak["treatment_cleared"] == str(cleared)
    assert int(peak["treatment_unfinished_veh"]) == unfinished
    mass = 14. if cleared else 13.
    assert float(peak["micro_cordon_co2_kg"]) == mass and float(peak["delta_micro_cordon_co2_kg"]) == mass - 10.
    assert float(peak["macro_cordon_co2_kg"]) == 12. and float(peak["delta_macro_cordon_co2_kg"]) == 0.
    assert float(peak["macro_outside_co2_kg"]) == 20. and float(peak["delta_macro_outside_co2_kg"]) == 2.

    # A failed R or A loop affects only the corresponding matched seed in the figures.
    macro, bins = stage4.metropolitan(dict(stage3a_summary=summary, stage3a_series=series), FOCAL)
    assert {r["seed"]: r["paired_loop_converged"] for r in macro} == {1001: False, 1002: True, 1003: True}
    assert all(r["paired_loop_converged"] == str(r["seed"] != "1001") for r in bins)


def test_invalid_base_collapse_panel(tmp_path):
    args = scaled_base_panel(tmp_path)
    for mode, arm, beh, index, alpha in (
        (s.CLOSED, FOCAL, "F", 0, 1.), (s.CLOSED, FOCAL, "A", 1, .99996),
        (s.CLOSED, FOCAL, "A", 1, None), (s.CLOSED, "no_eco", "R", 0, .9942),
        (s.SHAM, s.SHAM, "R", 0, .9942), (s.ONE_WAY, FOCAL, "R", 0, .9942),
        (s.CLOSED, FOCAL, "R", 1, .9942),  # Pass 2 followed by a third pass.
    ):
        path = s._arm_path(tmp_path, beh, mode, arm, 1001)
        original = path.read_bytes()
        item = s._read(path)
        item["trace"][index].update(alpha_sumo=alpha, base_cleared=False, sumo_cleared=False)
        item["converged_strict"] = False
        s._write(path, item)
        assert cli(*args) == 1
        held = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
        assert held["status"] == "INTEGRITY_HOLD" and "Uncleared untreated SUMO demand" in held["reason"]
        path.write_bytes(original)

    path = s._arm_path(tmp_path, "A", s.CLOSED, FOCAL, 1001)
    item = s._read(path)
    for record, field in ((item["trace"][-1], "sumo_cleared"), (item, "converged_strict")):
        record[field] = True
        s._write(path, item)
        assert cli(*args) == 1
        assert s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")["status"] == "INTEGRITY_HOLD"
        record[field] = False


def test_legacy_treatment_collapse_panel(tmp_path):
    def micro(arm, alpha, seed):
        if arm == FOCAL and alpha == 1.:
            return collapsed_micro(seed - 1000)
        return micro_totals()

    cases = [(s.CLOSED, "no_eco"), (s.SHAM, s.SHAM), (s.DISABLED, "no_eco")]
    cases.extend(itertools.product((s.CLOSED, s.ONE_WAY, s.DISABLED), s.TREATMENTS))
    identity = dict(micro_cfg=dict(CFG, clearance_end_s=36000))
    for (mode, arm), beh, seed in itertools.product(cases, s.BEHAVIORS, s.SEEDS):
        item = s.couple(beh, arm, mode, seed, city()["demand"], micro,
                        lambda k, fc, fv: city(90 if fc < 1. else 100), clearance_end_s=36000)
        if beh == "F":
            for key in ("base_cleared", "treatment_cleared", "treatment_unfinished_veh"):
                del item["trace"][0][key]
        s._write(s._arm_path(tmp_path, beh, mode, arm, seed),
                 dict(item, identity=identity, metro_seed=seed + (1000000 if mode == s.SHAM else 0)))
    isolated = tmp_path / "isolated.csv"
    s._csv(isolated, [dict(strategy=arm, seed=seed, bin_15m=i, delta_i_kg=-1.)
                      for arm, seed, i in itertools.product(s.TREATMENTS, s.SEEDS, s.PEAK)])
    args = ("evaluate-stage3a", "--out-root", tmp_path, "--isolated-deltas", isolated)
    report = tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json"
    assert cli(*args) == 0
    summary = s._read(report)
    assert summary["status"] == "COMPLETE" and summary["sumo_all_cleared"] is False
    assert summary["paired_arms"] == len(summary["service"]) == 135
    # Each seed collapses in fixed-route F and all three one-way cases. Closed R and A recover.
    counts = {arm: dict(n_uncleared_arms=0, total_unfinished_veh=0, max_unfinished_veh=0) for _, arm in cases}
    counts[FOCAL] = dict(n_uncleared_arms=12, total_unfinished_veh=24, max_unfinished_veh=3)
    assert summary["cordon_collapse_by_arm"] == counts
    assert [(r["behavior"], r["seed"], r["treatment_unfinished_veh"]) for r in summary["service"]
            if r["cordon_collapsed"] and r["coupling_mode"] == s.CLOSED] == [("F", i, i - 1000) for i in s.SEEDS]
    for name, count in (("CROSS_SCALE_DECOMPOSITION", 6), ("15MIN_TRAJECTORIES", 144)):
        rows = csv_rows(tmp_path / f"STAGE3A_{name}.csv")
        assert len(rows) == 135 * count * 2
        assert {r["strategy"] for r in rows} == set(counts)
        censored = [r for r in rows if r["strategy"] == FOCAL and r["behavior"] == "F"
                    and r["coupling_mode"] in (s.CLOSED, s.ONE_WAY)]
        assert any(abs(float(r["delta_kg"])) > float(r["sham_limit_kg"]) for r in censored)
        assert all(r["exceeds_sham_noise"] == "False" for r in censored)

    target = s._arm_path(tmp_path, "A", s.CLOSED, FOCAL, 1001)
    stopped = s.couple("A", FOCAL, s.CLOSED, 1001, city()["demand"], micro, lambda *_: city(), clearance_end_s=36000)
    s._write(target, dict(s._read(target), **stopped))
    assert cli(*args) == 1
    summary = s._read(report)
    assert summary["status"] == "NONCONVERGED"
    assert summary["nonconverged"] == [dict(strategy=FOCAL, behavior="A", seed=1001)]
    assert len(csv_rows(tmp_path / "STAGE3A_CROSS_SCALE_DECOMPOSITION.csv")) == 135 * 6 * 2
    assert len(csv_rows(tmp_path / "STAGE3A_15MIN_TRAJECTORIES.csv")) == 135 * 144 * 2
    assert all(not r["paired_loop_converged"] and not r["exceeds_sham_noise"] for r in summary["horizons"]
               if r["strategy"] == FOCAL and r["behavior"] == "A" and r["seed"] == 1001)

    baseline = s._arm_path(tmp_path, "F", s.CLOSED, "no_eco", 1001)
    item = s._read(baseline)
    item["trace"][0]["sumo_cleared"] = False
    s._write(baseline, item)
    assert cli(*args) == 1
    held = s._read(report)
    assert held["status"] == "INTEGRITY_HOLD" and "Uncleared untreated SUMO demand" in held["reason"]
