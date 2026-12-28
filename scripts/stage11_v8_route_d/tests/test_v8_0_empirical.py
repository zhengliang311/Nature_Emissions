"""Offline regression tests for the public empirical rebuilders."""
import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import v8_0_empirical_open_data as emp


def vehicle(position, cycle=0, site="lankershim", session=1118936699900, *,
            lane_change=False, blocked=False, censored=False, reverse=False):
    """A 7.05 m queue with a 0.2 s/vehicle release lag, moving at 3 m/s."""
    release = 600 * cycle + 30
    lag = (position - 1) * 2
    sign = -1 if reverse else 1
    for frame in range(release - 30, release + 400):
        distance = -7.05 * (position - 1) + max(0, frame - release - lag + 1) * 0.3
        if censored and distance > 1:
            break
        if blocked and distance > 2:
            distance = 2
        if distance > 32:
            break
        moving = frame >= release + lag and not (blocked and distance == 2)
        yield dict(Location=site, Vehicle_ID=position, Frame_ID=frame, Global_Time=session + frame * 100,
                   V_Vel=(3 if moving else 0) / emp.FT, Local_Y=sign * (300 + distance / emp.FT),
                   Local_X=10, Lane_ID=2 if lane_change and frame < release - 15 else 1,
                   Int_ID=int(distance > 0.05), Direction=4 if reverse else 2,
                   Movement=1, Preceding=position - 1)


def reconstruct(tmp_path, rows):
    src, report, audit = (tmp_path / name for name in ("frames.csv", "summary.json", "audit.csv"))
    pd.DataFrame(rows).to_csv(src, index=False)
    result = emp.reconstruct_ngsim_queued_discharge(src, report, audit)
    assert json.loads(report.read_text(encoding="utf-8")) == result
    return result, pd.read_csv(audit)


def test_front_crossing_and_discharge_strata(tmp_path):
    rows = [r for pos in range(1, 9) for r in vehicle(pos, reverse=True)]
    report, audit = reconstruct(tmp_path, rows[::-1])
    assert report["stop_lines"][0]["local_coordinate_ft"] == pytest.approx(-300)
    assert report["release_waves"] == 1
    assert report["queued_crossings"] == len(audit) == 8
    assert report["audit"]["manual_review"] == "pending"
    a = audit.sort_values("queue_position")
    np.testing.assert_allclose(a.crossing_time_s, 2.9 + np.arange(8) * 2.55, atol=1e-5, rtol=0)
    assert (a.post_frame == a.pre_frame + 1).all()
    assert a.stratum.tolist() == ["startup"] * 4 + ["saturated"] * 4
    assert a.stopped_duration_s.min() == 3
    assert report["startup_headway_s"]["n"] == report["saturated_headway_s"]["n"] == 4
    assert report["saturated_headway_s"]["share_2_to_3_s"] == 1
    assert report["startup_lost_time_s"]["mean"] == pytest.approx(-2.55)
    assert report["startup_lost_time_s"]["ci95"] is None


def test_strict_pre_release_stopping_and_frame_gaps(tmp_path):
    rows = list(vehicle(1))
    for pos in range(2, 7):
        for r in vehicle(pos):
            frame = r["Frame_ID"]
            if pos == 2 and frame < 10:  # exactly 20
                continue
            if pos == 3 and frame < 11:  # 19 before onset, more afterwards
                continue
            if pos == 4 and frame < 30:
                r["V_Vel"] = 0.5 / emp.FT
            if pos == 5 and frame == 15:
                continue
            if pos == 6:
                r["V_Vel"] = 3 / emp.FT
            rows.append(r)
    result, audit = reconstruct(tmp_path, rows)
    assert sorted(audit.vehicle_id) == [1, 2]
    assert audit.stopped_duration_s.min() == 2
    assert result["counts"]["no_qualifying_pre_release_stop"] == 4


def test_exclusions_do_not_renumber_or_bridge_crossings(tmp_path):
    rows = [r for i in range(1, 9) for r in vehicle(i, lane_change=i == 2, blocked=i == 5, censored=i == 7)]
    report, audit = reconstruct(tmp_path, rows)
    counts = report["counts"]
    assert counts["queued_lane_change"] == counts["queued_blocked"] == counts["queued_censored"] == 1
    assert counts["eligible_crossings"] == 5
    assert sorted(audit.loc[audit.eligible_headway, "queue_position"]) == [1, 4]
    assert report["startup_lost_time_s"]["n"] == report["saturated_headway_s"]["n"] == 0


def test_missing_bracket_and_unsignalized_site(tmp_path):
    rows = list(vehicle(1)) + [r for r in vehicle(2) if r["Frame_ID"] != 55]
    rows += [dict(r, Int_ID=4 if r["Int_ID"] else 0) for r in vehicle(1, site="peachtree")]
    result, audit = reconstruct(tmp_path, rows)
    assert result["counts"]["non_signalized_or_unrecognized_intersection"] == 1
    assert result["counts"]["queued_censored"] == 1
    assert audit.vehicle_id.tolist() == [1]


def test_no_moving_frame_fallback(tmp_path):
    rows = [dict(r, V_Vel=10, Time_Headway=2.5) for r in vehicle(1)]
    result, audit = reconstruct(tmp_path, rows)
    assert result["queued_crossings"] == 0 and audit.empty
    assert not result["stop_lines"]
    assert result["saturated_headway_s"]["n"] == 0


def test_stratified_250_and_recording_identity(tmp_path):
    rows = [r for site in ("peachtree", "lankershim") for session in (1163018600, 1163030300)
            for cycle in range(8) for pos in range(1, 9)
            for r in vehicle(pos, cycle, site, session)]
    report, audit = reconstruct(tmp_path, rows)
    assert len(audit) == report["audit"]["written"] == 250
    assert report["queued_crossings"] == 256
    assert report["saturated_headway_s"]["clusters"] == 32
    assert not audit.duplicated(["location", "cycle_id", "lane_id", "vehicle_id"]).any()
    assert audit.groupby(["location", "stratum"]).ngroups == 4
    assert report["bootstrap"]["draws"] == 2000


def test_cluster_bootstrap_reproducible_and_inclusive_band():
    clusters = {("a", 1, 1): [1.0, 1.0], ("a", 1, 2): [2.0, 3.0]}
    first = emp._cluster_summary(clusters, band=True)
    assert first == emp._cluster_summary(clusters, band=True)
    assert first["share_2_to_3_s"] == 0.5
    assert first["ci95"]["mean"] == [1, 2.5]
    assert first["ci95"]["share_2_to_3_s"] == [0, 1]
    assert "iqr" in first["ci95"]


def test_frost_controller_time_anomalies_and_green_intervals():
    rows = [
        dict(phenomenonTime="2026-12-20T12:00:01Z", result=3, resultTime="2026-12-20T12:00:00Z"),
        dict(phenomenonTime="2026-12-20T12:00:00Z", result=4),
        dict(phenomenonTime="2026-12-20T12:00:01Z", result=3),
        dict(phenomenonTime="2026-12-20T12:00:10Z", result=3),
        dict(phenomenonTime="2026-12-20T12:00:15Z", result=2),
        dict(phenomenonTime="invalid", result=2),
    ]
    values, audit = emp.parse_frost_observations(rows)
    assert len(values) == audit["unique_times"] == 4
    for field in ("out_of_order", "duplicate_time", "result_before_phenomenon", "invalid_time"):
        assert audit["counts"][field] == 1
        assert audit["rates"][field] == pytest.approx(1 / 6)
    assert list(emp.green_intervals(values)) == [(values[1][0], values[-1][0])]
    assert not list(emp.green_intervals([(0, 3), (1, 2), (2, 3), (3, 9), (4, 2), (5, 3)]))
    conflict, audit = emp.parse_frost_observations(rows + [dict(phenomenonTime=rows[3]["phenomenonTime"], result=1)])
    assert audit["counts"]["conflicting_time"] == 1
    assert not list(emp.green_intervals(conflict))


def test_request_gap_exact_no_future_leakage():
    signal = [(0, 1), (10, 3), (14.5, 2)]
    car = [(8.25, 40), (9, 0), (11.5, 90), (12, 0), (14, 100), (15, 0)]
    risk = list(emp.green_risk_rows("38", signal, car, [(0, 7), (12.5, 3)], [(11, 150), (13, 888)]))
    assert [r["delta_req_s"] for r in risk] == [1.75, 2.75, 0.5, 1.5, 0]
    assert [r["pt_request"] for r in risk] == [-1, 1, 0, 0, 0]
    assert [r["program"] for r in risk] == ["7", "7", "7", "3", "3"]
    assert [r["green_end"] for r in risk] == [0, 0, 0, 0, 1]
    assert not list(emp.green_risk_rows("38", signal, [(0, 0), (15, 1)]))


def test_first_pt_observation_does_not_change_earlier_risk_row():
    signal = [(0, 1), (10, 3), (13, 2)]
    car = [(9, 40), (13, 0)]
    absent = list(emp.green_risk_rows("43", signal, car))
    observed = list(emp.green_risk_rows("43", signal, car, pt=[(11, 150)]))
    assert observed[0] == absent[0]
    assert observed[0]["time_s"] == 10
    assert [r["pt_request"] for r in observed] == [-1, 1, 0]


def synthetic_hazard(gap_effect):
    rng = np.random.default_rng(726)
    for movement in range(8):
        for day in range(6):
            for cycle in range(60):
                # Pre-set 8 or 12 s schedules are independent of the request process.
                preset = rng.choice([8, 12])
                gap = 0
                for second in range(20 if gap_effect else preset):
                    gap = 0 if rng.random() < 0.27 else gap + 1
                    if gap_effect:
                        event = rng.random() < 1 / (1 + np.exp(4 - 0.55 * gap - 0.1 * second))
                    else:
                        event = second == preset - 1
                    yield dict(movement=movement, day=day, elapsed_green_s=second,
                               program=cycle % 2, pt_request=int(cycle % 5 == 0),
                               delta_req_s=gap, green_end=int(event))
                    if event:
                        break


def test_clustered_logit_positive_gap_slope():
    fit = emp.fit_green_hazard(synthetic_hazard(True))
    assert fit["status"] == "ok"
    assert fit["n_clusters"] == 48
    assert fit["beta"] == pytest.approx(0.55, abs=0.06)
    assert fit["p"] < 0.01 and fit["ci95"][0] > 0
    assert fit["positive_at_0_05"]


def test_fixed_time_null_and_unidentified_schedule():
    fixed = pd.DataFrame(synthetic_hazard(False))
    fit = emp.fit_green_hazard(fixed)
    assert fit["status"] == "ok"
    assert abs(fit["beta"]) < 0.05 and fit["p"] > 0.05
    assert not fit["positive_at_0_05"]
    fixed["green_end"] = (fixed.elapsed_green_s == 7).astype(int)
    constant = emp.fit_green_hazard(fixed[fixed.elapsed_green_s <= 7])
    assert constant["status"] == "no_within_stratum_outcome_variation"
    assert constant["beta"] is None and constant["p"] is None


def test_frost_movement_selection_nextlink_and_cache(tmp_path, monkeypatch):
    calls = []

    def get(url, params=None):
        calls.append(url)
        if url.endswith("Things"):
            return {"value": [], "@iot.nextLink": "Things?page=2"}
        if url.endswith("Things?page=2"):
            streams = [dict(name=name, **{"@iot.id": i}, phenomenonTime="2000-01-01T00:00:00Z/2099-01-01T00:00:00Z")
                       for i, name in enumerate(["Primary signal heads at 353_2", "Kfz-Anforderung",
                                                 "Bus checkout", "Cyclist request", "Bus pre-request point"])]
            return {"value": [{"@iot.id": 38, "name": "353_2",
                               "description": "Connection of lanes subject to the individual signal heads",
                               "Datastreams": streams}]}
        if "Datastreams(0)" in url:
            if params:
                return {"value": [dict(phenomenonTime=0, result=1), dict(phenomenonTime=1, result=3)],
                        "@iot.nextLink": "?page=2"}
            assert url.endswith("Observations?page=2")
            return {"value": [dict(phenomenonTime=5, result=2)]}
        assert "Datastreams(1)" in url
        return {"value": [dict(phenomenonTime=0, resultTime=3, result=50), dict(phenomenonTime=5, result=0)]}

    monkeypatch.setattr(emp, "_get_json", get)
    result = emp.fetch_and_analyze_hamburg_frost(tmp_path, 1, 14, 3)
    assert result["hazard"]["n_risk"] == 4
    # Reported at t=3, so only t=1 and t=2 use a positive observation still in transit.
    assert result["result_time_after_grid_count"] == result["movements"]["38"]["result_time_after_grid_count"] == 2
    assert result["missing_result_time_count"] == 0
    assert result["movements"]["38"]["streams"]["signal"]["audit"]["at_limit"]
    assert result["truncated_by_obs_cap"] is False
    assert len(list(tmp_path.rglob("*.jsonl.gz"))) == 2
    assert len(calls) == 5
    monkeypatch.setattr(emp, "_get_json", lambda *a: pytest.fail("Cache replay contacted the network"))
    assert result == emp.fetch_and_analyze_hamburg_frost(tmp_path, 1, 14, 3)


@pytest.mark.parametrize("missing_day", [False, True])
def test_hamburg_daily_windows_coverage_and_cap(tmp_path, monkeypatch, missing_day):
    class Clock(emp.datetime):
        @classmethod
        def now(cls, tz):
            return cls(2026, 12, 28, 7, tzinfo=tz)  # Today's 05:30–08:30 window is incomplete.

    monkeypatch.setattr(emp, "datetime", Clock)
    movements = {"43": {"streams": {"signal": {"id": 153}, "car": {"id": 122}}}}
    monkeypatch.setattr(emp, "_select_movements", lambda n, start, end: movements)
    queries = []

    def get(url, params):
        query = params["$filter"]
        queries.append(query)
        start = query.split()[2]
        if "Datastreams(153)" in url:
            # The last green has no observed end within this slice.
            rows = [(0, 1), (1, 3), (4, 2), (7200, 3)]
        else:
            assert "Datastreams(122)" in url
            rows = [(0, 50), (2, 0), (1800, 0), (3600, 0)]
            if start.startswith("2026-12-17"):
                if missing_day:
                    rows = []
                else:
                    rows.append((7000, 50))  # Overflow must not extend the observed span.
        return {"value": [dict(phenomenonTime=emp._timestamp(start) + offset, result=value)
                          for offset, value in rows]}

    monkeypatch.setattr(emp, "_get_json", get)
    emp.main(["hamburg", "--out-dir", str(tmp_path), "--n-movements", "1", "--days-back", "14",
              "--max-obs-per-stream", "4", "--window-utc-hours", "05:30-08:30"])
    result = json.loads((tmp_path / "hamburg_summary.json").read_text(encoding="utf-8"))
    assert queries == [f"phenomenonTime ge 2026-12-{d}T05:30:00Z and phenomenonTime lt 2026-12-{d}T08:30:00Z"
                       for d in range(14, 28) for _ in range(2)]
    movement = result["movements"]["43"]
    days = 13 if missing_day else 14
    assert result["covered_days"] == movement["covered_days"] == days
    assert result["movements_with_risk"] == 1
    assert result["overlap_hours_per_movement"] == {"43": days}
    assert movement["green_intervals"] == 14
    assert result["hazard"]["n_risk"] == movement["n_risk"] == 3 * days
    assert result["missing_result_time_count"] == 3 * days
    assert result["truncated_by_obs_cap"] is (not missing_day)
    audits = movement["streams"]["car"]["daily_audits"]
    assert audits["2026-12-17"]["truncated_by_obs_cap"] is (not missing_day)
    assert audits["2026-12-18"]["truncated_by_obs_cap"] is False
    monkeypatch.setattr(emp, "_get_json", lambda *a: pytest.fail("Daily replay contacted the network"))
    assert result == emp.fetch_and_analyze_hamburg_frost(tmp_path, 1, 14, 4, "05:30-08:30")


def nyc_rows():
    for hour, count in [(7, 120), (8, 160), (9, 200), (10, 999)]:
        for minute in (0, 15, 30, 45):
            if hour == 10 and minute == 45:
                continue
            yield dict(requestid="38537", boro="Bronx", segmentid="69574", direction="NB",
                       yr="2025", m="3", d="29", hh=str(hour), mm=str(minute), vol=str(count // 4))


def test_nyc_soda_quarters_and_direction():
    rows = list(nyc_rows())
    result = emp.parse_nyc_soda(rows + [dict(r, direction="SB") for r in rows] + [rows[0]])
    assert result["audit"]["incomplete_or_duplicate_hours"] == 3
    assert result["valid_hours"] == 5
    assert result["by_borough"]["Bronx"]["n"] == 2
    sb = next(u for u in result["units"] if u["direction"] == "SB")
    assert sb["segment_id"] == "69574"
    assert sb["q90_peak_veh_h"] == pytest.approx(156)
    assert sb["q995_all_veh_h"] == pytest.approx(199.6)
    assert sb["q90_over_q995"] == pytest.approx(156 / 199.6)


def test_paris_unequal_arc_support():
    rows = [dict(iu_ac="a", k="28", q="350")] * 9 + [dict(iu_ac="b", k=3, q=4)]
    result = emp.paris_occupancy(rows + [dict(iu_ac="c", k=None)])
    assert result["record_share"]["ge_25_pct"] == 0.9
    assert result["arc_share"]["ge_25_pct"] == 0.5
    assert result["record_occupancy_pct"]["n"] == 10
    assert result["arc_median_occupancy_pct"]["n"] == 2
    assert result["flow_veh_h_by_occupancy_pct"]["at_least_25"]["median"] == 350


def test_paris_paginated_year_boundaries(monkeypatch):
    windows = []

    def fetch(url, params):
        assert url == emp.PARIS
        windows.append((params["where"], params["offset"]))
        return [{"iu_ac": 1}] * (2 if len(windows) == 1 else 1)

    monkeypatch.setattr(emp, "_get_json", fetch)
    assert len(list(emp._paris_year(2024, 2))) == 368
    assert windows[1] == (windows[0][0], 2)
    assert len(set(k for k, _ in windows)) == 366
    assert "2024-01-01T00:00:00+01:00" in windows[0][0]
    assert "2025-01-01T00:00:00+01:00" in windows[-1][0]


def test_multicity_cli_and_normalization(tmp_path, monkeypatch):
    zurich, berlin, paris, out = [tmp_path / name for name in
                                 ("miv.csv", "mq_hr_2023_01.csv.gz", "paris.json", "exposure.json")]
    with zurich.open("w", encoding="utf-8-sig", newline="") as zh, gzip.open(berlin, "wt", newline="") as be:
        z = csv.writer(zh)
        b = csv.writer(be, delimiter=";")
        z.writerow(["MSID", "Richtung", "MessungDatZeit", "AnzFahrzeuge", "AnzFahrzeugeStatus"])
        b.writerow(["mq_name", "tag", "stunde", "q_kfz_mq_hr", "v_kfz_mq_hr"])
        for hour, count in [(7, 120), (8, 160), (9, 200)]:
            z.writerow(["Z001M001", "auswärts", f"2024-01-01T{hour:02}:00:00", count, "Gemessen"])
            b.writerow(["mq_01", "01.01.2023", hour, count, 32])
        z.writerow(["Z001M001", "auswärts", "2024-01-01T10:00:00", 2500, "Imputiert"])
    paris.write_text('[{"iu_ac":"3","q":75,"k":20}]', encoding="utf-8")
    monkeypatch.setattr(emp, "_get_json", lambda url, params: list(nyc_rows())[:params["$limit"]])
    emp.main(["exposure", "--zurich-path", str(zurich), "--berlin-path", str(berlin),
              "--paris-path", str(paris), "--nyc-limit", "15", "--out-json", str(out)])
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["metric"] == "q90_over_q995"
    for city in ("zurich", "berlin", "nyc"):
        assert result[city]["q90_over_q995"]["median"] == pytest.approx(156 / 199.6)
    assert result["zurich"]["audit"]["not_measured"] == 1
    assert result["paris"]["record_share"]["ge_15_pct"] == 1
    assert "trafficgcn" not in out.read_text(encoding="utf-8").lower()


def test_junction_start_does_not_reuse_next_approach_stop(tmp_path):
    # A Peachtree trajectory can start inside a junction, turn, lose its
    # lane code, and queue for a different junction on the exit section.
    rows = list(vehicle(1, site="peachtree"))
    rows[:5] = [dict(r, Int_ID=2, Direction=1, Movement=3) for r in rows[:5]]
    for r in rows[20:30]:
        r["Lane_ID"] = 9999
    for r in rows[30:]:
        r.update(Direction=1, Movement=2, Lane_ID=0)
    report, audit = reconstruct(tmp_path, rows)
    assert report["counts"]["censored_missing_incoming_section"] == 1
    assert [line["intersection_id"] for line in report["stop_lines"]] == [1]
    assert audit.loc[0, ["lane_id", "direction", "movement"]].tolist() == [1, 2, 2]
    assert not audit.loc[0, "lane_change"]


def test_median_line_preserves_rank_of_unobserved_leader(tmp_path):
    rows = []
    for cycle, offset_ft in enumerate((-1, 0, 1)):
        for position in range(1, 6):
            for r in vehicle(position, cycle):
                rows.append(dict(r, Local_Y=r["Local_Y"] + offset_ft))
    report, audit = reconstruct(tmp_path, rows)
    assert report["stop_lines"][0]["local_coordinate_ft"] == pytest.approx(300)
    last = audit[audit.release_frame == 1230].sort_values("queue_position")
    assert last.queue_position.tolist() == [2, 3, 4, 5]
    assert not last.eligible_headway.iloc[0]
    assert last.eligible_headway.iloc[-1]
    assert last.stratum.iloc[-1] == "saturated"
    eligible = audit[audit.eligible_headway]
    assert report["startup_headway_s"]["n"] == (eligible.queue_position <= 4).sum() == 10
    assert report["saturated_headway_s"]["n"] == (eligible.queue_position >= 5).sum() == 3
    assert report["startup_lost_time_s"]["n"] == 2
    assert report["counts"]["waves_with_unobserved_leader_crossing"] == 1


def test_parallel_lanes_share_cycle_but_keep_separate_headways(tmp_path):
    rows = []
    for i in range(1, 6):
        for r in vehicle(i):
            rows.extend([r, dict(r, Lane_ID=2, Vehicle_ID=i + 10, Preceding=i + 9 if i > 1 else 0,
                                 Frame_ID=r["Frame_ID"] + 5, Global_Time=r["Global_Time"] + 500)])
    result, audit = reconstruct(tmp_path, rows)
    assert result["release_waves"] == result["saturated_headway_s"]["clusters"] == 1
    assert result["saturated_headway_s"]["n"] == 2
    assert audit.groupby("lane_id").size().tolist() == [5, 5]
    assert result["saturated_headway_s"]["median"] == pytest.approx(2.55)


def test_receiving_road_lane_changes_and_censored_followup(tmp_path):
    rows = []
    for i in range(1, 4):
        for r in vehicle(i):
            distance = (r["Local_Y"] - 300) * emp.FT
            if distance > 8:
                r.update(Int_ID=0, Lane_ID=3)  # new lane numbering on exit
            if i == 2 and distance > 15:
                r.update(Lane_ID=4)
            if i == 3 and distance > 20:
                break
            rows.append(r)
    result, audit = reconstruct(tmp_path, rows)
    assert result["counts"]["queued_lane_change"] == 1
    assert audit.loc[audit.lane_change, "vehicle_id"].tolist() == [2]
    assert audit.loc[audit.censored, "vehicle_id"].tolist() == [3]
    assert audit.loc[audit.eligible, "vehicle_id"].tolist() == [1]
