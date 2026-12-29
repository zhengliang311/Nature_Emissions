#!/usr/bin/env python3
"""Queued discharge, green-ending hazards and urban detector exposure.

Run ngsim, audit-ngsim, hamburg or exposure followed by --help. Use host-local paths.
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


def _controller_id(name, thing_id):
    return name.split("_", 1)[0] if name and "_" in name else str(thing_id)


def green_risk_rows(movement, signal, car, program=(), pt=(), *, car_result_times=None,
                    controller_id=None):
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
            row = dict(movement=movement, day=datetime.fromtimestamp(now, timezone.utc).date().isoformat(),
                       time_s=now, elapsed_green_s=second, program=plan, pt_request=pt_request,
                       result_time_after_grid=None if reported is None else reported > now,
                       delta_req_s=now - last_request, green_end=int(end <= now + 1))
            if controller_id is not None:
                row["controller_id"] = controller_id
            yield row


def _group_sums(groups, values):
    return np.column_stack([np.bincount(groups, column) for column in values.T])


def _cluster_inference(beta, se, n_clusters):
    """Two-sided cluster t inference with G - 1 degrees of freedom."""
    result = dict(beta=float(beta), se=None, t=None, p=None, ci95=None)
    if not math.isfinite(beta):
        return dict(result, beta=None, status="nonfinite_estimate")
    if n_clusters < 2:
        return dict(result, status="insufficient_clusters")
    if not math.isfinite(se):
        return dict(result, status="nonfinite_variance")
    if se == 0:
        return dict(result, status="zero_cluster_variance")
    t = float(beta / se)
    half = float(student_t.ppf(0.975, n_clusters - 1) * se)
    ci = [float(beta - half), float(beta + half)]
    if not all(map(math.isfinite, [t, *ci])):
        return dict(result, status="nonfinite_inference")
    return dict(result, status="ok", se=float(se), t=t, ci95=ci,
                p=float(2 * student_t.sf(abs(t), n_clusters - 1)))


def _odds(beta):
    return math.exp(beta) if beta is not None and beta <= math.log(np.finfo(float).max) else None


def _with_odds_ratio(fit):
    ci = fit["ci95"]
    return dict(fit, odds_ratio=_odds(fit["beta"]),
                odds_ratio_ci95=list(map(_odds, ci)) if ci else None)


def _green_newton(strata, y, x):
    """Eliminate each intercept by weighted within-stratum projection at every step."""
    totals = np.bincount(strata)
    events = np.bincount(strata, y)
    alpha = np.log(events / (totals - events))
    x = x - (_group_sums(strata, x) / totals[:, None])[strata]
    beta = np.zeros(x.shape[1])
    scalar = len(beta) == 1
    for _ in range(80):
        prob = expit(alpha[strata] + x @ beta)
        residual = y - prob
        w = prob * (1.0 - prob)
        weight = np.bincount(strata, w)
        if np.any(weight == 0):
            return "separation", None
        xbar = _group_sums(strata, w[:, None] * x) / weight[:, None]
        z = x - xbar[strata]
        # Preserve the original scalar reduction order for cached linear fits.
        info = np.sum(w * z[:, 0] ** 2) if scalar else z.T @ (w[:, None] * z)
        minimum = info if scalar else np.linalg.eigvalsh(info)[0]
        if not math.isfinite(minimum) or minimum < 1e-10:
            return "insufficient_gap_variation_or_separation", None
        step = (np.array([np.sum(z[:, 0] * residual) / info]) if scalar
                else np.linalg.solve(info, z.T @ residual))
        shift = np.bincount(strata, residual) / weight - xbar @ step
        change = np.max(np.abs(shift[strata] + x @ step))
        if not math.isfinite(change):
            return "nonfinite_step", None
        if change < 1e-8:
            return "ok", (beta, info, z * residual[:, None])
        scale = min(1.0, 5.0 / change)
        alpha += scale * shift
        beta += scale * step
    return "nonconvergence", None


_GAP_BINS = ("[0,1)", "[1,2)", "[2,3)", "[3,4)", "[4,5)", "[5,10)", ">=10")


class _GreenHazard:
    """One risk set, shared fixed effects and alternative clustering of its score."""

    def __init__(self, data, units=("movement",)):
        self.data = data
        self.units = units
        self.counts = dict(n_risk=len(data))
        if "controller_id" in units:
            self.n_controllers = int(data.controller_id.nunique())
        self.status = "no_overlap"
        self.gap = np.empty(0)
        self.clusters = {}
        if data.empty:
            return
        keys = ["movement", "elapsed_green_s", "program", "pt_request"]
        rates = data.groupby(keys)["green_end"].transform("mean")
        self.mask = (rates > 0) & (rates < 1)
        sample = data[self.mask]
        self.counts.update(n_events=int(data.green_end.sum()), n_informative=len(sample))
        if sample.empty:
            self.status = "no_within_stratum_outcome_variation"
            return
        self.strata = sample.groupby(keys).ngroup().to_numpy()
        self.counts["n_strata"] = int(self.strata.max()) + 1
        self.y = sample.green_end.to_numpy(float)
        self.gap = sample.delta_req_s.to_numpy(float)
        for unit in units:
            self.clusters[unit] = sample.groupby([unit, "day"]).ngroup().to_numpy()
        self.status = "ok"

    def report(self, unit):
        cluster = self.clusters.get(unit)
        result = dict(self.counts, model="discrete-time logit, movement × elapsed second × program × PT intercepts",
                      cluster=unit.removesuffix("_id") + " × UTC day")
        if cluster is not None:
            result["n_clusters"] = int(cluster.max()) + 1
        if unit == "controller_id":
            result = dict(n_events=0, n_clusters=0, n_strata=0, n_controllers=self.n_controllers) | result
        return result

    def estimates(self, x, units):
        status, fit = _green_newton(self.strata, self.y, x) if self.status == "ok" else (self.status, None)
        for unit in units:
            report = self.report(unit)
            if fit is None:
                empty = dict(status=status, beta=None, se=None, p=None, ci95=None)
                yield report, [empty] * x.shape[1]
                continue
            beta, info, score = fit
            g = report["n_clusters"]
            se = np.zeros_like(beta)
            if g > 1:
                scores = _group_sums(self.clusters[unit], score)
                if len(beta) == 1:
                    se[0] = math.sqrt(np.sum(scores ** 2) * g / (g - 1)) / info
                else:
                    influence = np.linalg.solve(info, scores.T)
                    covariance = (influence @ influence.T) * (g / (g - 1))
                    se = np.sqrt(np.diag(covariance))
            yield report, [_cluster_inference(b, s, g) for b, s in zip(beta, se)]

    def linear(self, threshold=None):
        units = self.units if threshold is None else ("controller_id",)
        x = self.gap if threshold is None else (self.gap >= threshold).astype(float)
        for report, (fit,) in self.estimates(x[:, None], units):
            fit.pop("t", None)
            positive = bool(fit["beta"] > 0 and fit["p"] < 0.05) if fit["p"] is not None else None
            result = dict(report, **fit, positive_at_0_05=positive)
            yield _with_odds_ratio(result) if threshold is not None else result

    def nonlinear(self):
        report = self.report("controller_id")
        codes = np.searchsorted([1, 2, 3, 4, 5, 10], self.data.delta_req_s, side="right")
        n = len(_GAP_BINS)
        counts = np.bincount(codes, minlength=n)
        events = np.bincount(codes, self.data.green_end.to_numpy(float), minlength=n)
        bins = {}
        for j, name in enumerate(_GAP_BINS):
            status = "empty_bin" if not counts[j] else "collinear"
            bins[name] = dict(n_risk=int(counts[j]), n_events=int(events[j]), status=status,
                              beta=None, se=None, p=None, ci95=None, odds_ratio=None, odds_ratio_ci95=None)
        report.update(reference=_GAP_BINS[0], bins=bins)
        if self.status != "ok":
            return dict(report, status=self.status)
        # Only bins connected to the reference by shared informative strata
        # have identified log odds relative to [0,1).
        code = codes[self.mask.to_numpy()]
        present = np.bincount(n * self.strata + code, minlength=n * report["n_strata"]).reshape(-1, n) > 0
        if not present[:, 0].any():
            return dict(report, status="no_informative_reference")
        bins[_GAP_BINS[0]].update(status="reference", beta=0.0, odds_ratio=1.0)
        connected = np.linalg.matrix_power(present.T @ present, n - 1)[0]
        active = np.flatnonzero(connected)[1:]
        if not len(active):
            return dict(report, status="insufficient_gap_variation_or_separation")
        x = (code[:, None] == active).astype(float)
        _, fits = next(self.estimates(x, ["controller_id"]))
        for j, fit in zip(active, fits):
            bins[_GAP_BINS[j]].update(_with_odds_ratio(fit))
        return dict(report, status="ok" if any(f["status"] == "ok" for f in fits) else fits[0]["status"])


def _risk_data(rows):
    data = pd.DataFrame(rows)
    if data.empty:
        return pd.DataFrame(columns=["movement", "controller_id", "green_end", "delta_req_s",
                                     "result_time_after_grid"])
    gap = data.delta_req_s.to_numpy(float)
    valid = np.isfinite(gap) & (gap >= 0) & data.green_end.isin([0, 1])
    return data if valid.all() else data[valid]


def fit_green_hazard(rows):
    """Discrete-time fixed-effects logit with movement × day clustered inference."""
    return next(_GreenHazard(_risk_data(rows)).linear())


def _sensitivity_panel(data, *, full=False):
    units = ("movement", "controller_id") if full else ("controller_id",)
    result = {}
    for name in ("full", "restricted_0_10s"):
        sample = data if name == "full" else data[data.delta_req_s.between(0, 10)]
        model = _GreenHazard(sample, units)
        for unit, fit in zip(units, model.linear()):
            beta = fit["beta"]
            if name == "restricted_0_10s":
                fit = dict(n_events=0, n_clusters=0, n_strata=0) | fit
            result[f"{name}_{unit.removesuffix('_id')}_day"] = dict(
                fit, or_3s=_odds(3 * beta) if beta is not None else None)
        if name == "full":
            for cutoff in ([2, 3] if full else [3]):
                result[f"threshold_ge_{cutoff}s_controller_day"] = next(model.linear(threshold=cutoff))
            if full:
                result["nonlinear_bins_0_10s"] = model.nonlinear()
    return result


def fit_green_hazard_sensitivity(rows):
    """Vary gap specification, reporting latency and shared controller histories."""
    data = _risk_data(rows)
    movement = data.movement.astype(str)
    controller = data.get("controller_id", movement).fillna(movement).astype(str)
    data = data.assign(controller_id=controller)
    result = _sensitivity_panel(data, full=True)
    late = (data.result_time_after_grid if "result_time_after_grid" in data
            else pd.Series(None, index=data.index, dtype=object))
    result["no_delayed_reporting"] = dict(
        _sensitivity_panel(data[late.eq(False)]), excluded_delayed_count=int(late.eq(True).sum()),
        excluded_missing_count=int(late.isna().sum()))
    keep = movement == movement.groupby(controller).transform("min")
    result["unique_controller_subset"] = dict(
        _sensitivity_panel(data[keep]), n_movements_before=int(movement.nunique()),
        n_movements_after=int(movement[keep].nunique()))
    return result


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
        controller = _controller_id(movement.get("name"), thing)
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
                                               data.get("pt", ()), car_result_times=car_result_times,
                                               controller_id=controller))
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
    risks = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    sensitivity = fit_green_hazard_sensitivity(risks)
    hazard = sensitivity["full_movement_day"].copy()
    hazard.pop("or_3s")
    result = dict(source=FROST, usage_guide=GUIDE, **spec, days_back=days_back,
                  window_utc_hours=window_utc_hours, covered_days=len(covered_dates),
                  overlap_hours_per_movement=overlap_hours,
                  truncated_by_obs_cap=any(m["truncated_by_obs_cap"] for m in movements),
                  movements_with_risk=sum(m["n_risk"] > 0 for m in movements),
                  result_time_after_grid_count=sum(m["result_time_after_grid_count"] for m in movements),
                  missing_result_time_count=sum(m["missing_result_time_count"] for m in movements),
                  hazard=hazard, hazard_sensitivity=sensitivity,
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


AUDIT_MODE = "independent_raw_trajectory_waveform_verification"
WAVEFORM_CHECKS = ("bracket_verified", "pre_release_stop_verified", "forward_motion_verified",
                   "lane_change_flag_verified", "blocked_flag_verified", "censored_flag_verified")


def _audit_tracks(path, keys, excluded):
    """Read only the sampled recording/vehicle identities into memory."""
    if not keys:
        return {}
    identity = ["location", "session", "vehicle_id"]
    wanted = pd.DataFrame(sorted(keys), columns=identity)
    columns = {"location", "global_time", "vehicle_id", "frame_id", "v_vel",
               "local_x", "local_y", "int_id", "lane_id"}

    def normalize(c):
        return c.strip().lower().replace("intersection_id", "int_id")

    parts = []
    for fp in _csv_files(path):
        if fp.resolve() in excluded:
            continue
        for raw in pd.read_csv(fp, chunksize=250000, float_precision="round_trip",
                               usecols=lambda c: normalize(c) in columns):
            raw.columns = [normalize(c) for c in raw]
            if "frame_id" not in raw:  # Other audit tables in the same directory
                continue
            raw["vehicle_id"] = pd.to_numeric(raw.vehicle_id, errors="coerce")
            raw = raw[raw.vehicle_id.isin(wanted.vehicle_id)].copy()
            if raw.empty:
                continue
            if "location" not in raw:
                raw["location"] = next((s for s in SITES if s in fp.name.lower()), "")
            raw["location"] = raw.location.str.strip().str.lower()
            for col in set(raw) - {"location", "vehicle_id"}:
                raw[col] = pd.to_numeric(raw[col], errors="coerce")
            raw["session"] = raw.global_time - 100 * raw.frame_id if "global_time" in raw else 0
            matched = raw.merge(wanted, on=identity)
            if not matched.empty:
                parts.append(matched)
    if not parts:
        return {}
    data = pd.concat(parts, ignore_index=True).drop_duplicates().sort_values("frame_id")
    return {key: track for key, track in data.groupby(identity, sort=False)}


def _verify_waveform(row, track):
    """Measure the recorded bracket and its surrounding trace without re-running extraction."""
    checks = dict.fromkeys(WAVEFORM_CHECKS, False)
    if track is None or track.frame_id.duplicated().any():
        return checks
    pre, post, release = (int(row[k]) for k in ("pre_frame", "post_frame", "release_frame"))
    line = float(row["stop_line_m"])
    axis, sign = AXIS[int(row["direction"])]
    f = track.frame_id.to_numpy()
    front = track[axis].to_numpy(float) * (sign * FT)
    speed = track.v_vel.to_numpy(float)
    at, i = np.searchsorted(f, [release, pre])
    before = slice(at - 20, at)
    checks["pre_release_stop_verified"] = (
        at >= 20 and np.array_equal(f[before], np.arange(release - 20, release))
        and np.all(front[before] <= line) and np.all((speed[before] >= 0) & (speed[before] < STOP_FPS)))
    if i + 1 >= len(f) or f[i] != pre or f[i+1] != post or post != pre + 1:
        return checks
    a, b = front[i:i+2]
    checks["forward_motion_verified"] = b > a and speed[i+1] > 0
    if not a <= line < b:
        return checks
    fraction = (line - a) / (b - a)
    measured = (a, b, (pre + fraction) / 10)
    checks["bracket_verified"] = all(abs(v - float(row[k])) <= 1e-5 for v, k in
                                     zip(measured, ("pre_m", "post_m", "crossing_time_s")))

    # Bound the check to the incoming road, junction and receiving road. Lane
    # numbering restarts at section boundaries. Distance follows turns.
    ids = track.int_id.fillna(0).to_numpy(int)
    junction = (ids > 0) & (ids != 9999)
    entries = np.flatnonzero(junction & np.r_[True, np.diff(ids) != 0])
    exits = np.flatnonzero(junction & np.r_[np.diff(ids) != 0, True]) + 1
    j = np.searchsorted(exits, at)
    if j == len(entries) or ids[entries[j]] != int(row["intersection_id"]):
        return checks
    start, entry, exit_at = exits[j-1] if j else 0, entries[j], exits[j]
    following = np.flatnonzero(ids[exit_at:] != 0)
    end = exit_at + following[0] if len(following) else len(f)
    if i < start or i + 1 >= end:
        return checks
    dx, dy = (np.diff(track[c].to_numpy(float)) if c in track else 0 for c in ("local_x", "local_y"))
    path = np.r_[0., np.cumsum(np.hypot(dx, dy) * FT)]
    distance = path - (path[i] + fraction * (path[i+1] - path[i]))
    lane = track.lane_id.fillna(0).to_numpy(int)
    changed = blocked = False
    previous = stop_start = None
    for k in range(start, end):
        if k in (start, entry, exit_at):
            previous = None
        if lane[k] > 0 and lane[k] != 9999:
            if previous is not None and previous != lane[k] and abs(distance[k]) <= 30:
                changed = True
            previous = lane[k]
        if not (0 <= speed[k] < STOP_FPS and math.isfinite(front[k])):
            stop_start = None
        else:
            if stop_start is None or f[k] != f[k-1] + 1:
                stop_start = k
            if i < stop_start and distance[stop_start] <= 30 and k - stop_start >= 19:
                blocked = True
    beyond = np.flatnonzero(distance[i+1:end] > 30)
    follow_end = i + 2 + beyond[0] if len(beyond) else end
    censored = ((not len(beyond) and not blocked) or np.any(np.diff(f[max(0, at-1):follow_end]) != 1)
                or not np.isfinite(front[max(0, at-1):i+2]).all())
    for name, observed in (("lane_change", changed), ("blocked", blocked), ("censored", censored)):
        checks[name + "_flag_verified"] = row[name].lower() in (("true", "1") if observed else ("false", "0"))
    return checks


def verify_ngsim_audit_sample(csv_path_or_dir, audit_csv, out_audited_csv, out_json):
    """Verify the sampled crossings independently against raw DOT 10 Hz trajectories."""
    with Path(audit_csv).open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        columns = reader.fieldnames + [*WAVEFORM_CHECKS, "all_checks_passed", "audit_mode"]
    keys = [(r["location"].strip().lower(), int(r["session"]), int(r["vehicle_id"])) for r in rows]
    out = Path(out_audited_csv)
    tracks = _audit_tracks(csv_path_or_dir, set(keys), {Path(audit_csv).resolve(), out.resolve()})
    strata = defaultdict(list)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for row, key in zip(rows, keys):
            checks = _verify_waveform(row, tracks.get(key))
            row.update(checks, all_checks_passed=all(checks.values()), audit_mode=AUDIT_MODE)
            writer.writerow(row)
            strata[row["stratum"]].append(row)

    def summarize(group):
        n = sum(r["all_checks_passed"] for r in group)
        return dict(n_rows=len(group), n_verified=n, pass_rate=n / len(group) if group else None,
                    failure_counts={c: sum(not r[c] for r in group) for c in WAVEFORM_CHECKS})

    return _write_json(out_json, dict(
        audit_mode=AUDIT_MODE, **summarize(rows), by_stratum={s: summarize(g) for s, g in strata.items()},
        limitations="Automated raw-trajectory verification only. No human video review was performed. "
                    "The sampled stop lines and release times remain trajectory-derived proxies."))


# Hourly exposure. Preserve valid zero counts and leave ratios unclipped.
NYC = "https://data.cityofnewyork.us/resource/7ym2-wayt.json"
NYC_BOROUGHS = ("Bronx", "Brooklyn", "Manhattan", "Queens", "Staten Island")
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
    # Count support even when a unit lacks peak hours or has a zero envelope.
    counts = [u["hours"] for u in units]
    p10, median, p90 = np.percentile(counts, [10, 50, 90]).tolist() if counts else (None,) * 3
    support = dict(n_units=len(units), min_hours=min(counts, default=None), p10_hours=p10,
                   median_hours=median, p90_hours=p90, max_hours=max(counts, default=None))
    for cutoff in (720, 4380, 7008):
        n = sum(h >= cutoff for h in counts)
        support[f"units_ge_{cutoff}h"] = n
        if cutoff >= 4380:
            support[f"share_ge_{cutoff}h"] = n / len(units) if units else None

    def ratios(min_hours):
        return _distribution([u["q90_over_q995"] for u in units
                              if u["hours"] >= min_hours and u["q90_over_q995"] is not None])

    return dict(valid_hours=hours, units=units, coverage_support=support, q90_over_q995=ratios(0),
                q90_over_q995_ge_720h=ratios(720), q90_over_q995_ge_4380h=ratios(4380))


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


def _nyc_records(limit, borough=None):
    offset = 0
    while offset < limit:
        size = min(50000, limit - offset)
        params = {"$limit": size, "$offset": offset,
                  "$select": "requestid,boro,segmentid,direction,yr,m,d,hh,mm,vol",
                  "$order": "boro,segmentid,direction,yr,m,d,hh,mm,requestid,:id"}
        if borough is not None:
            params["$where"] = f"boro='{borough}'"
        page = _get_json(NYC, params)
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
    result.update(source=NYC, audit=dict(audit), boroughs_covered=sorted(boroughs),
                  n_boroughs=len(boroughs),
                  scope="all_five_boroughs" if len(boroughs) == 5 else "partial_borough_extract_not_citywide",
                  single_borough_label=next(iter(boroughs)) if len(boroughs) == 1 else None,
                  by_borough={k: _distribution(v) for k, v in boroughs.items()})
    return result


def _paris_year(year):
    """Hour-ending times over a Paris calendar year, one complete export per day."""
    start = datetime(year, 1, 1, tzinfo=timezone(timedelta(hours=1)))
    yield from _paris_days(start, start.replace(year=year + 1), hour_ending=True)


def _paris_days(start, finish, *, hour_ending=False):
    left, right = (">", "<=") if hour_ending else (">=", "<")
    while start < finish:
        end = start + timedelta(days=1)
        where = f"t_1h {left} date'{start.isoformat()}' AND t_1h {right} date'{end.isoformat()}'"
        yield from _get_json(PARIS, dict(select="iu_ac,t_1h,q,k", where=where,
                                         order_by="t_1h,iu_ac", limit=-1))
        start = end


def _paris_records(path):
    if str(path).startswith("api:"):
        dates = str(path).split(":")[1:]
        if len(dates) == 1:
            yield from _paris_year(int(dates[0]))
        else:
            start, finish = (datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=timezone.utc) for d in dates)
            if start >= finish:
                raise ValueError("Paris API end date must follow start date")
            yield from _paris_days(start, finish)
    elif str(path).endswith((".json", ".json.gz")):
        opener = gzip.open if str(path).endswith(".gz") else open
        with opener(path, "rt", encoding="utf-8-sig") as fh:
            data = json.load(fh)
        yield from data["results"] if isinstance(data, dict) else data
    else:
        yield from _csv_rows(path)


def _paris_fixed_effects(cells):
    """Weighted FWL on arc × hour × regime means preserves the row-level arc scores."""
    contrasts = {"mid_15_25_vs_low": [1, 0], "high_ge25_vs_low": [0, 1],
                 "high_ge25_minus_mid_15_25": [-1, 1]}
    empty = dict(beta=None, se=None, t=None, p=None, ci95=None)
    result = dict(n_obs=0, n_clusters=0, cluster="iu_ac", fixed_effects=["iu_ac", "hour_of_day"])
    if not cells:
        return dict(result, status="no_data", **{k: dict(empty, status="no_data") for k in contrasts})
    arc, hour, regime, w, q = np.asarray(cells).T
    arc = arc.astype(int)
    hour = np.unique(hour, return_inverse=True)[1]
    g = int(arc.max()) + 1
    result.update(n_obs=int(w.sum()), n_clusters=g)
    values = np.column_stack((q, regime == 1, regime == 2))
    groups = [(ids, np.bincount(ids, w)[:, None]) for ids in (arc, hour)]
    for _ in range(500):
        change = 0.
        for ids, weights in groups:
            means = _group_sums(ids, w[:, None] * values) / weights
            values -= means[ids]
            change = max(change, np.max(np.abs(means)))
        if change < 1e-10:
            break
    else:
        return dict(result, status="nonconvergence",
                    **{k: dict(empty, status="nonconvergence") for k in contrasts})

    y, x = values[:, 0], values[:, 1:]
    info = x.T @ (w[:, None] * x)
    # With no low-occupancy observations, the high-minus-mid contrast can
    # still be estimable even though neither comparison to low is identified.
    eig, vec = np.linalg.eigh(info)
    keep = eig > 1e-10
    basis = vec[:, keep]
    bread = (basis / eig[keep]) @ basis.T
    beta = bread @ (x.T @ (w * y))
    scores = _group_sums(arc, (w * (y - x @ beta))[:, None] * x)
    influence = scores @ bread
    for name, c in contrasts.items():
        if not np.allclose(basis @ (basis.T @ c), c):
            result[name] = dict(empty, status="unidentified")
            continue
        se = np.linalg.norm(influence @ c) * math.sqrt(g / (g - 1)) if g > 1 else None
        result[name] = _cluster_inference(beta @ c, se, g)
    result["status"] = result["high_ge25_minus_mid_15_25"]["status"]
    return result


def _paris_turnover(by_hour):
    cells, paired, same_hour, arc_changes = [], [], [], []
    for i, hours in enumerate(by_hour.values()):
        mid, high, differences = [], [], []
        for hour, regimes in hours.items():
            for regime, flows in enumerate(regimes):
                if flows:
                    cells.append((i, hour, regime, len(flows), np.mean(flows)))
            if regimes[1]:
                mid.append(regimes[1])
            if regimes[2]:
                high.append(regimes[2])
            if regimes[1] and regimes[2]:
                differences.append(np.median(regimes[2]) - np.median(regimes[1]))
        if differences:
            same_hour.extend(differences)
            arc_changes.append(np.median(differences))
        if mid and high:
            paired.append(np.median(np.concatenate(high)) - np.median(np.concatenate(mid)))

    def share_drops(changes):
        return float(np.mean(np.asarray(changes) < 0)) if changes else None

    def summary(changes):
        return dict(median_flow_change_veh_h=float(np.median(changes)) if changes else None,
                    mean_flow_change_veh_h=float(np.mean(changes)) if changes else None)

    return dict(n_paired_arcs=len(paired), share_arcs_flow_drops=share_drops(paired), **summary(paired),
                same_hour=dict(**summary(same_hour), n_paired_arc_hours=len(same_hour),
                               n_paired_arcs=len(arc_changes), share_arcs_flow_drops=share_drops(arc_changes),
                               share_arc_hours_flow_drops=share_drops(same_hour),
                               definition="One difference per paired arc-hour. Each arc's drop is "
                                          "defined by its median paired difference across hours."),
                fixed_effects=_paris_fixed_effects(cells))


def paris_occupancy(records):
    by_arc = defaultdict(lambda: array("d"))
    by_hour = defaultdict(lambda: defaultdict(lambda: (array("d"), array("d"), array("d"))))
    flow = defaultdict(lambda: array("d"))
    hours = {}
    audit = Counter()
    for record in records:
        audit["records"] += 1
        stamp = record.get("t_1h")
        if isinstance(stamp, datetime):
            stamp = stamp.isoformat()
        if not isinstance(stamp, str):
            stamp = None
        if stamp and stamp not in hours:
            try:
                parsed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                hours[stamp] = parsed.hour if len(stamp) > 10 else None
            except ValueError:
                hours[stamp] = None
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
        regime = 0 if k < 15 else 1 if k < 25 else 2
        flow[("below_15", "15_to_under_25", "at_least_25")[regime]].append(q)
        hour = hours.get(stamp)
        if hour is not None:
            by_hour[str(arc)][hour][regime].append(q)
        else:
            audit["missing_or_invalid_hour_for_turnover"] += 1
    medians = np.array([np.median(v) for v in by_arc.values()])
    values = np.concatenate(list(by_arc.values())) if by_arc else np.array([])

    def shares(x):
        return {f"ge_{cut}_pct": float(np.mean(x >= cut)) if len(x) else None for cut in (15, 25)}

    return dict(source=PARIS, audit=dict(audit), distinct_hour_ends=len(hours),
                first_hour_end=min(hours, default=None), last_hour_end=max(hours, default=None),
                record_occupancy_pct=_distribution(values), record_share=shares(values),
                arc_median_occupancy_pct=_distribution(medians), arc_share=shares(medians),
                arc_definition="One vote per iu_ac. Classify by median valid occupancy in percent.",
                flow_veh_h_by_occupancy_pct={k: _distribution(v) for k, v in flow.items()},
                within_arc_turnover=_paris_turnover(by_hour))


def build_multicity_exposure(zurich_path, berlin_path, paris_path, nyc_limit, out_json,
                             nyc_balanced_per_borough=0):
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
    if nyc_balanced_per_borough > 0:
        records = (row for b in NYC_BOROUGHS for row in _nyc_records(nyc_balanced_per_borough, b))
        nyc_limit = len(NYC_BOROUGHS) * nyc_balanced_per_borough
    else:
        records = _nyc_records(nyc_limit)
    result["nyc"] = dict(parse_nyc_soda(records), record_limit=nyc_limit,
                         balanced_per_borough=nyc_balanced_per_borough)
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
    audit = commands.add_parser("audit-ngsim", help="Verify a crossing sample against raw DOT trajectories")
    audit.add_argument("--csv-path-or-dir", required=True)
    audit.add_argument("--audit-csv", required=True)
    audit.add_argument("--out-audited-csv", required=True)
    audit.add_argument("--out-json", required=True)
    audit.set_defaults(run=verify_ngsim_audit_sample)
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
    exposure.add_argument("--paris-path", required=True,
                          help="JSON/CSV, api:YYYY or api:YYYY-MM-DD:YYYY-MM-DD (UTC, end exclusive)")
    exposure.add_argument("--nyc-limit", type=int, default=100000)
    exposure.add_argument("--nyc-balanced-per-borough", type=int, default=0,
                          help="If positive, replace --nyc-limit with this record limit per borough")
    exposure.add_argument("--out-json", required=True)
    exposure.set_defaults(run=build_multicity_exposure)
    args = vars(parser.parse_args(argv))
    run = args.pop("run")
    run(**args)


if __name__ == "__main__":
    main()
