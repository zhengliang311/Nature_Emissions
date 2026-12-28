"""Project MATSim corridor endpoints onto a known continuous SUMO route path."""

import argparse
import csv
import json
from pathlib import Path

from pyproj import CRS, Transformer
from sumolib import geomhelper


PATH_EDGES = ("328426208#0", "23851917#0", "60333313", "82654055#0", "60333311#1", "289966097")
LINKS = ("328426208#0", "23851917#0", "23851922", "60333313", "60333311#0", "289966097")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--geometry-json", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.geometry_json.read_text(encoding="utf-8"))
    sumo, matsim = data["sumo"], data["matsim"]
    offset_x, offset_y = map(float, sumo["location"]["netOffset"].split(","))
    transform = Transformer.from_crs("EPSG:25832", CRS.from_user_input(sumo["location"]["projParameter"]), always_xy=True)
    path = []
    cumulative = 0.0
    for key in PATH_EDGES:
        edge = sumo["edges"][key]
        lane = edge["lanes"][0]
        shape = [tuple(map(float, value.split(","))) for value in lane["shape"].split()]
        path.append({"edge": key, "shape": shape, "length_m": float(lane["length"]), "prefix_m": cumulative})
        cumulative += float(lane["length"])
    pairs = {(c["from"], c["to"]) for c in sumo["connections"]}
    if not all((a, b) in pairs for a, b in zip(PATH_EDGES, PATH_EDGES[1:])):
        raise ValueError("The selected SUMO path is not continuously connected")

    def endpoint(node_id):
        node = matsim["nodes"][node_id]
        x, y = transform.transform(float(node["x"]), float(node["y"]))
        point = (x+offset_x, y+offset_y)
        distances = [geomhelper.distancePointToPolygon(point, edge["shape"]) for edge in path]
        index = min(range(len(path)), key=distances.__getitem__)
        segment = path[index]
        geometric_offset = geomhelper.polygonOffsetWithMinimumDistanceToPoint(point, segment["shape"])
        lane_offset = geometric_offset/geomhelper.polyLength(segment["shape"])*segment["length_m"]
        return index, lane_offset, distances[index], segment["prefix_m"]+lane_offset

    rows = []
    for key in LINKS:
        link = matsim["links"][key]
        start, start_pos, start_error, start_distance = endpoint(link["from"])
        end, end_pos, end_error, end_distance = endpoint(link["to"])
        rows.append({"matsim_link_id": key, "matsim_length_m": float(link["length"]),
                     "sumo_path_edges": " ".join(PATH_EDGES[start:end+1]),
                     "sumo_start_edge": PATH_EDGES[start], "sumo_start_position_m": start_pos,
                     "sumo_end_edge": PATH_EDGES[end], "sumo_end_position_m": end_pos,
                     "start_endpoint_distance_m": start_error, "end_endpoint_distance_m": end_error,
                     "sumo_external_path_length_m": end_distance-start_distance,
                     "forward_order": end_distance > start_distance})
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "candidate_link_path_bridge.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    note = {
        "matsim_crs": "EPSG:25832", "sumo_projection": sumo["location"]["projParameter"],
        "known_connected_path": PATH_EDGES,
        "boundary_rule": "Project shared MATSim nodes onto the continuous SUMO corridor, allowing partial edges.",
        "limitations": "External-path lengths exclude internal-junction distance. Lane-specific turns, "
                       "projected endpoints near junction centers and upstream boundary buffers require trajectory validation. "
                       "This candidate geometry mapping does not by itself authorize a capacity or cost transfer.",
    }
    (args.output_dir / "candidate_bridge_definition.json").write_text(json.dumps(note, indent=2), encoding="utf-8")
    for row in rows:
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
