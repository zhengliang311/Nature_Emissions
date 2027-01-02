"""Stage 3 functional fixtures. All generated data and JVM classes live under tmp_path."""
import ast
import csv
import gzip
import hashlib
import importlib.util
import itertools
import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.stage11_v8_route_d import v8_7_stage3_matsim_and_bev as s

LINKS = {"L": dict(zone="core", capacity=1800., freespeed=12., length_m=100.)}
DEFAULT_TREATMENTS = ("glidepath_ead_v8", "pure_red_v8", "grg_v8", "grg_h_v8")


def cli(*args):
    return s.main(list(map(str, args)))


def csv_rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_python310():
    for path in (s.__file__, __file__):
        ast.parse(Path(path).read_text(encoding="utf-8"), feature_version=(3, 10))


@pytest.fixture
def geometry(tmp_path):
    # Native SUMO zone 33, offset coordinates. The reference is explicitly
    # WGS84 in zone 32. Link L is near one segment of the bent approach.
    x, y = Transformer.from_crs(4326, 25832, always_xy=True).transform(13.39, 52.52)
    native = Transformer.from_crs(25832, 32633, always_xy=True)
    u, v = native.transform(x, y)
    net = ET.Element("net")
    ET.SubElement(net, "location", netOffset=f"{-u},{-v}", projParameter="EPSG:32633")
    for eid, points in {"approach": [(0, -100), (0, 0), (300, 0)],
                        "side": [(500, -130), (500, 0)], "out": [(500, 0), (500, 100)]}.items():
        edge = ET.SubElement(net, "edge", id=eid, to="J")
        xy = [native.transform(x + xx, y + yy) for xx, yy in points]
        shape = " ".join(f"{a-u},{b-v}" for a, b in xy)
        ET.SubElement(edge, "lane", id=eid + "_0", index="0", speed="12", length="100", shape=shape)
    for i, edge in enumerate(("approach", "side")):
        ET.SubElement(net, "connection", {"from": edge, "to": "out", "tl": "T", "linkIndex": str(i)})
    source = tmp_path / "case.net.xml"
    ET.ElementTree(net).write(source)
    osm = ET.Element("network")
    nodes = ET.SubElement(osm, "nodes")
    links = ET.SubElement(osm, "links", capperiod="01:00:00")
    for lid, origin, dest in (("L", (190, 34.99), (290, 34.99)), ("far", (190, 35.01), (290, 35.01)),
                              ("reverse", (290, 0), (190, 0)), ("R", (500, -120), (500, -30)),
                              ("pt", (190, 0), (290, 0)), ("skew", (180, 0), (220, 50))):
        for suffix, (a, b) in zip("ab", (origin, dest)):
            ET.SubElement(nodes, "node", id=lid + suffix, x=str(x+a), y=str(y+b))
        ET.SubElement(links, "link", {"id": lid, "from": lid+"a", "to": lid+"b",
                                      "length": "100", "freespeed": "12", "capacity": "1800",
                                      "modes": "car,ride" if lid != "pt" else "pt"})
    target = tmp_path / "network.xml.gz"
    with gzip.open(target, "wb") as f:
        ET.ElementTree(osm).write(f)
    return source, target


def test_map_projected_segments_direction_zone_and_digest(tmp_path, geometry):
    net, matsim = geometry
    args = ("build-cordon-map", "--sumo-net-xml", net, "--matsim-net-xml-gz", matsim, "--out-root", tmp_path)
    assert cli(*args, "--controlled-edges", "approach") == 0
    mapped = s._read(tmp_path / s.MAP_NAME)
    assert mapped["matsim_net_sha256"] == hashlib.sha256(gzip.decompress(matsim.read_bytes())).hexdigest()
    assert mapped["links"].keys() == {"L", "R"}
    assert mapped["links"]["L"]["distance_m"] == pytest.approx(34.99, abs=.001)
    assert LINKS["L"].items() <= mapped["links"]["L"].items()
    assert mapped["links"]["R"]["zone"] == "catchment_ring"
    assert mapped["coverage"]["core"]["length_ratio_matsim_over_sumo"] == 1.
    assert mapped["coverage"]["total"]["matched_edges"] == 2
    assert mapped["catchment_sha256"] == s.runner.build_frozen_catchment(net, ["approach"])["catchment_sha256"]
    s._write(tmp_path / "meta.json", {"berlin_mitte_c01": dict(controlled_edges=["approach"]),
                                     "berlin_sat_c01": dict(controlled_edges=["other_site"])})
    assert cli(*args, "--corridors-meta", tmp_path / "meta.json") == 0
    assert s._read(tmp_path / s.MAP_NAME) == mapped
    canonical = {k: v for k, v in mapped.items() if k not in ("cordon_map_sha256", "sumo_net_xml", "matsim_net_xml_gz")}
    assert mapped["cordon_map_sha256"] == hashlib.sha256(
        json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def test_offline_manifest_binds_sample_and_actual_mapped_network(tmp_path, geometry, monkeypatch):
    # P1-5. The real preparer rewrites the DTD URI and re-compresses the mapped network.
    net, original = geometry
    source = tmp_path / "v6p4_10pct"
    source.mkdir()
    (source / "berlin-v6.4.output_config.xml").write_text("<config/>")
    mapped = source / "berlin-v6.4.output_network.xml.gz"
    body = gzip.decompress(original.read_bytes())
    with gzip.open(mapped, "wb") as stream:
        stream.write(b'<?xml version="1.0"?>\r\n<!DOCTYPE network SYSTEM "network_v2.dtd">\r\n' + body)
    cordon = s.build_cordon_map(net, ["approach"], mapped)
    monkeypatch.setattr(s.berlin, "REPO", tmp_path / "repo")
    monkeypatch.setattr(s.berlin, "extract_local_dtd_file", lambda folder, name: folder / name)

    def prepare(network, folder, files):
        local = s.berlin.write_offline_dtd_xml(network, folder / "offline.xml.gz", "network", "network_v2.dtd")
        return {"network.inputNetworkFile": local}

    monkeypatch.setattr(s.berlin, "local_inputs_with_offline_vehicle_definitions", prepare)
    args = s.argparse.Namespace(out_root=tmp_path, matsim_inputs=None)
    manifest = tmp_path / "offline_10pct" / "offline_inputs_manifest.json"
    offline = s._berlin_inputs(args, cordon)
    assert offline == s._read(manifest) == s._berlin_inputs(args, cordon)
    assert offline["scale_factor"] == 10.0
    assert offline["matsim_net_sha256"] == cordon["matsim_net_sha256"] == hashlib.sha256(body).hexdigest()
    with pytest.raises(ValueError, match="network"):
        s._berlin_inputs(args, dict(cordon, matsim_net_sha256="0" * 64))
    args.matsim_inputs = manifest
    for change in (dict(scale_factor=100.), dict(matsim_net_sha256="f" * 64)):
        s._write(manifest, dict(offline, **change))
        with pytest.raises(ValueError):
            s._berlin_inputs(args, cordon)
    for missing in ("scale_factor", "matsim_net_sha256"):
        s._write(manifest, {k: v for k, v in offline.items() if k != missing})
        with pytest.raises(ValueError):
            s._berlin_inputs(args, cordon)
    s._write(manifest, offline)
    with gzip.open(offline["inputs"]["network.inputNetworkFile"], "wb") as stream:
        stream.write(body.replace(b'capacity="1800"', b'capacity="900"'))
    with pytest.raises(ValueError, match="network"):
        s._berlin_inputs(args, cordon)


def test_reject_citywide_signal_mask_and_accept_signed_berlin_ids(geometry, tmp_path):
    # P0-2 and P1-6. Only a named, explicit set of Mitte approaches may be mapped.
    net, matsim = geometry
    args = ("build-cordon-map", "--sumo-net-xml", net, "--matsim-net-xml-gz", matsim, "--out-root", tmp_path)
    with pytest.raises(ValueError, match="ALL_SIGNALIZED"):
        s.build_cordon_map(net, "ALL_SIGNALIZED", matsim)
    assert cli(*args, "--controlled-edges", "ALL_SIGNALIZED") == 1
    for group in ("ALL_SIGNALIZED", ["ALL_SIGNALIZED"], ["approach", "ALL_SIGNALIZED"]):
        s._write(tmp_path / "meta.json", {"berlin_mitte": dict(controlled_edges=group)})
        assert cli(*args, "--corridors-meta", tmp_path / "meta.json") == 1
    assert not (tmp_path / s.MAP_NAME).exists()
    net.write_bytes(net.read_bytes().replace(b"approach", b"-33231769#1"))
    assert cli(*args, "--controlled-edges", "-33231769#1", "side") == 0
    mapped = s._read(tmp_path / s.MAP_NAME)
    assert mapped["controlled_edges"] == ["-33231769#1", "side"]
    assert mapped["links"]["L"]["sumo_edge"] == "-33231769#1"


def readback():
    return dict(times_s=[25199., 25201., 28799., 28801., 32400.],
                active_0700_0800_applied_ok=True, exact_0800_restoration_ok=True,
                links={"L": dict(modified=True, capacity_veh_h=[1800, 900, 900, 1800, 1800],
                                 freespeed_mps=[12, 9, 9, 12, 12]),
                       "control": dict(modified=False, capacity_veh_h=[720]*5, freespeed_mps=[8]*5)})


def test_readback_requires_control_or_explicit_disabled_network(tmp_path):
    # P1-1. A modified link cannot double as an unmodified control, even in a sham.
    expected = s.write_v8_network_change_events(tmp_path / "c.xml", LINKS, .5, .75)
    rb = readback()
    del rb["links"]["control"]
    for data in (rb, dict(rb, network_link_count=2)):
        with pytest.raises(ValueError, match="unmodified"):
            s.verify_nce_readback(data, expected)
    assert s.verify_nce_readback(dict(rb, network_link_count=1), expected)
    rb["links"].clear()
    for data in (rb, dict(rb, time_variant_network=True)):
        with pytest.raises(ValueError):
            s.verify_nce_readback(data, {})
    assert s.verify_nce_readback(dict(rb, time_variant_network=False), {})
    with pytest.raises(ValueError):
        s.verify_nce_readback(dict(rb, time_variant_network=False), expected)


@pytest.mark.parametrize("mode", [s.CLOSED, s.SHAM])
def test_absolute_events_and_sham(tmp_path, mode):
    xml = tmp_path / "change.xml"
    expected = s.write_v8_network_change_events(xml, LINKS, .5, .75, mode)
    events = list(ET.parse(xml).getroot())
    assert [e.get("startTime") for e in events] == ["07:00:00", "08:00:00"]
    rb = readback()
    if mode == s.SHAM:
        rb["links"]["L"].update(capacity_veh_h=[1800]*5, freespeed_mps=[12]*5)
    for event, index in zip(events, (1, 3)):
        assert event[0].get("refId") == "L"
        for item, field in zip(event[1:], ("capacity_veh_h", "freespeed_mps")):
            assert item.get("type") == "absolute"
            assert float(item.get("value")) == rb["links"]["L"][field][index]
    assert s.verify_nce_readback(rb, expected)


@pytest.mark.parametrize("fault", ["early", "missing", "active", "restoration", "later", "control", "nan", "flag"])
def test_nce_fails_closed(tmp_path, fault):
    rb = readback()
    expected = s.write_v8_network_change_events(tmp_path / "c.xml", LINKS, .5, .75)
    link = rb["links"]["L"]
    if fault == "early":
        rb["times_s"][0] = 23400
    if fault == "missing":
        del rb["links"]["L"]
    if fault == "active":
        link["capacity_veh_h"][2] = 1800
    if fault == "restoration":
        link["freespeed_mps"][3] += .00002  # below 1e-5 relative but above 1e-6
    if fault == "later":
        link["capacity_veh_h"][4] = 900
    if fault == "control":
        rb["links"]["control"]["freespeed_mps"][1] = 4
    if fault == "nan":
        link["capacity_veh_h"][1] = float("nan")
    if fault == "flag":
        rb["active_0700_0800_applied_ok"] = False
    with pytest.raises(ValueError):
        s.verify_nce_readback(rb, expected)


def micro_totals(mass=10., tail=2., flow=100):
    bins = {k: [0.] * 144 for k in s.ENERGY}
    bins["co2_kg"][28], bins["co2_kg"][32] = mass, tail
    groups = {z: dict(flow=flow, tt_s_per_km=200.) for z in ("core", "catchment_ring")}
    return dict(flow=flow, speed=5., tt=20., groups=groups, bins=bins, bus_bins_kg=[0.] * 144,
                service=dict(cohort_due_count=100, cohort_arrived=100), cleared=True)


def city(demand=100, shift=0.):
    result = {z: {k: [0.] * 144 for k in s.ENERGY} for z in ("all", "cordon", "outside")}
    for z, amount in zip(("all", "cordon", "outside"), (30 + shift, 12., 18 + shift)):
        result[z]["co2_kg"][28] = amount
        if z != "cordon":
            result[z]["co2_kg"][32] = 3.
            result[z]["co2_kg"][143] = 42.
    metrics = dict(stuck_car_events=0, stuck_events_total=0, mode_legs={"car": 15},
                   uncompleted_legs={}, pt_completed_legs=2, pt_total_travel_s=12)
    return dict(result, demand=dict(core=demand, catchment_ring=demand), service=metrics,
                nce_readback_ok=True, pt_pkm=[1.] * 144)


def test_hbefa_and_post_midnight_expansion(tmp_path):
    grid = {f"{v:.1f},{a:.1f}": dict(CO2=1000. + v * 5., electricity=a)
            for v in range(0, 37, 2) for a in (0., .5, -.5, 1.5, -1.5)}
    path = tmp_path / "hbefa.json"
    s._write(path, dict(classes={c: dict(grid=grid) for c in s.runner.PASSENGER_CLASSES}))
    s._write(tmp_path / "final_system_metrics.json", dict(pt_pkm_15min=[2]*144, n_link_15min_records=5))
    with gzip.open(tmp_path / "final_link_15min_car.csv.gz", "wt") as f:
        f.write("link_id,bin_15m,count,sum_tt_s,length_m,freespeed_mps,capacity_veh_h\n"
                "L,28,2,20,100,12,1800\nX,31,2,20,100,12,1800\nL,32,2,20,100,12,1800\n"
                "L,143,2,20,100,12,1800\nX,143,2,20,25,12,1800\n")
    totals = s.macro_totals(tmp_path, LINKS, s.HBEFA42(path))
    assert totals["demand"] == {"core": 20}
    assert totals["pt_pkm"][0] == 20
    peak = totals["cordon"]["co2_kg"][28]
    assert .2 < peak < .22
    assert totals["outside"]["co2_kg"][28] == 0
    assert totals["cordon"]["co2_kg"][32] == peak
    assert totals["outside"]["co2_kg"][31] == peak
    assert peak < totals["all"]["co2_kg"][143] < 2 * peak
    assert totals["cordon"]["co2_kg"][143] == peak
    assert totals["all"]["net_elec_kwh"][28] == pytest.approx(0)
    assert totals["all"]["gross_elec_kwh"][28] == totals["all"]["regen_elec_kwh"][28] > 0


@pytest.mark.parametrize("file,column,b", [("15min", "bin_15m", 143), ("hourly", "hour", 35)])
def test_duplicate_link_bin_cannot_replace_missing_row(tmp_path, monkeypatch, file, column, b):
    # P1-2. The record count is unchanged and the other link is valid. Force a chunk boundary.
    import pandas as pd

    read = pd.read_csv
    monkeypatch.setattr(pd, "read_csv", lambda *a, **kw: read(*a, **dict(kw, chunksize=2)))
    s._write(tmp_path / "final_system_metrics.json",
             dict(pt_pkm_15min=[0.] * 144, n_link_15min_records=3, n_link_hour_records=3))
    for kind, key in (("15min", "bin_15m"), ("hourly", "hour")):
        with gzip.open(tmp_path / f"final_link_{kind}_car.csv.gz", "wt") as f:
            f.write(f"link_id,{key},count,sum_tt_s,length_m,freespeed_mps,capacity_veh_h\n")
            for lid, i in (("X", b), ("L", b), ("X", b if file == kind else b - 1)):
                f.write(f"{lid},{i},1,90,100,12,1800\n")
    accountant = s.argparse.Namespace(emissions=lambda df: [df.sum_tt_s.to_numpy()] * 4)
    with pytest.raises(ValueError, match=f"Duplicate link X {column} {b}"):
        s.macro_totals(tmp_path, LINKS, accountant)


def test_same_clock_substitution_partitions_peak_clearance_and_rest_of_day():
    # P0-1. Cordon movement before 07:00 and at 08:30 stays macro, including partial traversals.
    macro, micro = city(), micro_totals()
    for i in range(27, 35):
        macro["all"]["co2_kg"][i] = 3.
        macro["outside"]["co2_kg"][i] = 1.
        macro["cordon"]["co2_kg"][i] = 2.
    for i in range(28, 34):
        micro["bins"]["co2_kg"][i] = 5.
    result = s.account_cordon(macro, micro, 30600)
    fixed, full = result["full_day_fixed_window"]["co2_kg"], result["full_day"]["co2_kg"]
    assert (fixed["macro_cordon"], fixed["micro_cordon"], fixed["coupled"]) == (8., 20., 78.)
    assert (full["macro_cordon"], full["micro_cordon"], full["coupled"]) == (12., 30., 84.)
    assert [b["co2_pt0_kg"] for b in result["bins"][27:35]] == [3., *([6.] * 6), 3.]
    assert result["peak"]["co2_pt0_kg"] == 24.
    assert result["peak_complete_clearance"]["co2_pt0_kg"] == 36.
    assert sum(b["co2_pt0_kg"] for b in result["bins"]) == full["coupled"]
    with pytest.raises(ValueError, match="outside"):
        s.account_cordon(macro, micro, 29700)
    with pytest.raises(ValueError, match="15-minute"):
        s.account_cordon(macro, micro, 30599)
    micro["bins"]["co2_kg"][33] = 0.  # Empty clearance tail still uses the paired cap.
    assert s.account_cordon(macro, micro, 30600)["bins"][33]["co2_pt0_kg"] == 1.
    assert s.account_cordon(macro, micro, 29700)["bins"][33]["co2_pt0_kg"] == 3.


def test_car_substitution_only_excludes_cordon_buses(tmp_path):
    # P0-2. The bus travels outside as well as inside the mapped cordon.
    path = tmp_path / "bus.xml"
    path.write_text('<meandata><interval begin="25200"><lane id="in" CO2_abs="3000000"/>'
                    '<lane id="outside" CO2_abs="21000000"/></interval>'
                    '<interval begin="28800"><lane id="in" CO2_abs="1000000"/></interval></meandata>')
    micro = micro_totals()
    mask = {"catchment_2c_lanes": {"in"}}
    run = {w: dict(service_ledger=dict(bus_co2_kg=kg)) for w, kg in zip(s.runner.WINDOWS, (24., 25.))}
    with pytest.raises(ValueError, match="service ledger"):
        s._cordon_bus_bins(tmp_path / "missing.xml", mask, run, micro["bins"])
    micro["bus_bins_kg"] = s._cordon_bus_bins(path, mask, run, micro["bins"])
    result = s.account_cordon(city(), micro)
    for name, car, bus in (("peak", 7., 3.), ("full_day_fixed_window", 7., 3.), ("full_day", 8., 4.)):
        a = result[name]
        assert a["cordon_car_co2_kg"] == a["co2_kg"]["micro_cordon"] == car
        assert a["cordon_bus_co2_kg"] == bus
        assert a["co2_pt65_kg"] == a["co2_kg"]["macro_outside"] + car + a["pt_co2_uba_longrun_kg"]


def test_accounting_independent_outside_clearance_and_additivity():
    macro = city()
    acc = s.account_cordon(macro, micro_totals())
    assert acc["peak"]["co2_pt0_kg"] == 30 - 12 + 10
    assert acc["peak"]["co2_pt65_kg"] == 28 + 4 * .065
    assert acc["peak_complete_clearance"]["co2_pt0_kg"] == 33
    assert acc["full_day_fixed_window"]["co2_pt0_kg"] == 73
    assert acc["full_day"]["co2_pt0_kg"] == 75
    assert acc["day_24h"]["co2_pt0_kg"] == 33
    assert acc["post_midnight"]["co2_pt0_kg"] == 42
    assert sum(x["co2_pt0_kg"] for x in acc["bins"]) == 75
    assert acc["bins"][32]["co2_pt0_kg"] == 5.
    assert s.account_cordon(macro, None)["full_day"]["co2_pt0_kg"] == 75
    macro["outside"]["co2_kg"][28] += .000002
    with pytest.raises(ValueError):
        s.account_cordon(macro, micro_totals())
    parts = s.decompose(-2., 5., 3., 4.)
    assert [parts[k] for k in ("network_kg", "rerouting_kg", "departure_mode_kg")] == [7., -2., 1.]
    assert parts["AMF"] == -2 and parts["residual_kg"] < 1e-6
    assert s.decompose(0., 5., 4., 3.)["AMF"] is None


def test_msa_and_two_consecutive_undamped_passes():
    applied = []
    reference = city()["demand"]

    def micro(strategy, alpha, seed):
        return micro_totals(flow=100 if strategy == "no_eco" or alpha == 1. else 103)

    def macro(k, fc, fv):
        applied.append(fc)
        return city(105)

    result = s.couple("R", "grg_v8", s.CLOSED, 1001, reference, micro, macro)
    assert applied == pytest.approx([1., 1.015, 1.0225, 1.02625])
    trace = result["trace"]
    assert trace[1]["res_cap"] == pytest.approx(.03)
    assert result["converged_strict"] and not s.strict_convergence(trace[:-1])
    assert not s.strict_convergence(trace[-1:])
    assert not s.strict_convergence([*trace[:-1], dict(trace[-1], nce_readback_ok=False)])
    for metric in ("res_demand_zone", "res_tt", "res_cap", "res_demand_agg"):
        fail = dict(trace[-2], **{metric: .01 if metric == "res_demand_agg" else .02})
        assert not s.strict_convergence([trace[0], fail, trace[-1]])
    assert len(s.couple("F", "grg_v8", s.CLOSED, 1, reference, micro, macro)["trace"]) == 1

    def oscillating(k, fc, fv):
        return dict(city(), demand=dict(core=103 if k % 2 else 97, catchment_ring=97 if k % 2 else 103))

    fail = s.couple("A", "grg_v8", s.CLOSED, 1, reference, micro, oscillating)
    assert not fail["converged_strict"] and len(fail["trace"]) == 8
    assert fail["trace"][-1]["res_demand_agg"] == 0
    assert fail["trace"][-1]["res_demand_zone"] > .05
    with pytest.raises(ValueError, match="NCE"):
        s.couple("A", "grg_v8", s.CLOSED, 1, reference, micro, lambda *_: dict(city(), nce_readback_ok=False))


def test_raw_capacity_swing_cannot_be_hidden_by_damping():
    # P0-3. The second applied capacity is 1.0095. Comparing against it would pass on step three.
    ratios = iter([1., 1.019, .991, 1.019, .991, 1.019, .991, 1.019])

    def micro(strategy, alpha, seed):
        return micro_totals(flow=100 if strategy == "no_eco" else 100 * next(ratios))

    result = s.couple("R", "grg_v8", s.CLOSED, 1, city()["demand"], micro, lambda *_: city())
    trace = result["trace"]
    assert trace[1]["fc_applied"] == pytest.approx(1.0095)
    assert trace[2]["res_cap"] == pytest.approx(.028)
    assert not s.strict_convergence(trace[:3])
    assert len(trace) == 8 and not result["converged_strict"]


@pytest.mark.parametrize("field,raw,residual", [
    ("flow", "fc_raw_z", "res_cap"), ("tt_s_per_km", "tt_ratio_raw_z", "res_tt")])
def test_opposing_zone_changes_do_not_cancel(field, raw, residual):
    direction = itertools.cycle((1., -1.))

    def micro(strategy, alpha, seed):
        sim = micro_totals()
        if strategy != "no_eco":
            shift = .015 * next(direction)
            sim["groups"]["core"][field] *= 1 + shift
            sim["groups"]["catchment_ring"][field] *= 1 - shift
        return sim

    result = s.couple("A", "grg_v8", s.CLOSED, 1, city()["demand"], micro, lambda *_: city())
    assert not result["converged_strict"]
    last = result["trace"][-1]
    assert last[raw] == pytest.approx(dict(core=.985, catchment_ring=1.015))
    assert last[residual] == pytest.approx(.03)
    assert last["res_demand_agg"] == 0 and last["fc_raw"] == last["tt_ratio_raw"] == 1


@pytest.mark.parametrize("field", ["res_demand_agg", "res_demand_zone", "res_tt", "res_cap"])
@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_all_four_residuals_must_be_finite(field, value):
    ok = dict(nce_readback_ok=True, sumo_cleared=True, res_demand_agg=0., res_demand_zone=0., res_tt=0., res_cap=0.)
    assert s.strict_convergence([ok] * 3)
    assert not s.strict_convergence([dict(ok, **{field: value}), ok, ok])
    assert not s.strict_convergence([ok, ok, dict(ok, **{field: value})])
    assert not s.strict_convergence([ok, dict(ok, **{field: value}), ok, ok])


@pytest.mark.parametrize("uncleared", ["no_eco", "grg_v8"])
def test_censored_sumo_pair_never_qualifies(uncleared):
    # P0-4. All four raw residuals would otherwise vanish.
    def micro(strategy, alpha, seed):
        sim = micro_totals()
        if strategy == uncleared:
            sim["cleared"] = False
            sim["service"].update(cohort_arrived=99, unfinished_running_end=1)
        return sim

    result = s.couple("A", "grg_v8", s.CLOSED, 1, city()["demand"], micro, lambda *_: city())
    assert not result["converged_strict"] and result["trace"][-1]["sumo_cleared"] is False
    ok = dict(nce_readback_ok=True, sumo_cleared=True, **dict.fromkeys(s.RESIDUALS, 0.))
    assert not s.strict_convergence([ok, ok, dict(ok, sumo_cleared=False)])


@pytest.mark.parametrize("samples", [[], [0.], [0., 1.], [0., 1., float("nan")], [0., 1., float("inf")]])
def test_sham_requires_three_finite_pairs(samples):
    with pytest.raises(ValueError, match="three finite"):
        s.sham_envelope(samples)


def test_cache_demand_scaling_and_service_retention(tmp_path, monkeypatch):
    config = schedule(tmp_path)
    root = ET.parse(s.scaled_schedule(dict(sumocfg=config, net_xml=tmp_path / "net.xml",
                                          warmup_s=0, seed=12), 1.5, tmp_path))
    scaled = ET.parse(tmp_path / root.find(".//route-files").get("value"))
    assert len(scaled.findall("vehicle")) == 4
    assert [v.get("id") for v in scaled.findall("vehicle") if v.get("type") == "bus"] == ["b"]
    called = []
    monkeypatch.setattr(s.runner, "build_frozen_catchment", lambda *_: dict(catchment_sha256="same"))
    monkeypatch.setattr(s, "run_micro", lambda cfg, _, d: called.append(d) or dict(micro_totals(), alpha=d))
    cfg = dict(net_xml="n", controlled_edges=["in"], expected_catchment_sha256="same")
    for _ in range(2):
        cached = s.MicroCache(cfg, tmp_path)
        for a in (1.01501, 1.01502):
            cached("grg_v8", a, 1)
            cached("no_eco", a, 1)
            cached("no_eco", a, 2)
    assert called == [1.015] * 3


def schedule(folder):
    config = folder / "case.sumocfg"
    config.write_text('<configuration><input><net-file value="net.xml"/>'
                      '<route-files value="cars.xml"/></input></configuration>')
    (folder / "cars.xml").write_text(
        '<routes><vType id="car"/><vType id="bus" vClass="bus"/>'
        '<route id="path" edges="in out"/><vehicle id="p" depart="25201" type="car" route="path"/>'
        '<vehicle id="b" depart="25220" type="bus" route="path"/>'
        '<vehicle id="q" depart="28795" type="car" route="path"/></routes>')
    return config


def test_live_micro_observation_on_tiny_cordon(tmp_path):
    if not all(shutil.which(t) for t in ("netconvert", "emissionsDrivingCycle")) or not importlib.util.find_spec("libsumo"):
        pytest.skip("SUMO tools are unavailable")
    (tmp_path / "nodes.xml").write_text(
        '<nodes><node id="W" x="-300" y="0"/><node id="E" x="300" y="0"/>'
        '<node id="S" x="0" y="-300"/><node id="N" x="0" y="300"/>'
        '<node id="J" x="0" y="0" type="traffic_light"/></nodes>')
    (tmp_path / "edges.xml").write_text(
        '<edges><edge id="in" from="W" to="J"/><edge id="out" from="J" to="E"/>'
        '<edge id="cross" from="S" to="J"/><edge id="north" from="J" to="N"/></edges>')
    subprocess.run(["netconvert", "-n", "nodes.xml", "-e", "edges.xml", "-o", "net.xml"],
                   cwd=tmp_path, check=True, capture_output=True)
    net = tmp_path / "net.xml"
    mask = s.runner.build_frozen_catchment(net, ["in"])
    cfg = dict(sumocfg=str(schedule(tmp_path)), net_xml=str(net), controlled_edges=["in"],
               warmup_s=0, scoring_start_s=25200, scoring_end_s=28800, clearance_end_s=29100,
               seed=1, expected_catchment_sha256=mask["catchment_sha256"], fleet_profile=s.FLEET,
               strategy="no_eco", time_to_teleport=-1)
    original = s.runner.LiveLedger
    observed = s.run_micro(cfg, mask, 1.)
    assert original is s.runner.LiveLedger
    assert observed["flow"] == 2 and observed["speed"] > 0 and observed["tt"] > 0
    assert observed["service"]["cohort_arrived"] == 3
    assert set(observed["groups"]) == {"core", "catchment_ring"}
    assert all(g["flow"] > 0 and g["tt_s_per_km"] > 0 for g in observed["groups"].values())
    assert observed["bus_bins_kg"][28] == pytest.approx(observed["service"]["bus_co2_kg"], abs=1e-6)
    assert observed["bus_bins_kg"][28] > sum(observed["bins"]["co2_kg"]) > 0
    assert observed["bins"]["co2_kg"][28] > 0
    assert observed["bins"]["co2_kg"][32] > 0
    site = dict(cfg, catchment_sha256=mask["catchment_sha256"])
    s._write(tmp_path / "meta.json", {"berlin_mitte": site})
    manifest = tmp_path / "jobs.jsonl"
    assert cli("build-stage3b-manifest", "--out-root", tmp_path, "--manifest-out", manifest,
               "--corridors-meta", tmp_path / "meta.json", "--seeds", 1, "--strategies", "grg_v8") == 0
    jobs = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    job = next(j for j in jobs if j["cfg"]["strategy"] == "grg_v8" and j["cfg"]["compliance"] == .75
               and j["cfg"]["cmd_latency_s"] == 1.5 and j["cfg"]["speed_noise_mps"] == .5)
    receipt = s.batch._run_job(job)
    assert receipt["status"] == "ok", receipt
    row = s._stage3b_row(job)
    assert row["cmd_latency_s"] == 1.5 and row["safety_ok"] and row["completed_demand_ratio"] == 1.


def test_full_paired_cli_sham_ablations_and_missing_pair(tmp_path, monkeypatch):
    # Substitute only the expensive engines. Exercise the actual arm orchestration,
    # cache, paired reductions, CSVs, convergence audit and ablation comparisons.
    mapping = dict(links=LINKS, controlled_edges=["in"], sumo_net_xml="net.xml", catchment_sha256="matched")
    mapping["cordon_map_sha256"] = s._map_sha(mapping)
    s._write(tmp_path / "map.json", mapping)
    monkeypatch.setattr(s, "_berlin_inputs", lambda *_: {})
    monkeypatch.setattr(s, "compile_cordon", lambda *_: None)
    monkeypatch.setattr(s, "HBEFA42", lambda *_: None)
    monkeypatch.setattr(s.runner, "build_frozen_catchment", lambda *_: dict(catchment_sha256="matched"))
    calls = []

    def simulate(cfg, _, alpha):
        calls.append((cfg["strategy"], alpha, cfg["seed"]))
        benefit = 0 if cfg["strategy"] == "no_eco" else (6 if alpha == 1. else 8)
        return dict(micro_totals(10 - benefit, 2 + benefit, 90 if benefit else 100), alpha=alpha)

    def metropolitan(args, offline, classes, links, acc, directory, seed, fc, fv):
        if args.coupling_mode == s.SHAM:
            assert 1001001 <= seed <= 1001003 and fc == fv == 1.
            return city(shift=seed - 1001002)
        return city(105 if fc < 1. else 100)

    monkeypatch.setattr(s, "run_micro", simulate)
    monkeypatch.setattr(s, "_macro_pass", metropolitan)
    cases = [(s.CLOSED, "no_eco"), (s.SHAM, "no_eco"), (s.DISABLED, "no_eco")]
    cases.extend(itertools.product((s.CLOSED, s.ONE_WAY, s.DISABLED), DEFAULT_TREATMENTS))
    for beh in "FRA":
        for mode, strategy in cases:
            before = len(calls)
            assert cli("run-cordon-arm", "--cordon-map", tmp_path / "map.json", "--out-root", tmp_path,
                       "--strategy", strategy, "--behavior", beh, "--coupling-mode", mode) == 0
            if mode == s.DISABLED:
                assert len(calls) == before
    assert len(calls) == len(set(calls)) == 30
    isolated = tmp_path / "isolated.csv"
    s._csv(isolated, [dict(strategy=arm, seed=seed, bin_15m=i, delta_i_kg=-1.)
                      for arm, seed, i in itertools.product(DEFAULT_TREATMENTS, s.SEEDS, s.PEAK)])
    args = ("evaluate-stage3a", "--out-root", tmp_path, "--isolated-deltas", isolated)
    assert cli(*args) == 0
    summary = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
    assert summary["strategies"] == list(DEFAULT_TREATMENTS) and summary["paired_arms"] == 135
    assert {r["coupling_mode"] for r in summary["horizons"] if r["strategy"] == "grg_h_v8"} == {
        s.CLOSED, s.ONE_WAY, s.DISABLED}

    args += ("--strategies", "grg_v8")
    assert cli(*args) == 0
    summary = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
    assert summary["paired_arms"] == 54 and not summary["nonconverged"]
    rows = csv_rows(tmp_path / "STAGE3A_CROSS_SCALE_DECOMPOSITION.csv")
    panel = {(r["coupling_mode"], r["horizon"]): r for r in rows if r["behavior"] == "A"
             and r["strategy"] == "grg_v8" and r["seed"] == "1002" and r["pt_g_pkm"] == "0"}
    peak = panel[s.CLOSED, "peak"]
    assert float(peak["AMF"]) == 2 and float(peak["rerouting_kg"]) == -2
    assert float(peak["max_abs_sham_kg"]) == 1 and 2.48 < float(peak["sham_limit_kg"]) < 2.49
    assert peak["exceeds_sham_noise"] == "True"
    assert panel[s.CLOSED, "full_day"]["exceeds_sham_noise"] == "False"
    assert float(panel[s.ONE_WAY, "peak"]["ablation_minus_two_way_kg"]) == 2
    assert float(panel[s.DISABLED, "peak"]["ablation_minus_two_way_kg"]) == 8
    bins = csv_rows(tmp_path / "STAGE3A_15MIN_TRAJECTORIES.csv")
    assert len(bins) == 144 * 54 * 2
    assert {r["bin_15m"] for r in bins if r["exceeds_sham_noise"] == "True"} == {"28", "32"}
    assert panel[s.ONE_WAY, "peak"]["exceeds_sham_noise"] == "False"

    # P1-3 and P1-4. Corrupt a total without changing either the additive identity or the trajectory.
    target = s._arm_path(tmp_path, "A", s.CLOSED, "grg_v8", 1002)
    original = s._read(target)
    for horizon, field in (("peak", "co2_pt0_kg"), ("full_day", "co2_pt65_kg"),
                           ("full_day_fixed_window", "co2_pt0_kg"), ("full_day", "cordon_bus_co2_kg")):
        item = s._read(target)
        item["accounting"][horizon][field] += 1000.
        s._write(target, item)
        assert cli(*args) == 1
        summary = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
        assert summary["status"] == "INTEGRITY_HOLD" and "trajectory" in summary["reason"]
        for name in ("STAGE3A_CROSS_SCALE_DECOMPOSITION.csv", "STAGE3A_15MIN_TRAJECTORIES.csv"):
            assert (tmp_path / name).read_bytes() == b""
        s._write(target, original)

    assert cli(*args, "--seeds", 1001, 1002) == 1
    assert "three paired" in s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")["reason"]

    def alternating(k, fc, fv):
        return dict(city(), demand=dict(core=103 if k % 2 else 97, catchment_ring=97 if k % 2 else 103))

    failed = s.couple("A", "grg_v8", s.CLOSED, 1002, city()["demand"],
                      lambda arm, *_: micro_totals(10. if arm == "no_eco" else 2.), alternating)
    s._write(target, dict(original, **failed))
    assert cli(*args) == 1
    summary = s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")
    assert summary["status"] == "NONCONVERGED"
    adverse = next(r for r in summary["horizons"] if r["coupling_mode"] == s.CLOSED and r["behavior"] == "A"
                   and r["strategy"] == "grg_v8" and r["seed"] == 1002 and r["horizon"] == "peak")
    assert abs(adverse["delta_kg"]) > adverse["sham_limit_kg"]
    assert adverse["paired_loop_converged"] is False and adverse["exceeds_sham_noise"] is False
    s._write(target, original)
    s._write(s._arm_path(tmp_path, "R", s.SHAM, s.SHAM, 1002), {})
    assert cli(*args) == 1
    assert s._read(tmp_path / "STAGE3A_CORDON_MATSIM_SUMMARY.json")["status"] == "INTEGRITY_HOLD"
    assert not csv_rows(tmp_path / "STAGE3A_CROSS_SCALE_DECOMPOSITION.csv")
    assert not csv_rows(tmp_path / "STAGE3A_15MIN_TRAJECTORIES.csv")


def fleet_manifest(tmp_path, *flags, strategies=("grg_v8",)):
    site = dict(sumocfg=str(schedule(tmp_path)), net_xml=str(tmp_path / "net.xml"),
                controlled_edges=["in"], catchment_sha256="frozen")
    (tmp_path / "net.xml").write_text("<net/>")
    s._write(tmp_path / "meta.json", {"berlin_mitte": site})
    path = tmp_path / "manifest.jsonl"
    selection = ("--strategies", *strategies) if strategies else ()
    assert cli("build-stage3b-manifest", "--out-root", tmp_path, "--manifest-out", path,
               "--corridors-meta", tmp_path / "meta.json", "--seeds", 10, *selection, *flags) == 0
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def fleet_result(cfg, *, due=10, running=0, waiting=0, co2=None):
    arrived = due - running - waiting
    service = dict(cohort_due_count=due, cohort_arrived=arrived, unfinished_running_end=running,
                   uninserted_waiting_end=waiting,
                   reservoir_removed=0, reservoir_removed_in_window=0,
                   cohort_conservation_ok=True, cohort_conservation_residual=0,
                   completed_demand_ratio=arrived / max(1, due), total_travel_time_s=100.,
                   collisions_total=0, teleports_total=0, warmup_collisions_total=0, warmup_teleports_total=0)
    if co2 is None:
        co2 = 100. if cfg["strategy"] == "no_eco" else 96.
    metrics = dict(co2_kg=co2, net_elec_kwh=-.25,
                   gross_elec_kwh=.25, regen_elec_kwh=.5, pm10_g=.2, nox_g=.1, co_g=.3)
    trip = dict(within_0_2_percent=True, relative_error=dict.fromkeys(s.runner.FIELDS[:5], 0.),
                max_rel_error=0., max_vehicle_rel_error=0., missing_tripinfo=0, n_vehicles_failed=0)
    zero = dict.fromkeys(s.runner.FIELDS, 0.)
    totals = dict(core=metrics, catchment_ring=zero, outside=zero, catchment_total=metrics, system_total=metrics)
    edges = {"in": [metrics["co2_kg"] * 1e6, 100., 200., 300., -250.]}
    run = dict(cfg, catchment_sha256=cfg["expected_catchment_sha256"], service_ledger=service,
               tripinfo_conservation=trip,
               job_fingerprint=s.batch.compute_job_fingerprint(cfg), **dict.fromkeys(s.batch.DIAGNOSTICS, 0))
    for name, end in zip(s.runner.WINDOWS, (28800, 29900)):
        run[name] = dict(start_s=25200, end_s=end, service_ledger=dict(service),
                         reconciliation=s.runner.reconcile(totals, totals, edges, edges, {}, {},
                                                           tripinfo_conservation=trip),
                         emissions_live=totals)
    return run


@pytest.mark.parametrize("strategies", [None, ("grg_h_v8",)])
def test_stage3b_grg_h_default_and_subset(tmp_path, strategies):
    jobs = fleet_manifest(tmp_path, strategies=strategies)
    expected = {"no_eco", *(strategies or DEFAULT_TREATMENTS)}
    assert {job["cfg"]["strategy"] for job in jobs} == expected
    assert len(jobs) == 16 * len(expected)
    for job in jobs:
        cfg = job["cfg"]
        s._write(cfg["out_json"], fleet_result(cfg))
    assert cli("evaluate-stage3b", "--manifest", tmp_path / "manifest.jsonl", "--out-root", tmp_path) == 0
    for axis in ("ELECTRIFICATION", "COMPLIANCE"):
        rows = csv_rows(tmp_path / f"STAGE3B_{axis}_TABLE.csv")
        assert {row["strategy"] for row in rows} == expected


def test_stage3b_panel_signed_energy_and_holds(tmp_path):
    jobs = fleet_manifest(tmp_path)
    assert len({job["cfg"]["out_json"] for job in jobs}) == len(jobs) == 32
    assert {j["bev_share"] for j in jobs} == {.0165, .25, .50, .75, 1.}
    assert {(j["cfg"]["compliance"], j["cfg"]["cmd_latency_s"], j["cfg"]["speed_noise_mps"])
            for j in jobs if "compliance" in j["axes"]} == set(itertools.product([1., .75, .5], [.5, 1.5], [0., .5]))
    args = ("evaluate-stage3b", "--manifest", tmp_path / "manifest.jsonl", "--out-root", tmp_path)
    for j in jobs:
        cfg = j["cfg"]
        assert cfg["expected_catchment_sha256"] == "frozen" and cfg["accounting_version"] == "ACCOUNTING_V2"
        s._write(cfg["out_json"], fleet_result(cfg))
    assert cli(*args) == 0
    assert len(csv_rows(tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv")) == 10
    tracking = csv_rows(tmp_path / "STAGE3B_COMPLIANCE_TABLE.csv")
    assert len(tracking) == 24
    assert all(float(r["net_elec_kwh"]) == -.25 and r["safety_ok"] == "True" for r in tracking)
    treated = [r for r in tracking if r["strategy"] == "grg_v8"]
    assert all(float(r["delta_co2_kg"]) == -4 and r["dominates_no_eco"] == "True" for r in treated)
    assert all(float(treated[0][k]) > 0 for k in ("pm10_g", "nox_g", "completed_demand_ratio", "total_travel_time_s"))
    for bad in ("accounting", "conservation", "negative_teleport", "warmup_collision", "latency", "mask",
                "arrivals", "negative_tt", "null_collision", "v2", "tripinfo",
                "worker", "routes", "missing_fingerprint", "missing_worker", "empty_files"):
        run = fleet_result(cfg)
        if bad == "accounting":
            run["fixed_window"]["reconciliation"]["within_0_2_percent_v2"] = False
        if bad == "conservation":
            run["complete_clearance"]["service_ledger"]["cohort_arrived"] -= 1
        if bad == "negative_teleport":
            run["service_ledger"]["teleports_total"] = -1
        if bad == "warmup_collision":
            run["service_ledger"]["warmup_collisions_total"] = 1
        if bad == "latency":
            run["job_fingerprint"] = s.batch.compute_job_fingerprint(dict(cfg, cmd_latency_s=3.))
        if bad == "mask":
            run["catchment_sha256"] = "other"
        if bad == "arrivals":
            for ledger in (run["service_ledger"], *(run[w]["service_ledger"] for w in s.runner.WINDOWS)):
                ledger.update(cohort_arrived=11, unfinished_running_end=-1, completed_demand_ratio=1.1)
        if bad == "negative_tt":
            run["service_ledger"]["total_travel_time_s"] = -1.
            run["complete_clearance"]["service_ledger"]["total_travel_time_s"] = -1.
        if bad == "null_collision":
            run["service_ledger"]["collisions_total"] = None
        if bad == "v2":
            run["complete_clearance"]["reconciliation"]["co2_rel_error_v2"] = .55
        if bad == "tripinfo":
            run["tripinfo_conservation"]["max_rel_error"] = .81
        if bad == "worker":
            run["job_fingerprint"]["code_sha256"] = "a" * 64
        if bad == "routes":
            files = run["job_fingerprint"]["input_files_sha256"]
            files[next(k for k in files if k.endswith("cars.xml"))] = "b" * 64
        if bad == "missing_fingerprint":
            del run["job_fingerprint"]
        if bad == "missing_worker":
            del run["job_fingerprint"]["code_sha256"]
        if bad == "empty_files":
            run["job_fingerprint"]["input_files_sha256"] = {}
        s._write(cfg["out_json"], run)
        assert cli(*args) == 1, bad
        assert s._read(tmp_path / "STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json")["status"] == "INTEGRITY_HOLD"
        assert not csv_rows(tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv")
        assert not csv_rows(tmp_path / "STAGE3B_COMPLIANCE_TABLE.csv")


def test_stage3b_unsafe_treatments_keep_tables_but_fail_dominance(tmp_path):
    jobs = fleet_manifest(tmp_path, strategies=("grg_v8", "pure_red_v8", "glidepath_ead_v8"))
    for job in jobs:
        cfg = job["cfg"]
        arm = cfg["strategy"]
        run = fleet_result(cfg, co2=98. if arm in ("pure_red_v8", "glidepath_ead_v8") else None)
        if arm == "grg_v8" and len(job["axes"]) == 2:
            # The same event appears in both windows, in the system ledger and on both axes.
            for part in (run, run["fixed_window"], run["complete_clearance"]):
                part["service_ledger"].update(collisions_total=1, teleports_total=1)
        if arm == "glidepath_ead_v8" and cfg["fleet_profile"] == "bev_only":
            run["complete_clearance"]["service_ledger"]["teleports_total"] = 2
        if arm == "pure_red_v8" and (cfg["compliance"], cfg["cmd_latency_s"], cfg["speed_noise_mps"]) == (.5, .5, 0):
            run["fixed_window"]["service_ledger"]["collisions_total"] = 1
        s._write(cfg["out_json"], run)
    assert cli("evaluate-stage3b", "--manifest", tmp_path / "manifest.jsonl", "--out-root", tmp_path) == 0
    summary = s._read(tmp_path / "STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json")
    assert summary["status"] == "PASS" and summary["safety_ok"] is False
    assert summary["safety_events_by_arm"] == {
        "no_eco": dict(n_unsafe_runs=0, collisions_total=0, teleports_total=0),
        "grg_v8": dict(n_unsafe_runs=1, collisions_total=1, teleports_total=1),
        "glidepath_ead_v8": dict(n_unsafe_runs=1, collisions_total=0, teleports_total=2),
        "pure_red_v8": dict(n_unsafe_runs=1, collisions_total=1, teleports_total=0)}
    assert sum(r["n_unsafe_pairs"] for r in summary["conditions"]) == 3
    for r in summary["conditions"]:
        assert r["safety_ok"] == (r["n_unsafe_pairs"] == 0)
        if r["strategy"] == "grg_v8":
            assert r["n_dominates_no_eco"] == r["n_dominates_selected_baselines"] == int(r["safety_ok"])
    for axis, size in (("ELECTRIFICATION", 20), ("COMPLIANCE", 48)):
        rows = csv_rows(tmp_path / f"STAGE3B_{axis}_TABLE.csv")
        unsafe = [r for r in rows if r["safety_ok"] == "False"]
        assert len(rows) == size and len(unsafe) == 2
        assert all(float(r["delta_co2_kg"]) < 0 for r in unsafe)
        assert all(r["dominates_no_eco"] == r["dominates_selected_baselines"] == "False" for r in unsafe)


@pytest.mark.parametrize("window,key", [("fixed_window", "collisions_total"), ("complete_clearance", "teleports_total")])
def test_stage3b_unsafe_no_eco_holds(tmp_path, window, key):
    for job in fleet_manifest(tmp_path):
        cfg = job["cfg"]
        run = fleet_result(cfg)
        if cfg["strategy"] == "no_eco" and cfg["fleet_profile"] == "bev_only":
            run[window]["service_ledger"][key] = 1
        s._write(cfg["out_json"], run)
    assert cli("evaluate-stage3b", "--manifest", tmp_path / "manifest.jsonl", "--out-root", tmp_path) == 1
    summary = s._read(tmp_path / "STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json")
    assert summary["status"] == "INTEGRITY_HOLD" and "Unsafe no_eco" in summary["reason"]
    assert not csv_rows(tmp_path / "STAGE3B_ELECTRIFICATION_TABLE.csv")
    assert not csv_rows(tmp_path / "STAGE3B_COMPLIANCE_TABLE.csv")


@pytest.mark.parametrize("path", [
    ("co2_rel_error_v2",), ("net_elec_rel_error_v2",),
    ("zone_self_rel_error_v2", "core", "co2_kg"), ("zone_rel_error_v2", "outside", "pm10_g"),
    ("split_edge_self_rel_error_v2", "net_elec_kwh"), ("lane_grouped_edge_rel_error_v2", "nox_g"),
    ("split_lane_rel_error_v2", "co_g"), ("tripinfo_conservation", "relative_error", "co2_kg"),
    ("tripinfo_conservation", "max_vehicle_rel_error"),
])
def test_stage3b_rechecks_numeric_v2_even_with_positive_flags(tmp_path, path):
    cfg = fleet_manifest(tmp_path)[0]["cfg"]
    run = fleet_result(cfg)
    target = run["fixed_window"]["reconciliation"]
    for component in path[:-1]:
        target = target[component]
    target[path[-1]] = .002
    s.audit_v8_run(run, cfg)
    for invalid in (.002001, .81, float("nan"), float("inf"), None, -1.):
        target[path[-1]] = invalid
        with pytest.raises(ValueError, match="relative error"):
            s.audit_v8_run(run, cfg)


@pytest.fixture
def fixed_window_ledger():
    return dict(cohort_due_count=100, fixed_window_due_count=98, deferred_substep_departures=2,
                loaded=98, cohort_arrived=95, unfinished_running_end=1, uninserted_waiting_end=1,
                reservoir_removed=1, reservoir_removed_in_window=1, cohort_conservation_ok=True,
                cohort_conservation_residual=0, completed_demand_ratio=.95, total_travel_time_s=100.,
                collisions_total=0, teleports_total=0)


@pytest.mark.parametrize("loaded", [98, 99, 100])
def test_fixed_window_substep_conservation(fixed_window_ledger, loaded):
    s._audit_service(dict(fixed_window_ledger, loaded=loaded), "fixed_window")


@pytest.mark.parametrize("changes", [
    dict(deferred_substep_departures=1), dict(loaded=97), dict(loaded=101),
    dict(unfinished_running_end=3), dict(completed_demand_ratio=95 / 98),
    dict(fixed_window_due_count=98.), dict(deferred_substep_departures=2.), dict(loaded=98.),
    dict(cohort_conservation_residual=2), dict(cohort_conservation_ok=False),
])
def test_fixed_window_rejects_invalid_substep_ledger(fixed_window_ledger, changes):
    with pytest.raises(ValueError, match="fixed_window"):
        s._audit_service(dict(fixed_window_ledger, **changes), "fixed_window")


@pytest.mark.parametrize("name", ["system", "complete_clearance"])
def test_full_cohort_does_not_allow_deferrals(tmp_path, name):
    ledger = fleet_result(fleet_manifest(tmp_path)[0]["cfg"], due=100)["service_ledger"]
    for changes in (dict(deferred_substep_departures=2), dict(loaded=99), dict(loaded=101),
                    dict(cohort_arrived=98, completed_demand_ratio=.98)):
        with pytest.raises(ValueError, match=name):
            s._audit_service(dict(ledger, **changes), name)


def test_windows_share_full_cohort(tmp_path, fixed_window_ledger):
    cfg = fleet_manifest(tmp_path)[0]["cfg"]
    run = fleet_result(cfg, due=100)
    run["fixed_window"]["service_ledger"] = fixed_window_ledger
    s.audit_v8_run(run, cfg)
    fixed_window_ledger.update(cohort_due_count=99, deferred_substep_departures=1, completed_demand_ratio=95 / 99)
    with pytest.raises(ValueError, match="Inconsistent fixed_window demand"):
        s.audit_v8_run(run, cfg)


def test_stage3b_service_counts_when_conservation_flag_is_true(tmp_path):
    cfg = fleet_manifest(tmp_path)[0]["cfg"]
    run = fleet_result(cfg)
    ledger = run["fixed_window"]["service_ledger"]
    ledger.update(cohort_arrived=9, completed_demand_ratio=.9, reservoir_removed=1, reservoir_removed_in_window=1)
    s.audit_v8_run(run, cfg)
    for changes in (dict(reservoir_removed=0, reservoir_removed_in_window=0),
                    dict(unfinished_running_end=-1, uninserted_waiting_end=1),
                    dict(unfinished_running_end=1, uninserted_waiting_end=-1),
                    dict(cohort_due_count=-1), dict(cohort_arrived=-1),
                    dict(total_travel_time_s=-.1), dict(collisions_total=0.), dict(teleports_total=None)):
        run["fixed_window"]["service_ledger"] = dict(ledger, **changes)
        with pytest.raises(ValueError):
            s.audit_v8_run(run, cfg)


@pytest.mark.parametrize("arm_missing,base_missing,delta,hold", [
    (1, 0, -.5, True), (0, 1, .5, True), (1, 1, -1.5, True), (1, 0, -4., False),
])
def test_stage3b_censored_pairs_use_both_bounds(tmp_path, arm_missing, base_missing, delta, hold):
    for job in fleet_manifest(tmp_path):
        cfg = job["cfg"]
        untreated = cfg["strategy"] == "no_eco"
        run = fleet_result(cfg, due=100, running=base_missing if untreated else arm_missing,
                           co2=100. if untreated else 100. + delta)
        s._write(cfg["out_json"], run)
    assert cli("evaluate-stage3b", "--manifest", tmp_path / "manifest.jsonl", "--out-root", tmp_path) == int(hold)
    result = s._read(tmp_path / "STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json")
    assert result["status"] == ("CENSORED_HOLD" if hold else "PASS")
    rows = csv_rows(tmp_path / "STAGE3B_COMPLIANCE_TABLE.csv")
    row = next(r for r in rows if r["strategy"] == "grg_v8")
    price = 100. / (100 - base_missing)
    assert float(row["residual_adjusted_delta_upper_kg"]) == pytest.approx(
        delta + max(0, arm_missing - base_missing) * price)
    assert float(row["symmetric_delta_upper_kg"]) == pytest.approx(delta + (arm_missing + base_missing) * price)
    assert float(row["symmetric_delta_lower_kg"]) == pytest.approx(delta - (arm_missing + base_missing) * price)
    assert row["dominates_no_eco"] == row["dominates_selected_baselines"] == str(not hold)


def test_stage3b_bounds_each_selected_comparator_at_no_eco_price(tmp_path):
    for job in fleet_manifest(tmp_path, strategies=("grg_v8", "pure_red_v8")):
        cfg = job["cfg"]
        run = fleet_result(cfg, waiting=1, co2=97.) if cfg["strategy"] == "pure_red_v8" else fleet_result(cfg)
        s._write(cfg["out_json"], run)
    summary = {}
    rows = s._stage3b_tables(tmp_path / "manifest.jsonl", summary)["compliance"]
    assert summary["status"] == "CENSORED_HOLD"
    pair = next(p for p in summary["ambiguous_pairs"] if p["comparator"] == "pure_red_v8")
    assert pair["residual_adjusted_delta_upper_kg"] == -1 and pair["symmetric_delta_upper_kg"] == 9
    row = next(r for r in rows if r["strategy"] == "grg_v8")
    assert row["dominates_no_eco"] and not row["dominates_selected_baselines"]


def test_optional_ice_keeps_service_vehicles(tmp_path):
    jobs = fleet_manifest(tmp_path, "--include-ice")
    zero = [j["cfg"] for j in jobs if j["bev_share"] == 0]
    assert len(jobs) == 34 and len(zero) == 2 and zero[0]["fleet_profile"] == "default"
    path = Path(zero[0]["sumocfg"])
    with gzip.open(path.parent / ET.parse(path).find(".//route-files").get("value"), "rb") as f:
        routes = ET.parse(f)
    classes = {v.get("id"): v.get("emissionClass") for v in routes.findall("vType")}
    assert classes["bus"] == s.runner.OTHER_CLASSES["bus"]
    for vehicle in routes.findall("vehicle"):
        if vehicle.get("id") != "b":
            assert classes[vehicle.get("type")] in s.runner.PASSENGER_CLASSES[:-1]


def test_java_official_switches_and_live_matsim_events(tmp_path):
    java = s.berlin.JAVA
    jar = s.berlin.JAR
    source = s.JAVA_SOURCE.read_text(encoding="utf-8")
    reference = (s.ROOT / "scripts/real_road_mapping/java/CoupledOfficialRestrictedScenario.java").read_text(
        encoding="utf-8")
    for body in (source, reference):
        assert "extends OfficialCalibratedBaselineScenario" in body
    switch = "protected Config prepareConfig(Config config)"
    assert source.split(switch)[1].split("return prepared;")[0] == reference.split(switch)[1].split("return prepared;")[0]
    for signature in ("protected void prepareControler(Controler controler)", "handleEvent(PersonStuckEvent event)",
                      "notifyIterationEnds(IterationEndsEvent event)", "getFlowCapacityPerSec(t) * 3600.0",
                      "getFreespeed(t)", "PersonStuckEventHandler", "final_link_15min_car.csv.gz"):
        assert signature in source
    javac = java.with_name("javac.exe" if os.name == "nt" else "javac")
    if not javac.is_file() and shutil.which("javac"):
        javac = Path(shutil.which("javac"))
        java = javac.with_name("java.exe" if os.name == "nt" else "java")
    if not jar.exists() or not javac.is_file():
        pytest.skip("Live MATSim event probe requires javac and the Berlin 6.4 JAR")
    s.compile_cordon(java, jar, tmp_path)
    xml = tmp_path / "events.xml"
    changes = s.write_v8_network_change_events(xml, LINKS, .5, .75)
    helper = tmp_path / "Sample.java"
    helper.write_text("""
import java.nio.file.Path;
import java.util.*;
import org.matsim.api.core.v01.*;
import org.matsim.api.core.v01.events.*;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.controler.events.IterationEndsEvent;
import org.matsim.core.network.*;
import org.matsim.core.network.io.NetworkChangeEventsParser;
public class Sample {
    public static void main(String[] args) throws Exception {
        var c = ConfigUtils.createConfig();
        c.network().setTimeVariantNetwork(true);
        var net = NetworkUtils.createNetwork(c);
        var a = NetworkUtils.createAndAddNode(net, Id.createNodeId("a"), new Coord(0,0));
        var b = NetworkUtils.createAndAddNode(net, Id.createNodeId("b"), new Coord(100,0));
        var l = Id.createLinkId("L");
        NetworkUtils.createAndAddLink(net, l, a, b, 100, 12, 1800, 1);
        for (String id : List.of("C", "E", "M", "last")) {
            NetworkUtils.createAndAddLink(net, Id.createLinkId(id), b, a, 100, 12, 1800, 1);
        }
        var changes = new ArrayList<NetworkChangeEvent>();
        new NetworkChangeEventsParser(net, changes).parse(Path.of("events.xml").toUri().toURL());
        NetworkUtils.setNetworkChangeEvents(net, changes);
        var car = Id.createVehicleId("car");
        var pt = Id.createVehicleId("pt");
        var p = Id.createPersonId("p");
        var driver = Id.createPersonId("d");
        var metrics = new CoupledV8CordonScenario.FinalLinkAndPtMetrics(
            net, Path.of("."), 1, Set.of(pt), "R1D0M0", null, c.network().isTimeVariantNetwork());
        metrics.reset(0);
        metrics.handleEvent(new PersonStuckEvent(1, p, l, "walk"));
        metrics.reset(1);
        metrics.handleEvent(new PersonDepartureEvent(11, p, l, "pt", "pt"));
        metrics.handleEvent(new VehicleEntersTrafficEvent(12, driver, l, pt, "car", 1.0));
        metrics.handleEvent(new PersonEntersVehicleEvent(13, p, pt));
        metrics.handleEvent(new LinkEnterEvent(14, pt, l));
        metrics.handleEvent(new LinkLeaveEvent(19, pt, l));
        metrics.handleEvent(new PersonArrivalEvent(20, p, l, "pt"));
        metrics.handleEvent(new PersonDepartureEvent(25190, p, l, "car", "car"));
        metrics.handleEvent(new VehicleEntersTrafficEvent(25190, p, l, car, "car", 1.0));
        record Trip(String id, double start, double end) {}
        for (Trip trip : List.of(new Trip("L", 25190, 25215), new Trip("E", 28790, 28810),
                new Trip("C", 31500, 32400), new Trip("M", 38690, 40520),
                new Trip("last", 129591, 129600), new Trip("last", 129600, 129609))) {
            var link = Id.createLinkId(trip.id());
            metrics.handleEvent(new LinkEnterEvent(trip.start(), car, link));
            metrics.handleEvent(new LinkLeaveEvent(trip.end(), car, link));
        }
        metrics.handleEvent(new PersonStuckEvent(129610, p, l, "car"));
        metrics.notifyIterationEnds(new IterationEndsEvent(null, 1, false));
        var fixedConfig = ConfigUtils.createConfig();
        var fixed = NetworkUtils.createNetwork(fixedConfig);
        var u = NetworkUtils.createAndAddNode(fixed, Id.createNodeId("a"), new Coord(0,0));
        var v = NetworkUtils.createAndAddNode(fixed, Id.createNodeId("b"), new Coord(100,0));
        NetworkUtils.createAndAddLink(fixed, l, u, v, 100, 12, 1800, 1).setAllowedModes(Set.of("pt"));
        new CoupledV8CordonScenario.CordonEvents(fixed, null, fixedConfig.network().isTimeVariantNetwork())
            .writeReadback(Path.of("disabled.json"));
    }
}
""", encoding="utf-8")
    cp = os.pathsep.join((str(tmp_path), str(jar)))
    subprocess.run([str(javac), "-proc:none", "-cp", cp, str(helper)], check=True, cwd=tmp_path)
    subprocess.run([str(java), "-cp", cp, "Sample"], check=True, cwd=tmp_path)
    data = s._read(tmp_path / "nce_readback_verification.json")
    assert data["network_link_count"] == 5 and data["time_variant_network"] is True
    assert not data["links"]["C"]["modified"]
    assert s.verify_nce_readback(data, changes)
    disabled = s._read(tmp_path / "disabled.json")
    assert disabled["network_link_count"] == 1 and disabled["time_variant_network"] is False
    assert disabled["links"]["L"]["modified"] is False
    assert s.verify_nce_readback(disabled, {})
    rows = csv_rows(tmp_path / "final_link_hourly_car.csv.gz")
    quarters = csv_rows(tmp_path / "final_link_15min_car.csv.gz")
    # Each link has one complete in-horizon car traversal. The PT event on L
    # and the departure at 36:00 contribute nothing to either car ledger.
    expected = {"L": {27: 10, 28: 15}, "E": {31: 10, 32: 10}, "C": {35: 900},
                "M": {42: 10, 43: 900, 44: 900, 45: 20}, "last": {143: 9}}
    hourly = {"L": {6: 10, 7: 15}, "E": {7: 10, 8: 10}, "C": {8: 900},
              "M": {10: 910, 11: 920}, "last": {35: 9}}
    for ledger, key, times in ((quarters, "bin_15m", expected), (rows, "hour", hourly)):
        assert len(ledger) == sum(map(len, times.values()))
        for lid, overlaps in times.items():
            entries = {int(r[key]): r for r in ledger if r["link_id"] == lid}
            assert entries.keys() == overlaps.keys()
            duration = sum(overlaps.values())
            for index, seconds in overlaps.items():
                assert float(entries[index]["sum_tt_s"]) == seconds
                assert float(entries[index]["count"]) == pytest.approx(seconds / duration, abs=1e-12)
            assert sum(float(r["count"]) for r in entries.values()) == pytest.approx(1, abs=1e-12)
            distance = sum(float(r["count"]) * float(r["length_m"]) for r in entries.values())
            assert distance == pytest.approx(100, abs=1e-12)
    assert {r["bin_15m"]: float(r["capacity_veh_h"]) for r in quarters
            if r["link_id"] == "L"} == {"27": 1800., "28": 900.}
    # P0-1. Carry the JVM's fractional counts into both Python substitutions.
    # A unit mass per metre makes the two boundary crossings directly observable.
    def by_distance(df):
        distance = (df["count"] * df.length_m).to_numpy()
        return [distance, distance * 0, distance * 0, distance * 0]

    mapped = {lid: LINKS["L"] for lid in ("L", "E")}
    macro = s.macro_totals(tmp_path, mapped, s.argparse.Namespace(emissions=by_distance))
    assert macro["demand"]["core"] == pytest.approx(11.)  # 10 × (15/25 + 10/20)
    accounts = s.account_cordon(macro, micro_totals(), 30600)
    fixed = accounts["full_day_fixed_window"]["co2_kg"]
    clearance = accounts["full_day"]["co2_kg"]
    assert fixed["macro_all"] == pytest.approx(500., abs=1e-12)
    assert fixed["macro_cordon"] == 110. and fixed["coupled"] == 500 - 110 + 10
    assert clearance["macro_cordon"] == 160. and clearance["coupled"] == 500 - 160 + 12
    assert accounts["bins"][27]["co2_pt0_kg"] == 40.
    assert accounts["bins"][32]["co2_pt0_kg"] == 2.
    metrics = s._read(tmp_path / "final_system_metrics.json")
    assert metrics["n_link_hour_records"] == len(rows) and metrics["n_link_15min_records"] == len(quarters)
    assert metrics["pt_completed_legs"] == 1 and metrics["pt_total_travel_s"] == 9
    assert metrics["pt_total_pkm"] == pytest.approx(.1)
    assert metrics["uncompleted_legs"] == {"pt": 0, "car": 1}
    assert metrics["stuck_events_total"] == metrics["stuck_car_events"] == 1
