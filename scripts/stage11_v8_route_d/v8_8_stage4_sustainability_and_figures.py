#!/usr/bin/env python3
"""Synthesize reconciled Route D ledgers. Run a subcommand with --help for input contracts.

Paths in JSON are relative to the containing JSON file. Output JSON is the
completion record, published after its tables. Use separate output directories
for different input panels. No simulation job or controller is launched.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import itertools
import json
import math
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import fmean

import numpy as np


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(x):
    require(not isinstance(x, bool) and math.isfinite(float(x)), f"Expected finite number, got {x}")
    return float(x)


def fraction(x):
    x = number(x)
    require(0 <= x <= 1, f"Invalid fraction {x}")
    return x


def flag(x):
    require(str(x) in ("True", "False", "1", "0"), f"Invalid indicator {x}")
    return str(x) in ("True", "1")


def read_json(path):
    if Path(path).suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8-sig") as stream:
            return json.load(stream)
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def check_status(obj, path):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key.lower().endswith(("status", "verdict")) and value in (
                    "INTEGRITY_HOLD", "CENSORED_HOLD", "INCOMPLETE_EVIDENCE", "AUDIT_FAIL"):
                raise ValueError(f"{path} {key}={value}")
            if isinstance(value, (list, dict)):
                check_status(value, path)
    elif isinstance(obj, list):
        for item in obj:
            check_status(item, path)


def ledger(path):
    path = Path(path)
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            data = list(csv.DictReader(stream))
    else:
        data = read_json(path)
    require(data and isinstance(data, (list, dict)), f"Empty ledger {path}")
    check_status(data, path)
    return data


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                          encoding="utf-8")
        staged.replace(path)


_CLAIM_KEYS = ("json_path", "dotted_field_path", "expected_scale", "abs_tol", "rel_tol",
               "required_denominator_phrase")
# Markdown emphasis can put an underscore immediately before a number.
_NUMBER = re.compile(
    r"(?<![^\W_])(?<![.+−-])([+−-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+))"
    r"(?:[eE]([+−-]?\d+)|\s*[×*]\s*10\s*(?:\^\s*([+−-]?\d+)|([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)))?"
    r"(?!\d|\.\d)")
_EXPONENT = str.maketrans("−⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-+-0123456789")
_RESULT_UNIT = re.compile(
    r"[\s*_`$]*(?:\\?%|percent\b|kg(?=\b|co[2₂])|g/km\b|g\s*km(?:\^-1|⁻¹)|[kmg]?t(?=\b|co[2₂])|"
    r"(?:(?:million|billion|metric)\s+)?ton(?:ne)?s?\b|[kMGT]?Wh(?:/km)?\b|×|(?<=\d)x\b|"
    r"veh(?:-|\s*)s\b|vehicle-seconds?\b|AUROC\b|Spearman\b|MAE\b|RMSE\b|vkm\b)", re.I)
_STAT_PREFIX = re.compile(r"\b(?:p\s*[=<>]|(?:AUROC|MAE)\s*=)[\s*_`$]*\Z", re.I)
_STAT_FRACTION = re.compile(
    r"(?<![\w./\\])(?!(?:19|20)\d{2}/(?:\d{2}|\d{4})\b)(\d+(?:,\d{3})*)/(\d+(?:,\d{3})*)(?![\w/\\]|\.\w)")
_BANNED_PHRASES = re.compile(
    r"\b(?:strictly\s+dominates|permanent\s+gridlock|validated\s+universal\s+threshold|"
    r"successful\s+prospective\s+prediction|all\s+outcomes\s+within\s+sham\s+noise|"
    r"certification\s+eliminated\s+collapse)\b", re.I)
_JARGON = re.compile(r"v8_\w*|\bt\d{3,}(?=\b|_)|run[-_]shard|pytest|slurm_node|within_0_2_percent"
                     r"|cohort_conservation_ok|INTEGRITY_HOLD|CENSORED_HOLD|ACCOUNTING_V[12]"
                     r"|tripinfo_conservation|catchment_sha256|grg(?:_h)?_v8|pure_red_v8", re.I)
# Markdown normalization may already have stripped the TeX subscript underscore.
_PM_PREFIX = r"\bPM\s*\}?\s*_?\s*\{?\s*"
_PM_FINE = re.compile(_PM_PREFIX + r"[2₂]\s*\.\s*[5₅](?!\d)", re.I)
_PM_COARSE = re.compile(_PM_PREFIX + r"(?:10|₁₀)(?!\d)", re.I)


def _claim_target(spec, base, cache):
    if isinstance(spec, dict):
        spec = [spec[k] for k in _CLAIM_KEYS]
    require(isinstance(spec, list) and len(spec) == len(_CLAIM_KEYS), "Expected six claim fields")
    file, field, scale, atol, rtol, phrase = spec
    require(isinstance(field, str) and field and isinstance(phrase, (str, type(None))),
            "Invalid dotted field path or denominator")
    path = base / file
    if path not in cache:
        cache[path] = ledger(path)
    value = cache[path]
    for key in field.split("."):
        if isinstance(value, list) and key.isdecimal():
            value = value[int(key)]
        else:
            require(isinstance(value, dict) and key in value, f"Missing {field} in {file}")
            value = value[key]
    atol, rtol = number(atol), number(rtol)
    require(atol >= 0 and rtol >= 0, "Negative tolerance")
    return number(number(value) * number(scale)), atol, rtol, phrase or "", field


def _claim_value(left, right, phrase, *, marker=None, covered=None):
    # Match the adjacent value independently of the expected result. A nearby
    # sample size, year or interval endpoint cannot rescue a wrong estimate.
    left = re.split(r"(?<=[.!?])\s+(?=\S)|[;|]", left)[-1]
    right = re.split(r"(?<=[.!?])\s+(?=\S)|[;|]", right, maxsplit=1)[0]
    if phrase:
        pattern = r"(?<!\w)" + r"\s+".join(map(re.escape, phrase.split())) + r"(?![\w-])"
        clause = re.sub(r"[*_`]", "", left + " " + right)
        denominator = re.search(pattern, clause, re.I)
        require(denominator, f"Missing denominator {phrase!r}")
        require(not re.search(r"\b(?:not|rather\s+than|instead\s+of|except)\s*$",
                              clause[:denominator.start()], re.I), f"Negated denominator {phrase!r}")
        # Keep offsets in the original line while excluding numbers in the denominator.
        left, right = (re.sub(pattern, lambda m: " " * len(m[0]), part, flags=re.I)
                       for part in (left, right))
    before = list(_NUMBER.finditer(left))
    after = _NUMBER.search(right)
    if before and after:
        gap_left, gap_right = left[before[-1].end():].strip(), right[:after.start()].strip()
        # Allow a percent sign and Markdown punctuation beside the marker.
        adjacent = r"[\s*_`%$:=()\[\]]*"
        lhs = bool(re.fullmatch(adjacent, gap_left))
        rhs = bool(re.fullmatch(adjacent, gap_right))
        require(lhs != rhs, "Ambiguous value, place the claim marker next to one number")
        match = before[-1] if lhs else after
    else:
        match = after or (before[-1] if before else None)
    require(match, "Missing numeric value")
    if covered is not None:
        offset = marker.end() if match is after else marker.start() - len(left)
        covered.add(offset + match.start())
    mantissa, scientific, power, superscript = match.groups()
    exponent = (scientific or power or superscript or "0").translate(_EXPONENT)
    return number(mantissa.replace("−", "-").replace(",", "") + "e" + exponent)


def audit_claims(args):
    """Place [claim:ID] or <!-- claim:ID --> beside each result and its denominator
    on the same line. Map quantitative results, including counts, rates and test statistics.

    Map each ID to [json_path, dotted_field_path, expected_scale, abs_tol,
    rel_tol, required_denominator_phrase] or an object with those fields.
    Array indices are zero-based dotted components. Displayed values equal
    the ledger field times expected_scale. Use an empty phrase if unnecessary.
    """
    issues, targets, cache, seen = [], {}, {}, set()

    def report(cid, line, reason):
        issues.append(dict(claim_id=cid, line=line, reason=str(reason)))

    try:
        path = Path(args.ledger_map_json)
        mapping = read_json(path)
        require(isinstance(mapping, dict) and mapping and all(k.strip() for k in mapping),
                "Expected a nonempty claim map")
        lines = Path(args.manuscript_md).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError) as exc:
        return dict(verdict="AUDIT_FAIL", issues=[dict(claim_id=None, line=None, reason=str(exc))])

    ids = "|".join(map(re.escape, sorted(mapping, key=len, reverse=True)))
    marker = re.compile(r"\[(?i:claim)\s*:\s*([^\]]*)\]|<!--\s*(?i:claim)\s*:\s*(.*?)-->"
                        r"|(?<![\w-])(" + ids + r")(?![\w-])")
    pm_lines = []
    for i, line in enumerate(lines, 1):
        marks = list(marker.finditer(line))
        names = [m[m.lastindex].strip() for m in marks]
        covered = set()
        sole = names[0] if len(names) == 1 else None
        for token in _JARGON.finditer(line):
            report(sole, i, f"Internal token {token.group()!r}")
        for m in _BANNED_PHRASES.finditer(line):
            report(sole, i, f"Prohibited overclaim phrase {m.group()!r}")
        plain = " ".join(re.sub(r"[*_`]|</?sub>", "", line, flags=re.I).split())
        pmx = bool(re.search("PMxabs", plain, re.I))
        particulate = bool(re.search("HBEFA|SUMO", plain, re.I))
        for j, (m, cid) in enumerate(zip(marks, names)):
            if cid not in mapping:
                report(cid, i, "Unknown claim ID")
                continue
            seen.add(cid)
            try:
                if cid not in targets:
                    targets[cid] = _claim_target(mapping[cid], path.parent, cache)
                expected, atol, rtol, phrase, field = targets[cid]
                pmx |= "pmx" in field.lower()
                particulate |= "pm10" in field.lower()
                left = line[marks[j - 1].end() if j else 0:m.start()]
                right = line[m.end():marks[j + 1].start() if j + 1 < len(marks) else None]
                value = _claim_value(left, right, phrase, marker=m, covered=covered)
                if not math.isclose(value, expected, abs_tol=atol, rel_tol=rtol):
                    report(cid, i, f"Value {value} differs from {field} × scale = {expected}")
            except (OSError, ValueError, TypeError, LookupError, OverflowError) as exc:
                report(cid, i, exc)
        for token in _NUMBER.finditer(line):
            if token.start() not in covered and (_RESULT_UNIT.match(line, token.end())
                                                  or _STAT_PREFIX.search(line, 0, token.start())):
                report(None, i, f"Unmapped quantitative claim {token[0]}")
        # A URL query can contain a count-like path. Keep the original marker offsets.
        prose = re.sub(r"https?://\S+", lambda m: " " * len(m[0]), line, flags=re.I)
        for ratio in _STAT_FRACTION.finditer(prose):
            if ratio.start(1) not in covered and ratio.start(2) not in covered:
                report(None, i, f"Unmapped quantitative claim {ratio[0]}")
        pm_lines.append((plain, sole, i, pmx, particulate))

    # A Markdown paragraph may wrap between the source, pollutant and subscript.
    for nonempty, rows in itertools.groupby(pm_lines, key=lambda row: bool(row[0])):
        if not nonempty:
            continue
        paragraph = list(rows)
        text = "\n".join(row[0] for row in paragraph)
        if not _PM_COARSE.search(text):
            for _, cid, i, pmx, _ in paragraph:
                if pmx:
                    report(cid, i, "SUMO PMx_abs requires the PM10 label")
        if any(pmx or particulate for _, _, _, pmx, particulate in paragraph):
            for label in _PM_FINE.finditer(text):
                # An explicit distinction from ambient PM2.5 is not a label for PMx_abs.
                before = text[:label.start()]
                if _PM_COARSE.search(before) and re.search(
                        r"\b(?:never|not)(?:\s+equated\s+with)?\s+ambient\s*\$?(?:\\mathrm\{)?$", before, re.I):
                    continue
                _, cid, i, _, _ = paragraph[text.count("\n", 0, label.start())]
                report(cid, i, "HBEFA4 particulate mass is PM10. Incorrect PM2.5 label")
    for cid in sorted(mapping.keys() - seen):
        report(cid, None, "Claim ID absent from manuscript")
    return dict(verdict="AUDIT_FAIL" if issues else "AUDIT_PASS", issues=issues,
                claims_checked=len(targets))


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


_FASTSIM_CARS = ("2012_Ford_Fusion.yaml", "2022_Renault_Zoe_ZE50_R135.yaml")
_HBEFA_CARS = ("HBEFA4/PC_petrol_Euro-6ab", "HBEFA4/PC_BEV")
_GASOLINE_CO2_KG_TJ = 69_300  # IPCC 2006, vol. 2, Table 3.2.1


def _urban_cycles():
    """One-second speeds in m/s. Match elapsed time, distance and initial/final speed."""
    start, brake = list(range(2, 13, 2)), list(range(10, -1, -2))
    approach = start + [12] * 24 + brake
    block = start + [12] * 14 + brake
    glide = [10, 8, 6, 4] + [4] * 38 + [6, 8, 10, 12]
    return {
        "untreated_stop_and_go": [0] + approach + [0] * 22 + approach,
        "smooth_gliding": [0] + start + [12] * 18 + glide + [12] * 18 + brake,
        "congested_double_stop": [0] + block + [0] * 8 + block + [0] * 8 + block,
    }


def _cycle_totals(fuel_g, co2_g, steps_wh):
    gross = sum(x for x in steps_wh if x > 0)
    regen = -sum(x for x in steps_wh if x < 0)
    return dict(ice_fuel_g=fuel_g, ice_co2_g=co2_g, bev_gross_wh=gross,
                bev_regen_wh=regen, bev_net_wh=gross - regen)


def _fastsim_totals(fs, speeds):
    cycle = fs.Cycle.from_dict(dict(time_seconds=list(range(len(speeds))),
                                    speed_meters_per_second=speeds))

    def run(resource):
        sim = fs.SimDrive(fs.Vehicle.from_resource(resource), cycle)
        sim.run()
        vehicle = sim.to_dict()["veh"]
        state = vehicle["state"]
        require(state["cyc_met_overall"] and math.isclose(state["dist_meters"], sum(speeds)),
                f"FASTSim failed to follow the drive cycle for {resource}")
        return vehicle["pt_type"]

    ice = run(_FASTSIM_CARS[0])["Conv"]
    joules = ice["fc"]["state"]["energy_fuel_joules"]
    fuel_g = joules * 1000 / ice["fs"]["specific_energy_joules_per_kilogram"]
    battery = run(_FASTSIM_CARS[1])["BEV"]["res"]
    # Drop the initial state. Net terminal discharge includes accessory loads.
    steps_wh = [w / 3600 for w in battery["history"]["pwr_out_electrical_watts"][1:]]
    require(len(steps_wh) == len(speeds) - 1 and math.isclose(
        sum(steps_wh) * 3600, battery["state"]["energy_out_electrical_joules"]),
        "FASTSim battery history does not reconcile with terminal energy")
    return _cycle_totals(fuel_g, joules * _GASOLINE_CO2_KG_TJ * 1e-9, steps_wh)


def _hbefa_totals(speeds, lookup):
    # Each one-second interval ends on an exact cell of the Stage 0 grid.
    states = [(v, v - u) for u, v in itertools.pairwise(speeds)]
    if lookup is not None:
        ice, bev = (lookup["classes"][c]["grid"] for c in _HBEFA_CARS)
        cells = [f"{v:.1f},{a:.1f}" for v, a in states]
        fuel = [number(ice[k]["fuel"]) for k in cells]
        co2 = [number(ice[k]["CO2"]) for k in cells]
        wh = [number(bev[k]["electricity"]) for k in cells]
    else:
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "cycle.txt", Path(tmp) / "rates.csv"
            src.write_text("".join(f"{i};{v};{a};0\n" for i, (v, a) in enumerate(states)),
                           encoding="ascii")

            def rates(car):
                subprocess.run(["emissionsDrivingCycle", "-t", str(src), "--have-slope",
                                "-e", car, "-o", str(dst)], check=True, capture_output=True)
                rows = [list(map(number, line.split(";")))
                        for line in dst.read_text(encoding="ascii").splitlines()]
                require([(r[1], r[2]) for r in rows] == states, "Mismatched SUMO drive cycle")
                return rows

            # t, v, a, slope, CO, CO2, HC, PMx, NOx, fuel, electricity.
            ice, bev = map(rates, _HBEFA_CARS)
            fuel, co2, wh = [r[9] for r in ice], [r[5] for r in ice], [r[10] for r in bev]
    return _cycle_totals(sum(fuel) / 1000, sum(co2) / 1000, wh)


def verify_drive_cycles(hbefa_map=None):
    """Compare paired differences on level synthetic approaches without fitting either model."""
    import fastsim as fs

    require(fs.__version__.startswith("3."), f"Expected FASTSim 3.x, found {fs.__version__}")
    lookup = ledger(hbefa_map) if hbefa_map else None
    cycles = []
    for name, speeds in _urban_cycles().items():
        cycles.append(dict(cycle=name, distance_m=sum(speeds), seconds=len(speeds) - 1,
                           speed_mps=speeds, fastsim=_fastsim_totals(fs, speeds),
                           sumo=_hbefa_totals(speeds, lookup)))

    base, *variants = cycles
    comparisons, agree = [], True
    for variant in variants:
        row = {"cycle": variant["cycle"]}
        for metric in base["fastsim"]:
            x, y = (variant[m][metric] - base[m][metric] for m in ("fastsim", "sumo"))
            same = (x > 0) == (y > 0) and (x < 0) == (y < 0)
            row[metric] = dict(fastsim_delta=x, sumo_delta=y, spread=abs(x - y),
                               sign_concordant=same)
            agree &= same
        comparisons.append(row)
    return {
        "verdict": "CONCORDANT" if agree else "DIRECTIONAL_DISAGREEMENT",
        "fastsim_version": fs.__version__, "fastsim_resources": _FASTSIM_CARS,
        "sumo_classes": _HBEFA_CARS, "sumo_source": str(hbefa_map or "emissionsDrivingCycle"),
        "gasoline_co2_kg_per_TJ": _GASOLINE_CO2_KG_TJ,
        "source": "IPCC 2006 Table 3.2.1 https://www.ipcc-nggip.iges.or.jp/public/2006gl/"
                  "pdf/2_Volume2/V2_3_Ch3_Mobile_Combustion.pdf#page=16",
        "scope": "Synthetic level approaches at 1 Hz. Variant minus untreated. "
                 "Positive battery discharge includes auxiliaries. Recovery is a positive magnitude.",
        "cycles": cycles, "comparisons": comparisons,
    }


# Scenario inputs. Effect sizes and service outcomes always come from ledgers.
PARAMETERS = {
    "grid_years": [2023, 2030, 2035, 2040, 2050],
    "world_g_co2_kwh": {
        "STEPS_baseline": [458, 312, 219, 164, 111],
        "APS_announced": [458, 270, 140, 73, 29],
        "NZE_rapid_decarb": [458, 195, 50, 3, -4],
    },
    "grid_source": "IEA WEO 2024 Annex A, tables A.5a–c, electricity generation. "
                   "https://iea.blob.core.windows.net/assets/60db7f34-da7f-41d7-8232-c0b718463fd0/WorldEnergyOutlook2024.pdf#page=301",
    "eu_2025_g_co2e_kwh": 178.4743,
    "eu_source": "EEA Fig. 1 EU gross electricity generation, 2025 early estimate. "
                 "https://www.eea.europa.eu/en/analysis/indicators/greenhouse-gas-emission-intensity-of-1/"
                 "greenhouse-gas-emission-intensity-1/",
    "grid_model": "EU starting intensity times the linearly interpolated world scenario index relative to 2025.",
    "ev_years": [2025, 2030, 2050],
    "bev_fraction": {"low_ev": [.029, .11, .33], "central_ev": [.029, .13, .83],
                     "rapid_ev": [.029, .30, .98]},
    "fleet_source": "Eurostat ROAD_EQS_CARPDA, Passenger cars in the EU, Fig. 1. "
                    "https://ec.europa.eu/eurostat/statistics-explained/SEPDF/cache/25886.pdf#page=2",
    "ev_model": "Linear stock-share sensitivities applied to vehicle-km. Low uses the older EU BEV projection "
                "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52021SC0631 . "
                "Central and rapid proxy BEV by overall and corporate zero-emission stock, respectively. "
                "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=SWD:2025:1060:FIN",
    "charging_efficiency_low_central_high": [.85, .90, .95],
    "charging_source": "Midpoint of GREET and IEA loss sensitivities. "
                       "https://www.energy.gov/sites/prod/files/2014/03/f13/van002_wang_2013_o.pdf#page=11 "
                       "https://www.iea.org/reports/global-ev-outlook-2020",
    "inventory_scope": "EDGAR v2024 1A3b TRO road fossil CO2, 1970–2023, is a scope reference only. "
                       "It supplies neither arterial vehicle-km nor activation. "
                       "https://edgar.jrc.ec.europa.eu/gallery?release=v2024ghg&sector=TRO&substance=CO2",
    "uncertainty": "Grid, fleet and charging ranges are sensitivity intervals. "
                   "Bootstrap intervals quantify corridor and paired-seed sampling separately.",
}

YEARS = range(2025, 2051)
BOROUGHS = ("Bronx", "Brooklyn", "Manhattan", "Queens", "Staten Island")
REGIMES = ("stable", "vulnerable")
BASE = "no_eco"


def exposure_vertices(data):
    """One vote per observed unit. Paris uses arcs, never hours or records."""
    vertices = {}
    for city in ("zurich", "berlin", "nyc"):
        groups = defaultdict(list)
        for u in data.get(city, {}).get("units", []):
            if u["q90_over_q995"] is None:
                continue
            value = number(u["q90_over_q995"])
            require(value >= 0, "Negative count ratio")
            name = city
            if city == "nyc":
                require(u["borough"] in BOROUGHS, "Unknown NYC borough")
                name += "/" + u["borough"]
            groups[name].append(value)
        for name, values in sorted(groups.items()):
            vertices[name] = dict(n=len(values), omega_obs=fmean(v >= .85 for v in values),
                                  basis="unit q90_over_q995 >= 0.85")
    paris = data.get("paris", {})
    n = paris.get("arc_median_occupancy_pct", {}).get("n", 0)
    if n:
        vertices["paris"] = dict(n=n, omega_obs=fraction(paris["arc_share"]["ge_25_pct"]),
                                 basis="arc median occupancy >= 25%")
    require(vertices, "No observed exposure units")
    expected = {"zurich", "berlin", "paris", *("nyc/" + b for b in BOROUGHS)}
    return vertices, sorted(expected - vertices.keys())


def indexed(rows, *keys):
    result = {}
    for r in rows:
        key = tuple(str(r[k]) for k in keys)
        require(key not in result, f"Duplicate {keys} {key}")
        result[key] = r
    return result


def energy_balance(row, prefix=""):
    gross, regen, net = (number(row[prefix + k + "_elec_kwh"]) for k in ("gross", "regen", "net"))
    require(gross >= 0 and regen >= 0 and math.isclose(net, gross - regen, abs_tol=1e-6),
            "Signed electricity mismatch")


def matched_delta(treatment, baseline, stored, label):
    require(abs(number(treatment) - number(baseline) - number(stored)) <= 1e-4,
            f"Paired delta mismatch {label}")


def untreated_distance(window, path):
    end, km = number(window["start_s"]), 0.
    for interval in window["mfd_30s_series"]:
        t, p = number(interval["t_s"]), number(interval["P_veh_km_h"])
        require(end == number(interval["begin_s"]) and t > end and p >= 0, f"Bad MFD interval in {path}")
        km += p * (t - end) / 3600
        end = t
    require(end == number(window["end_s"]), f"Missing production intervals in {path}")
    return km


def native_exposure(root, cells, decisions, reference):
    """Check both members in each spatial domain. Only untreated runs supply km."""
    regimes = {}
    for r in decisions:
        cid = str(r["corridor_id"])
        regime = "stable" if number(r["scalar_upper95"]) < .85 else "vulnerable"
        require(regimes.setdefault(cid, regime) == regime, f"Inconsistent baseline load at {cid}")
    design, live = {}, {}
    fields = ("co2_kg", "net_elec_kwh")
    for key, cell in cells.items():
        arm, cid, seed, profile = key
        name = "ice_only" if profile == "default" else profile
        path = root / "runs" / cid / f"{name}_c1.0_l0.5_n0.0" / f"{arm}_seed{seed}.json"
        run = ledger(path)
        window = run["complete_clearance"]
        require(all(str(run[k]) == str(cell[k]) for k in ("strategy", "seed", "fleet_profile", "catchment_sha256"))
                and flag(window["reconciliation"]["within_0_2_percent_v2"])
                and flag(window["service_ledger"]["cohort_conservation_ok"])
                and window["mfd_anomalies_count"] == 0, f"Unmatched native run in {path}")
        live[key] = {}
        for zone, prefix in (("catchment_total", ""), ("system_total", "system_")):
            totals = window["emissions_live"][zone]
            for field in fields:
                value = number(totals[field])
                require(abs(value - number(cell[prefix + field])) <= 1e-4,
                        f"Native {zone} {field} mismatch in {path}")
                live[key][prefix + field] = value
        if reference and arm == BASE and profile in (reference, "bev_only"):
            require(not decisions or cid in regimes, f"No baseline pressure regime for {cid}")
            unit = design.setdefault((cid, seed), dict(regime=regimes.get(cid, cell.get("regime", "pooled"))))
            distance = "ice_vkt_km" if profile == reference else "bev_vkt_km"
            unit[distance] = untreated_distance(window, path)
    for key, values in live.items():
        arm, cid, seed, profile = key
        base = BASE, cid, seed, profile
        for field in fields:
            matched_delta(values[field], live[base][field], cells[key]["delta_" + field], key)
            # v8_7 stores paired catchment deltas but separate totals for the system.
            system = "system_" + field
            stored = number(cells[key][system]) - number(cells[base][system])
            matched_delta(values[system], live[base][system], cells[key].get("delta_" + system, stored), key)
    return design


def check_stage3b(fleet):
    require(fleet.get("status", fleet.get("verdict")) == "PASS" and not fleet.get("ambiguous_pairs"),
            "Unresolved Stage 3B panel")
    require(not any(fleet.get("safety_events_by_arm", {}).get(BASE, {}).values()), "Unsafe no_eco baseline")


def paired_effects(summary, path, exposure_path, decisions, *, verification=None):
    """Recover the passenger ICE contrast above the non-passenger bev_only residual."""
    check_stage3b(summary)
    rows = ledger(path)
    cells = indexed(rows, "strategy", "corridor_id", "seed", "fleet_profile")
    conditions = indexed([r for r in summary["conditions"]
                          if (r["compliance"], r["cmd_latency_s"], r["speed_noise_std"]) == (1, .5, 0)],
                         "strategy", "fleet_profile")
    shares = {k: fraction(v) for k, v in summary["nominal_passenger_bev_shares"].items()}
    arms = {k[0] for k in cells}
    require(BASE in arms and conditions.keys() == set(itertools.product(arms, shares)),
            "Stage 3B condition mismatch")
    reference = next((k for k, v in shares.items() if v == 0), "berlin_2022_official")
    require(shares.get("bev_only") == 1 and
            (shares.get(reference) == 0 or shares.get(reference) == .0165),
            "Need bev_only and either ICE or the official Berlin 1.65% BEV profile")
    units = {(c, s) for _, c, s, _ in cells}
    require(cells.keys() == {(a, c, s, p) for a, p in conditions for c, s in units},
            "Incomplete Stage 3B paired panel")
    masks, unsafe_profiles = {}, defaultdict(list)
    for (arm, profile), condition in conditions.items():
        panel = [cells[arm, c, s, profile] for c, s in units]
        require(len(panel) == condition["n_pairs"], "Stage 3B pair count mismatch")
        for field in ("co2_kg", "net_elec_kwh"):
            mean = fmean(number(r["delta_" + field]) for r in panel)
            require(math.isclose(mean, number(condition["mean_delta_" + field]), abs_tol=1e-8),
                    f"Stage 3B mean mismatch {arm} {profile} {field}")
        for c, s in units:
            row, base = (cells[a, c, s, profile] for a in (arm, BASE))
            require(number(row["bev_share"]) == shares[profile], "Wrong fleet share")
            if arm == BASE:
                require(flag(base["safety_ok"]) is True, f"Unsafe no_eco baseline {c}/{s}/{profile}")
            elif not flag(row["safety_ok"]):
                unsafe_profiles[arm, c, s].append(profile)
            require(row["cohort_due_count"] == base["cohort_due_count"] and
                    masks.setdefault(c, row["catchment_sha256"]) == row["catchment_sha256"],
                    "Unmatched demand or catchment")
            energy_balance(row)
            for field in ("co2_kg", "net_elec_kwh"):
                matched_delta(row[field], base[field], row["delta_" + field], (arm, c, s, profile))
    system = "system_co2_kg" in rows[0]
    if system:
        for row in rows:
            energy_balance(row, "system_")
    native = not exposure_path or any((path.parent / "runs").glob("*/*_c1.0_l0.5_n0.0"))
    if exposure_path:
        design = indexed(ledger(exposure_path), "corridor_id", "seed")
        require(design.keys() == units, "Stage 3B exposure pair count or identity mismatch")
        if native:
            # External catchment km replace the denominator only. Available native emissions still apply.
            native_exposure(path.parent, cells, [], None)
    else:
        design = native_exposure(path.parent, cells, decisions, reference)
    effects = []
    for (cid, seed), unit in sorted(design.items()):
        def distance(field):
            require(unit.get(field) not in (None, "") and number(unit[field]) > 0,
                    f"Missing or invalid untreated distance {field} for {cid}/{seed}")
            return number(unit[field])

        ref_km = distance("official_vkt_km" if shares[reference] and "official_vkt_km" in unit else "ice_vkt_km")
        bev_km = distance("bev_vkt_km")
        for arm in sorted(arms - {BASE}):
            def components(use_system):
                def change(profile, field):
                    a, b = (cells[x, cid, seed, profile] for x in (arm, BASE))
                    if use_system:
                        return number(a["system_" + field]) - number(b["system_" + field])
                    return number(a["delta_" + field])

                ref = 1000 * change(reference, "co2_kg") / ref_km
                nonpc = 1000 * change("bev_only", "co2_kg") / bev_km
                pc = (ref - nonpc) / (1 - shares[reference])
                return pc, change("bev_only", "net_elec_kwh") / bev_km, nonpc

            pc, bev, nonpc = components(not exposure_path)
            unsafe = unsafe_profiles[arm, cid, seed]
            effects.append(dict(strategy=arm, corridor_id=cid, seed=seed, regime=unit["regime"],
                                safety_ok=not unsafe, unsafe_profiles=unsafe,
                                catchment_sha256=masks[cid], ice_g_km=pc + nonpc, ice_pc_g_km=pc,
                                ice_nonpc_g_km=nonpc, bev_kwh_km=bev))
            if exposure_path and system:
                # Change only the numerator. Pair both triples before sampling site and seed indices.
                effects[-1]["system_components"] = components(True)
    if verification is not None and native:
        verification["stage3b"] = "VERIFIED_NATIVE"
    return effects


CERTIFIED_ARMS = ("grg_v8", "grg_h_v8")


def native_root(summary_path, ids):
    root = summary_path.parent
    return root if any(next((root / "runs" / cid).glob("*_seed*.json*"), None) for cid in ids) else None


def certified_masks(summary, decisions, predictions):
    """The prediction file fixes each indicator before Stage 2C treatment."""
    table = indexed(decisions, "strategy", "corridor_id")
    eligible = set(itertools.chain.from_iterable(summary.get("overlap_clusters", [])))
    if "locked_predictions_sha256" in summary and predictions:
        require(predictions["predictions_sha256"] == summary["locked_predictions_sha256"],
                "Stage 2C predictions differ from the evaluated predictions")
    masks = {}
    for arm in CERTIFIED_ARMS:
        policy = "certified_" + arm
        info = summary.get("policies", {}).get(policy)
        require(info, f"Missing Stage 2C policy {policy}")
        mask = {c: flag(r["certified"]) for (a, c), r in table.items() if a == arm}
        if predictions:
            expected = {c: flag(p["certified"]) for c, p in predictions["arms"][arm]["predictions"].items()}
        else:
            require("certified_ids" in info and eligible,
                    "Need --stage2c-predictions or explicit eligible and certified site identities")
            active = set(info["certified_ids"])
            require(active <= eligible, f"Unknown certified site for {policy}")
            expected = {c: c in active for c in eligible}
        require(mask and mask == expected and (not eligible or mask.keys() == eligible)
                and len(mask) == info["n_eligible"] and sum(mask.values()) == info["n_deployed"],
                f"Stage 2C certified site identities disagree for {policy}")
        for zone in ("catchment", "system"):
            key = zone + "_complete"
            if key in table[arm, next(iter(mask))]:
                deployed = math.fsum(number(table[arm, c][key]) for c in mask if mask[c])
                require(abs(deployed / len(mask) - number(info[zone + "_co2_delta_kg"])) <= 1e-4,
                        f"Stage 2C {zone} policy contrast mismatch for {policy}")
        masks[arm] = mask
    require(masks["grg_v8"].keys() == masks["grg_h_v8"].keys(), "Stage 2C eligibility differs by arm")
    require({cid for _, cid in table} == masks["grg_v8"].keys(), "Stage 2C catchment IDs differ")
    return masks


def effect_panel(args, fleet, prospective, one, focal):
    decisions, masks, predictions = [], {}, {}
    verification = {"stage3b": "VERIFIED_SUMMARY_ONLY"}
    root = None
    if args.stage2c_summary:
        table = args.stage2c_table or args.stage2c_summary.with_name("STAGE2C_TABLE.csv")
        decisions = ledger(table)
        predictions = ledger(args.stage2c_predictions) if args.stage2c_predictions else {}
        masks = certified_masks(prospective, decisions, predictions)
        root = args.stage2c_root or native_root(args.stage2c_summary, masks["grg_v8"])
    elif args.stage2c_table:
        decisions = ledger(args.stage2c_table)
    verification["stage2c"] = verify_native_co2(root, prospective, decisions, seeds=predictions.get("seeds"))
    root = args.stage3b_summary.parent
    path = args.stage3b_electrification or root / "STAGE3B_ELECTRIFICATION_TABLE.csv"
    exposure = args.stage3b_exposure or root / "STAGE3B_EXPOSURE.csv"
    if not args.stage3b_exposure and not exposure.exists():
        exposure = None
    declared = fleet.get("regime_effects")
    if declared is None or args.stage3b_electrification or path.exists():
        rows = paired_effects(fleet, path, exposure, decisions, verification=verification)
        domain = ("Complete catchment per untreated catchment km, supplied regimes" if exposure else
                  "Complete system per untreated system km")
    else:
        rows = declared
        domain = "Reconciled Stage 3B per-km contrasts"
    require(rows, "No Stage 3B effects")
    keys = indexed(rows, "strategy", "corridor_id", "seed")
    arms = {a for a, _, _ in keys}
    required = {focal, "pure_red_v8", *CERTIFIED_ARMS}
    require(required <= arms, f"Missing Stage 3B controller families {sorted(required - arms)}")
    require(arms <= set(one["arms"]) - {BASE}, "Foreign Stage 3B strategy")
    units = {(c, s) for _, c, s in keys}
    require(len(keys) == len(arms) * len(units), "Stage 3B controller site or seed identities differ")
    if declared is not None:
        supplied = indexed(declared, "strategy", "corridor_id", "seed")
        require(supplied.keys() == keys.keys(), "Declared Stage 3B controller or site identities differ")
        if rows is declared:
            upstream = set(one["corridors"]) | set(masks.get("grg_v8", {}))
            ids = set(fleet.get("corridors", upstream))
            require({c for c, _ in units} == ids and ids <= upstream, "Declared Stage 3B catchment IDs differ")
        else:
            for key, r in supplied.items():
                require(r["regime"] == keys[key]["regime"] and all(
                    math.isclose(number(r[k]), keys[key][k], abs_tol=1e-8)
                    for k in ("ice_pc_g_km", "ice_nonpc_g_km", "bev_kwh_km")),
                    f"Declared Stage 3B contrast mismatch {key}")
    groups = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    regimes = {}
    frozen = dict(one.get("catchment_sha256_by_corridor", {}))
    for site in predictions.get("catchments_meta", {}).get("catchments", []):
        frozen[site["corridor_id"]] = site["catchment_sha256"]
    pooled = not decisions and declared is None and not exposure and all(r["regime"] == "pooled" for r in rows)
    for (arm, cid, seed), r in sorted(keys.items()):
        kind = r["regime"]
        require((kind == "pooled" if pooled else kind in REGIMES) and regimes.setdefault(cid, kind) == kind,
                f"Inconsistent exposure regime {arm}/{cid}")
        if cid in frozen:
            require(r.get("catchment_sha256") == frozen[cid], f"Upstream catchment mismatch {cid}")
        if arm in masks and cid in masks[arm] and "certified" in r:
            require(flag(r["certified"]) == masks[arm][cid], f"Certification mismatch {arm}/{cid}")
        pc, nonpc, bev = (number(r[k]) for k in ("ice_pc_g_km", "ice_nonpc_g_km", "bev_kwh_km"))
        require(math.isclose(pc + nonpc, number(r.get("ice_g_km", pc + nonpc)), abs_tol=1e-8),
                f"ICE components disagree at {arm}/{cid}")
        groups[arm][kind][cid].append((pc, bev, nonpc, *r.get("system_components", ())))
    for arm, mask in masks.items():
        require(mask.keys() <= regimes.keys(), f"Stage 3B missing Stage 2C sites for {arm}")
        for cid, active in sorted(mask.items()):
            kind = regimes[cid]
            values = groups[arm][kind][cid]
            groups["certified_" + arm][kind][cid] = values if active else [(0.,) * len(values[0])] * len(values)
    if pooled:
        domain += ". Pooled response without baseline pressure labels. Regime break-even is unidentified."
    else:
        require(all(set(panel) == set(REGIMES) for panel in groups.values()), "Both exposure regimes required")
    # Each effect combines multiple fleet runs at one site and seed.
    unsafe_runs = {}
    if all("unsafe_profiles" in r for r in rows):
        unsafe_runs = dict.fromkeys([BASE, *sorted(arms)], 0)
        for r in rows:
            unsafe_runs[r["strategy"]] += len(r["unsafe_profiles"])
    primary = "system" if not exposure and rows is not declared else "catchment"
    return groups, primary, domain, unsafe_runs, verification


def resample(sites, n, rng):
    """Equal-corridor estimator. Draw corridors, then paired seed vectors within each occurrence."""
    values = [np.asarray(v) for v in sites.values()]
    estimates = np.zeros((n, values[0].shape[1]))
    choices = rng.integers(len(values), size=(n, len(values)))
    for i, x in enumerate(values):
        draw = np.nonzero(choices == i)[0]
        seeds = rng.integers(len(x), size=(len(draw), len(x)))
        np.add.at(estimates, draw, x[seeds].mean(axis=1))
    return np.mean([x.mean(axis=0) for x in values], axis=0), estimates / len(values)


def breakeven(arm, samples, vertices, *, points=None):
    b, loss = -samples[0][:, 0] - samples[0][:, 2], samples[1][:, 0] + samples[1][:, 2]
    valid = (b > 0) & (loss > 0)
    roots = b[valid] / (b[valid] + loss[valid])
    plug_in = None
    if points is not None:
        b_pt = -(points[0][0] + points[0][2])
        l_pt = points[1][0] + points[1][2]
        if b_pt > 0 and l_pt > 0:
            plug_in = float(b_pt / (b_pt + l_pt))
    lo, med, hi = np.quantile(roots, [.025, .5, .975]).tolist() if len(roots) else (None,) * 3
    for name, obs in vertices.items():
        count = int(np.count_nonzero(obs["omega_obs"] > roots))
        yield dict(strategy=arm, exposure=name, **obs, n_draws=len(b), n_identified=len(roots),
                   identified_fraction=len(roots) / len(b), plug_in_omega_star=plug_in,
                   n_nonpositive_b=int(np.count_nonzero(b <= 0)), n_nonpositive_loss=int(np.count_nonzero(loss <= 0)),
                   omega_star_median=med, omega_star_ci025=lo, omega_star_ci975=hi,
                   n_exceed=count, probability_exceed=count / len(roots) if len(roots) else None,
                   probability_lower=count / len(b), probability_upper=(count + len(b) - len(roots)) / len(b))


def scenario_table():
    p = PARAMETERS
    for year in YEARS:
        grids = {name: float(p["eu_2025_g_co2e_kwh"] * np.interp(year, p["grid_years"], series)
                             / np.interp(2025, p["grid_years"], series))
                 for name, series in p["world_g_co2_kwh"].items()}
        fleets = {name: float(np.interp(year, p["ev_years"], series))
                  for name, series in p["bev_fraction"].items()}
        yield dict(year=year, grids=grids, fleets=fleets, intensity_range=[min(grids.values()), max(grids.values())],
                   fraction_range=[min(fleets.values()), max(fleets.values())])


def activity_table(fleet, vertices):
    data = fleet.get("activity")
    if "activity" not in fleet:
        # Equal cities, pooling observed NYC units without giving NYC five votes.
        cities = defaultdict(list)
        for name, vertex in vertices.items():
            cities[name.split("/")[0]].append((name, vertex["n"]))
        data = [dict(exposure=name, vkt_km=1e9 * n / sum(v for _, v in group) / len(cities), activation=1.)
                for group in cities.values() for name, n in group]
    require(data, "Empty activity table")
    table = {}
    for year in YEARS:
        cells = [r for r in data if int(r.get("year", year)) == year]
        require(cells, f"No activity in {year}")
        table[year] = []
        eta_lo, eta_default, eta_hi = PARAMETERS["charging_efficiency_low_central_high"]
        for r in cells:
            v, a = number(r["vkt_km"]), r["activation"]
            eta = number(r.get("eta", eta_default))
            require(v >= 0 and eta_lo <= eta <= eta_hi, "Invalid activity or efficiency outside sensitivity range")
            w = vertices[r["exposure"]]["omega_obs"]
            active = [v * fraction(a[k] if isinstance(a, dict) else a) for k in REGIMES]
            table[year].append((active, (1 - w, w), r.get("bev_fraction"), eta))
    require(all(int(r.get("year", 2025)) in YEARS for r in data), "Activity year outside scenario")
    return table, data


def pathways(arm, effects, samples, vertices, activity, scenarios, *, cumulative=None):
    """Column zero is the point estimate. Each other column follows one joint draw across years."""
    eff_lo, default_eta, eff_hi = PARAMETERS["charging_efficiency_low_central_high"]
    omega = [v["omega_obs"] for v in vertices.values()]
    lo_w, hi_w = min(omega), max(omega)
    vectors = np.concatenate((effects[:, None, :], np.asarray(samples)), axis=1)
    pc, electric, nonpc = vectors.transpose(2, 0, 1)
    if cumulative is None:
        cumulative = {}

    def ci(x):
        return np.quantile(x[1:], [.025, .975])

    for spec in scenarios:
        year = spec["year"]
        active, shares, fleets, efficiencies = zip(*activity[year])
        active, shares = np.asarray(active), np.asarray(shares)
        km = active * shares
        for ev, default_f in spec["fleets"].items():
            f = np.array([fraction(row[ev]) if row is not None else default_f for row in fleets])
            ev_km = f @ km.sum(axis=1)
            mean_f = ev_km / km.sum() if km.sum() else default_f
            eta = ev_km / ((f / efficiencies) @ km.sum(axis=1)) if ev_km else default_eta
            # Keep regional signs until after optimising regional charging losses.
            tail = active[:, :, None] * 1e-12 * ((1 - f[:, None, None]) * pc + nonpc)
            battery = active[:, :, None] * 1e-9 * f[:, None, None] * electric
            grid_energy = battery / np.asarray(efficiencies)[:, None, None]
            emissions = (tail * shares[:, :, None]).sum(axis=(0, 1))
            power = (grid_energy * shares[:, :, None]).sum(axis=(0, 1))
            energy = (battery * shares[:, :, None]).sum(axis=1)
            low_power = np.minimum(energy / eff_lo, energy / eff_hi).sum(axis=0)
            high_power = np.maximum(energy / eff_lo, energy / eff_hi).sum(axis=0)
            grid_lo, grid_hi = spec.get("intensity_range", (min(spec["grids"].values()), max(spec["grids"].values())))
            corners = [emissions + g * 1e-3 * p for g in (grid_lo, grid_hi) for p in (low_power, high_power)]
            low, high = np.min(corners, axis=0), np.max(corners, axis=0)
            joint_low = min(low[0], np.quantile(low[1:], .025))
            joint_high = max(high[0], np.quantile(high[1:], .975))
            power_ci = ci(power)
            for grid, intensity in spec["grids"].items():
                rate = 1e-3 * intensity
                operational = emissions + rate * power
                total = cumulative[grid, ev] = cumulative.get((grid, ev), 0.) + operational
                # Optimise each region at the two extreme observed vulnerable shares, per draw.
                by_region = tail + rate * grid_energy
                a, b = ((1-w)*by_region[:, 0] + w*by_region[:, 1] for w in (lo_w, hi_w))
                lower = np.minimum(a, b).sum(axis=0)
                upper = np.maximum(a, b).sum(axis=0)
                charging = [operational[0], emissions[0] + rate * low_power[0], emissions[0] + rate * high_power[0]]
                row = dict(strategy=arm, year=year, grid=grid, ev=ev, activated_vkt_km=km.sum(),
                           bev_fraction=mean_f, eta=eta, intensity_g_co2e_kwh=intensity,
                           tailpipe_mt=emissions[0], grid_twh=power[0], operational_mt=operational[0],
                           cumulative_mt=total[0], exposure_min_mt=lower[0], exposure_max_mt=upper[0],
                           charging_min_mt=min(charging), charging_max_mt=max(charging),
                           operational_low_mt=min(joint_low, operational[0]),
                           operational_high_mt=max(joint_high, operational[0]),
                           grid_ci025_twh=power_ci[0], grid_ci975_twh=power_ci[1])
                for name, x in (("bootstrap", operational), ("cumulative", total),
                                ("exposure_min", lower), ("exposure_max", upper)):
                    row[name + "_ci025_mt"], row[name + "_ci975_mt"] = ci(x)
                yield row


SUSTAINABILITY = "STAGE4_SUSTAINABILITY_LEDGER.json"
PATHWAYS = "STAGE4_2025_2050_PATHWAYS.csv"
OMEGA = "STAGE4_BREAKEVEN_OMEGA.csv"


def compute(args):
    """Pass the Stage 3B summary with its sibling STAGE3B_ELECTRIFICATION_TABLE.csv
    (bev_only and either default ICE or berlin_2022_official) and STAGE3B_EXPOSURE.csv (corridor_id,
    seed, regime=stable/vulnerable, ice_vkt_km, bev_vkt_km for untreated complete
    catchments). With archived system totals, calculate a second numerator using
    the same untreated catchment distances and joint site/seed draws.
    Without that exposure CSV, use the native Stage 3B runs tree
    for system effects per untreated system km. Without Stage 2C pressure
    labels, estimate the pooled response and leave break-even unidentified.
    A reconciled summary may instead include regime_effects rows
    (strategy, corridor_id, seed, regime, ice_pc_g_km, ice_nonpc_g_km, bev_kwh_km). Optional activity
    rows in that summary specify exposure, vkt_km, activation (scalar or by regime)
    and optionally year, eta and bev_fraction by adoption pathway.
    Provide --stage1c-summary for an explicitly selected focal controller.
    For policies provide --stage2c-table and the original --stage2c-predictions.
    Run roots contain runs/ and default to the corresponding summary directory.
    """
    require(args.n_draws > 0, "Positive n-draws required")
    inputs = {k: ledger(path) for k, path in vars(args).items() if k.endswith(("_summary", "0b_exposure")) and path}
    one, fleet = inputs["stage1b_summary"], inputs["stage3b_summary"]
    check_stage3b(fleet)
    require(one.get("gate_verdict", one.get("verdict")) in {"FORK1_PASS", "FORK2_ELIGIBLE", "PASS"}
            and not one.get("missing_runs") and not one.get("accounting_failures")
            and all(one.get("accounting_integrity_by_arm", {}).values()), "Unreconciled Stage 1B")
    vertices, missing = exposure_vertices(inputs["stage0b_exposure"])
    root = args.stage1b_root or native_root(args.stage1b_summary, one["corridors"])
    runs = ledger(args.stage1b_runs) if args.stage1b_runs else None
    if runs is not None:
        tournament(one, runs)
    s1b_receipt = verify_native_co2(root, one, runs=runs)
    focal = inputs.get("stage1c_summary", {}).get("focal_arm", one.get("focal_arm", fleet.get("focal_arm")))
    if not focal:
        # Stage 1C selects the original with the largest mean catchment increase.
        if not __package__:
            sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from scripts.stage11_v8_route_d.v8_1_controllers_and_qualification import ORIGINALS
        scores = {a: contrasts[BASE]["catchment_complete"]["equal_corridor_mean"]
                  for a, contrasts in one["pairwise"].items() if a in ORIGINALS}
        require(scores.keys() == ORIGINALS.keys(), "Need Stage 1C focal controller or four Stage 1B originals")
        focal = min(scores, key=lambda a: (-number(scores[a]), a))
    require(focal not in {BASE, "pure_red_v8", *CERTIFIED_ARMS}, "Expected a distinct focal original")
    groups, primary, domain, unsafe_runs, verification = effect_panel(
        args, fleet, inputs.get("stage2c_summary", {}), one, focal)
    events = fleet.get("safety_events_by_arm", {})
    safety_ok = flag(fleet["safety_ok"]) if "safety_ok" in fleet else None
    if any(unsafe_runs.values()) or any(r["n_unsafe_runs"] for r in events.values()):
        safety_ok = False
    activity, basis = activity_table(fleet, vertices)
    scenarios = list(scenario_table())
    out = dict(verdict="PASS", seed=args.seed, n_draws=args.n_draws, parameters=PARAMETERS, domain=domain, focal_arm=focal,
               native_verification=dict(stage1b=s1b_receipt, **verification),
               safety_ok=safety_ok, safety_events_by_arm=events, electrification_unsafe_runs_by_arm=unsafe_runs,
               upstream={k: obj.get("gate_verdict", obj.get("verdict", obj.get("status", "observations")))
                         for k, obj in inputs.items()}, scenarios=scenarios, activity=basis,
               basis="for supplied activity" if "activity" in fleet else "per billion activated vehicle-km, equal cities",
               exposure_vertices=vertices, missing_exposures=missing, effects={},
               inference="Fixed empirical pressure proxies. Convex hull of observed distributions per region. "
                         "Fleet shares and harmonic charging efficiency summarize activated km and BEV km. "
                         "Only passenger ICE scales with passenger electrification. The bev_only residual is fixed. "
                         "Equal-corridor mean, resample corridors then paired seeds, keeping draws across years. "
                         "95% percentile intervals condition on each pathway. Operational low/high span grid "
                         "and regional efficiency endpoints at the point estimate and bootstrap percentiles. "
                         "ICE break-even and strict exceedance conditional on positive b and loss. "
                         "Probability bounds retain every unidentified draw.",
               limitations="Flow ratios and Paris occupancy proxy pressure, not physical capacity. "
                           "EU-indexed scenarios hold regime responses constant. "
                           "Certified masks apply only at matched sites. No metropolitan extrapolation.")
    annual, roots, draws = [], [], {}
    for arm, panel in sorted(groups.items()):
        # Identical sorted site and seed order across arms gives paired resampling.
        rng = np.random.default_rng(args.seed)
        labels = ("pooled",) if "pooled" in panel else REGIMES
        draws[arm] = {r: resample(panel[r], args.n_draws, rng) for r in labels}
    out["boundary"] = primary
    boundaries = [(primary, out)]
    if next(iter(draws[focal].values()))[0].size == 6:
        sites = {cid: len(v) for panel in groups[focal].values() for cid, v in panel.items()}
        out["system_boundary_sensitivity"] = dict(
            boundary="system", domain="System emissions and electricity per untreated catchment km",
            seed=args.seed, n_draws=args.n_draws, site_seed_counts=sites,
            endpoint_runs=2 * len(unsafe_runs) * sum(sites.values()),
            effects={})
        boundaries.append(("system", out["system_boundary_sensitivity"]))
    for i, (name, result) in enumerate(boundaries):
        cols = slice(3*i, 3*i+3)
        totals = {}
        for arm, panel in draws.items():
            points, samples = zip(*((p[cols], x[:, cols]) for p, x in panel.values()))
            result["effects"][arm] = {
                r: dict(ice_g_km=p[0] + p[2], ice_pc_g_km=p[0], ice_nonpc_g_km=p[2], bev_kwh_km=p[1],
                        corridors=len(groups[arm][r]), pairs=sum(map(len, groups[arm][r].values())))
                for r, p in zip(panel, points)}
            if "pooled" in panel:
                points, samples = points * 2, samples * 2
            if i == 0:
                roots.extend(breakeven(arm, samples, vertices, points=points))
            totals[arm] = {}
            annual.extend(dict(boundary=name, **row) for row in pathways(
                arm, np.asarray(points), samples, vertices, activity, scenarios, cumulative=totals[arm]))
        result["paired_contrasts"] = paired_contrasts(groups, totals, focal)
        result["pathway_rows"] = sum(r["boundary"] == name for r in annual)
    # Derived policies have no separate safety observations.
    for row in itertools.chain(annual, roots):
        arm = row["strategy"]
        row["safety_ok"] = unsafe_runs[arm] == 0 if arm in unsafe_runs else None
    out["breakeven"] = roots
    args.out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out_dir) as tmp:
        root = Path(tmp)
        write_table(root / OMEGA, roots)
        write_table(root / PATHWAYS, annual)
        write_json(root / SUSTAINABILITY, out)
        for name in (OMEGA, PATHWAYS, SUSTAINABILITY):
            (root / name).replace(args.out_dir / name)
    return out


def paired_contrasts(groups, totals, focal):
    """Subtract controllers within each joint 2025–2050 draw before taking percentiles."""
    contrasts = []
    for arm in sorted(groups):
        if arm == focal or groups[arm].keys() != groups[focal].keys():
            continue
        # A certified policy can cover a subset of sites. Only identical designs share draw indices.
        if any(groups[arm][r].keys() != groups[focal][r].keys() for r in groups[focal]):
            continue
        for (grid, ev), total in totals[arm].items():
            delta = total - totals[focal][grid, ev]
            lo, hi = np.quantile(delta[1:], [.025, .975])
            contrasts.append(dict(treatment=arm, comparator=focal, grid=grid, ev=ev,
                                  delta_cumulative_2050_mt=float(delta[0]), ci025_mt=float(lo), ci975_mt=float(hi),
                                  prob_favorable=float(np.mean(delta[1:] < 0)),
                                  favorable_point_and_ci=bool(delta[0] < 0 and hi < 0)))
    return contrasts


# Figure production. Each artist and its worksheet consume the same observations.
FIGURES = ("cross_scale_reversal", "discharge_mechanism", "physical_boundary",
           "local_control_limits", "metropolitan_sustainability", "network_certification_framework")
BLUE, RED, GREEN, GOLD, PURPLE, SKY, INK = (
    "#0072B2", "#D55E00", "#009E73", "#E69F00", "#CC79A7", "#56B4E9", "#192A35")
COLORS = (BLUE, RED, GREEN, GOLD, PURPLE, SKY, INK)
STYLE = {"font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans", "Arial"],
         "font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 8, "legend.fontsize": 7,
         "axes.spines.right": False, "axes.spines.top": False, "axes.linewidth": .6,
         "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": "#637681",
         "xtick.labelsize": 7, "ytick.labelsize": 7, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
         "legend.frameon": False, "pdf.fonttype": 42, "axes.axisbelow": True, "axes.formatter.useoffset": False,
         "axes.xmargin": .085, "axes.ymargin": .1, "lines.linewidth": 1.1}


def arm_name(arm):
    special = {"no_eco": "Untreated", "pure_red_v7": "Legacy red", "pure_red_v8": "Plain red",
               "glidepath_ead_v8": "GlidePath", "queue_ead_v8": "Queue-EAD",
               "pure_red_storage_v8": "Red + storage", "grg_withholding_v8": "Random withholding",
               "grg_h_v8": "GRG-H", "grg_v8": "GRG"}
    if arm.startswith("certified_"):
        return "Certified " + arm_name(arm.removeprefix("certified_"))
    if arm in special:
        return special[arm]
    return (arm.replace("_di_v7", " DI (legacy)").replace("_di_v8", " DI")
            .replace("_v8", "").replace("_std", "").replace("_", " ").upper())


def values(rows, key):
    return np.array([number(r[key]) for r in rows])


def groupby(rows, key):
    result = defaultdict(list)
    for r in rows:
        result[r[key]].append(r)
    return result


def legend(ax, cols=2):
    from matplotlib.transforms import ScaledTranslation
    # Reserve physical space for ticks and axis labels even on shallow maps.
    offset = ScaledTranslation(0, -.43, ax.figure.dpi_scale_trans)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 0), bbox_transform=ax.transAxes + offset, ncol=cols,
              borderaxespad=0, columnspacing=.9, handlelength=1.6, handletextpad=.4)


def reference(ax, vertical=False):
    (ax.axvline if vertical else ax.axhline)(0, lw=.65, ls="--", color="#778899", zorder=0)


def tail_axis(ax, x, scale):
    """Use whole kg ticks on the continuous transformed axis."""
    ax.set_xscale("asinh", linear_width=scale)
    ticks = [v for v in (-5000, -1000, -50, 0, 50, 1000, 5000) if min(x) <= v <= max(x)]
    ax.set_xticks(ticks, [f"{v:,}".replace("-", "−") for v in ticks])
    ax.minorticks_off()


class Figure:
    def __init__(self, i, title, heights=(1, 1, 1)):
        from matplotlib.figure import Figure as MplFigure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from openpyxl import Workbook

        self.i = i
        self.panel_count = 0
        self.book = Workbook()
        self.book.remove(self.book.active)
        self.fig = MplFigure(figsize=(7.2, 9.0), layout="constrained", dpi=100)
        FigureCanvasAgg(self.fig)
        self.fig.get_layout_engine().set(w_pad=.095, h_pad=.08, wspace=.08, hspace=.055)
        self.fig.suptitle(title, fontsize=11, fontweight="bold", x=.02, ha="left")
        self.grid = self.fig.add_gridspec(len(heights), 2, height_ratios=heights)

    def panel(self, position, title, rows, xlabel="", ylabel="", *, wide=False):
        require(rows, f"Missing Fig. {self.i} data for {title}")
        letter = chr(97 + self.panel_count)
        self.panel_count += 1
        ax = self.fig.add_subplot(self.grid[position, :] if wide else self.grid[position // 2, position % 2])
        ax.set_title(letter + "   " + title, loc="left", fontweight="bold", pad=8, linespacing=1.4)
        ax.set(xlabel=xlabel, ylabel=ylabel)
        self.source_data(f"Fig {self.i}{letter}", title, rows)
        return ax

    def source_data(self, name, title, rows):
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils import get_column_letter

        sheet = self.book.create_sheet(name)
        sheet.append([title])
        sheet["A1"].font = Font(bold=True, color="005780", size=12)
        fields = list(dict.fromkeys(k for row in rows for k in row))
        sheet.append(fields)
        sheet.freeze_panes = "B3"
        for j, cell in enumerate(sheet[2], 1):
            cell.fill = PatternFill("solid", fgColor="005780")
            cell.font = Font(bold=True, color="FFFFFF")
            sheet.column_dimensions[get_column_letter(j)].width = max(19, len(cell.value)+3)
        def excel_value(field, value):
            if isinstance(value, str) and field not in ("corridor_id", "strategy", "seed"):
                if _NUMBER.fullmatch(value):
                    return float(value.replace(",", "").replace("−", "-"))
                if value in ("True", "False"):
                    return flag(value)
            return value

        for row in rows:
            sheet.append([excel_value(k, row.get(k)) for k in fields])
        sheet.auto_filter.ref = f"A2:{get_column_letter(len(fields))}{sheet.max_row}"

    def save(self, root):
        from io import BytesIO
        from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

        self.fig.canvas.draw()
        for ax in self.fig.axes:
            if not ax.axison:
                continue
            for data, limits in ((ax.dataLim.intervalx, ax.get_xlim()), (ax.dataLim.intervaly, ax.get_ylim())):
                require(min(limits) <= data[0] and max(limits) >= data[1],
                        f"Clipped range in Figure {self.i} {ax.get_title(loc='left')}")
        # openpyxl writes wall-clock times in both the core properties and ZIP headers.
        workbook = BytesIO()
        self.book.save(workbook)
        with ZipFile(workbook) as source, ZipFile(root / f"Source_Data_Fig{self.i}.xlsx", "w") as target:
            for name in source.namelist():
                content = source.read(name)
                if name == "docProps/core.xml":
                    content = re.sub(rb"<dcterms:(created|modified)\b.*?</dcterms:\1>", b"", content)
                target.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
        stem = root / f"Fig{self.i}_{FIGURES[self.i-1]}"
        self.fig.savefig(stem.with_suffix(".pdf"), dpi=300, facecolor="white", metadata={"CreationDate": None})
        self.fig.savefig(stem.with_suffix(".png"), dpi=300, facecolor="white")
        self.fig.clear()


def _stage1b_contrasts(summary, pairs):
    for arm, rows in groupby(pairs, "strategy").items():
        if arm == BASE:
            continue
        target = summary["pairwise"][arm][BASE]
        x = values(rows, "delta_kg")
        require(len(x) == target["n_pairs"] and abs(max(x) - number(target["max_paired_delta_kg"])) <= 1e-4,
                f"Stage 1B pairwise ledger mismatch for {arm}")
        for metric, field in (("catchment_complete", "delta_kg"), ("system_complete", "system_kg")):
            if metric == "system_complete" and metric not in target:
                continue
            mean = fmean(values(rows, field))  # Same seeds at every site.
            require(abs(mean - number(target[metric]["equal_corridor_mean"])) <= 1e-4,
                    f"Stage 1B pairwise ledger mismatch for {arm} {metric}")


def verify_native_co2(root, summary, decisions=None, runs=None, seeds=None):
    """Compare complete-clearance pairs to the Stage 1B run table and contrasts or Stage 2C site means."""
    if root is None:
        return dict(status="NOT_CHECKED", n_distinct_native_runs=0, n_pairs_checked=0, root=None)
    seen_paths = set()
    stored = indexed(runs, "strategy", "corridor_id", "seed") if runs is not None else {}
    masks = dict(summary.get("catchment_sha256_by_corridor", {}))
    zones = ("catchment_total", "system_total")

    def masses(arm, cid, seed):
        path = Path(root) / "runs" / cid / f"{arm}_seed{seed}.json"
        if decisions is not None and not path.is_file():
            path = path.with_suffix(".json.gz")
        require(path.is_file(), f"Missing native run {path}")
        run = ledger(path)
        seen_paths.add(path.resolve())
        key = arm, cid, str(seed)
        mask = run["catchment_sha256"]
        require((run["strategy"], run.get("corridor_id", cid), str(run["seed"])) == key
                and masks.setdefault(cid, mask) == mask, f"Native identity mismatch in {path}")
        live = run["complete_clearance"]["emissions_live"]
        totals = tuple(number(live[z]["co2_kg"]) for z in zones)
        if runs is not None:
            require(key in stored and stored[key]["catchment_sha256"] == mask,
                    f"Missing or mismatched Stage 1B run {key}")
            for z, value in zip(zones, totals):
                require(abs(value - number(stored[key][f"complete_clearance_{z}_co2_kg"])) <= 1e-4,
                        f"Native CO2 mismatch in {path} {z}")
        return totals

    if decisions is None:
        targets = dict.fromkeys(itertools.product(set(summary["arms"]) - {BASE}, summary["corridors"]))
        seeds = summary["seeds"]
    else:
        targets = indexed(decisions, "strategy", "corridor_id")
        if seeds is None:
            seeds = range(2001, 2006)
    require(targets and seeds, "Missing native comparison panel")
    baselines = {(cid, seed): masses(BASE, cid, seed) for cid in {c for _, c in targets} for seed in seeds}
    pairs = []
    for (arm, cid), target in targets.items():
        changes = []
        for seed in seeds:
            a, b = masses(arm, cid, seed), baselines[cid, seed]
            delta = a[0] - b[0], a[1] - b[1]
            if runs is not None:
                for zone, d in zip(zones, delta):
                    field = f"complete_clearance_{zone}_co2_kg"
                    expected = number(stored[arm, cid, str(seed)][field]) - number(stored[BASE, cid, str(seed)][field])
                    require(abs(d - expected) <= 1e-4, f"Native CO2 delta mismatch at {arm}/{cid}/{seed}")
            changes.append(delta)
            pairs.append(dict(strategy=arm, delta_kg=delta[0], system_kg=delta[1]))
        if decisions is not None:
            for metric, deltas in zip(("catchment_complete", "system_complete"), zip(*changes)):
                require(abs(fmean(deltas) - number(target[metric])) <= 1e-4,
                        f"Stage 2C native CO2 mismatch at {arm}/{cid} {metric}")
    if decisions is None:
        _stage1b_contrasts(summary, pairs)
    return dict(status="VERIFIED_NATIVE", n_distinct_native_runs=len(seen_paths),
                n_pairs_checked=len(pairs), root=str(root))


def tournament(summary, runs):
    if not __package__:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.stage11_v8_route_d.v8_1_controllers_and_qualification import V8_STRATEGIES

    arms = summary["arms"]
    require(len(arms) == len(set(arms)) == 19 and set(arms) == set(V8_STRATEGIES),
            "Figure 4 requires the full 19-arm roster")
    observed = indexed(runs, "strategy", "corridor_id", "seed")
    expected = set(itertools.product(arms, summary["corridors"], map(str, summary["seeds"])))
    require(expected == observed.keys() and len(expected) == summary["n_runs"] and not summary.get("missing_runs"),
            "Stage 1B missing or unexpected arm, corridor or seed")
    pairs = []
    for (arm, cid, seed), row in observed.items():
        base = observed[BASE, cid, seed]
        mask = summary.get("catchment_sha256_by_corridor", {}).get(cid, base["catchment_sha256"])
        require(flag(row["accounting_integrity_ok"]) and row["catchment_sha256"] == base["catchment_sha256"] == mask
                and row["cohort_due_count"] == base["cohort_due_count"], f"Unmatched Stage 1B {arm}/{cid}/{seed}")

        def change(zone, window="complete_clearance"):
            field = f"{window}_{zone}_co2_kg"
            return number(row[field]) - number(base[field])

        pairs.append(dict(strategy=arm, corridor_id=cid, seed=seed, completed=fraction(row["completed_demand_ratio"]),
                          travel_time_s=number(row["total_travel_time_s"]), fixed_kg=change("catchment_total", "fixed_window"),
                          core_kg=change("core"), ring_kg=change("catchment_ring"), outside_kg=change("outside"),
                          delta_kg=change("catchment_total"), system_kg=change("system_total")))
        for key, field in (("delta_co2_kg", "delta_kg"), ("delta_system_co2_kg", "system_kg")):
            if key in row:
                require(abs(pairs[-1][field] - number(row[key])) <= 1e-4,
                        f"Stage 1B CO2 delta mismatch at {arm}/{cid}/{seed}")
    _stage1b_contrasts(summary, pairs)
    return pairs


def metropolitan(data, focal):
    stage = data["stage3a_summary"]
    status = stage["status"]
    require(status in ("COMPLETE", "NONCONVERGED"), f"Invalid metropolitan coupling status {status}")
    failures = stage.get("nonconverged") or []
    require((status == "NONCONVERGED") == bool(failures),
            f"Metropolitan status {status} disagrees with nonconverged arms")
    # Either R or A can invalidate the focal pair for a seed.
    failed_seeds = {str(entry["seed"]) for entry in failures if entry["strategy"] == focal}

    def selected(row):
        return (row["strategy"] == focal and row["behavior"] == "A" and number(row["pt_g_pkm"]) == 0
                and row["coupling_mode"] == "two_way_closed_loop")

    rows = [r for r in stage["horizons"] if selected(r) and r["horizon"] == "full_day"]
    require(set(indexed(rows, "seed")) == {(str(s),) for s in stage["seeds"]}, "Incomplete metropolitan seeds")
    for r in rows:
        expected_converged = str(r["seed"]) not in failed_seeds
        require(flag(r["paired_loop_converged"]) is expected_converged,
                f"Metropolitan full-day convergence mismatch for {focal} seed {r['seed']}")
        parts = [number(r[k]) for k in ("delta_i_kg", "network_kg", "rerouting_kg", "departure_mode_kg")]
        require(all(abs(value - number(r[f"delta_{k}_kg"])) < 1e-6
                    for k, value in zip("ifra", itertools.accumulate(parts))), "Invalid cross-scale decomposition")
        require((r["AMF"] is None if not parts[0] else
                 math.isclose(number(r["AMF"]) * parts[0], number(r["delta_a_kg"]), rel_tol=0, abs_tol=1e-6)),
                "Metropolitan amplification mismatch")
    series = []
    for r in data["stage3a_series"]:
        if not selected(r):
            continue
        expected_converged = str(r["seed"]) not in failed_seeds
        converged = r.get("paired_loop_converged")
        if converged in (None, ""):
            converged = expected_converged
        else:
            require(flag(converged) is expected_converged,
                    f"Metropolitan trajectory convergence mismatch for {focal} seed {r['seed']} bin {r['bin_15m']}")
        series.append(dict(seed=r["seed"], hour=number(r["bin_15m"])/4, delta_kg=number(r["delta_kg"]),
                           sham_limit_kg=number(r["sham_limit_kg"]), paired_loop_converged=converged))
    require(indexed(series, "seed", "hour").keys() ==
            {(str(r["seed"]), str(t/4)) for r in rows for t in range(144)}, "Missing metropolitan bins")
    for r in rows:
        total = math.fsum(t["delta_kg"] for t in series if str(t["seed"]) == str(r["seed"]))
        require(math.isclose(total, number(r["delta_a_kg"]), rel_tol=0, abs_tol=1e-6), "Time series total differs")
    return rows, series


def crossing_tracks(observations, simulated, focal):
    """Centre measured positions on each stop-line passage. Native audits retain only the bracket."""
    tracks = []
    for role, source in (("NGSIM", observations), ("SUMO", simulated)):
        for i, row in enumerate(source):
            if not all(flag(row.get(k, True)) for k in ("eligible", "all_checks_passed", "previously_queued")):
                continue
            arm = role if role == "NGSIM" else row["strategy"]
            if arm not in ("NGSIM", BASE, focal):
                continue
            crossing = number(row["crossing_time_s"])
            if "pre_frame" in row:
                points = [(number(row[k + "_frame"])/10, number(row[k + "_m"]) - number(row["stop_line_m"]))
                          for k in ("pre", "post")]
                (a, x), (b, y) = points
                require(x <= 0 < y and math.isclose(b - a, .1, abs_tol=1e-8)
                        and math.isclose(a - .1*x/(y-x), crossing, abs_tol=1e-6), "Invalid NGSIM crossing")
                track = str(i)
            else:
                points = [(number(row["t_s"]), number(row["distance_m"]))]
                track = "/".join(str(row.get(k, "")) for k in
                                 ("location", "session", "corridor_id", "seed", "vehicle_id", "crossing_time_s"))
            for t, distance in points:
                tracks.append(dict(row, source=arm, track=track, relative_s=t-crossing, distance_m=distance))
    if simulated:
        arms = {k: {(r["corridor_id"], r["seed"], r["vehicle_id"]) for r in tracks if r["source"] == k}
                for k in (BASE, focal)}
        require(arms[BASE] and arms[BASE] == arms[focal], "Unpaired simulated trajectories")
    return tracks


def trajectory_panel(fig, position, title, rows, focal):
    ax = fig.panel(position, title, rows, "Time from crossing (s)", "Position from stop line (m)")
    for arm, label, color in (("NGSIM", "NGSIM", INK), (BASE, "Untreated", BLUE), (focal, "Advised", RED)):
        group = [r for r in rows if r["source"] == arm]
        for j, points in enumerate(groupby(group, "track").values()):
            points.sort(key=lambda r: r["relative_s"])
            ax.plot(values(points, "relative_s"), values(points, "distance_m"), lw=.9, alpha=.55,
                    color=color, label=label if not j else None)
    reference(ax)
    reference(ax, True)
    legend(ax, 3)


def mfd_panel(fig, position, runs, focal):
    rows = []
    for r in runs if isinstance(runs, list) else [runs]:
        if r["strategy"] != focal:
            continue
        if "complete_clearance" in r:
            w = r["complete_clearance"]
            require(not w["mfd_anomalies_count"] and flag(w["reconciliation"]["within_0_2_percent"]),
                    "Unreconciled MFD")
            rows.extend(dict(p, strategy=focal, corridor_id=r["corridor_id"], seed=r["seed"])
                        for p in w["mfd_30s_series"])
        else:
            rows.append(r)
    n_tracks = len({(r["corridor_id"], r["seed"]) for r in rows})
    hour, minute = divmod(int(max(values(rows, "t_s")) // 60), 60)
    label = "GlidePath" if focal == "glidepath_ead_v8" else arm_name(focal)
    title = f"{n_tracks} {label} MFD trajectories\nThrough {hour:02d}:{minute:02d} clearance cap"
    ax = fig.panel(position, title, rows,
                   "Accumulation (vehicles)", "Production (vehicle-km/h)")
    for i, (seed, group) in enumerate(groupby(rows, "seed").items()):
        for j, points in enumerate(groupby(group, "corridor_id").values()):
            points.sort(key=lambda r: number(r["t_s"]))
            x, y = values(points, "N_running"), values(points, "P_veh_km_h")
            require(len(x) >= 2 and min(x) >= 0 and min(y) >= 0, "Invalid MFD series")
            color = COLORS[i % len(COLORS)]
            ax.plot(x, y, lw=.85, color=color, alpha=.7, label=f"Seed {seed}" if not j else None)
            k = int(np.argmax(np.hypot(np.diff(x)/max(1, max(x)), np.diff(y)/max(1, max(y)))))
            ax.annotate("", (x[k+1], y[k+1]), (x[k], y[k]), arrowprops=dict(arrowstyle="->", color=color))
    legend(ax, 2)


def time_course(fig, position, data, series, *, wide=False):
    bins = data["stage3a_summary"]["fixed_window_bins"]
    start, end = min(bins), max(bins) + 1
    rows = [dict(r, intervention=start <= r["hour"]*4 < end) for r in series]
    ax = fig.panel(position, "Metropolitan time course and sham range", rows,
                   "Hour from midnight", "ΔCO₂ per 15 min (kg)", wide=wide)
    window = "–".join(f"{t//4:02d}:{t%4*15:02d}" for t in (start, end))
    ax.axvspan(start/4, end/4, color=GOLD, alpha=.2, label=window)
    for i, panel in enumerate(groupby(rows, "seed").values()):
        panel.sort(key=lambda r: r["hour"])
        x = values(panel, "hour")
        band = values(panel, "sham_limit_kg")
        ax.fill_between(x, -band, band, alpha=.09, color=INK, label="Sham" if not i else None)
        ax.plot(x, values(panel, "delta_kg"), lw=.8, color=BLUE, alpha=.8, label="Adapted" if not i else None)
    reference(ax)
    legend(ax, 3)


def metropolitan_panel(fig, position, title, macro):
    all_converged = all(flag(r["paired_loop_converged"]) for r in macro)
    if not all_converged:
        title += " (nonconverged)"
    ax = fig.panel(position, title, macro, "", "ΔCO₂ (kg)")
    if not all_converged and position == 1:
        # Let the longer right-column heading extend over its own y-axis labels.
        ax.set_title(ax.get_title(loc="left"), loc="left", x=1, ha="right", fontweight="bold", pad=8)
    limit = max((number(r["sham_limit_kg"]) for r in macro if r.get("sham_limit_kg") not in (None, "")),
                default=0.)
    if limit > 0:
        ax.axhspan(-limit, limit, color=INK, alpha=.08, zorder=0, label="A sham band")
    return ax


def cordon_accumulation(series, focal):
    """Integrate fixed-route paired cordon mass at the end of each 15-minute bin."""
    bins = range(28, 40)
    selected = [r for r in series if r["strategy"] in (focal, "grg_h_v8") and r["behavior"] == "F"
                and r["coupling_mode"] == "two_way_closed_loop" and number(r["pt_g_pkm"]) == 0
                and r.get("delta_micro_cordon_co2_kg") not in (None, "") and number(r["bin_15m"]) in bins]
    arms = groupby(selected, "strategy")
    if focal not in arms:
        return []
    rows = []
    for arm in (focal, "grg_h_v8"):
        for seed, observations in sorted(groupby(arms[arm], "seed").items()):
            ordered = sorted(observations, key=lambda r: number(r["bin_15m"]))
            require([number(r["bin_15m"]) for r in ordered] == list(bins),
                    f"Incomplete fixed-route cordon series for {arm}/{seed}")
            case = dict(strategy=arm, seed=seed, behavior="F", coupling_mode="two_way_closed_loop", pt_g_pkm=0)
            rows.append(dict(**case, bin_15m=None, hour=7., delta_micro_cordon_co2_kg=None,
                             cumulative_delta_micro_cordon_co2_kg=0.))
            total = 0.
            for t, r in zip(bins, ordered):
                delta = number(r["delta_micro_cordon_co2_kg"])
                total += delta
                rows.append(dict(**case, bin_15m=t, hour=(t+1)/4, delta_micro_cordon_co2_kg=delta,
                                 cumulative_delta_micro_cordon_co2_kg=total))
    return rows


def cross_scale(data, pairs, focal, macro, series):
    extras = "stage0b_ngsim" in data or "stage1b_mfd" in data
    fig = Figure(1, "From individual vehicles to the metropolitan network   ·   " + arm_name(focal),
                 (1, 1, 1, 1) if extras else (1, 1, 1))
    subset = [r for r in pairs if r["strategy"] == focal]
    if "links" in data:
        from matplotlib.collections import LineCollection
        from matplotlib.colors import CenteredNorm, LinearSegmentedColormap
        links = [r for r in data["links"] if r.get("strategy", focal) == focal]
        ax = fig.panel(0, "Street-level carbon change", links, "Easting (m)", "Northing (m)")
        coords = np.array([[number(r[k]) for k in ("x0", "y0", "x1", "y1")] for r in links]).reshape(-1, 2, 2)
        cmap = LinearSegmentedColormap.from_list("diverging", (BLUE, "#DFE6E8", RED))
        layer = LineCollection(coords, array=values(links, "delta_kg"), cmap=cmap, norm=CenteredNorm(), linewidths=1)
        ax.add_collection(layer)
        ax.autoscale_view()
        ax.set_aspect("equal", adjustable="box")
        fig.fig.colorbar(layer, ax=ax, label="ΔCO₂ (kg)", shrink=.72)
    elif accumulated := cordon_accumulation(data.get("stage3a_series", []), focal):
        ax = fig.panel(0, "Delayed cordon accumulation (07:00–10:00)", accumulated,
                       "Hour", "Cumulative ΔCO₂ (kg)")
        for arm, rows in groupby(accumulated, "strategy").items():
            for i, track in enumerate(groupby(rows, "seed").values()):
                ax.plot(values(track, "hour"), values(track, "cumulative_delta_micro_cordon_co2_kg"),
                        color=RED if arm == focal else BLUE, ls="-", label=arm_name(arm) if not i else None)
        ax.axvline(8., color=INK, ls="--", lw=.8, label="Advice ends 08:00")
        ax.set_xticks([7, 8, 9, 10])
        reference(ax)
        legend(ax, 3)
    else:
        ax = fig.panel(0, "Effect of clearance", subset, "Fixed window ΔCO₂ (kg)", "Through clearance (kg)")
        ax.scatter(values(subset, "fixed_kg"), values(subset, "delta_kg"), s=9, c=BLUE, alpha=.75)
        reference(ax)
        reference(ax, True)
    ax = metropolitan_panel(fig, 1, "Matched metropolitan effects", macro)
    for i, r in enumerate(macro):
        effects = [number(r[f"delta_{k}_kg"]) for k in "ifra"]
        converged = flag(r["paired_loop_converged"])
        ax.plot(range(4), effects, "o-" if converged else "o--", ms=3, color=BLUE, alpha=.7,
                mfc=BLUE if converged else "white", label="Paired seeds" if not i else None)
    ax.set_xticks(range(4), ["Isolated", "Fixed", "Rerouted", "Adapted"])
    reference(ax)
    legend(ax, 2)
    ax = fig.panel(2, "Capped follow-up CO₂", subset, "", "ΔCO₂ (kg)")
    for i, k in enumerate(("core_kg", "ring_kg", "outside_kg", "system_kg")):
        y = values(subset, k)
        ax.scatter(i + np.linspace(-.15, .15, len(y)), y, s=7, color=COLORS[i], alpha=.65)
        ax.plot(i, fmean(y), "_", ms=14, mew=2, color=INK)
    ax.set_xticks(range(4), ["Core", "Ring", "Exterior", "System"])
    reference(ax)
    ax = fig.panel(3, "Catchment and exterior", subset, "Catchment ΔCO₂ (kg)", "Exterior ΔCO₂ (kg)")
    ax.scatter(values(subset, "delta_kg"), values(subset, "outside_kg"), s=9, color=GREEN)
    reference(ax)
    reference(ax, True)
    if "basemap" in data:
        from matplotlib.collections import LineCollection
        ax = fig.panel(4, "Berlin metropolitan network", data["basemap"], "Easting (m)", "Northing (m)")
        layers = groupby(data["basemap"], "layer")
        for i, layer in enumerate(sorted(layers, key=lambda k: len(layers[k]), reverse=True)):
            rows = layers[layer]
            segments = [[[number(r[f"x{j}"]), number(r[f"y{j}"])] for j in (0, 1)] for r in rows]
            width = 1.8 if layer == "Controlled approaches" else (.5, 1.1, 1.6)[min(i, 2)]
            ax.add_collection(LineCollection(segments, colors=COLORS[i % len(COLORS)], label=layer,
                                             linewidths=width, alpha=.45 if i == 0 else 1, zorder=2+i))
        ax.autoscale_view()
        ax.set_aspect("equal", adjustable="box")
        legend(ax, 3)
    else:
        time_course(fig, 4, data, series)
    cities = [r for r in data["stage2c_table"] if r["strategy"] == focal]
    if not cities:
        cities = [dict(r, city="Berlin", cdr=r["completed"], catchment_complete=r["delta_kg"]) for r in subset]
    ax = fig.panel(5, "Transport service across sites", cities, "Completed demand (%)", "Catchment ΔCO₂ (kg)")
    for i, (city, rows) in enumerate(groupby(cities, "city").items()):
        ax.scatter(100*values(rows, "cdr"), values(rows, "catchment_complete"), s=10,
                   color=COLORS[i], alpha=.65, label=city.title())
    reference(ax)
    legend(ax)
    if "stage0b_ngsim" in data:
        tracks = crossing_tracks(data["stage0b_ngsim"], data.get("stage1c_trajectories", []), focal)
        require(any(r["source"] == "NGSIM" for r in tracks), "No eligible queued NGSIM crossings")
        title = "Queued stop-line crossings" if "pre_frame" in tracks[0] else "Queued stop-line trajectories"
        trajectory_panel(fig, 6, title, tracks, focal)
    if "stage1b_mfd" in data:
        mfd_panel(fig, 7, data["stage1b_mfd"], focal)
    return fig


def detector_observations(trace):
    """Distinguish a last detection at SUMO's initial −3,600 s from a measured passage."""
    phases = trace.get("detector_telemetry", trace)["phases"]
    rows = []
    endings = affected = only = 0
    for p in phases:
        end = number(p["end_s"])
        evidence = []
        for key, d in p["termination_evidence"].items():
            if d["time_since_last_detection"] is None:
                continue
            gap = number(d["time_since_last_detection"])
            evidence.append(dict(tl_id=p["tl_id"], phase_index=p["phase_index"], end_s=end,
                                 detector_id=key, detector_source=p["detector_source"], termination=p["termination"],
                                 gap_s=gap, max_gap_s=number(d["max_gap_s"]),
                                 initialization=abs(gap - (end + 3600.0)) < 1e-3))
        rows.extend(evidence)
        if p["termination"] == "GAP_OUT_CONFIRMED":
            endings += 1
            require(evidence, "Confirmed gap-out lacks detector evidence")
            affected += any(r["initialization"] for r in evidence)
            only += all(r["initialization"] for r in evidence)
    sentinels = [r for r in rows if r["initialization"]]
    return rows, dict(raw_rows=len(rows), observed_rows=len(rows)-len(sentinels), sentinel_rows=len(sentinels),
                      gap_out_sentinel_rows=sum(r["termination"] == "GAP_OUT_CONFIRMED" for r in sentinels),
                      gap_out_endings=endings, affected_gap_out_endings=affected, sentinel_only_gap_out_endings=only)


def detector_panel(fig, position, trace, *, wide=False):
    from matplotlib.ticker import MultipleLocator, StrMethodFormatter

    raw, counts = detector_observations(trace)
    rows = [r for r in raw if not r["initialization"]]
    ax = fig.panel(position, "Detector evidence at phase termination", rows,
                   "Phase end (s)", "Detection gap − limit (s)", wide=wide)
    fig.source_data("Detector audit", "Detector rows and confirmed phase endings", [counts])
    if counts["sentinel_rows"]:
        fig.source_data("Excluded initializations", "Unobserved gaps excluded from the scatter",
                        [r for r in raw if r["initialization"]])
    if np.ptp(values(rows, "end_s")) >= 2000:
        ax.xaxis.set_major_locator(MultipleLocator(2000))
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    if max(values(rows, "gap_s")) > 1000:
        ax.set_yscale("asinh", linear_width=2)
        ticks = [-3, 0, 10, 100, 1000, 4000]
        ax.set_yticks(ticks, [f"{v:,}".replace("-", "−") for v in ticks])
        ax.set_ylabel("Gap − limit (s, asinh)")
        ax.minorticks_off()
    for gap_out, label, color, alpha, zorder in ((False, "Other endings", BLUE, .35, 2),
                                               (True, "Confirmed gap-out", RED, .85, 4)):
        group = [r for r in rows if (r["termination"] == "GAP_OUT_CONFIRMED") == gap_out]
        if group:
            ax.scatter(values(group, "end_s"), values(group, "gap_s") - values(group, "max_gap_s"),
                       color=color, s=9, alpha=alpha, zorder=zorder, label=label)
    reference(ax)
    legend(ax)


def mechanism(causal, detectors=None, trajectories=None):
    from matplotlib.ticker import FuncFormatter

    def millions(axis):
        axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1e6:g}".replace("-", "−")))
        axis.set_label_text(axis.get_label_text() + " (× 10⁶)")

    fig = Figure(2, "Discharge, storage and propagation of a queue",
                 (1, 1, 1, 1) if detectors or trajectories else (1, 1, 1))
    cells, events = [], []
    for cid, site in causal["per_site"].items():
        require(len(site["cells_by_seed"]) == site["n_pairs"] > 0, f"Unmatched Stage 1C seeds at {cid}")
        for seed, row in site["cells_by_seed"].items():
            outcomes = {int(k[4:6]): v for k, v in row.items()}
            for i, j in [(5, 1), (6, 2), (7, 3), (8, 4), (9, 1), (10, 5), (11, 5), (12, 5), (13, 5)]:
                changes = {k: number(outcomes[i][k]) - number(outcomes[j][k])
                           for k in ("catchment_complete_co2_kg", "queue_veh_s", "total_travel_time_s")}
                cells.append(dict(corridor_id=cid, seed=seed, cell=i, reference=j, **changes))
        events.append(dict(corridor_id=cid, n_pairs=site["n_pairs"], **site["temporal_counts"]))
    # Keep all pairs in Source Data. Each site contributes one mean to each displayed contrast.
    metrics = ("queue_veh_s", "catchment_complete_co2_kg", "total_travel_time_s")
    for rows in groupby(cells, "cell").values():
        groups = groupby(rows, "corridor_id")
        for metric in metrics:
            means = {cid: fmean(values(points, metric)) for cid, points in groups.items()}
            estimate = fmean(means.values())
            for row in rows:
                row["site_mean_" + metric] = means[row["corridor_id"]]
                row["equal_site_mean_" + metric] = estimate
    impacts, interventions = [r for r in cells if r["cell"] <= 8], [r for r in cells if r["cell"] > 8]
    for pos, (key, title, unit) in enumerate((("queue_veh_s", "Queue exposure", "Vehicle-seconds"),
                                              ("catchment_complete_co2_kg", "Catchment emissions", "ΔCO₂ (kg)"),
                                              ("total_travel_time_s", "Travel time", "Change (s)"))):
        ax = fig.panel(pos, title, impacts, "", unit)
        for i, rows in enumerate(groupby(impacts, "cell").values()):
            y = values(rows, key)
            ax.scatter(i + np.linspace(-.15, .15, len(y)), y, s=7, c=COLORS[i], alpha=.7)
            ax.plot(i, rows[0]["equal_site_mean_" + key], "_", ms=14, mew=2, color=INK)
        ax.set_xticks(range(4), ["Native\nfinite", "Native\nreservoir", "Replay\nfinite", "Replay\nreservoir"],
                      linespacing=1.4)
        if pos in (0, 2) and max(abs(values(impacts, key))) >= 1e6:
            millions(ax.yaxis)
        reference(ax)
    parts = []
    for cid, rows in groupby(impacts, "corridor_id").items():
        means = {r["cell"]: r["site_mean_catchment_complete_co2_kg"] for r in rows}
        total, native, finite, direct = (means[k] for k in range(5, 9))
        parts.append(dict(corridor_id=cid, total_kg=total, direct_kg=direct,
                          signal_kg=native-direct, storage_kg=finite-direct,
                          interaction_kg=math.fsum((total, -native, -finite, direct))))
    ax = fig.panel(3, "Factorial contributions by site", parts, "", "ΔCO₂ (kg)")
    for i, key in enumerate(("direct_kg", "signal_kg", "storage_kg", "interaction_kg")):
        y = values(parts, key)
        ax.scatter(i + np.linspace(-.15, .15, len(y)), y, s=10, color=COLORS[i])
        ax.plot(i, fmean(y), "_", ms=14, mew=2, color=INK)
    ax.set_xticks(range(4), ["Direct", "Signal", "Storage", "Interaction"])
    reference(ax)
    first = values(events, "precedence_signal_before_queue")
    counts = values(events, "n_pairs")
    equal = fmean(first / counts)
    for row in events:
        row.update(signal_first_equal_site=equal, signal_first_pooled=first.sum()/counts.sum())
    title = (f"Equal-site mean event shares\nSignal first {equal:.1%}  ·  pooled {first.sum():g}/{counts.sum():g}")
    ax = fig.panel(4, title, events, "", "Share of pairs (%)")
    for i, k in enumerate(("gap_out_events", "slot_loss_events", "precedence_signal_before_queue",
                           "precedence_slot_before_queue")):
        y = values(events, k) / values(events, "n_pairs") * 100
        ax.bar(i, fmean(y), color=COLORS[i], alpha=.65, width=.6)
        ax.scatter(i + np.linspace(-.17, .17, len(y)), y, color=INK, s=6)
    ax.set_xticks(range(4), ["Gap\ntermination", "Slot\nloss", "Signal\nfirst", "Slot\nfirst"], linespacing=1.4)
    queue = causal.get("overall", {}).get("metrics", {}).get("queue_veh_s", {})
    title = "Single-cycle interventions"
    if "rescue_gate" in causal and "phase_extension_rescue_fraction" in queue:
        signal = causal["rescue_gate"]["mechanisms"]["signal_gap_out"]
        pooled = (-math.fsum(r["queue_veh_s"] for r in interventions if r["cell"] == 11)
                  / math.fsum(r["queue_veh_s"] for r in impacts if r["cell"] == 5))
        lo, hi = signal.get("paired_bootstrap_ci95", (None, None))
        if lo is not None:
            title += f"\nEligible {signal['rho_m']:.1%} (95% CI {100*lo:.1f}–{hi:.1%})"
        for row in interventions:
            row.update(conditional_phase_ext_rescue=signal["rho_m"],
                       conditional_ci025=lo, conditional_ci975=hi, n_eligible=signal.get("eligible_count"),
                       unrestricted_pooled_phase_ext_rescue=pooled,
                       unrestricted_phase_ext_rescue=queue["phase_extension_rescue_fraction"],
                       idm_consistent=signal["idm_consistent"])
    ax = fig.panel(5, title, interventions, "ΔQueue (vehicle-seconds)")
    for i, rows in enumerate(groupby(interventions, "cell").values()):
        x = values(rows, "queue_veh_s")
        ax.scatter(x, i + np.linspace(-.16, .16, len(x)), s=8, color=COLORS[i])
        ax.plot(rows[0]["equal_site_mean_queue_veh_s"], i, "|", ms=12, mew=2, color=INK)
    ax.set_yticks(range(5), ["Inject vs untreated", "Remove vs advice", "Extend vs advice",
                            "Recover vs advice", "Sham vs advice"])
    if max(abs(values(interventions, "queue_veh_s"))) >= 1e6:
        millions(ax.xaxis)
    reference(ax, True)
    if detectors:
        detector_panel(fig, 6 if trajectories else 3, detectors, wide=not trajectories)
    if trajectories:
        tracks = crossing_tracks([], trajectories, causal["focal_arm"])
        trajectory_panel(fig, 7, "Matched stop-line trajectories", tracks, causal["focal_arm"])
    return fig


def surface_slices(summary, grid=None):
    """The native slice averages include invalid pairs even when the slice is marked unsupported."""
    slices = summary["boundary_gate"]["slices"]
    for line in slices:
        require(line.get("unsupported_reason") != "invalid_pair" and flag(line.get("valid_pair", True)),
                "Invalid Stage 2A/B surface pair")
        if grid is None:
            # v8_5 reports incomplete demand before it tests pair validity.
            require(line.get("unsupported_reason") != "incomplete_demand_grid" or flag(line.get("valid_pair", False)),
                    "Need the surface grid to verify pairs in an incomplete demand slice")
    if grid is None:
        return slices

    def key(r, demand):
        return (r["corridor_id"], r["mode"], r["axis"], r["strategy"],
                number(r["p"]), number(r["epsilon"]), number(demand))

    cells = defaultdict(list)
    for r in grid:
        require(flag(r.get("valid_pair")), "Invalid Stage 2A/B surface pair")
        cells[key(r, r["d"])].append(r)
    for line in slices:
        for d, carbon, collapse in zip(line["demand"], line["delta_co2_kg"], line["collapse_probability"], strict=True):
            rows = cells.pop(key(line, d), [])
            require(rows and len(indexed(rows, "seed")) == line.get("seeds", len(rows)) and
                    math.isclose(fmean(values(rows, "delta_co2_kg")), number(carbon), abs_tol=1e-8) and
                    math.isclose(fmean(flag(r["collapse"]) for r in rows), fraction(collapse), abs_tol=1e-10),
                    "Stage 2A/B grid and slice differ")
    require(not cells and len(grid) == summary.get("surface_runs", len(grid)), "Unexpected Stage 2A/B surface rows")
    return slices


def carbon_response_panels(fig, contours, penetration, focal):
    colors = {"actuated": RED, "static": BLUE}
    ax = fig.panel(2, "Carbon reversal by signal mode", contours, "Penetration (%)", "Demand multiplier")
    reversals = [dict(r, chain=r["corridor_id"].removesuffix("_" + r["mode"]))
                 for r in contours if r["d_zero_CO2"] is not None]
    # Use the same marker for each chain length in both signal modes.
    chains = sorted({r["chain"] for r in reversals}, key=lambda k: (len(k), k))
    for mode, group in groupby(reversals, "mode").items():
        by_chain = groupby(group, "chain")
        for i, chain in enumerate(chains):
            points = by_chain[chain]
            if not points:
                continue
            length = chain.removeprefix("chain") + " signals" if chain.startswith("chain") else chain
            ax.scatter(100*values(points, "p"), values(points, "d_zero_CO2"), color=colors[mode],
                       marker=("o", "^", "s")[i], s=15, alpha=.8, label=f"{mode.capitalize()} · {length}")
    if reversals:
        legend(ax)
    else:
        ax.text(.5, .5, "No reversal in the tested range", ha="center", transform=ax.transAxes)

    p = max(r["fraction"] for r in penetration)
    high = [r for r in penetration if r["fraction"] == p]
    means = [dict(strategy=focal, mode=mode, p=p, demand=d, n_corridors=len(rows),
                  mean_delta_co2_kg=fmean(values(rows, "delta_co2_kg")))
             for mode, group in groupby(high, "mode").items()
             for d, rows in sorted(groupby(group, "demand").items())]
    ax = fig.panel(3, "High-penetration carbon response", means,
                   f"Demand multiplier ({100*p:g}% penetration)", "Mean ΔCO₂ (kg)")
    ax.set_title(ax.get_title(loc="left"), loc="left", x=1, ha="right", fontweight="bold", pad=8)
    for mode, group in groupby(means, "mode").items():
        ax.plot(values(group, "demand"), values(group, "mean_delta_co2_kg"), "o-", ms=3,
                color=colors[mode], label=mode.capitalize())
    reference(ax)
    legend(ax)


def boundary(data, focal):
    from matplotlib.colors import CenteredNorm, LinearSegmentedColormap

    ramps = data.get("stage2a_hysteresis")
    fig = Figure(3, "Service instability and carbon reversal", (1, 1, 1, .85) if ramps else (1, 1, 1))
    summary = data["stage2ab_summary"]
    slices = surface_slices(summary, data.get("stage2a_surface_grid"))
    contours = []
    for pos, axis in enumerate(("penetration", "epsilon")):
        metric = "collapse_probability" if pos else "delta_co2_kg"
        rows = []
        for line in slices:
            if line["axis"] != axis or (not pos and line["strategy"] != focal):
                continue
            y = number(line["epsilon" if pos else "p"])
            for d, z in zip(line["demand"], line[metric], strict=True):
                rows.append(dict(corridor_id=line["corridor_id"], mode=line["mode"], strategy=line["strategy"],
                                 demand=number(d), fraction=y, **{metric: number(z)}))
            if not pos:
                contours.append({k: line[k] for k in ("corridor_id", "mode", "p", "d_crit_anal",
                                                      "d_crit_emp", "d_zero_CO2", "supported")})
        ax = fig.panel(pos, "Collapse probability" if pos else "Mean carbon response", rows, "Demand multiplier",
                       "Time-gap expansion ε (%)" if pos else "Penetration (%)")
        cells = defaultdict(list)
        for r in rows:
            cells[r["demand"], r["fraction"]].append(r[metric])
        xs, ys = (sorted({k[i] for k in cells}) for i in range(2))
        z = np.array([[fmean(cells[x, y]) if (x, y) in cells else np.nan for x in xs] for y in ys])
        cmap = LinearSegmentedColormap.from_list("phase", ("#F2F6FA", BLUE) if pos else (BLUE, "#FAFAFA", RED))
        if not pos:
            penetration = rows
        scale = dict(vmin=0.0, vmax=1.0) if pos else dict(norm=CenteredNorm())
        img = ax.pcolormesh(xs, np.array(ys)*100, z, shading="nearest", cmap=cmap, **scale)
        bar = ax.inset_axes([1.04, .10, .035, .80])
        fig.fig.colorbar(img, cax=bar, label="Probability" if pos else "ΔCO₂ (kg)")
        if pos and not any(r[metric] for r in rows):
            ax.text(.5, .5, f"0 collapses observed\n(d ≤ {max(xs):.2f})", transform=ax.transAxes,
                    ha="center", va="center", fontsize=7, weight="bold", linespacing=1.4)
    has_onset = any(r["d_crit_anal"] is not None and r["d_crit_emp"] is not None for r in contours)
    if has_onset:
        ax = fig.panel(2, "Analytical and observed onset", contours, "Predicted demand", "Observed collapse demand")
        for i, (mode, group) in enumerate(groupby(contours, "mode").items()):
            subset = [r for r in group if r["d_crit_anal"] is not None and r["d_crit_emp"] is not None]
            ax.scatter(values(subset, "d_crit_anal"), values(subset, "d_crit_emp"), label=mode.capitalize(),
                       color=COLORS[i], s=10, alpha=.75)
        legend(ax)
        ax = fig.panel(3, "Two distinct boundaries", contours, "Penetration (%)", "Demand multiplier")
        for key, color, label in (("d_crit_anal", BLUE, "Service"), ("d_zero_CO2", RED, "Carbon")):
            subset = [r for r in contours if r[key] is not None]
            if subset:
                ax.scatter(100*values(subset, "p"), values(subset, key), s=9, color=color, alpha=.65, label=label)
        legend(ax)
    else:
        carbon_response_panels(fig, contours, penetration, focal)
    sites = data["stage2c_table"]
    ax = fig.panel(4, "Prospective prediction", sites, "Predicted ΔCO₂ (kg)", "Observed ΔCO₂ (kg)")
    for i, (city, group) in enumerate(groupby(sites, "city").items()):
        subset = [r for r in group if flag(r["supported"])]
        ax.scatter(values(subset, "catchment_complete_physical"), values(subset, "catchment_complete"),
                   color=COLORS[i], s=10, alpha=.7, label=city.title())
    if ax.has_data() and np.isfinite(ax.dataLim.bounds).all():
        diag = [min(ax.dataLim.min), max(ax.dataLim.max)]
        ax.plot(diag, diag, color=INK, lw=.7, ls="--")
    legend(ax)
    munich = [r for r in sites if r["city"].lower() == "munich"]
    evaluation = munich or sites
    ax = fig.panel(5, "Munich prediction error" if munich else "Absolute error by model",
                   evaluation, "", "Absolute error (kg)")
    supported = [r for r in evaluation if flag(r["supported"])]
    for i, key in enumerate(("zero", "scalar", "physical")):
        y = abs(values(supported, "catchment_complete") - values(supported, "catchment_complete_" + key))
        if len(y):
            ax.scatter(i + np.linspace(-.2, .2, len(y)), y, color=COLORS[i], s=7, alpha=.55)
            ax.plot(i, fmean(y), "_", ms=14, mew=2, color=INK)
    ax.set_xticks(range(3), ["Zero", "Scalar", "Physical"])
    if ramps:
        rows = [r for r in ramps if r["strategy"] == focal]
        require(all(flag(r["valid"]) for r in rows), "Invalid loading or recovery observation")
        ax = fig.panel(3, "Loading, unloading and recovery", rows, "Cycle", "Queued vehicles", wide=True)
        for i, (initial, group) in enumerate(groupby(rows, "initial").items()):
            by_cycle = groupby(group, "cycle")
            cycles = sorted(by_cycle, key=number)
            queue = [values(by_cycle[t], "queue") for t in cycles]
            x = list(map(number, cycles))
            ax.fill_between(x, list(map(min, queue)), list(map(max, queue)), alpha=.14, color=COLORS[i])
            ax.plot(x, list(map(fmean, queue)), label=initial.capitalize().replace("_", "-"), color=COLORS[i])
        legend(ax)
    return fig


def local_control(data, pairs):
    fig = Figure(4, "Local control, completed demand and adverse tails", (2.1, 1, 1))
    groups = groupby(pairs, "strategy")
    arms = sorted(groups, key=lambda k: fmean(values(groups[k], "delta_kg")))
    ordered = [r for a in arms for r in groups[a]]
    all_x = values(ordered, "delta_kg")
    scale = np.median(np.abs(all_x[all_x != 0])) if np.any(all_x) else 0
    compress = scale > 0 and max(abs(all_x)) > 10 * scale
    label = "Paired ΔCO₂ (kg)" + (" · asinh scale" if compress else "")
    ax = fig.panel(0, "All corridors   ·   points show pairs, diamonds show means", ordered,
                   f"{label}     [min {min(all_x):,.1f}, max {max(all_x):,.1f}]".replace("-", "−"), wide=True)
    if compress:
        tail_axis(ax, all_x, scale)
    reference(ax, True)
    summaries, tails = [], []
    for i, arm in enumerate(arms):
        rows = groups[arm]
        x = values(rows, "delta_kg")
        color = RED if fmean(x) > 0 else BLUE
        ax.scatter(x, i + np.linspace(-.23, .23, len(x)), s=6, color=color, alpha=.45, linewidths=0)
        ax.plot(fmean(x), i, "D", color=INK, ms=3)
        summaries.append(dict(strategy=arm, mean_kg=fmean(x), worst_kg=max(x), n=len(rows),
                              completion_pct=100 * fmean(values(rows, "completed"))))
        for v in sorted(set(x)):
            tails.append(dict(strategy=arm, delta_kg=v, probability=float(np.mean(x >= v))))
    ax.set_yticks(range(len(arms)), [arm_name(a) for a in arms])
    ax.margins(y=.035)
    ax = fig.panel(2, "Carbon and service", summaries, "Completed demand (%)", "Mean ΔCO₂ (kg)")
    ax.scatter(values(summaries, "completion_pct"), values(summaries, "mean_kg"), s=15, c=GREEN)
    reference(ax)
    ax = fig.panel(3, "Complete survival curves", tails, label, "Share at or above")
    if compress:
        tail_axis(ax, all_x, scale)
    highlights = {"grg_h_v8": (BLUE, "GRG-H"), "grg_v8": (GREEN, "GRG"),
                  "grg_withholding_v8": (RED, "Withholding")}
    other = "Other arms"
    for a, group in groupby(tails, "strategy").items():
        color, name = highlights.get(a, ("#768590", other))
        if a not in highlights:
            other = None
        ax.step(values(group, "delta_kg"), values(group, "probability"), where="pre",
                color=color, alpha=.95 if a in highlights else .45, lw=.85, marker=".", ms=1.4, label=name)
    legend(ax, 2)
    controls = ("pure_red_v8", "pure_red_storage_v8", "grg_withholding_v8", "grg_v8", "grg_h_v8")
    ax = fig.panel(4, "Storage and withholding", [r for a in controls for r in groups[a]], "Paired ΔCO₂ (kg)")
    for i, arm in enumerate(controls):
        x = values(groups[arm], "delta_kg")
        ax.scatter(x, i + np.linspace(-.2, .2, len(x)), s=6, color=COLORS[i])
    ax.set_yticks(range(len(controls)), [arm_name(a).replace("Random withholding", "Withholding") for a in controls])
    reference(ax, True)
    rows = [r for r in data["stage3b_summary"]["conditions"] if r["fleet_profile"] == "berlin_2022_official"]
    latencies = sorted({r["cmd_latency_s"] for r in rows})
    levels = sorted(set(values(rows, "compliance")))
    title = "Human tracking sensitivity"
    if len(latencies) > 1:
        title += f"\n○ {latencies[0]:g} s   □ {latencies[1]:g} s   ·   filled = noise"
    ax = fig.panel(5, title, rows, "Compliance (%)", "Mean ΔCO₂ (kg)")
    for i, (arm, group) in enumerate(groupby(rows, "strategy").items()):
        for j, row in enumerate(group):
            delay = latencies.index(row["cmd_latency_s"])
            noise = row["speed_noise_std"] > 0
            # Separate the four latency/noise conditions within each compliance category.
            x = levels.index(row["compliance"])
            if len(latencies) > 1:
                x += .10*(2*delay + noise - 1.5)
            color = COLORS[i % len(COLORS)]
            ax.scatter(x, row["mean_delta_co2_kg"], marker=("o", "s")[delay], s=10, linewidths=.7,
                       edgecolors=color, facecolors=color if noise else "none", label=arm_name(arm) if not j else None)
    ax.set_xticks(range(len(levels)), [f"{100*v:g}" for v in levels])
    if max(abs(values(rows, "mean_delta_co2_kg"))) > 100:
        ax.set_yscale("asinh", linear_width=.5)
        ax.margins(y=.10)
        ticks = [v for v in (-1000, -100, -10, -1, 0, 1, 10, 100, 1000)
                 if ax.get_ylim()[0] <= v <= ax.get_ylim()[1]]
        ax.set_yticks(ticks, [f"{t:,}".replace("-", "−") for t in ticks])
        ax.set_ylabel("Mean ΔCO₂ (kg, asinh)")
        ax.minorticks_off()
    reference(ax)
    legend(ax, 2)
    return fig


def reconcile_pathways(stage, cells, *, effects=None):
    """Rebuild annual carbon at every observed exposure vertex, in chronological order."""
    vertices = stage["exposure_vertices"]
    activity, _ = activity_table(stage, vertices)
    scenarios = {r["year"]: r for r in stage["scenarios"]}
    totals = defaultdict(float)
    for (arm, grid, ev, year), row in sorted(cells.items()):
        spec = scenarios[int(year)]
        panels = (stage["effects"] if effects is None else effects)[arm]
        intensity = number(row["intensity_g_co2e_kwh"])
        require(intensity == spec["grids"][grid], "Annual grid intensity mismatch")
        expected = number(row["tailpipe_mt"]) + 1e-3 * number(row["grid_twh"]) * intensity
        require(math.isclose(number(row["operational_mt"]), expected, abs_tol=1e-14), "Operational carbon mismatch")
        totals[arm, grid, ev] += number(row["operational_mt"])
        lower = upper = observed = 0.
        for active, shares, adoption, eta in activity[int(year)]:
            f = fraction((adoption if adoption is not None else spec["fleets"])[ev])
            costs = []
            for regime, km in zip(REGIMES, active):
                point = panels["pooled"] if "pooled" in panels else panels[regime]
                grams = (1-f)*point["ice_pc_g_km"] + point["ice_nonpc_g_km"]
                costs.append(km * 1e-12 * (grams + intensity*f*point["bev_kwh_km"]/eta))
            observed += sum(v*w for v, w in zip(costs, shares))
            choices = [(1-v["omega_obs"])*costs[0] + v["omega_obs"]*costs[1] for v in vertices.values()]
            lower += min(choices)
            upper += max(choices)
        for field, total in (("cumulative_mt", totals[arm, grid, ev]), ("operational_mt", observed),
                             ("exposure_min_mt", lower), ("exposure_max_mt", upper)):
            require(math.isclose(number(row[field]), total, rel_tol=1e-11, abs_tol=1e-14),
                    f"Stage 4 {field} mismatch for {arm}/{grid}/{ev}/{year}")


def climate(data, focal, macro, time_bins=None):
    stage = data["stage4_ledger"]
    annual, roots = data["stage4_pathways"], stage["breakeven"]
    require(stage["verdict"] == "PASS", "Incomplete Stage 4")
    require(stage["focal_arm"] == focal, "Stage 1C and Stage 4 focal controllers differ")
    if "stage0b_exposure" in data:
        require(exposure_vertices(data["stage0b_exposure"])[0] == stage["exposure_vertices"],
                "Stage 0B exposures differ from the Stage 4 ledger")
    require(indexed(roots, "strategy", "exposure").keys() ==
            set(itertools.product(stage["effects"], stage["exposure_vertices"])), "Incomplete break-even ledger")
    params = stage["parameters"]
    grids, fleets = list(params["world_g_co2_kwh"]), list(params["bev_fraction"])
    expected = set(itertools.product(stage["effects"], grids, fleets, map(str, YEARS)))
    boundaries = [stage]
    if "system_boundary_sensitivity" in stage:
        boundaries.append(stage["system_boundary_sensitivity"])
    require(len(annual) == sum(b["pathway_rows"] for b in boundaries), "Incomplete Stage 4")
    contrasts = []
    for result in boundaries:
        name = result["boundary"]
        cells = indexed([r for r in annual if r["boundary"] == name], "strategy", "grid", "ev", "year")
        require(cells.keys() == expected and len(cells) == result["pathway_rows"], "Stage 4 pathway identities differ")
        reconcile_pathways(stage, cells, effects=result["effects"])
        for row in result["paired_contrasts"]:
            key = row["grid"], row["ev"], str(max(YEARS))
            delta = (number(cells[(row["treatment"], *key)]["cumulative_mt"])
                     - number(cells[(focal, *key)]["cumulative_mt"]))
            require(row["comparator"] == focal and math.isclose(delta, row["delta_cumulative_2050_mt"], abs_tol=1e-14),
                    "Paired contrast differs from matched 2050 totals")
            contrasts.append(dict(boundary=name, **row, displayed=row["treatment"] == "grg_h_v8",
                                  delta_kt=1000*delta, ci025_kt=1000*row["ci025_mt"], ci975_kt=1000*row["ci975_mt"]))
    hamburg = data.get("stage0b_hamburg")
    fig = Figure(5, "Metropolitan adaptation and the carbon balance   ·   " + arm_name(focal),
                 (1, 1, 1, .85) if hamburg or time_bins else (1, 1, 1))
    basis = ("per billion untreated catchment vehicle-km annually, equal city weights"
             if len(boundaries) == 2 and stage["basis"].startswith("per billion") else stage["basis"])
    fig.fig.supxlabel("Pathways " + basis, fontsize=7)
    ax = metropolitan_panel(fig, 0, "Additive contributions", macro)
    faces = [INK if flag(r["paired_loop_converged"]) else "white" for r in macro]
    for i, key in enumerate(("delta_i_kg", "network_kg", "rerouting_kg", "departure_mode_kg")):
        x = values(macro, key)
        ax.bar(i, fmean(x), width=.62, color=COLORS[i], alpha=.72)
        ax.scatter(i + np.linspace(-.1, .1, len(x)), x, s=9, facecolors=faces, edgecolors=INK)
    ax.set_xticks(range(4), ["Isolated", "Network", "Rerouting", "Timing\nand mode"], linespacing=1.4)
    reference(ax)
    obs = [dict(exposure=name, **v) for name, v in stage["exposure_vertices"].items()]
    ax = fig.panel(1, "Observed pressure proxies", obs, "Vulnerable share (%)")
    ax.barh(range(len(obs)), values(obs, "omega_obs") * 100, color=BLUE, height=.6)
    ax.set_yticks(range(len(obs)), [r["exposure"].replace("nyc/", "").title() for r in obs])
    panel = [r for r in annual if r["strategy"] == focal and r["boundary"] == stage["boundary"]]
    paths = indexed(panel, "grid", "ev", "year")
    labels = [ev.split("_")[0].capitalize() + " EV" for ev in fleets]
    ax = fig.panel(2, "Annual catchment change  ·  APS\nShading spans STEPS, APS and NZE", annual,
                   "Year", "ΔCO₂e (kt per year)")
    reference(ax)
    for j, ev in enumerate(fleets):
        y = np.array([[number(paths[g, ev, str(year)]["operational_mt"]) for year in YEARS] for g in grids]) * 1000
        ax.fill_between(YEARS, y.min(axis=0), y.max(axis=0), color=COLORS[j], alpha=.28)
        ax.plot(YEARS, y[grids.index("APS_announced")], color=COLORS[j], ls=("--", "-", ":")[j], label=labels[j])
    legend(ax, 3)

    ax = fig.panel(3, "Cumulative GRG-H − GlidePath\n2025–2050  ·  paired 95% intervals", contrasts,
                   "STEPS, APS, NZE within each group", "ΔCO₂e (kt)")
    reference(ax)
    x = np.arange(len(fleets)) * (len(grids) + 1)
    shown = indexed([r for r in contrasts if r["displayed"]], "boundary", "ev", "grid")
    ax.axvspan(x[1]-1.65, x[1]+1.65, color="#EDF2F6", zorder=-1)
    for i, result in enumerate(boundaries):
        name = result["boundary"]
        rows = [shown[name, ev, g] for ev in fleets for g in grids]
        pos = (x[:, None] + np.arange(len(grids)) - 1).ravel() + (i-(len(boundaries)-1)/2)*.38
        color = BLUE if name == "catchment" else RED
        lo, hi = (values(rows, key) for key in ("ci025_kt", "ci975_kt"))
        ax.vlines(pos, lo, hi, lw=.85, color=color)
        ax.plot(pos, lo, "_", pos, hi, "_", color=color, ms=3, mew=.7)
        ax.scatter(pos, values(rows, "delta_kt"), color=color, marker=("o", "D")[i], s=10,
                   label=name.capitalize(), zorder=3)
    ax.set_xticks(x, labels)
    legend(ax)

    power = [r for r in panel if r["grid"] == "APS_announced"]
    ax = fig.panel(4, "Signed grid electricity", power, "Year", "ΔElectricity (GWh per year)")
    reference(ax)
    for j, ev in enumerate(fleets):
        series = sorted([r for r in power if r["ev"] == ev], key=lambda r: r["year"])
        ax.plot(YEARS, 1000*values(series, "grid_twh"), color=COLORS[j], ls=("--", "-", ":")[j], label=labels[j])
    legend(ax, 3)
    ax = fig.panel(5, "Break-even share", roots, "Vulnerable share (%)")
    levels = groupby(roots, "strategy")
    observed = values(roots, "omega_obs") * 100
    ax.axvspan(min(observed), max(observed), color=SKY, alpha=.2)
    labels = []
    has_plug_in = False
    for i, (arm, group) in enumerate(levels.items()):
        r = group[0]
        if not r["n_identified"]:
            labels.append(arm_name(arm) + " (undefined)")
            continue
        labels.append(f"{arm_name(arm)} ({100*r['n_identified']/r['n_draws']:.0f}% id.)")
        ax.plot(100*np.array([r["omega_star_ci025"], r["omega_star_ci975"]]), [i, i], color=INK, lw=1.4)
        median, = ax.plot(100*r["omega_star_median"], i, "o", color=RED, ms=4, zorder=5)
        if r.get("plug_in_omega_star") is not None:
            plug_in, = ax.plot(100*r["plug_in_omega_star"], i, "D", mfc="white", mec=BLUE, ms=3.5, zorder=4)
            if not has_plug_in:
                median.set_label("Cond. median")
                plug_in.set_label("Plug-in")
                has_plug_in = True
    if has_plug_in:
        legend(ax, 2)
    ax.update_datalim([(min(observed), 0), (max(observed), len(levels)-1)])
    ax.set_yticks(range(len(levels)), labels)
    ax.margins(y=.12)
    if time_bins:
        time_course(fig, 6 if hamburg else 3, data, time_bins, wide=not hamburg)
    if hamburg:
        model = hamburg["hazard_sensitivity"]["nonlinear_bins_0_10s"]
        bins = []
        for interval, b in model["bins"].items():
            n, ends = (number(b[k]) for k in ("n_risk", "n_events"))
            require(0 <= ends <= n, "Invalid Hamburg green-ending counts")
            bins.append(dict(request_gap_s=interval, n_risk=n, n_events=ends,
                             hazard=ends/n if n else None, covered_days=hamburg["covered_days"]))
        require(sum(values(bins, "n_risk")) == model["n_risk"] > 0
                and sum(values(bins, "n_events")) == model["n_events"], "Inconsistent Hamburg hazard totals")
        ax = fig.panel(7 if time_bins else 3, "Hamburg green-ending hazard", bins,
                       "Time since last positive detector occupancy (s)", "Green ends in 1 s (%)", wide=not time_bins)
        ax.plot(range(len(bins)), [100*r["hazard"] if r["n_risk"] else np.nan for r in bins],
                "o-", ms=3, color=GREEN)
        ax.set_xticks(range(len(bins)), [r["request_gap_s"].replace(">=", "≥") for r in bins])
    return fig


def deployment_panel(fig, summary):
    """Pair each network total with the sum for the same deployment mask."""
    policies = summary["policies"]
    n = policies[BASE]["n_eligible"]
    sum_key = f"isolated_sum_{n}_kg"
    rows = []
    for arm, trials in summary.get("simultaneous", {}).items():
        for name, key in (("unconditional_all", arm + "_everywhere"), ("certified_simultaneous", "certified_" + arm)):
            if name not in trials:
                continue
            trial = trials[name]
            policy = policies.get(key, {})
            isolated = number(trial["sum_isolated_deltas_kg"])
            simultaneous = number(trial["system_co2_delta_kg"])
            gap = number(trial["non_additivity_gap_kg"])
            require(math.isclose(simultaneous - isolated, gap, abs_tol=1e-8),
                    f"Inconsistent non-additivity gap for {key}")
            row = dict(policy=key, strategy=arm, configuration=name, n_eligible=n,
                       n_deployed=trial["n_deployed"], covered_vkt_share=policy.get("covered_vkt_share"),
                       isolated_mean_kg=isolated/n, **{sum_key: isolated},
                       simultaneous_total_kg=simultaneous, non_additivity_gap_kg=gap)
            for prefix, metric in (("isolated_sum", "sum_isolated_deltas_kg"),
                                   ("simultaneous_total", "system_co2_delta_kg"),
                                   ("non_additivity_gap", "non_additivity_gap_kg")):
                lo, hi = trial["paired_seed_ci95"][metric]
                row[prefix + "_ci025_kg"], row[prefix + "_ci975_kg"] = lo, hi
            row["non_additivity_gap_ci95_kg"] = json.dumps(trial["paired_seed_ci95"]["non_additivity_gap_kg"])
            rows.append(row)
    if not rows:
        # Isolated-only ledgers have no matched network trial.
        rows = [dict(policy=k, n_eligible=n, covered_vkt_share=p["covered_vkt_share"],
                     isolated_mean_kg=p["system_co2_delta_kg"],
                     **{sum_key: n * p["system_co2_delta_kg"]}) for k, p in policies.items()]
        ax = fig.panel(2, "Network  ·  sum of isolated effects", rows,
                       "Eligible distance covered (%)", "System ΔCO₂ (kg)")
        ax.scatter(100*values(rows, "covered_vkt_share"), values(rows, sum_key), s=17, color=BLUE)
        reference(ax)
        return

    ax = fig.panel(2, f"Network  ·  {n}-corridor totals and 95% CIs", rows,
                   "All sites (left)  ·  Certified subset (right)", "System ΔCO₂ (kg, asinh)")
    arms = list(groupby(rows, "strategy"))
    centers = np.array([arms.index(r["strategy"]) for r in rows])
    certified = np.array([r["configuration"] == "certified_simultaneous" for r in rows])
    x = centers + np.where(certified, .21, -.21)
    reference(ax)
    for i in range(1, len(arms)):
        ax.axvline(i-.5, color="#CCD4DA", lw=.6, zorder=0)
    for mask, offset, key, prefix, marker, color, label in (
            (~certified, -.075, sum_key, "isolated_sum", "o", BLUE, "All sites, isolated"),
            (certified, -.075, sum_key, "isolated_sum", "D", GREEN, "Certified (isol.)"),
            (np.ones(len(rows), bool), .075, "simultaneous_total_kg", "simultaneous_total", "^", RED, "Simultaneous")):
        positions = x[mask] + offset
        lower, upper = (values(rows, prefix + suffix)[mask] for suffix in ("_ci025_kg", "_ci975_kg"))
        ax.vlines(positions, lower, upper, color=color, lw=.8, alpha=.8)
        ax.plot(positions, lower, "_", positions, upper, "_", color=color, ms=3, mew=.7)
        ax.scatter(positions, values(rows, key)[mask], color=color, marker=marker, s=14, zorder=3, label=label)
    ax.set_yscale("asinh", linear_width=100)
    ticks = [v for v in (-5000, -1000, -200, 0, 200, 1000, 5000, 20000)
             if ax.get_ylim()[0] <= v <= ax.get_ylim()[1]]
    ax.set_yticks(ticks, [f"{v:,}".replace("-", "−") for v in ticks])
    ax.minorticks_off()
    ax.set_xticks(range(len(arms)), ["GlidePath" if a == "glidepath_ead_v8" else arm_name(a) for a in arms])
    legend(ax, 2)


def framework(data):
    from matplotlib.patches import Rectangle
    fig = Figure(6, "Network-level verification of eco-driving strategies", (1, 1, .85, .45))
    metrics = {"ice_fuel_g": "ICE fuel", "ice_co2_g": "ICE CO₂", "bev_gross_wh": "BEV gross",
               "bev_regen_wh": "BEV regen", "bev_net_wh": "BEV net"}
    rows = []
    for c in data["fastsim"]["comparisons"]:
        require(metrics.keys() <= c.keys(), "Incomplete ICE or BEV comparison")
        for key in metrics:
            x, y = number(c[key]["sumo_delta"]), number(c[key]["fastsim_delta"])
            agree = bool(np.sign(x) == np.sign(y))
            require(agree == flag(c[key].get("sign_concordant", agree)), "FASTSim sign mismatch")
            rows.append(dict(cycle=c["cycle"], metric=key, sumo_delta=x, fastsim_delta=y,
                             sign_concordant=agree, spread=abs(x-y)))
    # Scale each metric identically across models and cycles so grams and Wh share one sign plot.
    for group in groupby(rows, "metric").values():
        scale = max(max(abs(r["sumo_delta"]), abs(r["fastsim_delta"])) for r in group)
        for r in group:
            r["scale"] = scale or 1.
    agreed = sum(r["sign_concordant"] for r in rows)
    ax = fig.panel(0, f"Vehicle  ·  drive-cycle signs agree in {agreed}/{len(rows)}", rows,
                   "SUMO (Δ / metric maximum)", "FASTSim (Δ / metric maximum)")
    for i, (key, label) in enumerate(metrics.items()):
        subset = [r for r in rows if r["metric"] == key]
        scale = values(subset, "scale")
        ax.scatter(values(subset, "sumo_delta")/scale, values(subset, "fastsim_delta")/scale,
                   color=COLORS[i], marker=("o", "s", "^", "D", "x")[i], label=label, s=19)
    for row in rows:
        if not row["sign_concordant"]:
            ax.plot(row["sumo_delta"]/row["scale"], row["fastsim_delta"]/row["scale"],
                    "o", ms=9, mfc="none", mec=RED, mew=1.2)
    reference(ax)
    reference(ax, True)
    legend(ax, 3)
    sites = data["stage2c_table"]
    ax = fig.panel(1, "Infrastructure  ·  service and storage", sites, "Upper load index", "Completed demand (%)")
    for i, (decision, label) in enumerate(((False, "Withheld"), (True, "Eligible"))):
        sub = [r for r in sites if flag(r["certified"]) == decision and r["R_upper95"] not in ("", None)]
        ax.scatter(values(sub, "R_upper95"), 100*values(sub, "cdr"), s=11, color=(RED, BLUE)[i], label=label, alpha=.7)
    legend(ax)
    deployment_panel(fig, data["stage2c_summary"])
    effects = [dict(strategy=arm, regime=k, **v) for arm, panel in data["stage4_ledger"]["effects"].items()
               for k, v in panel.items()]
    ax = fig.panel(3, "Climate  ·  paired regime responses", effects, "Fuel vehicle ΔCO₂ (g/km)", "Battery change (Wh/km)")
    for i, k in enumerate(REGIMES):
        ax.scatter([], [], s=17, color=COLORS[i], label=k.title())
    for j, (arm, group) in enumerate(groupby(effects, "strategy").items()):
        x, y = values(group, "ice_g_km"), 1000*values(group, "bev_kwh_km")
        ax.plot(x, y, lw=.65, color="#ADBCC6", zorder=1)
        marker = ("o", "D", "^", "s", "v", "P")[j]
        ax.scatter(x, y, s=18, marker=marker, color=[COLORS[REGIMES.index(r["regime"])] for r in group])
        label = "GlidePath" if arm == "glidepath_ead_v8" else arm_name(arm)
        ax.scatter([], [], s=16, marker=marker, color=INK, label=label)
    reference(ax)
    reference(ax, True)
    legend(ax, 3 if len(effects) == 8 else 2)
    rules = [dict(regime="Stable and supported", action="Verify for deployment", criterion="Confirm service and carbon benefits"),
             dict(regime="Near the boundary", action="Guard and monitor", criterion="Protect discharge and receiving space"),
             dict(regime="Overloaded or unsupported", action="Withhold", criterion="Reassess operating conditions")]
    ax = fig.panel(2, "Proposed operating decisions", rules, wide=True)
    ax.set_axis_off()
    for i, r in enumerate(rules):
        y = .81 - i*.31
        color = (GREEN, GOLD, RED)[i]
        ax.add_patch(Rectangle((0, y-.12), 1, .25, color=color, alpha=.11, transform=ax.transAxes))
        for x, k in zip((.02, .34, .59), ("regime", "action", "criterion")):
            ax.text(x, y, r[k], va="center", weight="bold" if k == "action" else "normal")
    steps = ["Measure", "Predict", "Intervene", "Verify system outcomes", "Update eligibility"]
    ax = fig.panel(3, "Feedback from complete-system observations", [dict(step=s) for s in steps], wide=True)
    ax.set_axis_off()
    positions = (.07, .235, .405, .63, .895)
    for x, step in zip(positions, steps):
        ax.text(x, .68, step, ha="center", va="center", weight="bold", color=BLUE, transform=ax.transAxes)
    for x in (.155, .32, .488, .775):
        ax.annotate("", (x+.023, .68), (x-.023, .68), xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color=INK))
    ax.plot([positions[-1], positions[-1], positions[0]], [.48, .2, .2], transform=ax.transAxes, color=GREEN)
    ax.annotate("", (positions[0], .53), (positions[0], .18), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="->", color=GREEN))
    return fig


def build_figures(args):
    """Map JSON keys to paths for stage1b_summary, stage1b_runs (CSV), stage1c_summary,
    stage2ab_summary, stage2c_summary, stage2c_table (CSV), stage3a_summary,
    stage3a_series (15-min CSV), stage3b_summary, stage4_ledger, stage4_pathways
    (CSV) and fastsim. Optional stage0b_exposure, stage2a_hysteresis and links
    records supply original exposures, cycle traces and x0,y0,x1,y1 (metres), delta_kg.
    Optional basemap uses those coordinates with layer. stage2a_surface_grid is
    STAGE2A_SURFACE_GRID.csv (read automatically beside the phase summary).
    stage0b_ngsim accepts audited crossing CSV or queued trajectories (vehicle_id,
    crossing_time_s, t_s, distance_m signed from the line). stage1c_trajectories
    adds corridor_id, seed and strategy for paired simulated tracks. stage1b_mfd
    takes a native run or its mfd_30s_series with corridor_id, seed and strategy.
    stage2c_predictions supplies the native site-level certification decisions.
    stage1c_detectors takes a native phase trace or run JSON. stage0b_hamburg
    takes hamburg_summary.json with the request-gap counts.
    """
    import matplotlib as mpl

    manifest = read_json(args.inputs_json)
    data = {k: ledger(args.inputs_json.parent / path) for k, path in manifest.items()}
    grid = (args.inputs_json.parent / manifest["stage2ab_summary"]).with_name("STAGE2A_SURFACE_GRID.csv")
    if "stage2a_surface_grid" not in data and grid.exists():
        data["stage2a_surface_grid"] = ledger(grid)
    pairs = tournament(data["stage1b_summary"], data["stage1b_runs"])
    one, two = data["stage1b_summary"], data["stage2c_summary"]
    predictions = data.get("stage2c_predictions", {})
    masks = certified_masks(two, data["stage2c_table"], predictions)
    s1b_root = native_root(args.inputs_json.parent / manifest["stage1b_summary"], one["corridors"])
    s2c_root = native_root(args.inputs_json.parent / manifest["stage2c_summary"], masks["grg_v8"])
    s1b_receipt = verify_native_co2(s1b_root, one, runs=data["stage1b_runs"])
    s2c_receipt = verify_native_co2(s2c_root, two, data["stage2c_table"], seeds=predictions.get("seeds"))
    causal = data["stage1c_summary"]
    focal = causal["focal_arm"]
    macro, series = metropolitan(data, focal)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out_dir) as tmp, mpl.rc_context(STYLE):
        root = Path(tmp)
        cross_scale(data, pairs, focal, macro, series).save(root)
        mechanism(causal, data.get("stage1c_detectors"), data.get("stage1c_trajectories")).save(root)
        boundary(data, focal).save(root)
        local_control(data, pairs).save(root)
        climate(data, focal, macro, series).save(root)
        framework(data).save(root)
        for path in root.iterdir():
            path.replace(args.out_dir / path.name)
    return dict(verdict="FIGURES_BUILT", native_verification=dict(stage1b=s1b_receipt, stage2c=s2c_receipt))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, func, required, optional=()):
        sub = commands.add_parser(name, description=func.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        for arg in (*required, *optional):
            sub.add_argument("--" + arg, type=Path, required=arg in required)
        sub.set_defaults(func=func)
        return sub

    calc = command("compute-sustainability-ledger", compute,
                   ("stage0b-exposure", "stage1b-summary", "stage3b-summary", "out-dir"),
                   ("stage1b-root", "stage1b-runs", "stage1c-summary", "stage2c-summary", "stage2c-table", "stage2c-predictions",
                    "stage2c-root", "stage3a-summary", "stage3b-electrification", "stage3b-exposure"))
    calc.add_argument("--n-draws", type=int, default=10000)
    calc.add_argument("--seed", type=int, default=20261229)
    verify = command("verify-fastsim-drive-cycles", verify_drive_cycles, ("out-dir",))
    verify.add_argument("--hbefa-map", "--hbefa42-map", type=Path)
    command("build-source-data-and-figures", build_figures, ("inputs-json", "out-dir"))
    command("audit-manuscript-claims", audit_claims, ("manuscript-md", "ledger-map-json", "out-json"))
    args = parser.parse_args(argv)
    try:
        if args.func is verify_drive_cycles:
            result = verify_drive_cycles(args.hbefa_map)
            write_json(args.out_dir / "STAGE4_FASTSIM_VERIFICATION.json", result)
        else:
            result = args.func(args)
            if args.func is audit_claims:
                write_json(args.out_json, result)
    except (ValueError, LookupError, TypeError, OSError, ImportError, ArithmeticError, subprocess.CalledProcessError) as exc:
        result = dict(verdict="INTEGRITY_HOLD", reason=str(exc))
        if args.func is compute:
            write_json(args.out_dir / SUSTAINABILITY, result)
    print(result["verdict"], result.get("reason", ""))
    return int(result["verdict"] in ("INTEGRITY_HOLD", "AUDIT_FAIL", "DIRECTIONAL_DISAGREEMENT"))


if __name__ == "__main__":
    raise SystemExit(main())
