"""Stage 3A live bus and car accounting on a small SUMO cordon."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.stage11_v8_route_d import v8_7_stage3_matsim_and_bev as s


def test_live_bus_bins_across_cordon_and_clearance(tmp_path, monkeypatch):
    if not all(shutil.which(tool) for tool in ("netconvert", "emissionsDrivingCycle")):
        pytest.skip("SUMO tools are unavailable")
    (tmp_path / "nodes.xml").write_text(
        '<nodes><node id="W" x="-300" y="0"/><node id="E" x="300" y="0"/>'
        '<node id="S" x="0" y="-300"/><node id="N" x="0" y="300"/>'
        '<node id="F" x="600" y="0"/><node id="J" x="0" y="0" type="traffic_light"/></nodes>')
    (tmp_path / "edges.xml").write_text(
        '<edges><edge id="in" from="W" to="J"/><edge id="out" from="J" to="E"/>'
        '<edge id="far" from="E" to="F"/>'
        '<edge id="cross" from="S" to="J"/><edge id="north" from="J" to="N"/></edges>')
    subprocess.run(["netconvert", "-n", "nodes.xml", "-e", "edges.xml", "-o", "net.xml"],
                   cwd=tmp_path, check=True, capture_output=True)
    net = tmp_path / "net.xml"
    mask = s.runner.build_frozen_catchment(net, ["in"])
    schedule = tmp_path / "case.sumocfg"
    schedule.write_text('<configuration><input><net-file value="net.xml"/>'
                        '<route-files value="cars.xml"/></input></configuration>')
    cfg = dict(sumocfg=str(schedule), net_xml=str(net), controlled_edges=["in"],
               warmup_s=0, scoring_start_s=25200, scoring_end_s=28800, clearance_end_s=29700,
               seed=1, expected_catchment_sha256=mask["catchment_sha256"], fleet_profile="berlin_2022_official",
               strategy="no_eco", time_to_teleport=-1)
    (tmp_path / "cars.xml").write_text(
        '<routes><vType id="bus" vClass="bus"/><route id="path" edges="in out"/>'
        '<route id="beyond" edges="in out far"/><vehicle id="p" depart="25201" route="path"/>'
        '<vehicle id="b" type="bus" depart="25220" route="beyond">'
        '<stop lane="in_0" endPos="150" duration="20" parking="true"/></vehicle>'
        '<vehicle id="late" type="bus" depart="28795" route="path"/></routes>')
    libsumo = pytest.importorskip("libsumo")
    set_class = libsumo.vehicle.setEmissionClass
    types = {}

    def observe_type(vid, emission):
        set_class(vid, emission)
        types[vid] = libsumo.vehicle.getTypeID(vid)

    monkeypatch.setattr(libsumo.vehicle, "setEmissionClass", observe_type)
    run, bins, buses = s._live_bins(cfg)
    assert types["b"] == "bus@b" and types["late"] == "bus@late"
    assert bins["co2_kg"][28] > 0 and buses[28] > 0
    assert buses[31] > 0 and buses[32] > 0
    for field in s.ENERGY:  # The late diesel bus is the only vehicle in these bins.
        assert bins[field][31:33] == pytest.approx([0., 0.], abs=1e-12)
    # Only b travels outside. Only late finishes after 08:00, inside the ring.
    fixed, full = run["fixed_window"], run["complete_clearance"]
    assert fixed["service_ledger"]["cohort_arrived"] == 2
    assert full["service_ledger"]["cohort_arrived"] == 3
    assert full["arrival_interval_from_tripinfo"]["co2_kg"] > fixed["arrival_interval_from_tripinfo"]["co2_kg"]
    for window, indices in ((fixed, s.PEAK), (full, s.BINS)):
        live = window["emissions_live"]
        outside = live["outside"]["co2_kg"]
        assert outside > 0
        inside = sum(buses[i] for i in indices)
        assert inside + outside == pytest.approx(window["service_ledger"]["bus_co2_kg"], abs=1e-6)
        assert inside + bins["co2_kg"][28] == pytest.approx(live["catchment_total"]["co2_kg"], abs=1e-6)
