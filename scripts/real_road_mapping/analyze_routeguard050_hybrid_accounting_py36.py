import argparse
import csv
import gzip
import math
import os
import re


CAR_CO2_G_PER_KM = 180.0
STOP_GO_EXCESS_CO2_G_PER_S = 0.12
ATTR_RE = re.compile(r'(\w+)="([^"]*)"')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--city-csv", required=True)
    parser.add_argument("--event-summary-csv", required=True)
    parser.add_argument("--micro-summary-csv", required=True)
    parser.add_argument("--mask-csv", required=True)
    parser.add_argument("--outside-intensity-benefit-pct", type=float, default=0.0)
    parser.add_argument("--suffix", default="routeguard050_v1")
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    output_root = resolve(root, args.output_root)
    city = read_csv(resolve(root, args.city_csv))[0]
    event_rows = [row for row in read_csv(resolve(root, args.event_summary_csv)) if row.get("event_kind") == "time_bin"]
    if not event_rows:
        raise SystemExit("No time_bin rows in event summary")
    micro_rows = dict((row["strategy_key"], row) for row in read_csv(resolve(root, args.micro_summary_csv)))
    mask_rows = read_csv(resolve(root, args.mask_csv))
    link_ids = sorted(set(row["matsim_link_id"] for row in mask_rows if row.get("matsim_link_id")))
    mask_scope = mask_rows[0].get("mask_scope", "corridor_micro_region") if mask_rows else "corridor_micro_region"
    begin_s = min(fnum(row["time_bin_begin_s"]) for row in event_rows)
    end_s = max(fnum(row["time_bin_end_s"]) for row in event_rows)

    baseline_dir = resolve(root, city["baseline_run_dir"])
    corrected_dir = resolve(root, city["corrected_run_dir"])
    baseline_mask = compute_mask_proxy("baseline", baseline_dir, link_ids, begin_s, end_s)
    corrected_mask = compute_mask_proxy("corrected", corrected_dir, link_ids, begin_s, end_s)

    human = micro_rows["human"]
    strategy_key = city["strategy_key"]
    strategy = micro_rows[strategy_key]

    baseline_city_g = fnum(city["baseline_tailpipe_proxy_g"])
    corrected_city_g = fnum(city["corrected_tailpipe_proxy_g"])
    city_delta_g = corrected_city_g - baseline_city_g

    baseline_sumo_g = scaled_micro_region_co2(human, baseline_mask["traversal_count"])
    corrected_sumo_g = scaled_micro_region_co2(strategy, corrected_mask["traversal_count"])
    sumo_delta_g = corrected_sumo_g - baseline_sumo_g
    mask_delta_g = corrected_mask["tailpipe_proxy_g"] - baseline_mask["tailpipe_proxy_g"]

    hybrid_baseline_g = baseline_city_g - baseline_mask["tailpipe_proxy_g"] + baseline_sumo_g
    hybrid_corrected_g = corrected_city_g - corrected_mask["tailpipe_proxy_g"] + corrected_sumo_g
    hybrid_delta_g = hybrid_corrected_g - hybrid_baseline_g
    hybrid_delta_pct = pct_delta(hybrid_delta_g, hybrid_baseline_g)

    corrected_outside_distance_proxy_g = max(
        0.0,
        fnum(city["corrected_car_distance_proxy_g"]) - corrected_mask["distance_proxy_g"],
    )
    outside_credit_g = corrected_outside_distance_proxy_g * args.outside_intensity_benefit_pct / 100.0
    hybrid_corrected_with_outside_g = hybrid_corrected_g - outside_credit_g
    hybrid_delta_with_outside_g = hybrid_corrected_with_outside_g - hybrid_baseline_g
    hybrid_delta_with_outside_pct = pct_delta(hybrid_delta_with_outside_g, hybrid_baseline_g)

    micro_delta_pct = fnum(city["micro_route_slice_delta_CO2_pct_vs_human"])
    micro_region_delta_pct = pct_value(fnum(strategy["micro_region_CO2_g"]), fnum(human["micro_region_CO2_g"]))

    row = {
        "strategy_key": strategy_key,
        "mask_scope": mask_scope,
        "matsim_link_ids": ";".join(link_ids),
        "time_window_begin_s": fmt(begin_s),
        "time_window_end_s": fmt(end_s),
        "city_proxy_delta_g": fmt(city_delta_g),
        "city_proxy_delta_pct": city["delta_tailpipe_proxy_pct"],
        "baseline_mask_traversals": str(baseline_mask["traversal_count"]),
        "corrected_mask_traversals": str(corrected_mask["traversal_count"]),
        "delta_mask_traversals": str(corrected_mask["traversal_count"] - baseline_mask["traversal_count"]),
        "baseline_mask_matsim_proxy_g": fmt(baseline_mask["tailpipe_proxy_g"]),
        "corrected_mask_matsim_proxy_g": fmt(corrected_mask["tailpipe_proxy_g"]),
        "delta_mask_matsim_proxy_g": fmt(mask_delta_g),
        "baseline_scaled_sumo_micro_region_CO2_g": fmt(baseline_sumo_g),
        "corrected_scaled_sumo_micro_region_CO2_g": fmt(corrected_sumo_g),
        "delta_scaled_sumo_micro_region_CO2_g": fmt(sumo_delta_g),
        "sumo_route_slice_delta_CO2_pct": city["micro_route_slice_delta_CO2_pct_vs_human"],
        "sumo_micro_region_delta_CO2_pct": fmt(micro_region_delta_pct),
        "hybrid_baseline_tailpipe_proxy_g": fmt(hybrid_baseline_g),
        "hybrid_corrected_tailpipe_proxy_g": fmt(hybrid_corrected_g),
        "hybrid_delta_tailpipe_proxy_g": fmt(hybrid_delta_g),
        "hybrid_delta_tailpipe_proxy_pct": fmt(hybrid_delta_pct),
        "hybrid_direction_without_outside_credit": classify(hybrid_delta_pct, micro_delta_pct),
        "outside_intensity_benefit_pct": fmt(args.outside_intensity_benefit_pct),
        "corrected_outside_distance_proxy_g": fmt(corrected_outside_distance_proxy_g),
        "outside_intensity_credit_g": fmt(outside_credit_g),
        "hybrid_corrected_with_outside_credit_g": fmt(hybrid_corrected_with_outside_g),
        "hybrid_delta_with_outside_credit_g": fmt(hybrid_delta_with_outside_g),
        "hybrid_delta_with_outside_credit_pct": fmt(hybrid_delta_with_outside_pct),
        "hybrid_direction_with_outside_credit": classify(hybrid_delta_with_outside_pct, micro_delta_pct),
        "decomposition_no_outside_credit_g": fmt(city_delta_g - mask_delta_g + sumo_delta_g),
        "method_note": "final-state events replay for corridor mask exposure; B3 20it city proxy retained",
    }

    mask_rows_out = [
        mask_proxy_to_row(strategy_key, baseline_mask, root),
        mask_proxy_to_row(strategy_key, corrected_mask, root),
    ]
    accounting_csv = os.path.join(output_root, "routeguard050_hybrid_accounting_%s.csv" % args.suffix)
    mask_csv = os.path.join(output_root, "routeguard050_hybrid_mask_proxy_%s.csv" % args.suffix)
    report = os.path.join(output_root, "ROUTEGUARD050_HYBRID_ACCOUNTING_%s_REPORT.md" % args.suffix.upper())
    write_csv(accounting_csv, [row])
    write_csv(mask_csv, mask_rows_out)
    write_report(report, row, accounting_csv, mask_csv)
    print("wrote", accounting_csv)
    print("wrote", mask_csv)
    print("wrote", report)
    print(row)


def compute_mask_proxy(run_label, run_dir, link_ids, begin_s, end_s):
    target_links = set(link_ids)
    links = read_target_links(os.path.join(run_dir, "berlin-v6.4.output_links.csv.gz"), target_links)
    missing = target_links - set(links)
    if missing:
        raise SystemExit("Missing target links in %s: %s" % (run_dir, sorted(missing)))
    events_path = os.path.join(run_dir, "berlin-v6.4.output_events.xml.gz")
    if not os.path.exists(events_path):
        raise SystemExit("Missing events file: %s" % events_path)

    proxy = {
        "run_label": run_label,
        "run_dir": run_dir,
        "link_ids": ";".join(link_ids),
        "window_begin_s": begin_s,
        "window_end_s": end_s,
        "modes": "car",
        "traversal_count": 0,
        "distance_km": 0.0,
        "travel_time_s": 0.0,
        "freeflow_time_s": 0.0,
        "moving_excess_time_s": 0.0,
        "distance_proxy_g": 0.0,
        "stop_go_proxy_g": 0.0,
        "tailpipe_proxy_g": 0.0,
    }
    mode_by_vehicle = {}
    enter_time_by_vehicle = {}
    with gzip.open(events_path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if "<event " not in line:
                continue
            time_s = fast_attr_float(line, "time")
            if time_s > end_s:
                break
            is_vehicle_enters = 'type="vehicle enters traffic"' in line
            touches_target = any(('link="%s"' % link_id) in line for link_id in target_links)
            if not is_vehicle_enters and not touches_target:
                continue
            attrs = attrs_from_line(line)
            event_type = attrs.get("type", "")
            vehicle = attrs.get("vehicle", "")
            if event_type == "vehicle enters traffic":
                mode = attrs.get("networkMode", "")
                if vehicle and mode == "car":
                    mode_by_vehicle[vehicle] = mode
                    link_id = attrs.get("link", "")
                    if link_id in target_links:
                        enter_time_by_vehicle[vehicle] = time_s
            elif event_type == "entered link":
                link_id = attrs.get("link", "")
                if link_id in target_links and mode_by_vehicle.get(vehicle) == "car":
                    enter_time_by_vehicle[vehicle] = time_s
            elif event_type == "left link":
                link_id = attrs.get("link", "")
                if link_id in target_links and mode_by_vehicle.get(vehicle) == "car":
                    enter_time = enter_time_by_vehicle.pop(vehicle, time_s)
                    add_traversal(proxy, links[link_id], enter_time, time_s)
            elif event_type == "vehicle leaves traffic":
                link_id = attrs.get("link", "")
                if link_id in target_links and mode_by_vehicle.get(vehicle) == "car":
                    enter_time = enter_time_by_vehicle.pop(vehicle, time_s)
                    add_traversal(proxy, links[link_id], enter_time, time_s)
                mode_by_vehicle.pop(vehicle, None)
    proxy["tailpipe_proxy_g"] = proxy["distance_proxy_g"] + proxy["stop_go_proxy_g"]
    return proxy


def add_traversal(proxy, link, enter_time, leave_time):
    if leave_time < proxy["window_begin_s"] or leave_time >= proxy["window_end_s"]:
        return
    travel_time_s = max(0.0, leave_time - enter_time)
    freeflow_time_s = link["length_m"] / link["freespeed_mps"] if link["freespeed_mps"] > 0 else 0.0
    moving_excess_s = max(0.0, travel_time_s - freeflow_time_s)
    distance_km = link["length_m"] / 1000.0
    proxy["traversal_count"] += 1
    proxy["distance_km"] += distance_km
    proxy["travel_time_s"] += travel_time_s
    proxy["freeflow_time_s"] += freeflow_time_s
    proxy["moving_excess_time_s"] += moving_excess_s
    proxy["distance_proxy_g"] += distance_km * CAR_CO2_G_PER_KM
    proxy["stop_go_proxy_g"] += moving_excess_s * STOP_GO_EXCESS_CO2_G_PER_S


def read_target_links(path, target_links):
    links = {}
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for row in reader:
            link_id = row.get("link", "")
            if link_id in target_links:
                links[link_id] = {
                    "length_m": fnum(row.get("length")),
                    "freespeed_mps": fnum(row.get("freespeed")),
                }
    return links


def attrs_from_line(line):
    return dict((m.group(1), m.group(2)) for m in ATTR_RE.finditer(line))


def fast_attr_float(line, attr):
    marker = '%s="' % attr
    start = line.find(marker)
    if start < 0:
        return math.nan
    start += len(marker)
    end = line.find('"', start)
    if end < 0:
        return math.nan
    return fnum(line[start:end])


def scaled_micro_region_co2(row, traversal_count):
    vehicle_count = fnum(row["vehicle_count"])
    if vehicle_count <= 0:
        return math.nan
    return fnum(row["micro_region_CO2_g"]) / vehicle_count * traversal_count


def mask_proxy_to_row(strategy_key, proxy, root):
    mean_travel = proxy["travel_time_s"] / proxy["traversal_count"] if proxy["traversal_count"] else 0.0
    mean_excess = proxy["moving_excess_time_s"] / proxy["traversal_count"] if proxy["traversal_count"] else 0.0
    return {
        "strategy_key": strategy_key,
        "run_label": proxy["run_label"],
        "run_dir": relpath(proxy["run_dir"], root),
        "link_ids": proxy["link_ids"],
        "time_window_begin_s": fmt(proxy["window_begin_s"]),
        "time_window_end_s": fmt(proxy["window_end_s"]),
        "modes": proxy["modes"],
        "traversal_count": str(proxy["traversal_count"]),
        "distance_km": fmt(proxy["distance_km"]),
        "travel_time_s": fmt(proxy["travel_time_s"]),
        "freeflow_time_s": fmt(proxy["freeflow_time_s"]),
        "moving_excess_time_s": fmt(proxy["moving_excess_time_s"]),
        "mean_travel_time_s": fmt(mean_travel),
        "mean_moving_excess_time_s": fmt(mean_excess),
        "distance_proxy_g": fmt(proxy["distance_proxy_g"]),
        "stop_go_proxy_g": fmt(proxy["stop_go_proxy_g"]),
        "tailpipe_proxy_g": fmt(proxy["tailpipe_proxy_g"]),
    }


def write_report(path, row, accounting_csv, mask_csv):
    lines = [
        "# Routeguard050 Hybrid Accounting",
        "",
        "Status: complete.",
        "",
        "## Purpose",
        "",
        "This server-side accounting run evaluates whether the completed B3 routeguard050 result crosses the preserved-benefit boundary after corridor SUMO micro-region replacement and optional outside-region intensity credit.",
        "",
        "It uses the B3 20-iteration city proxy, plus a 0-iteration final-state events replay to recover corridor-mask exposure without rerunning behavioral learning.",
        "",
        "## Result",
        "",
        "| scenario | city proxy % | mask traversals baseline/corrected | hybrid delta % | direction |",
        "|---|---:|---:|---:|---|",
        "| micro replacement only | {city_proxy_delta_pct} | {baseline_mask_traversals}/{corrected_mask_traversals} | {hybrid_delta_tailpipe_proxy_pct} | {hybrid_direction_without_outside_credit} |".format(**row),
        "| micro replacement + outside intensity credit | {city_proxy_delta_pct} | {baseline_mask_traversals}/{corrected_mask_traversals} | {hybrid_delta_with_outside_credit_pct} | {hybrid_direction_with_outside_credit} |".format(**row),
        "",
        "## Decomposition",
        "",
        "- city proxy delta g: `{city_proxy_delta_g}`",
        "- MATSim mask delta g removed: `{delta_mask_matsim_proxy_g}`",
        "- scaled SUMO micro-region delta g added: `{delta_scaled_sumo_micro_region_CO2_g}`",
        "- outside intensity benefit pct: `{outside_intensity_benefit_pct}`",
        "- outside intensity credit g: `{outside_intensity_credit_g}`",
        "",
        "## Interpretation",
        "",
        "The first line tests the replacement identity alone. The second line adds a deployment-accounting credit for the full-route mild-eco benefit outside the SUMO replacement mask. A preserved second line should be interpreted as a conditional deployment boundary, not as a universal eco-driving effect.",
        "",
        "## Files",
        "",
        "- accounting CSV: `%s`" % accounting_csv,
        "- mask proxy CSV: `%s`" % mask_csv,
    ]
    path_dir = os.path.dirname(path)
    if path_dir and not os.path.exists(path_dir):
        os.makedirs(path_dir)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines).format(**row) + "\n")


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    path_dir = os.path.dirname(path)
    if path_dir and not os.path.exists(path_dir):
        os.makedirs(path_dir)
    if not rows:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("")
        return
    fields = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def resolve(root, path):
    return path if os.path.isabs(path) else os.path.join(root, path)


def relpath(path, root):
    try:
        return os.path.relpath(path, root)
    except ValueError:
        return path


def fnum(value):
    if value is None or value == "":
        return 0.0
    return float(value)


def fmt(value):
    return "%.6f" % float(value)


def pct_delta(delta, baseline):
    baseline = fnum(baseline)
    return 0.0 if baseline == 0 else fnum(delta) / baseline * 100.0


def pct_value(value, baseline):
    baseline = fnum(baseline)
    return 0.0 if baseline == 0 else (fnum(value) - baseline) / baseline * 100.0


def classify(city_delta_pct, micro_delta_pct):
    if micro_delta_pct < 0 and city_delta_pct < 0:
        return "benefit_preserved"
    if micro_delta_pct < 0 and city_delta_pct > 0:
        return "benefit_reversed"
    if micro_delta_pct < 0 and abs(city_delta_pct) < 1e-9:
        return "near_break_even"
    if micro_delta_pct > 0 and city_delta_pct > 0:
        return "harm_preserved"
    return "mixed_or_neutral"


if __name__ == "__main__":
    main()
