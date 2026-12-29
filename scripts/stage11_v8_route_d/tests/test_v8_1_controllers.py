"""Controller and command-lifetime checks, including the isolated SUMO qualification."""

import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.stage11_v8_route_d import v8_1_controllers_and_qualification as ctrl
from scripts.stage11_v8_route_d import v8_2_catchment_observer_and_runner as runner


ORIGINALS = ("glosa_std_v8", "glidepath_ead_v8", "queue_ead_v8", "eco_mpc_v8")
DI = ("glosa_di_v8", "glidepath_di_v8", "queue_di_v8", "eco_mpc_di_v8")
STORAGE = ("grg_v8", "pure_red_storage_v8", *DI)
RED = (*STORAGE, "grg_h_v8", "pure_red_v8", "grg_withholding_v8")


@pytest.fixture
def state():
    return ctrl.ApproachState(
        veh_id="A", now_s=5.0, sim_dt=0.5, speed_mps=12.0, speed_limit_mps=13.89,
        dist_to_stopline_m=100.0, lane_id="in_0", edge_id="in", movement_id="in_0|tl|1|left_0",
        tl_id="tl", tl_link_index=1, phase_index=0, signal_state="r", is_actuated=False,
        timing=ctrl.MovementTiming("r", 10, 10, 35, 35, 60, True),
        queue_veh_ahead_same_lane=0, upstream_lane_occ_veh=1, upstream_lane_cap_veh=12,
        receiving_lane_occ_veh=0, receiving_lane_cap_veh=10,
        forecast_upstream_peak_veh=None, forecast_receiving_peak_veh=None,
        leader_gap_m=None, leader_speed_mps=None, detector_max_gap_s=None,
        detector_time_since_last_veh_s=None, predicted_det_headway_native_s=None,
        predicted_det_headway_advised_s=None,
    )


def test_tournament(state):
    legacy = {name.replace("_v8", "_v7") for name in DI}
    assert len(ctrl.V8_STRATEGIES) == 19
    assert ctrl.V8_STRATEGIES[ctrl.V8_STRATEGIES.index("grg_v8") + 1] == "grg_h_v8"
    assert set(ctrl.V8_STRATEGIES) == {"no_eco", "pure_red_v7", *legacy, *ORIGINALS, *RED}
    assert ctrl.V8ControllerSuite("no_eco").compute_command(state, 0) is None


def test_full_qualification(tmp_path):
    from scripts.stage11_v8_route_d.v8_5_stage2_phase_diagram import _platoon_responses

    out = tmp_path / "qualification" / "V8_1_QUALIFICATION_684.json"
    assert ctrl.main(["--run-qualification", "--out-json", str(out)]) == 0
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["passed"] and result["cases_passed"] == result["cases_run"] == 684
    assert result["prohibited_commands"] == 0
    assert "grg_h_v8" in result["advisory_telemetry_by_arm"]
    assert set(_platoon_responses(out)) == set(ctrl.V8_STRATEGIES)
    cases = [row for row in result["cases"] if row["strategy"] == "grg_h_v8"]
    assert len(cases) == 36 and all(row["passed"] for row in cases)
    assert all(row["observed"].get(key, 0) == 0 for row in cases
               for key in ("red_accel", "yellow", "nonred", "post_green"))


def test_historical_red_counterexample_is_preserved(state):
    legacy = replace(state, speed_mps=6.0, phase_remaining_s=10.0, legacy_approach_occ=0.1,
                     legacy_queue_veh_ahead=0)
    assert ctrl.V8ControllerSuite("glosa_di_v7").compute_command(legacy, 0) == 9.5
    assert ctrl.V8ControllerSuite("pure_red_v7").compute_command(legacy, 0) == pytest.approx(100 / 11)
    suite = ctrl.V8ControllerSuite("glosa_di_v7")
    assert suite.compute_command(replace(legacy, legacy_queue_veh_ahead=None)) is None
    assert suite.telemetry["abstain_sensing"] == 1


@pytest.mark.parametrize("arm", RED)
def test_red_counterexample_and_positive_control(state, arm):
    suite = ctrl.V8ControllerSuite(arm, withhold_keep_prob=1.0)
    for loss in (0.0, 2.0):  # 10 m/s exact target and the default startup loss
        speed = suite.compute_command(replace(state, speed_mps=6.0, startup_lost_time_s=loss), 0)
        assert speed is None or 0 <= speed <= 6.0
    assert 0 < suite.compute_command(state, 1) < state.speed_mps


@pytest.mark.parametrize("arm", RED + ORIGINALS)
def test_yellow_abstention(state, arm):
    suite = ctrl.V8ControllerSuite(arm, withhold_keep_prob=1.0)
    for signal in ("y", "Y"):
        yellow = replace(state, signal_state=signal, timing=replace(state.timing, signal_state=signal))
        assert suite.compute_command(yellow, 0) is None


def test_phase_windows_follow_the_selected_link_through_multiple_red_phases():
    ring = [
        SimpleNamespace(state="Gr", duration=12, minDur=8, maxDur=15),
        SimpleNamespace(state="gr", duration=9, minDur=5, maxDur=14),
        SimpleNamespace(state="rG", duration=20, minDur=12, maxDur=25),
        SimpleNamespace(state="ry", duration=3),
    ]
    fixed = ctrl.compute_movement_phase_windows(ring, 0, 3, 1, False)
    assert fixed.timing_valid and fixed.signal_state == "r"
    assert fixed.earliest_green_s == fixed.latest_green_s == 9 + 9
    assert fixed.earliest_red_s == fixed.latest_red_s == 18 + 20 + 3
    assert fixed.cycle_s == 44
    actuated = ctrl.compute_movement_phase_windows(ring, 0, 3, 1, True)
    assert actuated.timing_valid
    assert (actuated.earliest_green_s, actuated.latest_green_s) == (5 + 5, 12 + 14)
    assert (actuated.earliest_red_s, actuated.latest_red_s) == (10 + 12 + 3, 26 + 25 + 3)
    wrapped = ctrl.compute_movement_phase_windows(ring, 3, 1, 1, False)
    assert wrapped.earliest_green_s == 2 + 12 + 9


def test_green_spans_two_phases_and_ends_at_yellow(state):
    phases = [dict(state=c, duration=d) for c, d in zip("Ggyr", (4, 8, 3, 12))]
    w = ctrl.compute_movement_phase_windows(phases, 0, 3, 0, False)
    assert (w.earliest_green_s, w.green_end_s, w.earliest_red_s, w.next_green_s) == (0, 9, 12, 24)
    current = replace(state, timing=w, tl_link_index=0, signal_state="G", speed_mps=8.0)
    # A green departure is available across the switch from protected to permissive green.
    assert ctrl.V8ControllerSuite("glidepath_ead_v8").compute_command(current) == 8.75
    assert ctrl.compute_grg_command(current) is None


def test_native_switch_observation_applies_to_current_phase_only():
    phases = [dict(state="r", duration=10, minDur=5, maxDur=20),
              dict(state="r", duration=2), dict(state="G", duration=8)]
    # Elapsed + observed remaining exceeds the nominal red duration.
    static = ctrl.compute_movement_phase_windows(phases, 0, 9, 0, False, 4)
    actuated = ctrl.compute_movement_phase_windows(phases, 0, 9, 0, True, 4)
    assert (static.earliest_green_s, static.latest_green_s) == (6, 6)
    assert (actuated.earliest_green_s, actuated.latest_green_s) == (6, 13)
    assert (actuated.earliest_red_s, actuated.latest_red_s) == (14, 21)


@pytest.mark.parametrize("colors,arm,distance,speed,expected", [
    ("rrrrrrrrGyrr", "glidepath_ead_v8", 20., 8., 8.75),
    ("rrGyrrrrrrrr", "grg_v8", 120., 6., 120 / 21.5),
    ("rrGyrrrrrrrr", "grg_h_v8", 120., 6., 120 / 21.5),
])
def test_qualification_matches_runner_after_actuated_extension(colors, arm, distance, speed, expected):
    # SUMO cross phase durations, probing the through and conflicting signal
    # sequences on the qualification lane at phase 8, 0.5 s beyond minDur.
    durations = (3, 3, 25, 3, 3, 5, 3, 3, 33, 3, 3, 5)
    phases = [dict(state="r" * 7 + color, duration=d) for color, d in zip(colors, durations)]
    for i, lo, hi in [(2, 20, 30), (5, 5, 10), (8, 28, 35), (11, 5, 10)]:
        phases[i].update(minDur=lo, maxDur=hi)
    program = dict(type="actuated", phases=phases, params={})
    signal = ("0", 7, distance, colors[8])
    car = runner.Vehicle("1si_1", 135.75 - distance, speed, 13.89)
    api = SimpleNamespace(
        simulation=SimpleNamespace(getTime=lambda: 88.5),
        trafficlight=SimpleNamespace(getPhase=lambda _: 8, getSpentDuration=lambda _: 28.5,
                                     getNextSwitch=lambda _: 91., getParameter=lambda *_: "3"),
        lane=SimpleNamespace(getLastStepVehicleIDs=lambda lane: ["A"] if lane == car.lane else [],
                             getLastStepVehicleNumber=lambda _: 0,
                             getLength=lambda lane: 135.75 if lane == car.lane else 127.07),
        vehicle=SimpleNamespace(getLanePosition=lambda _: car.pos, getSpeed=lambda _: speed,
                                getAllowedSpeed=lambda _: car.allowed, getNextTLS=lambda _: [signal],
                                getLeader=lambda *_: None),
        inductionloop=SimpleNamespace(getPosition=lambda _: 115., getTimeSinceDetection=lambda _: 3.5),
    )
    qualified = ctrl._observe_approach(api, phases, "loop", 0., arm)["A"]
    movement = dict(movement_id="1si_1|0|7|2o_0", upstream_cap_veh=18, receiving_cap_veh=16, to_lane="2o_0")
    detector = dict(lane_id=car.lane, position_m=115., time_since_detection_s=3.5)
    topology = dict(lane_edges={car.lane: "1si"}, lane_lengths={car.lane: 135.75, "2o_0": 127.07},
                    lane_predecessors={car.lane: ("1fi_0",)})
    ctx = runner.DecisionContext(arm, api, 88.5, .5, "A", car, movement, signal,
                                 {car.lane: [car], "2o_0": []}, topology,
                                 {"0": {"loop": detector}})
    production = runner._approach(ctrl, ctx, 8, 28.5, program, 2.5, 0., .25, {"A": (0, None)}, {})
    assert qualified.phase_remaining_s == production.phase_remaining_s == 2.5
    assert qualified.timing == production.timing
    up, rec = (2, 1) if arm == "grg_h_v8" else (None, None)
    assert qualified.forecast_upstream_peak_veh == production.forecast_upstream_peak_veh == up
    assert qualified.forecast_receiving_peak_veh == production.forecast_receiving_peak_veh == rec
    if colors[8] == "G":
        assert qualified.timing.green_end_s == 2.5
    else:
        assert qualified.timing.earliest_green_s == 19.5
    qualification_commands, runner_commands = {}, {}
    ctrl.V8ControllerSuite(arm).step([qualified], 177, qualification_commands.__setitem__)
    ctrl.V8ControllerSuite(arm).step([production], 177, runner_commands.__setitem__)
    assert qualification_commands == runner_commands == {"A": expected}


@pytest.mark.parametrize("phase", [
    dict(state="Gr", duration=10),  # green only for the other link
    dict(state="G", duration=10),
    dict(state="rG", duration=10, minDur=12, maxDur=8),
    dict(state="rG", duration=float("nan")),
])
def test_invalid_timing_abstains(state, phase):
    ring = [dict(state="Gr", duration=10), phase]
    timing = ctrl.compute_movement_phase_windows(ring, 0, 1, 1, True)
    assert not timing.timing_valid
    counts = {}
    assert ctrl.compute_grg_command(replace(state, timing=timing), telemetry=counts) is None
    assert counts["abstain_signal"] == 1


@pytest.mark.parametrize("braking", [1.0, 1.5, 2.0])
def test_braking_bound_and_queue_slot(state, braking):
    suite = ctrl.V8ControllerSuite("grg_v8", b_c=braking)
    assert suite.compute_command(state, 0) == 12 - braking * 0.5
    # At 140 m, a single extra queued vehicle moves the target from 11.67 to 10 m/s.
    far = replace(state, dist_to_stopline_m=140.0)
    assert suite.compute_command(far, 1) == pytest.approx(140 / 12)
    assert suite.compute_command(replace(far, queue_veh_ahead_same_lane=1), 2) == 12 - braking * 0.5
    assert suite.compute_command(replace(far, dist_to_stopline_m=144.0), 3) is None


def test_discharge_slot_and_safety_floors(state):
    counts = {}
    limited = replace(state, speed_limit_mps=5.0)
    assert ctrl.compute_grg_command(limited, telemetry=counts) is None
    assert counts["abstain_discharge"] == 1
    assert ctrl.compute_grg_command(limited, enable_discharge_guard=False) == 5.0
    close = replace(state, leader_gap_m=7.9, leader_speed_mps=10.0)
    assert ctrl.compute_grg_command(close) is None
    slow = replace(state, speed_mps=1.7, dist_to_stopline_m=16.0)
    assert ctrl.compute_grg_command(slow, enable_discharge_guard=False) is None


def test_discharge_uses_green_end_and_followers_slot(state):
    # The front can reach its 12 s slot, but a close follower with a 24 m
    # spacing would miss its 14 s slot at the advised speed.
    pair = replace(state, dist_to_stopline_m=140, follower_speed_mps=12, follower_gap_m=24)
    assert ctrl.compute_grg_command(pair, enable_discharge_guard=False) == pytest.approx(140 / 12)
    assert ctrl.compute_grg_command(pair) is None
    short = replace(state, timing=replace(state.timing, green_end_s=11.5))
    assert ctrl.compute_grg_command(short) is None


@pytest.mark.parametrize("remaining", [1.2, 1.5])
def test_command_must_expire_before_green(state, remaining):
    timing = replace(state.timing, earliest_green_s=remaining, latest_green_s=remaining)
    near = replace(state, timing=timing, dist_to_stopline_m=24, cmd_latency_s=1.0)
    counts = {}
    assert ctrl.compute_grg_command(near, telemetry=counts) is None
    assert counts["abstain_signal"] == 1


def test_empty_controlled_set_releases_every_vehicle(state):
    suite = ctrl.V8ControllerSuite("grg_v8")
    calls = []

    def send(vid, speed):
        calls.append((vid, speed))

    suite.step([state, replace(state, veh_id="B")], 0, send)
    assert sorted(calls) == [("A", 11.25), ("B", 11.25)]
    calls.clear()
    suite.clear_stale_commands(active_vehicle_ids=set(), set_speed=send)
    assert sorted(calls) == [("A", -1.0), ("B", -1.0)]


def test_old_red_at_exact_switch_releases_even_a_frozen_request(state):
    suite = ctrl.V8ControllerSuite("pure_red_v7")
    issued = {}
    approach = replace(state, dist_to_stopline_m=30.0, phase_remaining_s=0.5)
    suite.step([approach], 0, issued.__setitem__)
    assert issued["A"] > 0
    boundary = replace(approach, now_s=5.5, phase_remaining_s=0.0)
    assert suite.compute_command(boundary) > 0
    suite.step([boundary], 1, issued.__setitem__)
    assert issued["A"] == -1.0 and suite.telemetry["abstain_phase_boundary"] == 1


def test_ring_index_alone_clears_delayed_request_between_red_phases(state):
    suite = ctrl.V8ControllerSuite("grg_v8")
    issued = {}
    ring = [dict(state=c, duration=10) for c in "rrG"]
    for step, index in enumerate((0, 1, 1)):
        timing = ctrl.compute_movement_phase_windows(ring, index, 0, 0, False)
        suite.step([replace(state, timing=timing, now_s=5.0 + step * 0.5, cmd_latency_s=0.5)],
                   step, issued.__setitem__)
        if step < 2:
            assert not issued
    assert issued["A"] == 11.25


@pytest.mark.parametrize("change", [
    dict(phase_index=1), dict(lane_id="in_1"), dict(movement_id="in_0|tl|1|right_0")])
def test_release_includes_red_to_red_transition(state, change):
    suite = ctrl.V8ControllerSuite("grg_v8")
    calls = []

    def send(vid, speed):
        calls.append((vid, speed))

    suite.step([state], 0, send)
    changed = replace(state, now_s=5.5, **change)
    suite.clear_stale_commands({"A"}, send, states={"A": changed})
    assert calls == [("A", 11.25), ("A", -1.0)]


def test_delayed_command_is_revalidated_at_delivery(state):
    suite = ctrl.V8ControllerSuite("grg_v8")
    delayed = replace(state, cmd_latency_s=1.0)
    issued = {}
    suite.step([delayed], 0, issued.__setitem__)
    suite.step([replace(delayed, now_s=5.5)], 1, issued.__setitem__)
    assert not issued
    jam = replace(delayed, now_s=6.0, receiving_lane_occ_veh=10)
    suite.step([jam], 2, issued.__setitem__)
    assert issued.get("A", -1) == -1
    assert suite.telemetry["abstain_storage"] > 0


def test_delayed_command_cancelled_on_receiving_lane_change(state):
    suite = ctrl.V8ControllerSuite("grg_v8", cmd_latency_s=0.5)
    issued = {}
    suite.step([state], 0, issued.__setitem__)
    right = replace(state, movement_id="in_0|tl|1|right_0", now_s=5.5)
    suite.step([right], 1, issued.__setitem__)
    assert not issued
    suite.step([replace(right, now_s=6.0)], 2, issued.__setitem__)
    assert issued == {"A": 11.25}


def test_delayed_command_cannot_accelerate_after_native_braking(state):
    suite = ctrl.V8ControllerSuite("grg_v8")
    issued = {}
    delayed = replace(state, cmd_latency_s=0.5)
    suite.step([delayed], 0, issued.__setitem__)
    slower = replace(delayed, now_s=5.5, speed_mps=10.0)
    assert suite.compute_command(slower) == 9.25
    suite.step([slower], 1, issued.__setitem__)
    assert not issued and suite.telemetry["abstain_latency"] == 1


def test_missing_sensing_releases_previous_request(state):
    suite = ctrl.V8ControllerSuite("grg_v8")
    issued = {}
    suite.step([state], 0, issued.__setitem__)
    assert issued["A"] > 0
    suite.step([replace(state, now_s=5.5, speed_mps=float("nan"))], 1, issued.__setitem__)
    assert issued["A"] == -1 and suite.telemetry["abstain_sensing"] == 1


def test_empty_step_cancels_pending_command_before_reentry(state):
    suite = ctrl.V8ControllerSuite("grg_v8")
    delayed = replace(state, cmd_latency_s=1.0)
    issued = {}
    suite.step([delayed], 0, issued.__setitem__)
    suite.step([], 1, issued.__setitem__)
    for step in (2, 3, 4):
        suite.step([replace(delayed, now_s=5.0 + step * 0.5)], step, issued.__setitem__)
        if step < 4:
            assert issued.get("A", -1) == -1
    assert issued["A"] == 11.25


@pytest.mark.parametrize("arm", STORAGE)
def test_lane_and_receiving_storage(state, arm):
    suite = ctrl.V8ControllerSuite(arm)
    pocket = replace(state, upstream_lane_occ_veh=5, upstream_lane_cap_veh=5)
    free = replace(pocket, veh_id="B", lane_id="in_1", movement_id="in_1|tl|1|out_0", upstream_lane_occ_veh=0)
    issued = {}
    suite.step([pocket, free], 0, issued.__setitem__)
    assert issued.get("A", -1) == -1 and issued["B"] > 0
    assert suite.compute_command(replace(state, receiving_lane_occ_veh=10), 1) is None
    assert suite.compute_command(replace(state, receiving_lane_cap_veh=None), 2) is None
    assert suite.telemetry["abstain_storage"] == 3


def test_forecast_storage_slack(state):
    one_left = replace(state, forecast_upstream_peak_veh=11, forecast_receiving_peak_veh=9)
    assert ctrl.compute_grg_command(one_left) == 11.25
    assert ctrl.compute_grg_command(replace(one_left, forecast_upstream_peak_veh=12)) is None
    assert ctrl.compute_grg_command(replace(one_left, forecast_receiving_peak_veh=10)) is None
    assert ctrl.compute_grg_command(replace(state, receiving_lane_occ_veh=9)) is None


def test_grg_h_at_14_of_15_cannot_relax_grg_with_no_approaching_traffic(state):
    near_full = replace(state, upstream_lane_occ_veh=14, upstream_lane_cap_veh=15,
                        receiving_lane_cap_veh=30)
    assert ctrl.V8ControllerSuite("grg_v8").compute_command(near_full) is None
    peaks = ctrl.forecast_storage_peaks(state.timing, 14, 0, approaching=0, outflow=20)
    assert peaks == (15, 1)
    suite = ctrl.V8ControllerSuite("grg_h_v8")
    for peak in (14, peaks[0]):
        assert suite.compute_command(replace(near_full, forecast_upstream_peak_veh=peak)) is None
    assert suite.compute_command(replace(state, receiving_lane_occ_veh=9, forecast_receiving_peak_veh=9)) is None
    assert suite.compute_command(state) == 11.25


def test_empty_movement_clears_latch_after_two_clean_cycles(state):
    suite = ctrl.V8ControllerSuite("grg_h_v8")
    for tick, signal in enumerate("rGr"):
        suite.step([replace(state, speed_mps=0., signal_state=signal)], tick, lambda *_: None)
    assert suite.compute_command(state) is None
    for tick, signal in enumerate("GrGr", start=3):
        suite.step([], tick, lambda *_: None, movement_signals={state.movement_id: (signal, 0, 12, 0, 10)})
        if tick < 6:
            assert suite.compute_command(state) is None
    assert suite.telemetry["hysteresis_latch_clears"] == 1
    assert suite.compute_command(state) == 11.25


def test_grg_h_forecast_latches_before_any_command_on_the_movement(state):
    base = replace(state, upstream_lane_occ_veh=2, receiving_lane_occ_veh=3, receiving_lane_cap_veh=5)
    upstream, receiving = ctrl.forecast_storage_peaks(base.timing, 2, 3, approaching=0, outflow=0)
    assert (upstream, receiving) == (3, 5)
    full = replace(base, veh_id="B", forecast_upstream_peak_veh=upstream, forecast_receiving_peak_veh=receiving)
    suite = ctrl.V8ControllerSuite("grg_h_v8")
    assert suite.compute_command(full) is None
    assert suite.compute_command(base) == 11.25
    other = replace(base, veh_id="C", movement_id="in_0|tl|2|out_0")
    sent = {}
    suite.step([base, full, other], 0, sent.__setitem__)
    assert sent == {"C": 11.25}
    assert suite.telemetry["hysteresis_latch_activations"] == 1
    assert suite.telemetry["abstain_hysteresis_latch"] == 2
    assert suite.compute_command(base) is None
    frozen = ctrl.V8ControllerSuite("grg_v8")
    frozen.step([base, full], 0, sent.__setitem__)
    assert sent["A"] == 11.25 and "B" not in sent
    assert frozen.compute_command(base) == 11.25
    assert "hysteresis_latch_activations" not in frozen.telemetry


@pytest.mark.parametrize("final_green,post_green", [(1., 4.), (4., 1.)])
def test_grg_h_nonclearance_requires_two_consecutive_clean_cycles(state, final_green, post_green):
    suite = ctrl.V8ControllerSuite("grg_h_v8")
    frozen = ctrl.V8ControllerSuite("grg_v8")
    tick = 0

    def observe(signal, speed, spare=2):
        nonlocal tick
        current = replace(state, now_s=5 + tick * .5, signal_state=signal, speed_mps=speed,
                          timing=replace(state.timing, signal_state=signal),
                          forecast_receiving_peak_veh=state.receiving_lane_cap_veh - spare)
        for controller in (suite, frozen):
            controller.step([current], tick, lambda *_: None)
        tick += 1

    observe("r", 0.)
    observe("G", final_green)
    observe("y", post_green)
    assert suite.telemetry["hysteresis_latch_activations"] == 1
    assert suite.compute_command(state) is None
    assert frozen.compute_command(state) == 11.25
    for spare in (2, 1, 2, 2):
        observe("r", 12., spare)
        assert suite.compute_command(state) is None
        observe("G", 12.)
        observe("y", 12.)
    assert suite.compute_command(state) == 11.25
    assert suite.telemetry["hysteresis_latch_clears"] == 1
    assert suite.telemetry["hysteresis_latch_activations"] == 1


def test_grg_h_discharged_pre_green_queue_does_not_latch(state):
    suite = ctrl.V8ControllerSuite("grg_h_v8")
    for tick, (signal, speed, vid) in enumerate([("r", 0., "A"), ("G", 0., "A"), ("G", 8., "A"), ("r", 0., "B")]):
        current = replace(state, signal_state=signal, speed_mps=speed, veh_id=vid,
                          timing=replace(state.timing, signal_state=signal))
        suite.step([current], tick, lambda *_: None)
    assert suite.compute_command(state) == 11.25
    assert suite.telemetry["hysteresis_latch_activations"] == 0


@pytest.mark.parametrize("arm", ("grg_v8", "grg_h_v8", *DI))
def test_detector_uncertainty_and_missing_prediction(state, arm):
    suite = ctrl.V8ControllerSuite(arm)
    sensed = replace(state, is_actuated=True, detector_max_gap_s=3.0,
                     detector_time_since_last_veh_s=1.0, predicted_det_headway_native_s=2.2,
                     predicted_det_headway_advised_s=2.9)
    assert suite.compute_command(sensed, 0) is None
    assert suite.compute_command(replace(sensed, predicted_det_headway_advised_s=None), 1) is None
    assert suite.telemetry["abstain_detector"] == 2
    assert suite.compute_command(replace(sensed, predicted_det_headway_advised_s=2.75), 2) > 0


def test_second_detector_and_observed_distance(state):
    sensed = replace(state, is_actuated=True, detector_max_gap_s=3,
                     detector_time_since_last_veh_s=1.0, detector_distance_m=20.0)
    # 1 + 20/12 fits, but 1 + 20/11.25 + 0.25 exceeds the extension limit.
    assert ctrl.compute_grg_command(sensed) is None
    near = replace(sensed, detector_distance_m=10.0)
    assert ctrl.compute_grg_command(near) == 11.25
    assert ctrl.compute_grg_command(replace(near, secondary_detectors=((20., 1., 3.),))) is None


def test_secondary_detector_uses_actual_glosa_speed(state):
    suite = ctrl.V8ControllerSuite("glosa_di_v8")
    sensed = replace(state, is_actuated=True, detector_max_gap_s=3.0,
                     detector_distance_m=10.0, detector_time_since_last_veh_s=1.0)
    proposed = suite.compute_command(sensed)
    assert proposed == pytest.approx(11.175)
    assert 1 + 19.6 / 11.25 + .25 < 3 < 1 + 19.6 / proposed + .25
    guarded = replace(sensed, secondary_detectors=((19.6, 1., 3.),))
    assert suite.compute_command(guarded) is None
    assert suite.telemetry["abstain_detector"] == 1
    relaxed = ctrl.V8ControllerSuite("glosa_di_v8", headway_uncertainty_s=.24)
    assert relaxed.compute_command(guarded) == proposed


def test_secondary_detector_checks_queued_speed_using_current_readings(state):
    suite = ctrl.V8ControllerSuite("glosa_di_v8", cmd_latency_s=.5)
    issued = {}
    sensed = replace(state, is_actuated=True, detector_distance_m=10.0,
                     detector_time_since_last_veh_s=1.0, detector_max_gap_s=3.0,
                     secondary_detectors=((25., .5, 3.),))
    suite.step([sensed], 0, issued.__setitem__)
    assert suite.compute_command(sensed) == pytest.approx(11.175)
    # The fresh faster proposal fits. The queued speed would miss the detector.
    now = replace(sensed, now_s=5.5, speed_mps=12.3, detector_distance_m=4.6,
                  secondary_detectors=((19.6, 1., 3.),))
    assert suite.compute_command(now) > 11.25
    suite.step([now], 1, issued.__setitem__)
    assert not issued and suite.telemetry["abstain_delivery_detector"] == 1


@pytest.mark.parametrize("arm", ("eco_mpc_v8", "eco_mpc_di_v8"))
@pytest.mark.parametrize("success,first", [(False, -1.0), (True, float("nan"))])
def test_failed_or_nonfinite_solver_with_populated_iterate(state, monkeypatch, arm, success, first):
    def solve(fun, x0, **kwargs):
        assert kwargs["method"] == "SLSQP"
        return SimpleNamespace(success=success, x=np.full_like(x0, first))

    monkeypatch.setattr(ctrl, "minimize", solve)
    suite = ctrl.V8ControllerSuite(arm)
    assert suite.compute_command(state, 0) is None
    assert suite.telemetry["abstain_solver"] == 1


def test_withholding_key_and_frequency(state):
    p, n = 0.37, 4000
    suite = ctrl.V8ControllerSuite("grg_withholding_v8", seed=42, withhold_keep_prob=p)
    replay = ctrl.V8ControllerSuite("grg_withholding_v8", seed=42, withhold_keep_prob=p)
    plain = ctrl.V8ControllerSuite("pure_red_v8").compute_command(state, 0)
    assert plain is not None
    draws = [suite.compute_command(state, i) for i in range(n)]
    assert draws[::-1] == [replay.compute_command(state, i) for i in reversed(range(n))]
    for i, command in enumerate(draws):
        key = hashlib.sha256(f"42:A:{i}".encode()).digest()
        assert command == (plain if int.from_bytes(key, "big") / 2**256 < p else None)
    assert suite.telemetry["abstain_withholding"] == draws.count(None)
    assert abs(draws.count(plain) / n - p) < 0.025


def test_matching_uses_red_opportunities_and_delivered_advisories(state):
    suite = ctrl.V8ControllerSuite("grg_v8", cmd_latency_s=.5)
    for step, signal in enumerate(("r", "r", "y")):
        obs = replace(state, now_s=5. + step * .5, signal_state=signal)
        suite.step([obs], step, lambda vid, speed: None)
    assert suite.telemetry["eligible_red_steps"] == 2
    assert suite.telemetry["commanded_steps"] == 1
    assert suite.telemetry["empirical_advisory_rate"] == .5
    plain = {"advisory_telemetry": {"eligible_red_steps": 10, "commanded_steps": 8}}
    grg = {"telemetry": suite.telemetry}
    assert ctrl.compute_matched_withhold_prob(grg, plain) == .625
    assert ctrl.compute_matched_withhold_prob(plain, grg) == 1.
    with pytest.raises(ValueError, match="opportunities"):
        ctrl.compute_matched_withhold_prob({"eligible_red_steps": 0}, plain)
