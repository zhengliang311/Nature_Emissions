from __future__ import annotations

import argparse
from pathlib import Path

import osmium


ROOT = Path(__file__).resolve().parents[2]


class NodeInBboxCollector(osmium.SimpleHandler):
    def __init__(self, west: float, south: float, east: float, north: float) -> None:
        super().__init__()
        self.west = west
        self.south = south
        self.east = east
        self.north = north
        self.node_ids: set[int] = set()
        self.nodes_seen = 0

    def node(self, node: osmium.osm.Node) -> None:
        self.nodes_seen += 1
        if not node.location.valid():
            return
        lon = node.location.lon
        lat = node.location.lat
        if self.west <= lon <= self.east and self.south <= lat <= self.north:
            self.node_ids.add(node.id)


class WayCollector(osmium.SimpleHandler):
    def __init__(self, node_ids_in_bbox: set[int]) -> None:
        super().__init__()
        self.node_ids_in_bbox = node_ids_in_bbox
        self.way_ids: set[int] = set()
        self.required_node_ids: set[int] = set()
        self.highway_ways_seen = 0

    def way(self, way: osmium.osm.Way) -> None:
        if "highway" not in way.tags:
            return
        self.highway_ways_seen += 1
        refs = [node.ref for node in way.nodes]
        if any(ref in self.node_ids_in_bbox for ref in refs):
            self.way_ids.add(way.id)
            self.required_node_ids.update(refs)


class OsmXmlWriter(osmium.SimpleHandler):
    def __init__(self, output: Path, required_node_ids: set[int], way_ids: set[int]) -> None:
        super().__init__()
        self.writer = osmium.SimpleWriter(str(output))
        self.required_node_ids = required_node_ids
        self.way_ids = way_ids
        self.nodes_written = 0
        self.ways_written = 0
        self.relations_written = 0

    def node(self, node: osmium.osm.Node) -> None:
        if node.id in self.required_node_ids:
            self.writer.add_node(node)
            self.nodes_written += 1

    def way(self, way: osmium.osm.Way) -> None:
        if way.id in self.way_ids:
            self.writer.add_way(way)
            self.ways_written += 1

    def relation(self, relation: osmium.osm.Relation) -> None:
        if relation.tags.get("type") != "restriction":
            return
        for member in relation.members:
            if member.type == "w" and member.ref in self.way_ids:
                self.writer.add_relation(relation)
                self.relations_written += 1
                return

    def close(self) -> None:
        self.writer.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract a highway-focused OSM XML bbox from a Geofabrik PBF file.")
    parser.add_argument("--pbf", type=Path, required=True)
    parser.add_argument("--bbox", required=True, help="west,south,east,north in WGS84 degrees")
    parser.add_argument("--output-osm", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    west, south, east, north = parse_bbox(args.bbox)
    pbf = resolve(args.pbf)
    output_osm = resolve(args.output_osm)
    report = resolve(args.report)
    output_osm.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)

    node_collector = NodeInBboxCollector(west, south, east, north)
    node_collector.apply_file(str(pbf), locations=True)

    way_collector = WayCollector(node_collector.node_ids)
    way_collector.apply_file(str(pbf), locations=False)

    writer = OsmXmlWriter(output_osm, way_collector.required_node_ids, way_collector.way_ids)
    writer.apply_file(str(pbf), locations=True)
    writer.close()

    lines = [
        "# PBF Bbox Extraction Report",
        "",
        f"- source PBF: `{relative(pbf)}`",
        f"- bbox west,south,east,north: `{west:.8f},{south:.8f},{east:.8f},{north:.8f}`",
        f"- nodes seen: `{node_collector.nodes_seen}`",
        f"- nodes inside bbox: `{len(node_collector.node_ids)}`",
        f"- highway ways seen: `{way_collector.highway_ways_seen}`",
        f"- selected highway ways: `{len(way_collector.way_ids)}`",
        f"- required way nodes: `{len(way_collector.required_node_ids)}`",
        f"- nodes written: `{writer.nodes_written}`",
        f"- ways written: `{writer.ways_written}`",
        f"- restriction relations written: `{writer.relations_written}`",
        f"- output OSM XML: `{relative(output_osm)}`",
        "",
        "Interpretation: this local extraction replaces fragile public Overpass requests with a reproducible Geofabrik-PBF based asset gate. The extracted XML is a highway-focused bbox input for SUMO `netconvert`; geometry and route-gate QA still decide whether the generated cutout is usable.",
    ]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"output_osm={output_osm}")
    print(f"selected_highway_ways={len(way_collector.way_ids)}")
    print(f"nodes_written={writer.nodes_written}")
    print(f"ways_written={writer.ways_written}")
    print(f"relations_written={writer.relations_written}")


def parse_bbox(value: str) -> tuple[float, float, float, float]:
    parts = [float(item.strip()) for item in value.split(",")]
    if len(parts) != 4:
        raise ValueError("--bbox must contain west,south,east,north")
    west, south, east, north = parts
    if not (west < east and south < north):
        raise ValueError(f"Invalid bbox ordering: {value}")
    return west, south, east, north


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


if __name__ == "__main__":
    main()
