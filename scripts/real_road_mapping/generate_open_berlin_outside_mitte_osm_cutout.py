from __future__ import annotations

import argparse
import csv
import http.client
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from pyproj import Transformer


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_QUEUE = (
    ROOT
    / "05_experiment_runs"
    / "phase3_open_berlin_outside_mitte_cutout_queue_v1"
    / "outside_mitte_cutout_queue_v1.csv"
)
DEFAULT_ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an OSM-derived SUMO cutout for an outside-Mitte Open Berlin candidate.")
    parser.add_argument("--candidate-link-id", required=True)
    parser.add_argument("--queue", type=Path, default=DEFAULT_QUEUE)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--netconvert", default="netconvert")
    parser.add_argument("--endpoints", default=",".join(DEFAULT_ENDPOINTS))
    parser.add_argument(
        "--radius-override-m",
        type=float,
        default=None,
        help="Optional bbox radius override for lighter local OSM micro-window prototypes.",
    )
    parser.add_argument(
        "--overpass-maxsize",
        default="1073741824",
        help="Overpass maxsize value; set to 0 to omit maxsize from the query header.",
    )
    parser.add_argument("--rerun-download", action="store_true")
    parser.add_argument("--rerun-netconvert", action="store_true")
    args = parser.parse_args()

    candidate = read_candidate(args.queue, args.candidate_link_id)
    candidate_safe = safe_id(args.candidate_link_id)
    output_dir = args.output_dir
    osm_dir = output_dir / "osm"
    sumo_dir = output_dir / "sumo"
    plain_dir = sumo_dir / "plain"
    logs_dir = output_dir / "logs"
    for directory in (osm_dir, sumo_dir, plain_dir, logs_dir):
        directory.mkdir(parents=True, exist_ok=True)

    osm_file = osm_dir / f"{candidate_safe}_osm_bbox.osm.xml"
    query_file = logs_dir / "overpass_query.ql"
    net_file = sumo_dir / f"{candidate_safe}_osm_derived.net.xml"
    plain_prefix = plain_dir / f"{candidate_safe}_osm_derived"
    log_file = logs_dir / "netconvert_osm_derived.log"

    radius_used_m = args.radius_override_m if args.radius_override_m is not None else float(candidate["recommended_cutout_radius_m"])
    bbox_wgs84 = bbox_wgs84_from_candidate(candidate, args.radius_override_m)
    query = overpass_query(bbox_wgs84, args.overpass_maxsize)
    query_file.write_text(query, encoding="utf-8")

    if args.rerun_download or not osm_file.exists():
        download_overpass(query, osm_file, logs_dir, parse_endpoints(args.endpoints))
    if args.rerun_netconvert or not net_file.exists():
        run_netconvert(args.netconvert, osm_file, net_file, plain_prefix, log_file)

    report_path = output_dir / f"OSM_DERIVED_CUTOUT_{candidate_safe}_GENERATION_REPORT.md"
    write_report(report_path, candidate, bbox_wgs84, radius_used_m, osm_file, net_file, query_file, log_file)

    print(f"candidate={args.candidate_link_id}")
    print(f"osm_file={osm_file}")
    print(f"net_file={net_file}")
    print(f"bbox_wgs84={','.join(f'{value:.8f}' for value in bbox_wgs84)}")
    print(f"output={output_dir}")


def read_candidate(path: Path, link_id: str) -> dict[str, str]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row["matsim_link_id"] == link_id:
                return row
    raise RuntimeError(f"Candidate {link_id} not found in {path}")


def bbox_wgs84_from_candidate(row: dict[str, str], radius_override_m: float | None = None) -> tuple[float, float, float, float]:
    x = float(row["midpoint_x"])
    y = float(row["midpoint_y"])
    radius = radius_override_m if radius_override_m is not None else float(row["recommended_cutout_radius_m"])
    xmin, ymin, xmax, ymax = x - radius, y - radius, x + radius, y + radius
    transformer = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)
    lon_min, lat_min = transformer.transform(xmin, ymin)
    lon_max, lat_max = transformer.transform(xmax, ymax)
    return (min(lat_min, lat_max), min(lon_min, lon_max), max(lat_min, lat_max), max(lon_min, lon_max))


def overpass_query(bbox: tuple[float, float, float, float], maxsize: str = "1073741824") -> str:
    south, west, north, east = bbox
    box = f"{south:.8f},{west:.8f},{north:.8f},{east:.8f}"
    header = "[out:xml][timeout:240];" if maxsize in ("", "0", "none", "None") else f"[out:xml][timeout:240][maxsize:{maxsize}];"
    return "\n".join(
        [
            header,
            "(",
            f'  way["highway"]({box});',
            f'  node["highway"]({box});',
            f'  relation["restriction"]({box});',
            ");",
            "(._;>;);",
            "out body;",
            "",
        ]
    )


def parse_endpoints(value: str) -> list[str]:
    endpoints = [item.strip() for item in value.split(",") if item.strip()]
    return endpoints or list(DEFAULT_ENDPOINTS)


def download_overpass(query: str, target: Path, logs_dir: Path, endpoints: list[str]) -> None:
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    errors = []
    for endpoint in endpoints:
        request = urllib.request.Request(
            endpoint,
            data=data,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/xml,text/xml,*/*",
                "User-Agent": "Nature-Emissions-OpenBerlin-SUMO-cutout/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                payload = response.read()
            if len(payload) < 1000 or b"<osm" not in payload[:500]:
                raise RuntimeError(f"Unexpected Overpass response length={len(payload)}")
            target.write_bytes(payload)
            (logs_dir / "overpass_endpoint_used.txt").write_text(endpoint + "\n", encoding="utf-8")
            return
        except urllib.error.HTTPError as exc:
            try:
                body = exc.read().decode("utf-8", errors="replace")[:1000]
            except Exception:
                body = ""
            errors.append(f"{endpoint}: HTTP {exc.code} {exc.reason}; body={body}")
        except (urllib.error.URLError, TimeoutError, RuntimeError, http.client.RemoteDisconnected) as exc:
            errors.append(f"{endpoint}: {exc}")
    (logs_dir / "overpass_download_errors.txt").write_text("\n".join(errors) + "\n", encoding="utf-8")
    raise RuntimeError("All Overpass endpoints failed; see overpass_download_errors.txt")


def run_netconvert(netconvert: str, osm_file: Path, net_file: Path, plain_prefix: Path, log_file: Path) -> None:
    command = [
        netconvert,
        "--osm-files",
        str(osm_file),
        "--output-file",
        str(net_file),
        "--plain-output-prefix",
        str(plain_prefix),
        "--proj.utm",
        "--geometry.remove",
        "--roundabouts.guess",
        "--tls.guess",
        "--tls.join",
        "--tls.guess-signals",
        "--ramps.guess",
        "--keep-edges.by-vclass",
        "passenger",
        "--remove-edges.isolated",
        "--junctions.join",
        "--osm.lane-access",
        "--osm.bike-access",
        "--osm.turn-lanes",
    ]
    with log_file.open("w", encoding="utf-8") as log:
        log.write("command: " + " ".join(command) + "\n\n")
        completed = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"netconvert failed with exit code {completed.returncode}; see {log_file}")


def write_report(
    path: Path,
    candidate: dict[str, str],
    bbox_wgs84: tuple[float, float, float, float],
    radius_used_m: float,
    osm_file: Path,
    net_file: Path,
    query_file: Path,
    log_file: Path,
) -> None:
    lines = [
        f"# OSM-Derived Cutout {candidate['matsim_link_id']} Generation Report",
        "",
        "Status: OSM bbox downloaded and converted to a SUMO network. Geometry parity and route-gate QA must still be run.",
        "",
        f"- candidate: `{candidate['candidate_id']}` / `{candidate['matsim_link_id']}`",
        f"- type/name: `{candidate['bottleneck_type']}` / `{candidate.get('name', '')}`",
        f"- WGS84 bbox south,west,north,east: `{','.join(f'{value:.8f}' for value in bbox_wgs84)}`",
        f"- recommended radius: `{candidate['recommended_cutout_radius_m']} m`",
        f"- radius used: `{radius_used_m:.1f} m`",
        f"- OSM source: `{relative(osm_file)}`",
        f"- SUMO net: `{relative(net_file)}`",
        f"- Overpass query: `{relative(query_file)}`",
        f"- netconvert log: `{relative(log_file)}`",
        "",
        "Next gate: run OSM parity QA against the Open Berlin MATSim target link, then map the selected route slice to OSM/SUMO route gates.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def safe_id(value: str) -> str:
    return value.replace("#", "_").replace("-", "m")


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


if __name__ == "__main__":
    main()
