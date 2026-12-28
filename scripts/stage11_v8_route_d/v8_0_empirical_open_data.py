#!/usr/bin/env python3
"""Queued discharge, green-ending hazards and urban detector exposure.

Run ngsim, hamburg or exposure followed by --help. Use host-local paths.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import re
import time
from array import array
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import islice
from pathlib import Path
from urllib.parse import urljoin

import numpy as np
import pandas as pd
import requests
from scipy.special import expit
from scipy.stats import t as student_t


def _write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, allow_nan=False, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return obj


def _get_json(url, params=None):
    for attempt in range(4):
        time.sleep(0.2)
        try:
            response = requests.get(url, params=params, timeout=(10, 60))
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            if attempt == 3 or (exc.response is not None and
                                exc.response.status_code not in (408, 429) and
                                exc.response.status_code < 500):
                raise
            time.sleep(2 ** attempt)


def _csv_files(path):
    path = Path(path)
    if path.is_file():
        return [path]
    files = sorted(p for p in path.rglob("*.csv*") if p.name.endswith((".csv", ".csv.gz")))
    if not files:
        raise FileNotFoundError(f"No CSV inputs under {path}")
    return files


# Hamburg. Signal state and detector semantics follow TLD Usage Guide v1.2.
FROST = "https://tld.iot.hamburg.de/v1.1/"
GUIDE = "https://www.daten-hamburg.de/tlf_public/TLD_UsageGuide_V1.2.pdf"


def _timestamp(value):
    if isinstance(value, (float, int)):
        return float(value)
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def parse_frost_observations(observations, *, result_times=None):
    """Order by controller time and optionally retain the first report of each event."""
    values = {}
    counts = dict(invalid_time=0, out_of_order=0, duplicate_time=0,
                  conflicting_time=0, result_before_phenomenon=0, invalid_result_time=0)
    previous = None
    n = 0
    for row in observations:
        n += 1
        try:
            stamp = _timestamp(row["phenomenonTime"])
        except (ValueError, AttributeError, KeyError, TypeError):
            counts["invalid_time"] += 1
            continue
        if previous is not None and stamp < previous:
            counts["out_of_order"] += 1
        previous = stamp
        if row.get("resultTime") is not None:
            try:
                reported = _timestamp(row["resultTime"])
                counts["result_before_phenomenon"] += int(reported < stamp)
                if result_times is not None:
                    result_times[stamp] = min(reported, result_times.get(stamp, reported))
            except (ValueError, AttributeError, TypeError):
                counts["invalid_result_time"] += 1
        result = row.get("result")
        if stamp in values:
            counts["duplicate_time"] += 1
            if values[stamp] != result:
                counts["conflicting_time"] += 1
                values[stamp] = None
        else:
            values[stamp] = result
    audit = dict(raw=n, unique_times=len(values), counts=counts,
                 rates={k: v / n if n else None for k, v in counts.items()})
    if values:
        audit.update(first_s=min(values), last_s=max(values))
    return sorted(values.items()), audit


def green_intervals(signal):
    """Require observed entry and exit of steady green. Dark/unknown breaks a spell."""
    start = previous = None
    for stamp, state in signal:
        state = str(state).lower()
        if state in ("3", "green"):
            if previous in ("1", "2", "4", "red", "amber", "red-amber"):
                start = stamp
        else:
            if start is not None and state in ("1", "2", "4", "red", "amber", "red-amber"):
                yield start, stamp
            start = None
        previous = state


def green_risk_rows(movement, signal, car, program=(), pt=(), *, car_result_times=None):
    """Use controller events through each grid time and audit reporting delays separately."""
    if not car:
        return
    i = j = k = 0
    last_request = last_pt = None
    plan = "unknown"
    for start, end in green_intervals(signal):
        for second in range(math.ceil(end - start)):
            now = start + second
            if now > car[-1][0]:
                return
            while i < len(car) and car[i][0] <= now:
                stamp, value = car[i]
                if value is None:
                    last_request = None
                elif 0 < float(value) <= 100:
                    last_request = stamp
                i += 1
            if last_request is None:
                continue
            while j < len(program) and program[j][0] <= now:
                plan = str(program[j][1]) if program[j][1] is not None else "unknown"
                j += 1
            while k < len(pt) and pt[k][0] <= now:
                if pt[k][1] and int(pt[k][1]) not in (888, 999):
                    last_pt = pt[k][0]
                k += 1
            pt_request = int(last_pt is not None and now - last_pt < 1) if k else -1
            reported = car_result_times.get(last_request) if car_result_times is not None else None
            yield dict(movement=movement, day=datetime.fromtimestamp(now, timezone.utc).date().isoformat(),
                       time_s=now, elapsed_green_s=second, program=plan, pt_request=pt_request,
                       result_time_after_grid=None if reported is None else reported > now,
                       delta_req_s=now - last_request, green_end=int(end <= now + 1))


def fit_green_hazard(rows):
    """Logit with a separate intercept per movement × elapsed × program × PT.

    Newton steps eliminate the diagonal intercept block by a Schur complement.
    The same projection gives the cluster-robust slope score. Constant-outcome
    strata contribute no within-stratum information.
    """
    data = pd.DataFrame(rows)
    report = dict(model="discrete-time logit, movement × elapsed second × program × PT intercepts",
                  cluster="movement × UTC day", n_risk=len(data), beta=None, p=None,
                  se=None, ci95=None, positive_at_0_05=None)
    if data.empty:
        return dict(report, status="no_overlap")
    group = ["movement", "elapsed_green_s", "program", "pt_request"]
    rates = data.groupby(group)["green_end"].transform("mean")
    sample = data[(rates > 0) & (rates < 1)]
    report.update(n_events=int(data.green_end.sum()), n_informative=len(sample))
    if sample.empty:
        return dict(report, status="no_within_stratum_outcome_variation")
    strata = sample.groupby(group).ngroup().to_numpy()
    cluster = sample.groupby(["movement", "day"]).ngroup().to_numpy()
    n_clusters = int(cluster.max()) + 1
    report.update(n_clusters=n_clusters, n_strata=int(strata.max()) + 1)
    x = sample.delta_req_s.to_numpy(dtype=float)
    y = sample.green_end.to_numpy(dtype=float)
    totals = np.bincount(strata)
    events = np.bincount(strata, y)
    x = x - (np.bincount(strata, x) / totals)[strata]
    alpha = np.log(events / (totals - events))
    beta = 0.0
    for _ in range(80):
        prob = expit(alpha[strata] + beta * x)
        residual = y - prob
        w = prob * (1.0 - prob)
        weight = np.bincount(strata, w)
        if np.any(weight == 0):
            return dict(report, status="separation")
        xbar = np.bincount(strata, w * x) / weight
        z = x - xbar[strata]
        info = float(np.sum(w * z ** 2))
        if info < 1e-10:
            return dict(report, status="insufficient_gap_variation_or_separation")
        step = np.sum(z * residual) / info
        shift = np.bincount(strata, residual) / weight - xbar * step
        change = np.max(np.abs(shift[strata] + step * x))
        if change < 1e-8:
            break
        scale = min(1.0, 5.0 / change)
        alpha += scale * shift
        beta += scale * step
    else:
        return dict(report, status="nonconvergence")
    report["beta"] = float(beta)
    if n_clusters < 2:
        return dict(report, status="insufficient_clusters")
    scores = np.bincount(cluster, z * residual)
    df = n_clusters - 1
    se = math.sqrt(np.sum(scores ** 2) * n_clusters / df) / info
    if se == 0:
        return dict(report, status="zero_cluster_variance")
    p = float(2 * student_t.sf(abs(beta / se), df))
    half = student_t.ppf(0.975, df) * se
    return dict(report, status="ok", se=se, p=p, ci95=[float(beta - half), float(beta + half)],
                positive_at_0_05=bool(beta > 0 and p < 0.05))


def _frost_pages(url, params):
    while url:
        page = _get_json(url, params)
        yield from page["value"]
        link = page.get("@iot.nextLink")
        url = urljoin(url, link) if link else None
        params = None


def _stream_role(stream):
    layer = stream.get("properties", {}).get("layerName", "").lower()
    roles = {"primary_signal": "signal", "detector_car": "car", "signal_program": "program",
             "cycle_second": "cycle", "bus_request_point": "pt"}
    if layer in roles:
        return roles[layer]
    name = stream["name"].casefold()
    if "primary signal head" in name or "hauptsignal" in name:
        return "signal"
    if re.search(r"bus|public transport|\bpt\b|öpnv", name):
        if re.search("request|anforderung", name) and not re.search("pre|vor|checkout", name):
            return "pt"
    elif re.search(r"\bcar\b|kfz|pkw|auto", name) and re.search("request|detector|anforderung|detektor", name):
        return "car"
    if "signal program" in name or "signalprogramm" in name:
        return "program"
    if "cycle second" in name or "umlaufsekunde" in name:
        return "cycle"


def _select_movements(n, start, end):
    params = {"$top": 50, "$orderby": "id asc", "$select": "@iot.id,name,description,properties",
              "$expand": "Datastreams($select=@iot.id,name,phenomenonTime,properties)"}
    selected = {}
    for thing in _frost_pages(FROST + "Things", params):
        if not re.search("lane|signal head|fahrstreifen|fahrspur", thing["description"], re.I):
            continue
        roles = defaultdict(list)
        for stream in thing["Datastreams"]:
            role = _stream_role(stream)
            if role:
                roles[role].append(stream)
        if any(len(roles[k]) != 1 for k in ("signal", "car")):
            continue
        pair = [roles[k][0] for k in ("signal", "car")]
        groups = {s["properties"].get("signalGroupID") for s in pair if s.get("properties")}
        if len(groups - {None}) > 1 or not all(s.get("phenomenonTime") for s in pair):
            continue
        windows = [s["phenomenonTime"].split("/") for s in pair]
        if max([_timestamp(start)] + [_timestamp(w[0]) for w in windows]) >= min(
                [_timestamp(end)] + [_timestamp(w[-1]) for w in windows]):
            continue
        streams = {k: {"id": v[0]["@iot.id"], "name": v[0]["name"]}
                   for k, v in roles.items() if len(v) == 1}
        selected[str(thing["@iot.id"])] = dict(name=thing["name"], streams=streams)
        if len(selected) == n:
            return selected
    raise ValueError(f"Only {len(selected)} of {n} unambiguous lane connections have overlapping metadata")


def _cached_observations(cache, stream, start, end, limit, *, result_times=None):
    path = cache / f"{stream}.jsonl.gz"
    if not path.exists():
        url = FROST + f"Datastreams({stream})/Observations"
        params = {"$filter": f"phenomenonTime ge {start} and phenomenonTime lt {end}",
                  "$orderby": "phenomenonTime asc,id asc", "$top": min(limit + 1, 1000),
                  "$select": "phenomenonTime,resultTime,result"}
        # Cache one lookahead record to distinguish a full final page from truncation.
        rows = list(islice(_frost_pages(url, params), limit + 1))
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        values, audit = parse_frost_observations(islice(map(json.loads, fh), limit),
                                                 result_times=result_times)
        audit["truncated_by_obs_cap"] = bool(fh.readline())
    audit["at_limit"] = audit["raw"] == limit
    return values, audit


def _hamburg_windows(now, days_back, window_utc_hours):
    """Return the rolling interval or the latest complete daily UTC windows."""
    if window_utc_hours is None:
        intervals = [(now - timedelta(days=days_back), now)]
    else:
        match = re.fullmatch(r"(\d{2}):([0-5]\d)-(\d{2}):([0-5]\d)", window_utc_hours)
        if not match:
            raise ValueError("Expected UTC hours HH:MM-HH:MM")
        h1, m1, h2, m2 = map(int, match.groups())
        start, end = timedelta(hours=h1, minutes=m1), timedelta(hours=h2, minutes=m2)
        if not start < end <= timedelta(days=1):
            raise ValueError("UTC window must increase within a single day")
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        if midnight + end > now:
            midnight -= timedelta(days=1)
        days = (midnight - timedelta(days=i) for i in reversed(range(days_back)))
        intervals = [(day + start, day + end) for day in days]
    return [dict(start=a.strftime("%Y-%m-%dT%H:%M:%SZ"), end=b.strftime("%Y-%m-%dT%H:%M:%SZ"))
            for a, b in intervals]


def fetch_and_analyze_hamburg_frost(out_dir, n_movements=25, days_back=14, max_obs_per_stream=15000,
                                    window_utc_hours=None):
    """A given output directory and parameter tuple reuse the original query window."""
    if min(n_movements, days_back, max_obs_per_stream) < 1:
        raise ValueError("Positive movement, day and observation counts required")
    suffix = "" if window_utc_hours is None else "_" + window_utc_hours.replace(":", "")
    cache = Path(out_dir) / f"cache_{n_movements}_{days_back}_{max_obs_per_stream}{suffix}"
    plan = cache / "movements.json"
    if plan.exists():
        spec = json.loads(plan.read_text(encoding="utf-8"))
    else:
        windows = _hamburg_windows(datetime.now(timezone.utc), days_back, window_utc_hours)
        start, end = windows[0]["start"], windows[-1]["end"]
        spec = _write_json(plan, dict(start=start, end=end, windows=windows, limit=max_obs_per_stream,
                                      movements=_select_movements(n_movements, start, end)))
    windows = spec.get("windows", [dict(start=spec["start"], end=spec["end"])])
    frames = []
    covered_dates = set()
    overlap_hours = {}
    for thing, movement in spec["movements"].items():
        days = set()
        n_green = n_risk = late = missing = 0
        overlap_s = 0.0
        truncated = False
        for window in windows:
            day = window["start"][:10]
            directory = cache / day if window_utc_hours else cache
            directory.mkdir(exist_ok=True)
            data, car_result_times = {}, {}
            for role, stream in movement["streams"].items():
                data[role], audit = _cached_observations(
                    directory, stream["id"], window["start"], window["end"], max_obs_per_stream,
                    result_times=car_result_times if role == "car" else None)
                if "windows" not in spec and audit["at_limit"]:
                    # The original rolling cache stopped at the cap without a lookahead.
                    audit["truncated_by_obs_cap"] = True
                truncated |= audit["truncated_by_obs_cap"]
                if window_utc_hours:
                    stream.setdefault("daily_audits", {})[day] = audit
                else:
                    stream["audit"] = audit
            # Never infer a green transition or carry a request across unsampled hours.
            signal, car = data["signal"], data["car"]
            if signal and car:
                overlap_s += max(0, min(signal[-1][0], car[-1][0]) - max(signal[0][0], car[0][0]))
            n_green += sum(1 for _ in green_intervals(signal))
            risk = pd.DataFrame(green_risk_rows(thing, signal, car, data.get("program", ()),
                                               data.get("pt", ()), car_result_times=car_result_times))
            if risk.empty:
                continue
            days.update(risk.day.unique())
            n_risk += len(risk)
            late += int(risk.result_time_after_grid.sum())
            missing += int(risk.result_time_after_grid.isna().sum())
            frames.append(risk)
        covered_dates.update(days)
        overlap_hours[thing] = overlap_s / 3600
        movement.update(green_intervals=n_green, n_risk=n_risk, risk_days=sorted(days),
                        covered_days=len(days), truncated_by_obs_cap=truncated,
                        result_time_after_grid_count=late, missing_result_time_count=missing)
    movements = spec["movements"].values()
    result = dict(source=FROST, usage_guide=GUIDE, **spec, days_back=days_back,
                  window_utc_hours=window_utc_hours, covered_days=len(covered_dates),
                  overlap_hours_per_movement=overlap_hours,
                  truncated_by_obs_cap=any(m["truncated_by_obs_cap"] for m in movements),
                  movements_with_risk=sum(m["n_risk"] > 0 for m in movements),
                  result_time_after_grid_count=sum(m["result_time_after_grid_count"] for m in movements),
                  missing_result_time_count=sum(m["missing_result_time_count"] for m in movements),
                  hazard=fit_green_hazard(pd.concat(frames, ignore_index=True) if frames else []),
                  coverage="Distinct UTC dates with risk rows. Overlap sums the intersection of signal "
                           "and car observation spans within each query window. Caps apply per stream "
                           "per window. Original caches without lookahead flag any stream at the cap.",
                  result_time_audit="Risk rows whose latest positive car observation was reported after "
                                    "the grid time. Missing or invalid resultTime is counted separately.",
                  estimand="Log odds per second since last observed positive one-second car occupancy. "
                           "Grid begins at steady green onset. End in (t,t+1]. Two-sided cluster t test.",
                  controls="Controller event time, last program, bus request in (t-1,t] excluding 888/999, "
                           "unknown before the first PT observation. Cycle seconds retained for inspection.",
                  limitations="Observed transitions only. No controller-internal gap-out logs or termination "
                              "causes. Transmission gaps and per-stream limits may reduce overlapping coverage. "
                              "Use a fresh output directory for a new window.")
    return _write_json(Path(out_dir) / "hamburg_summary.json", result)


# US DOT 8ect-6jqj. The local reference point is already the front centre.
FT = 0.3048
STOP_FPS = 0.5 / FT  # Compare in source units so equality cannot round below 0.5 m/s.
AXIS = {1: ("local_x", 1), 2: ("local_y", 1), 3: ("local_x", -1), 4: ("local_y", -1)}
SITES = {"lankershim": {1, 2, 3, 4}, "peachtree": {1, 2, 3, 5}}
AUDIT_COLUMNS = [
    "vehicle_id", "location", "session", "intersection_id", "direction", "movement",
    "lane_id", "cycle_id", "release_frame", "queue_position", "stratum", "stopped_duration_s",
    "pre_frame", "post_frame", "pre_m", "post_m", "stop_line_m", "crossing_time_s",
    "headway_s", "lane_change", "blocked", "censored", "eligible", "eligible_headway",
]


@dataclass
class Approach:
    vehicle: int
    session: int
    movement: int
    frames: np.ndarray
    front: np.ndarray
    speed_fps: np.ndarray
    lane: np.ndarray
    preceding: np.ndarray
    entry: int
    junction_end: int
    stops: list
    path_m: np.ndarray


def _runs(mask, frames):
    """Half-open runs, never spanning a missing 10 Hz sample."""
    gaps = np.diff(frames) != 1
    left = np.flatnonzero(mask & np.r_[True, ~mask[:-1] | gaps])
    right = np.flatnonzero(mask & np.r_[~mask[1:] | gaps, True]) + 1
    return [(int(a), int(b)) for a, b in zip(left, right) if b - a >= 20]


def _ngsim_frames(path, audit_path, counts):
    required = {"vehicle_id", "frame_id", "v_vel", "int_id", "direction", "movement", "lane_id"}
    fields = required | {"global_time", "location", "local_x", "local_y", "preceding"}
    chunks = []
    for fp in _csv_files(path):
        if fp.resolve() == Path(audit_path).resolve():
            continue
        def normalize(c):
            return c.strip().lower().replace("intersection_id", "int_id")

        for part in pd.read_csv(fp, chunksize=250000, float_precision="round_trip",
                                usecols=lambda c: normalize(c) in fields):
            part.columns = [normalize(c) for c in part]
            missing = required - set(part)
            if missing or not {"local_x", "local_y"}.intersection(part):
                raise ValueError(f"{fp} requires arterial front coordinates and columns {sorted(missing)}")
            if "location" not in part:
                site = next((s for s in SITES if s in fp.name.lower()), None)
                if not site:
                    raise ValueError(f"{fp} needs Location or an arterial name in the filename")
                part["location"] = site
            part["location"] = part.location.str.strip().str.lower()
            counts["source_frames"] += len(part)
            part = part[part.location.isin(SITES)].copy()
            if part.empty:
                continue
            for field in fields.intersection(part) - {"location"}:
                part[field] = pd.to_numeric(part[field], errors="coerce")
            if "global_time" in part:
                # The two Peachtree clocks overlap in raw time. Use the recording
                # intercept, not a calendar date inferred from its digit count.
                part["session"] = part.global_time - 100 * part.frame_id
            else:
                part["session"] = 0
                counts["frames_without_recording_clock"] += len(part)
            before = len(part)
            part = part.dropna(subset=["frame_id", "vehicle_id", "session", "v_vel"])
            counts["invalid_frames"] += before - len(part)
            chunks.append(part)
    if not chunks:
        raise ValueError("No Lankershim or Peachtree frames")
    df = pd.concat(chunks, ignore_index=True)
    keys = ["location", "session", "vehicle_id", "frame_id"]
    duplicates = df.duplicated(keys, keep=False)
    if duplicates.any():
        if len(df[duplicates].drop_duplicates()) > len(df[duplicates].drop_duplicates(keys)):
            raise ValueError("Conflicting vehicle frames. Supply Global_Time and separate recording periods.")
        counts["duplicate_frames"] = int(df.duplicated(keys).sum())
        df = df.drop_duplicates(keys)
    return df.sort_values(keys)


def _map_approaches(df, counts):
    lanes = defaultdict(list)
    for (site, session, vehicle), track in df.groupby(["location", "session", "vehicle_id"], sort=False):
        ids = track.int_id.fillna(0).to_numpy(int)
        frames = track.frame_id.to_numpy(int)
        speeds = track.v_vel.to_numpy(float)
        lane = track.lane_id.fillna(0).to_numpy(int)
        directions = track.direction.fillna(0).to_numpy(int)
        movement = track.movement.fillna(0).to_numpy(int)
        preceding = (track.preceding.fillna(0).to_numpy(int) if "preceding" in track
                     else np.zeros(len(track), int))
        changes = np.r_[0, np.flatnonzero(np.diff(ids)) + 1, len(ids)]
        # Measure downstream distance along the path, including turns where
        # the approach coordinate stops increasing inside the intersection.
        dx, dy = (np.diff(track[c].to_numpy(float)) if c in track else 0
                  for c in ("local_x", "local_y"))
        path_m = np.r_[0.0, np.cumsum(np.hypot(dx, dy) * FT)]
        previous = 0
        for j, begin in enumerate(changes[:-1]):
            iid = int(ids[begin])
            if iid <= 0 or iid == 9999:
                continue
            first, previous = previous, changes[j + 1]
            if iid not in SITES[site]:
                counts["non_signalized_or_unrecognized_intersection"] += 1
                continue
            # In DOT files Int_ID usually starts inside the junction. Retain
            # incoming direction and lane even if the vehicle turns within it.
            entry = begin - first
            if not entry and previous < len(ids):
                # The recording starts inside a junction. Its exit section
                # belongs to the next approach, never to this queue.
                counts["censored_missing_incoming_section"] += 1
                counts["censored"] += 1
                continue
            incoming = slice(first, begin if entry else previous)
            valid = lane[incoming]
            valid = valid[(valid > 0) & (valid != 9999)]
            d = directions[incoming]
            d = d[(d >= 1) & (d <= 4)]
            if not len(valid) or not len(d):
                counts["unmapped_lane_or_direction"] += 1
                continue
            direction = int(d[-1] if entry else d[0])
            lane_id = int(valid[-1])
            axis, sign = AXIS[direction]
            if axis not in track:
                raise ValueError(f"Missing {axis} for direction {direction}")
            # Include the exit section for downstream re-stops.
            end = changes[j + 2] if previous < len(ids) and ids[previous] == 0 else previous
            sl = slice(first, end)
            front = track[axis].to_numpy(float)[sl] * (sign * FT)
            f, v = frames[sl], speeds[sl]
            stops = _runs((v >= 0) & (v < STOP_FPS) & np.isfinite(front), f)
            key = (site, iid, direction, lane_id)
            lanes[key].append(Approach(int(vehicle), int(session), int(movement[begin]), f, front, v,
                                       lane[sl], preceding[sl], entry, previous - first, stops, path_m[sl]))
            counts["mapped_approaches"] += 1
        if previous < len(ids):
            counts["unassigned_terminal_sections"] += 1
    return lanes


def _calibrate(tracks):
    """One vote per stopped leader. Select the densest 2 m span, downstream on ties."""
    episodes = defaultdict(list)
    for tr in tracks:
        for a, b in reversed(tr.stops):
            if tr.entry and a >= tr.entry:
                continue
            if b == len(tr.frames) or tr.frames[b] != tr.frames[b-1] + 1 or tr.speed_fps[b] < STOP_FPS:
                continue
            episodes[tr.session].append((tr.frames[a], tr.frames[b], float(np.median(tr.front[a:b])),
                                         tr.vehicle))
            # A stop-and-creep sequence has only one final release.
            break
    leaders = []
    for session, stops in episodes.items():
        for start, release, front, vehicle in stops:
            # A follower may begin moving after its predecessor has left.
            # Compare concurrent stop spells, not just the release instant.
            if not any(other > front and min(release, b) - max(start, a) >= 20
                       for a, b, other, _ in stops):
                leaders.append((front, session, int(release), vehicle))
    if not leaders:
        return None, []
    leaders.sort()
    left = 0
    best = []
    for right, (front, *_) in enumerate(leaders):
        while front - leaders[left][0] > 2:
            left += 1
        if right + 1 - left >= len(best):
            best = leaders[left:right + 1]
    return float(np.median([x[0] for x in best])), best


def interpolate_crossing(frame, pre_m, post_m, line_m):
    """Seconds from recording frame zero for a contiguous forward bracket."""
    if not pre_m <= line_m < post_m:
        raise ValueError("A forward front-bumper crossing bracket is required")
    return (frame + (line_m - pre_m) / (post_m - pre_m)) / 10.0


def _passage(tr, line):
    """First observed forward crossing. No interpolation across gaps or endpoint extrapolation."""
    s, f = tr.front, tr.frames
    brackets = np.flatnonzero((s[:-1] <= line) & (s[1:] > line))
    i = int(brackets[0]) if len(brackets) else None
    if i is not None and f[i + 1] != f[i] + 1:
        i = None
    # Lane numbering can reset at each section boundary. Compare observed
    # lanes within sections, including the receiving road after a turn.
    valid = np.flatnonzero((tr.lane > 0) & (tr.lane != 9999))
    section = np.searchsorted([tr.entry, tr.junction_end], valid, side="right")
    changes = valid[1:][(np.diff(tr.lane[valid]) != 0) & (np.diff(section) == 0)]
    if i is None:
        changed = bool(np.any(np.abs(s[changes] - line) <= 30))
        return dict(crossing_time_s=None, censored=True, lane_change=changed, blocked=False)
    crossing = interpolate_crossing(int(f[i]), float(s[i]), float(s[i+1]), line)
    # A second sustained stop just beyond the line is a blockage proxy.
    path_at_line = np.interp(line, s[i:i+2], tr.path_m[i:i+2])
    changed = bool(np.any(np.abs(tr.path_m[changes] - path_at_line) <= 30))
    beyond = np.flatnonzero(tr.path_m[i+1:] - path_at_line > 30)
    end = i + 1 + int(beyond[0]) if len(beyond) else len(f)
    blocked = any(i < a < end for a, b in tr.stops)
    censored = (not len(beyond) and not blocked) or np.any(np.diff(f[i:end+1]) != 1)
    return dict(pre_frame=int(f[i]), post_frame=int(f[i+1]), pre_m=float(s[i]), post_m=float(s[i+1]),
                crossing_time_s=crossing, lane_change=changed, blocked=blocked, censored=bool(censored))


def _lane_discharges(key, tracks, line, waves, counts):
    site, iid, direction, lane = key
    passages = [_passage(tr, line) for tr in tracks]
    queues = defaultdict(list)
    observed = defaultdict(list)
    for idx, (tr, passage) in enumerate(zip(tracks, passages)):
        for flag in ("lane_change", "blocked", "censored"):
            counts[flag] += int(passage[flag])
        crossing = passage["crossing_time_s"]
        if crossing is not None:
            observed[tr.session].append((crossing, idx))
        onsets = waves.get((site, iid, direction, tr.session), {})
        # A queue can persist through several waves. Assign the final
        # qualifying release before this vehicle's crossing exactly once.
        for release in reversed(onsets):
            if lane not in onsets[release]:
                continue
            if crossing is not None and crossing < (release - 1) / 10:
                continue
            at = int(np.searchsorted(tr.frames, release))
            if at < 20 or tr.frames[at-1] != release - 1 or (tr.entry and at > tr.entry):
                continue
            span = next(((a, b) for a, b in tr.stops if a + 20 <= at <= b), None)
            if span is None or not np.all(tr.front[at-20:at] <= line):
                continue
            a, b = span
            if crossing is not None:
                window = slice(at-1, np.searchsorted(tr.frames, passage["post_frame"]) + 1)
                if np.any(np.diff(tr.frames[window]) != 1) or not np.isfinite(tr.front[window]).all():
                    if not passage["censored"]:
                        counts["censored"] += 1
                    passage["censored"] = True
            queues[tr.session, release].append((-tr.front[at-1], idx, at, a))
            break
        else:
            counts["no_qualifying_pre_release_stop"] += 1

    # Even an unqueued crossing can separate two queued vehicles.
    previous = {}
    for events in observed.values():
        events.sort()
        for (_, first), (_, second) in zip(events, events[1:]):
            previous[second] = first
    for (session, release), queue in sorted(queues.items()):
        cycle = f"{session}/{direction}/{release}"
        last = None
        last_idx = None
        rows = []
        leader = waves[site, iid, direction, session][release][lane]
        # A leader already beyond the median line cannot supply a queued
        # crossing. Retain its rank without inventing its headway.
        missing_leader = not any(tracks[idx].vehicle == leader for _, idx, _, _ in queue)
        counts["waves_with_unobserved_leader_crossing"] += int(missing_leader)
        for position, (_, idx, at, start) in enumerate(sorted(queue), 1 + missing_leader):
            tr, p = tracks[idx], passages[idx]
            counts["queued"] += 1
            eligible = not (p["censored"] or p["blocked"] or p["lane_change"])
            counts["eligible_crossings"] += int(eligible)
            counts["queued_censored"] += int(p["censored"])
            counts["queued_blocked"] += int(p["blocked"])
            counts["queued_lane_change"] += int(p["lane_change"])
            headway = None
            if p["crossing_time_s"] is not None:
                if position == 1:
                    headway = p["crossing_time_s"] - (release - 1) / 10
                elif (last is not None and previous.get(idx) == last_idx and last["crossing_time_s"] is not None
                      and tr.preceding[at-1] in (0, 9999, last["vehicle_id"])):
                    headway = p["crossing_time_s"] - last["crossing_time_s"]
                    if headway <= 0:
                        headway = None
            accepted = eligible and headway is not None and (position == 1 or last["eligible"])
            row = dict(vehicle_id=tr.vehicle, location=site, session=session, intersection_id=iid,
                       direction=direction, movement=tr.movement, lane_id=lane, cycle_id=cycle,
                       release_frame=release, queue_position=position, stop_line_m=line,
                       stopped_duration_s=(at - start) / 10, eligible=eligible,
                       stratum="startup" if position <= 4 else "saturated",
                       headway_s=headway, eligible_headway=accepted, **p)
            rows.append(row)
            last, last_idx = row, idx
        yield (site, iid, cycle), rows


def _cluster_summary(groups, band=False, draws=2000):
    """Resample whole intersection-cycles across all their lanes."""
    blocks = [np.array(a, float) for a in groups.values() if len(a)]
    result = dict(n=sum(map(len, blocks)), clusters=len(blocks))
    if not blocks:
        return result

    def stats(values):
        q1, median, q3 = np.percentile(values, [25, 50, 75])
        s = dict(mean=float(values.mean()), median=float(median), iqr=float(q3 - q1),
                 q25=float(q1), q75=float(q3))
        if band:
            s["share_2_to_3_s"] = float(np.mean((values >= 2) & (values <= 3)))
        return s

    result.update(stats(np.concatenate(blocks)))
    result["ci95"] = None
    if len(blocks) > 1:
        rng = np.random.default_rng(805)
        samples = defaultdict(list)
        for _ in range(draws):
            indices = rng.integers(len(blocks), size=len(blocks))
            values = np.concatenate([blocks[i] for i in indices])
            for k, v in stats(values).items():
                samples[k].append(v)
        result["ci95"] = {k: np.percentile(v, [2.5, 97.5]).tolist() for k, v in samples.items()}
    return result


def _write_crossing_audit(rows, path, n):
    # Randomized round robin includes small strata without padding or replacement.
    rng = np.random.default_rng(805)
    groups = defaultdict(list)
    for row in rows:
        key = tuple(row[k] for k in ("location", "intersection_id", "stratum",
                                     "lane_change", "blocked", "censored"))
        groups[key].append(row)
    pools = list(groups.values())
    for pool in pools:
        rng.shuffle(pool)
    sample = []
    while pools and len(sample) < n:
        rng.shuffle(pools)
        sample.extend(pool.pop() for pool in pools[:n-len(sample)])
        pools = [pool for pool in pools if pool]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=AUDIT_COLUMNS)
        writer.writeheader()
        writer.writerows(sample)
    return len(sample)


def reconstruct_ngsim_queued_discharge(csv_path_or_dir, out_json, out_audit_csv, n_audit=250):
    counts = Counter(dict(queued=0, lane_change=0, blocked=0, censored=0, eligible_crossings=0,
                          queued_lane_change=0, queued_blocked=0, queued_censored=0))
    lanes = _map_approaches(_ngsim_frames(csv_path_or_dir, out_audit_csv, counts), counts)
    calibration, lines = [], {}
    candidates, waves = defaultdict(list), defaultdict(dict)
    for key, tracks in sorted(lanes.items()):
        line, leaders = _calibrate(tracks)
        site, iid, direction, lane = key
        if line is None:
            counts["uncalibrated_approaches"] += len(tracks)
            continue
        axis, sign = AXIS[direction]
        calibration.append(dict(location=site, intersection_id=iid, direction=direction, lane_id=lane,
                                axis=axis, downstream_sign=sign, stop_line_m=line,
                                local_coordinate_ft=sign * line / FT, leaders=len(leaders),
                                cluster_range_m=[leaders[0][0], leaders[-1][0]]))
        lines[key] = line
        for _, session, release, vehicle in leaders:
            candidates[site, iid, direction, session].append((release, lane, vehicle))
    for key, releases in candidates.items():
        onset = None
        for release, lane, vehicle in sorted(releases):
            if onset is None or release - onset > 30:
                onset = release
                waves[key][onset] = {}
            waves[key][onset].setdefault(lane, vehicle)
    audit = []
    saturated, startup, losses = defaultdict(list), defaultdict(list), defaultdict(list)
    for key, line in lines.items():
        for cluster, rows in _lane_discharges(key, lanes[key], line, waves, counts):
            audit.extend(r for r in rows if r["crossing_time_s"] is not None)
            early = [r["headway_s"] for r in rows if r["eligible_headway"] and r["queue_position"] <= 4]
            late = [r["headway_s"] for r in rows if r["eligible_headway"] and r["queue_position"] >= 5]
            startup[cluster].extend(early)
            saturated[cluster].extend(late)
            if len(early) == 4 and late:
                losses[cluster].append(sum(early) - 4 * np.mean(late))
    sampled = _write_crossing_audit(audit, out_audit_csv, n_audit)
    return _write_json(out_json, dict(
        source="US DOT 8ect-6jqj", counts=dict(counts), stop_lines=calibration,
        release_waves=sum(map(len, waves.values())), queued_crossings=len(audit),
        audit=dict(requested=n_audit, written=sampled, available=len(audit), manual_review="pending"),
        calibration="Front-centre Local_X (east +, west -) or Local_Y (north +, south -), metres. "
                    "Median of densest 2 m span of foremost concurrently stopped leaders, no offset. "
                    "Peachtree 4 is unsignalized (University of Minnesota CTS 12-35, section 2.1).",
        timing="Trajectory-inferred releases, no timing records. First moving frame of leader, "
               "pooling lanes within 3 s by approach. Grid origin is recording frame zero. "
               "First headway starts at the last stopped frame of the leader.",
        queue="20 consecutive upstream 10 Hz samples below 0.5 m/s immediately before release. "
              "Positions follow front order in each incoming lane, including excluded vehicles.",
        exclusions="Overlapping flags. Within-section lane changes within 30 m on either side, "
                   "missing crossing or incomplete follow-up to 30 m downstream, or a 20-frame "
                   "downstream re-stop below 0.5 m/s as a blockage proxy.",
        bootstrap=dict(cluster="location/intersection_id/cycle_id", draws=2000, seed=805,
                       interval="95% percentile, IQR is q75 minus q25"),
        startup_headway_s=_cluster_summary(startup),
        startup_lost_time_s=_cluster_summary(losses),
        startup_loss_definition="Sum of headways 1–4 minus four times same lane-wave mean headway at 5+.",
        saturated_headway_s=_cluster_summary(saturated, band=True),
        limitations="Stop-line location and release onset are trajectory proxies. Startup loss omits "
                    "unobserved delay before leader movement. Sparse tracks may miss queue members."))


# Hourly exposure. Preserve valid zero counts and leave ratios unclipped.
NYC = "https://data.cityofnewyork.us/resource/7ym2-wayt.json"
PARIS = ("https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/"
         "comptages-routiers-permanents/exports/json")


def _csv_rows(path):
    for file in _csv_files(path):
        opener = gzip.open if file.suffix == ".gz" else open
        with opener(file, "rt", newline="", encoding="utf-8-sig") as fh:
            header = fh.readline()
            fh.seek(0)
            yield from csv.DictReader(fh, delimiter=";" if header.count(";") > header.count(",") else ",")


def _distribution(values):
    if len(values) == 0:
        return dict(n=0, median=None, q75=None, q90=None)
    median, q75, q90 = np.percentile(values, [50, 75, 90])
    return dict(n=len(values), median=float(median), q75=float(q75), q90=float(q90))


def _ratios(hourly, dimensions):
    groups = defaultdict(lambda: (array("d"), array("d")))
    hours = 0
    for key, hour, flow in hourly:
        if not 0 <= hour < 24 or not math.isfinite(flow) or flow < 0 or not key[0]:
            continue
        hours += 1
        all_hours, peaks = groups[key]
        all_hours.append(flow)
        if hour in (7, 8):
            peaks.append(flow)
    units = []
    for key, (values, peak) in sorted(groups.items()):
        envelope = float(np.percentile(values, 99.5))
        demand = float(np.percentile(peak, 90)) if peak else None
        units.append(dict(zip(dimensions, key), hours=len(values), peak_hours=len(peak),
                          q90_peak_veh_h=demand, q995_all_veh_h=envelope,
                          q90_over_q995=demand / envelope if envelope > 0 and peak else None))
    valid = [u["q90_over_q995"] for u in units if u["q90_over_q995"] is not None]
    return dict(valid_hours=hours, units=units, q90_over_q995=_distribution(valid))


def _european_hourly(path, city, audit):
    for r in _csv_rows(path):
        audit["records"] += 1
        try:
            if city == "zurich":
                ts = r["MessungDatZeit"]
                if not ts.startswith("2024"):
                    audit["outside_year"] += 1
                    continue
                if r.get("AnzFahrzeugeStatus", "Gemessen").strip() != "Gemessen":
                    audit["not_measured"] += 1
                    continue
                key = (r["MSID"].strip(), r.get("Richtung", "").strip())
                yield key, int(ts[11:13]), float(r["AnzFahrzeuge"])
            else:
                if "tag" in r and not r["tag"].strip().endswith("2023"):
                    audit["outside_year"] += 1
                    continue
                yield (r["mq_name"].strip(),), int(r["stunde"]), float(r["q_kfz_mq_hr"])
        except (ValueError, TypeError):
            audit["malformed"] += 1


def _nyc_records(limit):
    offset = 0
    while offset < limit:
        size = min(50000, limit - offset)
        page = _get_json(NYC, {"$limit": size, "$offset": offset,
                               "$select": "requestid,boro,segmentid,direction,yr,m,d,hh,mm,vol",
                               "$order": "boro,segmentid,direction,yr,m,d,hh,mm,requestid,:id"})
        yield from page
        offset += len(page)
        if len(page) < size:
            break


def parse_nyc_soda(records):
    """Require four distinct quarter-hours within one directional count request."""
    by_hour = defaultdict(list)
    audit = Counter()
    for r in records:
        audit["records"] += 1
        try:
            unit = (r["boro"], str(r["segmentid"]), r["direction"])
            hour = int(r["hh"])
            stamp = datetime(int(r["yr"]), int(r["m"]), int(r["d"]), hour)
            minute, volume = int(r["mm"]), float(r["vol"])
            if not math.isfinite(volume) or volume < 0:
                raise ValueError
            by_hour[unit, stamp, r["requestid"]].append((minute, volume))
        except (KeyError, TypeError, ValueError):
            audit["invalid_quarters"] += 1
    complete = defaultdict(list)
    for (key, stamp, _), values in by_hour.items():
        if sorted(m for m, _ in values) != [0, 15, 30, 45]:
            audit["incomplete_or_duplicate_hours"] += 1
            continue
        complete[key, stamp].append(sum(v for _, v in values))
    hourly = []
    for (key, stamp), totals in complete.items():
        if len(set(totals)) != 1:
            audit["conflicting_hours"] += 1
            continue
        hourly.append((key, stamp.hour, totals[0]))
    result = _ratios(hourly, ("borough", "segment_id", "direction"))
    boroughs = defaultdict(list)
    for unit in result["units"]:
        if unit["q90_over_q995"] is not None:
            boroughs[unit["borough"]].append(unit["q90_over_q995"])
    result.update(source=NYC, audit=dict(audit),
                  by_borough={k: _distribution(v) for k, v in boroughs.items()})
    return result


def _paris_year(year, page_size=50000):
    """Hour-ending times over a Paris calendar year, paginated within daily windows."""
    start = datetime(year, 1, 1, tzinfo=timezone(timedelta(hours=1)))
    finish = start.replace(year=year + 1)
    while start < finish:
        end = start + timedelta(days=1)
        where = f"t_1h > date'{start.isoformat()}' AND t_1h <= date'{end.isoformat()}'"
        offset = 0
        while True:
            page = _get_json(PARIS, dict(select="iu_ac,t_1h,q,k", where=where,
                                         order_by="t_1h,iu_ac", limit=page_size, offset=offset))
            yield from page
            if len(page) < page_size:
                break
            offset += len(page)
        start = end


def _paris_records(path):
    if str(path).startswith("api:"):
        yield from _paris_year(int(str(path).split(":")[1]))
    elif str(path).endswith((".json", ".json.gz")):
        opener = gzip.open if str(path).endswith(".gz") else open
        with opener(path, "rt", encoding="utf-8-sig") as fh:
            data = json.load(fh)
        yield from data["results"] if isinstance(data, dict) else data
    else:
        yield from _csv_rows(path)


def paris_occupancy(records):
    by_arc = defaultdict(lambda: array("d"))
    flow = defaultdict(lambda: array("d"))
    hours = set()
    audit = Counter()
    for record in records:
        audit["records"] += 1
        if record.get("t_1h"):
            hours.add(record["t_1h"])
        arc = record.get("iu_ac")
        try:
            k = float(record["k"])
            if not 0 <= k <= 100 or arc in ("", None):
                raise ValueError
        except (ValueError, TypeError, KeyError):
            audit["missing_arc_or_invalid_occupancy"] += 1
            continue
        by_arc[str(arc)].append(k)
        try:
            q = float(record.get("q"))
            if q < 0 or not math.isfinite(q):
                raise ValueError
        except (ValueError, TypeError):
            audit["missing_or_invalid_flow"] += 1
            continue
        flow["below_15" if k < 15 else "15_to_under_25" if k < 25 else "at_least_25"].append(q)
    medians = np.array([np.median(v) for v in by_arc.values()])
    values = np.concatenate(list(by_arc.values())) if by_arc else np.array([])

    def shares(x):
        return {f"ge_{cut}_pct": float(np.mean(x >= cut)) if len(x) else None for cut in (15, 25)}

    return dict(source=PARIS, audit=dict(audit), distinct_hour_ends=len(hours),
                first_hour_end=min(hours, default=None), last_hour_end=max(hours, default=None),
                record_occupancy_pct=_distribution(values), record_share=shares(values),
                arc_median_occupancy_pct=_distribution(medians), arc_share=shares(medians),
                arc_definition="One vote per iu_ac. Classify by median valid occupancy in percent.",
                flow_veh_h_by_occupancy_pct={k: _distribution(v) for k, v in flow.items()})


def build_multicity_exposure(zurich_path, berlin_path, paris_path, nyc_limit, out_json):
    result = dict(metric="q90_over_q995", definition="Recurrent demand-to-envelope ratio. "
                  "90th percentile of 07:00–08:59 local hourly counts divided by the 99.5th "
                  "percentile of all valid hourly counts for the same unit. All days, including zeros.",
                  limitations="Observed flow envelopes do not measure physical capacity. "
                  "NYC count campaigns and capped extracts have uneven support and do not identify "
                  "functional road class. Paris coverage "
                  "depends on archive availability and valid occupancy records.")
    for city, source, year, path, dims in [
        ("zurich", "Zurich MIV", 2024, zurich_path, ("msid", "direction")),
        ("berlin", "Berlin VIZ TEU", 2023, berlin_path, ("mq_name",)),
    ]:
        audit = Counter()
        summary = _ratios(_european_hourly(path, city, audit), dims)
        result[city] = dict(summary, source=source, year=year, input=str(path), audit=dict(audit))
    result["paris"] = dict(paris_occupancy(_paris_records(paris_path)), input=str(paris_path))
    result["nyc"] = dict(parse_nyc_soda(_nyc_records(nyc_limit)), record_limit=nyc_limit)
    return _write_json(out_json, result)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    ngsim = commands.add_parser("ngsim", help="Reconstruct queued crossings from DOT CSV or CSV.gz")
    ngsim.add_argument("--csv-path-or-dir", required=True)
    ngsim.add_argument("--out-json", required=True)
    ngsim.add_argument("--out-audit-csv", required=True)
    ngsim.add_argument("--n-audit", type=int, default=250)
    ngsim.set_defaults(run=reconstruct_ngsim_queued_discharge)
    hamburg = commands.add_parser("hamburg", help="Analyze Hamburg traffic lights and requests")
    hamburg.add_argument("--out-dir", required=True, help="Reuse this directory to replay the cached window")
    hamburg.add_argument("--n-movements", type=int, default=25)
    hamburg.add_argument("--days-back", type=int, default=14)
    hamburg.add_argument("--max-obs-per-stream", type=int, default=15000,
                         help="Maximum observations analyzed per stream per query window")
    hamburg.add_argument("--window-utc-hours", metavar="HH:MM-HH:MM",
                         help="Query the last --days-back complete daily UTC windows, e.g. 05:30-08:30")
    hamburg.set_defaults(run=fetch_and_analyze_hamburg_frost)
    exposure = commands.add_parser("exposure", help="Normalize hourly detector and count records")
    exposure.add_argument("--zurich-path", required=True, help="MIV 2024 CSV")
    exposure.add_argument("--berlin-path", required=True, help="TEU 2023 Messquerschnitte file or directory")
    exposure.add_argument("--paris-path", required=True, help="Archived JSON/CSV or api:YYYY for a calendar year")
    exposure.add_argument("--nyc-limit", type=int, default=100000)
    exposure.add_argument("--out-json", required=True)
    exposure.set_defaults(run=build_multicity_exposure)
    args = vars(parser.parse_args(argv))
    run = args.pop("run")
    run(**args)


if __name__ == "__main__":
    main()
