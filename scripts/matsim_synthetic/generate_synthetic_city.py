"""Topology generator for the synthetic MATSim city.

The current implementation supports two safe milestones:

* dry-run topology checks with no writes;
* network/mapping generation without population, config or simulation runs.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import xml.etree.ElementTree as ET


@dataclass(frozen=True)
class ScenarioParams:
    scenario_id: str
    out: Path
    grid_size: int
    spacing_m: float
    agents: int
    seed: int
    modes: tuple[str, ...]
    write_variants: bool
    dry_run: bool
    write_network: bool
    write_scenario_skeleton: bool
    force: bool
    road_freespeed_mps: float = 13.89
    road_capacity_veh_h: float = 900.0
    road_lanes: int = 1
    bottleneck_capacity_factor: float = 0.65

    @property
    def signalized_min(self) -> int:
        return (self.grid_size - 9) // 2

    @property
    def signalized_max(self) -> int:
        return self.signalized_min + 8

    @property
    def micro_region_row(self) -> int:
        return self.grid_size // 2

    @property
    def micro_region_cols(self) -> range:
        center = self.grid_size // 2
        return range(center - 2, center + 3)


@dataclass(frozen=True)
class Node:
    node_id: str
    row: int
    col: int
    x: float
    y: float
    signalized: bool


@dataclass(frozen=True)
class Link:
    link_id: str
    from_node: str
    to_node: str
    from_row: int
    from_col: int
    to_row: int
    to_col: int
    length_m: float
    freespeed_mps: float
    capacity_veh_h: float
    permlanes: int
    modes: tuple[str, ...]
    role: str
    capacity_factor: float


@dataclass(frozen=True)
class Gate:
    gate_id: str
    gate_type: str
    link_id: str
    direction: str


@dataclass(frozen=True)
class Facility:
    facility_id: str
    facility_type: str
    node_id: str
    x: float
    y: float
    activities: tuple[str, ...]


@dataclass(frozen=True)
class Person:
    person_id: str
    home_facility_id: str
    work_facility_id: str
    initial_mode: str
    car_availability: str
    morning_departure_s: int
    evening_departure_s: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Synthetic MATSim grid topology generator."
    )
    parser.add_argument(
        "--scenario-id",
        default="synthetic_high_density_grid_v1",
        help="Synthetic scenario id.",
    )
    parser.add_argument(
        "--out",
        default="04_simulation_assets/matsim/synthetic_high_density_grid_v1",
        help="Planned output directory. Dry-run never creates it.",
    )
    parser.add_argument("--grid-size", type=int, default=15)
    parser.add_argument("--spacing-m", type=float, default=250.0)
    parser.add_argument("--agents", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=251920)
    parser.add_argument("--modes", default="car,pt,walk_bike")
    parser.add_argument("--write-variants", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Print topology counts and planned paths without writing files.",
    )
    mode.add_argument(
        "--write-network",
        action="store_true",
        help="Write only network.xml, mapping CSVs and manifests.",
    )
    mode.add_argument(
        "--write-scenario-skeleton",
        action="store_true",
        help="Write network, mapping, facilities, population, vehicles and draft config.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow overwriting generated network/mapping files in write mode.",
    )
    return parser.parse_args()


def build_params(args: argparse.Namespace) -> ScenarioParams:
    modes = tuple(mode.strip() for mode in args.modes.split(",") if mode.strip())
    params = ScenarioParams(
        scenario_id=args.scenario_id,
        out=Path(args.out),
        grid_size=args.grid_size,
        spacing_m=args.spacing_m,
        agents=args.agents,
        seed=args.seed,
        modes=modes,
        write_variants=args.write_variants,
        dry_run=args.dry_run,
        write_network=args.write_network,
        write_scenario_skeleton=args.write_scenario_skeleton,
        force=args.force,
    )
    validate_params(params)
    return params


def validate_params(params: ScenarioParams) -> None:
    if not params.dry_run and not params.write_network and not params.write_scenario_skeleton:
        raise SystemExit(
            "Choose --dry-run, --write-network or --write-scenario-skeleton. "
            "Simulation runs are not implemented here."
        )
    if params.grid_size < 9 or params.grid_size % 2 == 0:
        raise SystemExit("--grid-size must be an odd integer >= 9.")
    if params.spacing_m <= 0:
        raise SystemExit("--spacing-m must be positive.")
    if params.agents <= 0:
        raise SystemExit("--agents must be positive.")
    if "car" not in params.modes:
        raise SystemExit("--modes must include car for the first synthetic city.")


def node_id(row: int, col: int) -> str:
    return f"n_r{row}_c{col}"


def link_id(from_node: str, to_node: str) -> str:
    return f"l_{from_node}_{to_node}"


def build_grid_nodes(params: ScenarioParams) -> list[Node]:
    nodes: list[Node] = []
    for row in range(params.grid_size):
        for col in range(params.grid_size):
            signalized = (
                params.signalized_min <= row <= params.signalized_max
                and params.signalized_min <= col <= params.signalized_max
            )
            nodes.append(
                Node(
                    node_id=node_id(row, col),
                    row=row,
                    col=col,
                    x=col * params.spacing_m,
                    y=row * params.spacing_m,
                    signalized=signalized,
                )
            )
    return nodes


def build_grid_links(params: ScenarioParams, nodes: list[Node]) -> list[Link]:
    node_lookup = {(node.row, node.col): node for node in nodes}
    links: list[Link] = []
    for node in nodes:
        for d_row, d_col in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            to_row = node.row + d_row
            to_col = node.col + d_col
            if (to_row, to_col) not in node_lookup:
                continue
            target = node_lookup[(to_row, to_col)]
            role, capacity_factor = classify_link(params, node, target)
            links.append(
                Link(
                    link_id=link_id(node.node_id, target.node_id),
                    from_node=node.node_id,
                    to_node=target.node_id,
                    from_row=node.row,
                    from_col=node.col,
                    to_row=target.row,
                    to_col=target.col,
                    length_m=params.spacing_m,
                    freespeed_mps=params.road_freespeed_mps,
                    capacity_veh_h=params.road_capacity_veh_h * capacity_factor,
                    permlanes=params.road_lanes,
                    modes=("car",),
                    role=role,
                    capacity_factor=capacity_factor,
                )
            )
    return links


def classify_link(params: ScenarioParams, from_node: Node, to_node: Node) -> tuple[str, float]:
    from_inside = is_micro_region_node(params, from_node.row, from_node.col)
    to_inside = is_micro_region_node(params, to_node.row, to_node.col)

    if is_primary_bottleneck(params, from_node, to_node):
        return "bottleneck", params.bottleneck_capacity_factor
    if from_inside and to_inside:
        return "micro_internal", 1.0
    if not from_inside and to_inside:
        return "micro_entry", 1.0
    if from_inside and not to_inside:
        return "micro_exit", 1.0
    return "road", 1.0


def is_micro_region_node(params: ScenarioParams, row: int, col: int) -> bool:
    return row == params.micro_region_row and col in params.micro_region_cols


def is_primary_bottleneck(params: ScenarioParams, from_node: Node, to_node: Node) -> bool:
    center = params.grid_size // 2
    return (
        from_node.row == params.micro_region_row
        and to_node.row == params.micro_region_row
        and from_node.col in (center - 1, center)
        and to_node.col == from_node.col + 1
    )


def mark_micro_region(params: ScenarioParams, links: list[Link]) -> tuple[list[Link], list[Gate]]:
    micro_links = [link for link in links if link.role.startswith("micro_") or link.role == "bottleneck"]
    gates: list[Gate] = []
    for link in micro_links:
        if link.role == "micro_entry":
            gates.append(
                Gate(
                    gate_id=f"gate_entry_{link.link_id}",
                    gate_type="entry",
                    link_id=link.link_id,
                    direction=link_direction(link),
                )
            )
        elif link.role == "micro_exit":
            gates.append(
                Gate(
                    gate_id=f"gate_exit_{link.link_id}",
                    gate_type="exit",
                    link_id=link.link_id,
                    direction=link_direction(link),
                )
            )
    return micro_links, gates


def link_direction(link: Link) -> str:
    if link.to_col > link.from_col:
        return "eastbound"
    if link.to_col < link.from_col:
        return "westbound"
    if link.to_row > link.from_row:
        return "northbound"
    return "southbound"


def planned_outputs(params: ScenarioParams) -> list[str]:
    base = params.out
    paths = [
        base / "inputs" / "network.xml",
        base / "inputs" / "population.xml",
        base / "inputs" / "facilities.xml",
        base / "inputs" / "vehicles.xml",
        base / "inputs" / "transitSchedule.xml",
        base / "inputs" / "transitVehicles.xml",
        base / "inputs" / "config.xml",
        base / "manifests" / "scenario_manifest.md",
        base / "manifests" / "generation_parameters.json",
        base / "manifests" / "validation_report.md",
        base / "mapping" / "micro_region_links.csv",
        base / "mapping" / "boundary_gates.csv",
        base / "mapping" / "bottleneck_links.csv",
        base / "placeholders" / "micro_feedback_placeholder.csv",
    ]
    if params.write_variants:
        paths.extend(
            [
                base / "variants" / "behavior_B0_no_feedback.config.xml",
                base / "variants" / "behavior_B1_route_only.config.xml",
                base / "variants" / "behavior_B2_route_departure.config.xml",
                base / "variants" / "behavior_B3_full_behavior.config.xml",
            ]
        )
    return [str(path) for path in paths]


def generated_network_outputs(params: ScenarioParams) -> list[Path]:
    base = params.out
    return [
        base / "inputs" / "network.xml",
        base / "mapping" / "micro_region_links.csv",
        base / "mapping" / "boundary_gates.csv",
        base / "mapping" / "bottleneck_links.csv",
        base / "manifests" / "scenario_manifest.md",
        base / "manifests" / "generation_parameters.json",
        base / "manifests" / "validation_report.md",
    ]


def generated_scenario_outputs(params: ScenarioParams) -> list[Path]:
    base = params.out
    outputs = [
        base / "inputs" / "network.xml",
        base / "inputs" / "facilities.xml",
        base / "inputs" / "population.xml",
        base / "inputs" / "vehicles.xml",
        base / "inputs" / "config.xml",
        base / "mapping" / "micro_region_links.csv",
        base / "mapping" / "boundary_gates.csv",
        base / "mapping" / "bottleneck_links.csv",
        base / "manifests" / "scenario_manifest.md",
        base / "manifests" / "generation_parameters.json",
        base / "manifests" / "validation_report.md",
    ]
    if params.write_variants:
        outputs.extend(variant_config_path(params, variant) for variant in behavior_variants())
    return outputs


def behavior_variants() -> list[dict[str, str]]:
    return [
        {
            "id": "B0_no_feedback",
            "file": "behavior_B0_no_feedback.config.xml",
            "routeChoice": "off",
            "departureTimeChoice": "off",
            "modeChoice": "off",
            "experimentUse": "E18_no_behavior_feedback",
        },
        {
            "id": "B1_route_only",
            "file": "behavior_B1_route_only.config.xml",
            "routeChoice": "on",
            "departureTimeChoice": "off",
            "modeChoice": "off",
            "experimentUse": "E19_route_feedback_decomposition",
        },
        {
            "id": "B2_route_departure",
            "file": "behavior_B2_route_departure.config.xml",
            "routeChoice": "on",
            "departureTimeChoice": "on",
            "modeChoice": "off",
            "experimentUse": "intermediate_route_departure_feedback",
        },
        {
            "id": "B3_full_behavior",
            "file": "behavior_B3_full_behavior.config.xml",
            "routeChoice": "on",
            "departureTimeChoice": "on",
            "modeChoice": "on",
            "experimentUse": "E20_full_feedback_decomposition",
        },
    ]


def variant_config_path(params: ScenarioParams, variant: dict[str, str]) -> Path:
    return params.out / "variants" / variant["file"]


def validate_topology(params: ScenarioParams, nodes: list[Node], links: list[Link]) -> None:
    expected_nodes = params.grid_size * params.grid_size
    expected_links = 4 * params.grid_size * (params.grid_size - 1)
    signalized = [node for node in nodes if node.signalized]
    expected_signalized = 81 if params.grid_size == 15 else 9 * 9
    if len(nodes) != expected_nodes:
        raise SystemExit(f"Node count mismatch: got {len(nodes)}, expected {expected_nodes}.")
    if len(links) != expected_links:
        raise SystemExit(f"Link count mismatch: got {len(links)}, expected {expected_links}.")
    if len(signalized) != expected_signalized:
        raise SystemExit(
            f"Signalized count mismatch: got {len(signalized)}, expected {expected_signalized}."
        )


def dry_run_report(
    params: ScenarioParams,
    nodes: list[Node],
    links: list[Link],
    micro_links: list[Link],
    gates: list[Gate],
) -> str:
    signalized_count = sum(1 for node in nodes if node.signalized)
    bottleneck_links = [link for link in links if link.role == "bottleneck"]
    entry_gates = [gate for gate in gates if gate.gate_type == "entry"]
    exit_gates = [gate for gate in gates if gate.gate_type == "exit"]
    role_counts = count_by_role(links)

    lines = [
        "Synthetic MATSim city dry-run",
        f"scenario_id: {params.scenario_id}",
        f"grid_size: {params.grid_size}",
        f"spacing_m: {params.spacing_m:g}",
        f"seed: {params.seed}",
        f"agents: {params.agents}",
        f"modes: {','.join(params.modes)}",
        f"nodes: {len(nodes)}",
        f"directed_links: {len(links)}",
        f"signalized_candidate_nodes: {signalized_count}",
        f"micro_region_id: central_bottleneck_corridor",
        f"micro_region_row: {params.micro_region_row}",
        f"micro_region_cols: {params.micro_region_cols.start}..{params.micro_region_cols.stop - 1}",
        f"micro_region_links: {len(micro_links)}",
        f"bottleneck_links: {len(bottleneck_links)}",
        f"entry_gates: {len(entry_gates)}",
        f"exit_gates: {len(exit_gates)}",
        "link_roles:",
    ]
    for role in sorted(role_counts):
        lines.append(f"  {role}: {role_counts[role]}")
    lines.extend(
        [
            "planned_outputs:",
            *[f"  {path}" for path in planned_outputs(params)],
            "will_write: false",
        ]
    )
    return "\n".join(lines)


def count_by_role(links: list[Link]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for link in links:
        counts[link.role] = counts.get(link.role, 0) + 1
    return counts


def build_facilities(params: ScenarioParams, nodes: list[Node]) -> list[Facility]:
    node_lookup = {(node.row, node.col): node for node in nodes}
    specs: list[tuple[str, range, range, tuple[str, ...]]] = [
        ("home_west", range(2, 13), range(0, 4), ("home",)),
        ("home_east", range(2, 13), range(11, 15), ("home",)),
        ("work_cbd", range(5, 10), range(5, 10), ("work",)),
        ("work_secondary_north", range(11, 15), range(4, 11), ("work",)),
        ("work_secondary_south", range(0, 4), range(4, 11), ("work",)),
        ("transit_access", range(params.micro_region_row, params.micro_region_row + 1), range(0, 15), ("transit_access",)),
        ("transit_access", range(0, 15), range(params.grid_size // 2, params.grid_size // 2 + 1), ("transit_access",)),
    ]

    facilities: list[Facility] = []
    seen: set[tuple[str, str]] = set()
    for facility_type, rows, cols, activities in specs:
        local_index = 0
        for row in rows:
            for col in cols:
                node = node_lookup[(row, col)]
                key = (facility_type, node.node_id)
                if key in seen:
                    continue
                seen.add(key)
                facilities.append(
                    Facility(
                        facility_id=f"fac_{facility_type}_r{row}_c{col}_{local_index:03d}",
                        facility_type=facility_type,
                        node_id=node.node_id,
                        x=node.x,
                        y=node.y,
                        activities=activities,
                    )
                )
                local_index += 1
    return facilities


def build_population(params: ScenarioParams, facilities: list[Facility]) -> list[Person]:
    rng = random.Random(params.seed)
    home_facilities = [
        facility for facility in facilities if facility.facility_type in {"home_west", "home_east"}
    ]
    work_facilities = [
        facility
        for facility in facilities
        if facility.facility_type in {"work_cbd", "work_secondary_north", "work_secondary_south"}
    ]
    home_weights = [0.45 if facility.facility_type == "home_west" else 0.25 for facility in home_facilities]
    work_weights = [
        {
            "work_cbd": 0.60,
            "work_secondary_north": 0.20,
            "work_secondary_south": 0.20,
        }[facility.facility_type]
        for facility in work_facilities
    ]

    people: list[Person] = []
    for index in range(params.agents):
        home = rng.choices(home_facilities, weights=home_weights, k=1)[0]
        work = rng.choices(work_facilities, weights=work_weights, k=1)[0]
        mode = sample_initial_mode(params, rng)
        people.append(
            Person(
                person_id=f"p_{index + 1:06d}",
                home_facility_id=home.facility_id,
                work_facility_id=work.facility_id,
                initial_mode=mode,
                car_availability="always" if mode == "car" else "sometimes",
                morning_departure_s=clipped_normal_seconds(rng, 8 * 3600, 30 * 60, 6.5 * 3600, 9.5 * 3600),
                evening_departure_s=clipped_normal_seconds(rng, 17.5 * 3600, 45 * 60, 15.5 * 3600, 19.5 * 3600),
            )
        )
    return people


def sample_initial_mode(params: ScenarioParams, rng: random.Random) -> str:
    base_weights = {"car": 0.70, "pt": 0.20, "walk_bike": 0.10}
    weights = [base_weights.get(mode, 0.05) for mode in params.modes]
    return rng.choices(list(params.modes), weights=weights, k=1)[0]


def clipped_normal_seconds(
    rng: random.Random, mean_s: float, std_s: float, min_s: float, max_s: float
) -> int:
    value = rng.gauss(mean_s, std_s)
    return int(max(min_s, min(max_s, value)))


def seconds_to_time(seconds: int) -> str:
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def write_network_package(
    params: ScenarioParams,
    nodes: list[Node],
    links: list[Link],
    micro_links: list[Link],
    gates: list[Gate],
) -> list[Path]:
    outputs = generated_network_outputs(params)
    ensure_safe_write(params, outputs)
    for directory in {
        params.out / "inputs",
        params.out / "mapping",
        params.out / "manifests",
    }:
        directory.mkdir(parents=True, exist_ok=True)

    network_path = params.out / "inputs" / "network.xml"
    write_network_xml(network_path, nodes, links)
    write_micro_region_links_csv(params.out / "mapping" / "micro_region_links.csv", micro_links)
    write_boundary_gates_csv(params.out / "mapping" / "boundary_gates.csv", gates)
    write_bottleneck_links_csv(params.out / "mapping" / "bottleneck_links.csv", links, nodes)
    write_generation_parameters(params, nodes, links, micro_links, gates)
    write_scenario_manifest(params, nodes, links, micro_links, gates)
    validation_lines = validate_written_network_package(params, nodes, links, micro_links, gates)
    write_validation_report(params.out / "manifests" / "validation_report.md", validation_lines)
    return outputs


def write_scenario_skeleton_package(
    params: ScenarioParams,
    nodes: list[Node],
    links: list[Link],
    micro_links: list[Link],
    gates: list[Gate],
) -> list[Path]:
    facilities = build_facilities(params, nodes)
    people = build_population(params, facilities)
    outputs = generated_scenario_outputs(params)
    ensure_safe_write(params, outputs)
    for directory in {
        params.out / "inputs",
        params.out / "mapping",
        params.out / "manifests",
        params.out / "variants",
    }:
        directory.mkdir(parents=True, exist_ok=True)

    write_network_xml(params.out / "inputs" / "network.xml", nodes, links)
    write_micro_region_links_csv(params.out / "mapping" / "micro_region_links.csv", micro_links)
    write_boundary_gates_csv(params.out / "mapping" / "boundary_gates.csv", gates)
    write_bottleneck_links_csv(params.out / "mapping" / "bottleneck_links.csv", links, nodes)
    write_facilities_xml(params.out / "inputs" / "facilities.xml", facilities)
    write_population_xml(params.out / "inputs" / "population.xml", people, facilities)
    write_vehicles_xml(params.out / "inputs" / "vehicles.xml")
    write_config_xml(params.out / "inputs" / "config.xml", params, behavior_variants()[0])
    if params.write_variants:
        write_behavior_variant_configs(params)
    write_generation_parameters(params, nodes, links, micro_links, gates, facilities, people)
    write_scenario_manifest(params, nodes, links, micro_links, gates, facilities, people)
    validation_lines = validate_written_scenario_skeleton(
        params, nodes, links, micro_links, gates, facilities, people
    )
    write_validation_report(params.out / "manifests" / "validation_report.md", validation_lines)
    return outputs


def ensure_safe_write(params: ScenarioParams, outputs: list[Path]) -> None:
    if params.dry_run:
        return
    existing = [path for path in outputs if path.exists()]
    if existing and not params.force:
        formatted = "\n".join(f"  {path}" for path in existing)
        raise SystemExit(
            "Generated files already exist. Re-run with --force to overwrite:\n" + formatted
        )


def write_network_xml(path: Path, nodes: list[Node], links: list[Link]) -> None:
    network_el = ET.Element("network")
    nodes_el = ET.SubElement(network_el, "nodes")
    for node in nodes:
        ET.SubElement(
            nodes_el,
            "node",
            {
                "id": node.node_id,
                "x": f"{node.x:.1f}",
                "y": f"{node.y:.1f}",
            },
        )

    links_el = ET.SubElement(network_el, "links", {"capperiod": "01:00:00"})
    for link in links:
        ET.SubElement(
            links_el,
            "link",
            {
                "id": link.link_id,
                "from": link.from_node,
                "to": link.to_node,
                "length": f"{link.length_m:.1f}",
                "freespeed": f"{link.freespeed_mps:.2f}",
                "capacity": f"{link.capacity_veh_h:.1f}",
                "permlanes": str(link.permlanes),
                "modes": ",".join(link.modes),
            },
        )

    tree = ET.ElementTree(network_el)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def write_facilities_xml(path: Path, facilities: list[Facility]) -> None:
    facilities_el = ET.Element("facilities")
    for facility in facilities:
        facility_el = ET.SubElement(
            facilities_el,
            "facility",
            {
                "id": facility.facility_id,
                "x": f"{facility.x:.1f}",
                "y": f"{facility.y:.1f}",
                "linkId": "",
            },
        )
        for activity in facility.activities:
            ET.SubElement(facility_el, "activity", {"type": activity})
    write_xml(path, facilities_el)


def write_population_xml(path: Path, people: list[Person], facilities: list[Facility]) -> None:
    facility_by_id = {facility.facility_id: facility for facility in facilities}
    population_el = ET.Element("population")
    for person in people:
        home = facility_by_id[person.home_facility_id]
        work = facility_by_id[person.work_facility_id]
        person_el = ET.SubElement(
            population_el,
            "person",
            {
                "id": person.person_id,
                "home_facility_id": person.home_facility_id,
                "work_facility_id": person.work_facility_id,
                "initial_mode": person.initial_mode,
                "car_availability": person.car_availability,
            },
        )
        plan_el = ET.SubElement(person_el, "plan", {"selected": "yes"})
        ET.SubElement(
            plan_el,
            "act",
            {
                "type": "home",
                "facility": home.facility_id,
                "x": f"{home.x:.1f}",
                "y": f"{home.y:.1f}",
                "end_time": seconds_to_time(person.morning_departure_s),
            },
        )
        ET.SubElement(plan_el, "leg", {"mode": person.initial_mode})
        ET.SubElement(
            plan_el,
            "act",
            {
                "type": "work",
                "facility": work.facility_id,
                "x": f"{work.x:.1f}",
                "y": f"{work.y:.1f}",
                "end_time": seconds_to_time(person.evening_departure_s),
            },
        )
        ET.SubElement(plan_el, "leg", {"mode": person.initial_mode})
        ET.SubElement(
            plan_el,
            "act",
            {
                "type": "home",
                "facility": home.facility_id,
                "x": f"{home.x:.1f}",
                "y": f"{home.y:.1f}",
            },
        )
    write_xml(path, population_el)


def write_vehicles_xml(path: Path) -> None:
    vehicles_el = ET.Element("vehicles")
    ET.SubElement(
        vehicles_el,
        "vehicleType",
        {
            "id": "car_default",
            "networkMode": "car",
            "description": "Synthetic baseline car type; microscopic dynamics are handled by SUMO later.",
        },
    )
    ET.SubElement(
        vehicles_el,
        "vehicleType",
        {
            "id": "pt_bus_default",
            "networkMode": "pt",
            "description": "Placeholder abstract PT vehicle type; no transit schedule generated yet.",
        },
    )
    write_xml(path, vehicles_el)


def write_config_xml(path: Path, params: ScenarioParams, variant: dict[str, str]) -> None:
    config_el = ET.Element("config")
    ET.SubElement(
        config_el,
        "note",
    ).text = "Draft skeleton only. XML-parse checked, not MATSim-runtime validated."
    input_el = ET.SubElement(config_el, "module", {"name": "inputFiles"})
    for name, value in {
        "networkFile": "inputs/network.xml",
        "plansFile": "inputs/population.xml",
        "facilitiesFile": "inputs/facilities.xml",
        "vehiclesFile": "inputs/vehicles.xml",
    }.items():
        ET.SubElement(input_el, "param", {"name": name, "value": value})

    controller_el = ET.SubElement(config_el, "module", {"name": "controller"})
    ET.SubElement(
        controller_el,
        "param",
        {
            "name": "outputDirectory",
            "value": f"05_experiment_runs/phase2_synthetic_city_smoke/runs/{variant['id']}/",
        },
    )
    ET.SubElement(controller_el, "param", {"name": "firstIteration", "value": "0"})
    ET.SubElement(controller_el, "param", {"name": "lastIteration", "value": "0"})

    qsim_el = ET.SubElement(config_el, "module", {"name": "qsim"})
    ET.SubElement(qsim_el, "param", {"name": "startTime", "value": "00:00:00"})
    ET.SubElement(qsim_el, "param", {"name": "endTime", "value": "24:00:00"})
    ET.SubElement(qsim_el, "param", {"name": "flowCapacityFactor", "value": "1.0"})
    ET.SubElement(qsim_el, "param", {"name": "storageCapacityFactor", "value": "1.0"})

    strategy_el = ET.SubElement(config_el, "module", {"name": "strategy"})
    ET.SubElement(strategy_el, "param", {"name": "behaviorVariant", "value": variant["id"]})
    ET.SubElement(strategy_el, "param", {"name": "routeChoice", "value": variant["routeChoice"]})
    ET.SubElement(
        strategy_el,
        "param",
        {"name": "departureTimeChoice", "value": variant["departureTimeChoice"]},
    )
    ET.SubElement(strategy_el, "param", {"name": "modeChoice", "value": variant["modeChoice"]})
    ET.SubElement(strategy_el, "param", {"name": "experimentUse", "value": variant["experimentUse"]})

    metadata_el = ET.SubElement(config_el, "module", {"name": "syntheticMetadata"})
    ET.SubElement(metadata_el, "param", {"name": "scenarioId", "value": params.scenario_id})
    ET.SubElement(metadata_el, "param", {"name": "agents", "value": str(params.agents)})
    ET.SubElement(metadata_el, "param", {"name": "modes", "value": ",".join(params.modes)})
    ET.SubElement(metadata_el, "param", {"name": "matSimRunPerformed", "value": "false"})
    write_xml(path, config_el)


def write_behavior_variant_configs(params: ScenarioParams) -> None:
    for variant in behavior_variants():
        write_config_xml(variant_config_path(params, variant), params, variant)


def write_xml(path: Path, root: ET.Element) -> None:
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def write_micro_region_links_csv(path: Path, micro_links: list[Link]) -> None:
    rows = []
    for link in micro_links:
        rows.append(
            {
                "micro_region_id": "central_bottleneck_corridor",
                "matsim_link_id": link.link_id,
                "role": mapping_role(link.role),
                "direction": link_direction(link),
            }
        )
    write_csv(path, ["micro_region_id", "matsim_link_id", "role", "direction"], rows)


def write_boundary_gates_csv(path: Path, gates: list[Gate]) -> None:
    rows = [
        {
            "gate_id": gate.gate_id,
            "micro_region_id": "central_bottleneck_corridor",
            "gate_type": gate.gate_type,
            "matsim_link_id": gate.link_id,
            "direction": gate.direction,
            "paired_sumo_edge_id": "",
        }
        for gate in gates
    ]
    write_csv(
        path,
        [
            "gate_id",
            "micro_region_id",
            "gate_type",
            "matsim_link_id",
            "direction",
            "paired_sumo_edge_id",
        ],
        rows,
    )


def write_bottleneck_links_csv(path: Path, links: list[Link], nodes: list[Node]) -> None:
    node_by_id = {node.node_id: node for node in nodes}
    rows = []
    for link in links:
        if link.role != "bottleneck":
            continue
        downstream = node_by_id[link.to_node]
        rows.append(
            {
                "bottleneck_id": "bn_central_eastbound",
                "matsim_link_id": link.link_id,
                "capacity_factor": f"{link.capacity_factor:.2f}",
                "signalized_downstream_node": "yes" if downstream.signalized else "no",
            }
        )
    write_csv(
        path,
        ["bottleneck_id", "matsim_link_id", "capacity_factor", "signalized_downstream_node"],
        rows,
    )


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def mapping_role(role: str) -> str:
    return {
        "micro_internal": "internal",
        "micro_entry": "upstream_approach",
        "micro_exit": "downstream_exit",
        "bottleneck": "bottleneck",
    }.get(role, role)


def write_generation_parameters(
    params: ScenarioParams,
    nodes: list[Node],
    links: list[Link],
    micro_links: list[Link],
    gates: list[Gate],
    facilities: list[Facility] | None = None,
    people: list[Person] | None = None,
) -> None:
    facilities = facilities or []
    people = people or []
    generated_scope = (
        "scenario_skeleton_without_runtime_validation"
        if people
        else "network_and_mapping_only"
    )
    data = {
        "scenario_id": params.scenario_id,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "grid_size": params.grid_size,
        "spacing_m": params.spacing_m,
        "agents_planned": params.agents,
        "seed": params.seed,
        "modes": list(params.modes),
        "road_freespeed_mps": params.road_freespeed_mps,
        "road_capacity_veh_h": params.road_capacity_veh_h,
        "road_lanes": params.road_lanes,
        "bottleneck_capacity_factor": params.bottleneck_capacity_factor,
        "counts": {
            "nodes": len(nodes),
            "directed_links": len(links),
            "signalized_candidate_nodes": sum(1 for node in nodes if node.signalized),
            "micro_region_links": len(micro_links),
            "entry_gates": sum(1 for gate in gates if gate.gate_type == "entry"),
            "exit_gates": sum(1 for gate in gates if gate.gate_type == "exit"),
            "facilities": len(facilities),
            "persons": len(people),
        },
        "link_roles": count_by_role(links),
        "behavior_variants": [variant["id"] for variant in behavior_variants()]
        if params.write_variants
        else [],
        "generated_scope": generated_scope,
        "mat_sim_run_performed": False,
    }
    path = params.out / "manifests" / "generation_parameters.json"
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def write_scenario_manifest(
    params: ScenarioParams,
    nodes: list[Node],
    links: list[Link],
    micro_links: list[Link],
    gates: list[Gate],
    facilities: list[Facility] | None = None,
    people: list[Person] | None = None,
) -> None:
    facilities = facilities or []
    people = people or []
    scenario_skeleton = bool(people)
    generated_files = (
        generated_scenario_outputs(params)
        if scenario_skeleton
        else generated_network_outputs(params)
    )
    status = (
        "scenario skeleton generated. No MATSim run or runtime validation exists yet."
        if scenario_skeleton
        else "network and mapping skeleton generated only. No population, config or MATSim run exists yet."
    )
    scope_lines = (
        [
            "- Generated files include network, facilities, population, vehicles, draft config, mapping CSVs and manifests.",
            "- `config.xml` is XML-parse checked but not MATSim-runtime validated.",
            "- Transit schedule is not generated in this milestone.",
            "- B0-B3 behavior configs are generated only when `--write-variants` is used.",
        ]
        if scenario_skeleton
        else [
            "- Generated files are limited to `network.xml`, mapping CSVs and manifests.",
            "- Feedback values, population, facilities, vehicles, transit and behavior configs are not generated in this milestone.",
        ]
    )
    lines = [
        f"# {params.scenario_id} Manifest",
        "",
        f"Status: {status}",
        "",
        "## Scope",
        "",
        "- Synthetic scenario, not Berlin.",
        *scope_lines,
        "",
        "## Counts",
        "",
        f"- Nodes: {len(nodes)}",
        f"- Directed links: {len(links)}",
        f"- Signalized candidate nodes: {sum(1 for node in nodes if node.signalized)}",
        f"- Micro-region links: {len(micro_links)}",
        f"- Entry gates: {sum(1 for gate in gates if gate.gate_type == 'entry')}",
        f"- Exit gates: {sum(1 for gate in gates if gate.gate_type == 'exit')}",
        f"- Facilities: {len(facilities)}",
        f"- Persons: {len(people)}",
        f"- Behavior variant configs: {len(behavior_variants()) if params.write_variants else 0}",
        "",
        "## Generated Files",
        "",
    ]
    for path in generated_files:
        lines.append(f"- `{path.relative_to(params.out)}`")
    lines.extend(
        [
            "",
            "## Limitations",
            "",
            "- No MATSim runtime compatibility has been tested.",
            "- No behavior replanning config has been generated.",
            "- No SUMO or MATSim simulation has been run.",
            "",
        ]
    )
    (params.out / "manifests" / "scenario_manifest.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def validate_written_network_package(
    params: ScenarioParams,
    nodes: list[Node],
    links: list[Link],
    micro_links: list[Link],
    gates: list[Gate],
) -> list[str]:
    network_path = params.out / "inputs" / "network.xml"
    tree = ET.parse(network_path)
    root = tree.getroot()
    written_nodes = root.findall("./nodes/node")
    written_links = root.findall("./links/link")
    if len(written_nodes) != len(nodes):
        raise SystemExit("Written network node count mismatch.")
    if len(written_links) != len(links):
        raise SystemExit("Written network link count mismatch.")

    network_link_ids = {link.link_id for link in links}
    for link in micro_links:
        if link.link_id not in network_link_ids:
            raise SystemExit(f"Micro-region link missing from network: {link.link_id}")
    for gate in gates:
        if gate.link_id not in network_link_ids:
            raise SystemExit(f"Boundary gate link missing from network: {gate.link_id}")

    return [
        "# Synthetic City Network Validation Report",
        "",
        "Status: passed.",
        "",
        f"- Parsed XML: `{network_path}`",
        f"- Nodes: {len(written_nodes)}",
        f"- Directed links: {len(written_links)}",
        f"- Micro-region links checked: {len(micro_links)}",
        f"- Boundary gates checked: {len(gates)}",
        "- Population/config validation: not applicable in this milestone.",
        "- MATSim run validation: not performed.",
        "",
    ]


def validate_written_scenario_skeleton(
    params: ScenarioParams,
    nodes: list[Node],
    links: list[Link],
    micro_links: list[Link],
    gates: list[Gate],
    facilities: list[Facility],
    people: list[Person],
) -> list[str]:
    network_lines = validate_written_network_package(params, nodes, links, micro_links, gates)
    parsed_counts: dict[str, int] = {}
    for name, rel_path in {
        "facilities": "inputs/facilities.xml",
        "population": "inputs/population.xml",
        "vehicles": "inputs/vehicles.xml",
        "config": "inputs/config.xml",
    }.items():
        ET.parse(params.out / rel_path)
        parsed_counts[name] = 1

    facility_ids = {facility.facility_id for facility in facilities}
    population_root = ET.parse(params.out / "inputs" / "population.xml").getroot()
    person_nodes = population_root.findall("./person")
    if len(person_nodes) != len(people):
        raise SystemExit("Written population person count mismatch.")
    for act in population_root.findall(".//act"):
        facility_id = act.attrib.get("facility")
        if facility_id and facility_id not in facility_ids:
            raise SystemExit(f"Population references missing facility: {facility_id}")

    facilities_root = ET.parse(params.out / "inputs" / "facilities.xml").getroot()
    facility_nodes = facilities_root.findall("./facility")
    if len(facility_nodes) != len(facilities):
        raise SystemExit("Written facility count mismatch.")

    config_root = ET.parse(params.out / "inputs" / "config.xml").getroot()
    for param in config_root.findall(".//param"):
        value = param.attrib.get("value", "")
        if value.startswith("inputs/") and not (params.out / value).exists():
            raise SystemExit(f"Config input path does not exist: {value}")
        if "04_simulation_assets" in value and "outputDirectory" in param.attrib.get("name", ""):
            raise SystemExit("Config output path must not point inside 04_simulation_assets.")

    variant_ids: list[str] = []
    if params.write_variants:
        for variant in behavior_variants():
            variant_path = variant_config_path(params, variant)
            variant_root = ET.parse(variant_path).getroot()
            parsed_variant = {
                param.attrib.get("name"): param.attrib.get("value")
                for param in variant_root.findall(".//module[@name='strategy']/param")
            }
            if parsed_variant.get("behaviorVariant") != variant["id"]:
                raise SystemExit(f"Behavior variant mismatch in {variant_path}")
            for name in ("routeChoice", "departureTimeChoice", "modeChoice"):
                if parsed_variant.get(name) != variant[name]:
                    raise SystemExit(f"{name} mismatch in {variant_path}")
            for param in variant_root.findall(".//module[@name='inputFiles']/param"):
                value = param.attrib.get("value", "")
                if value.startswith("inputs/") and not (params.out / value).exists():
                    raise SystemExit(f"Variant config input path does not exist: {value}")
            variant_ids.append(variant["id"])

    return [
        "# Synthetic City Scenario Skeleton Validation Report",
        "",
        "Status: passed.",
        "",
        *network_lines[4:9],
        f"- Facilities parsed: {len(facility_nodes)}",
        f"- Persons parsed: {len(person_nodes)}",
        f"- Vehicles XML parsed: {parsed_counts['vehicles'] == 1}",
        f"- Config XML parsed: {parsed_counts['config'] == 1}",
        f"- Behavior variant configs parsed: {len(variant_ids)}",
        "- Population facility references: passed.",
        "- Config input path references: passed.",
        "- Behavior variant strategy flags: passed." if params.write_variants else "- Behavior variant strategy flags: not generated.",
        "- MATSim run validation: not performed.",
        "- MATSim runtime/schema validation: not performed.",
        "",
    ]


def write_validation_report(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines), encoding="utf-8")


def write_report(params: ScenarioParams, outputs: list[Path]) -> str:
    scope = (
        "scenario_skeleton_without_runtime_validation"
        if params.write_scenario_skeleton
        else "network_and_mapping_only"
    )
    lines = [
        "Synthetic MATSim city generation",
        f"scenario_id: {params.scenario_id}",
        f"generated_scope: {scope}",
        "mat_sim_run_performed: false",
        "generated_files:",
    ]
    for path in outputs:
        lines.append(f"  {path}")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    params = build_params(args)
    nodes = build_grid_nodes(params)
    links = build_grid_links(params, nodes)
    validate_topology(params, nodes, links)
    micro_links, gates = mark_micro_region(params, links)
    if params.dry_run:
        print(dry_run_report(params, nodes, links, micro_links, gates))
        return 0

    if params.write_scenario_skeleton:
        outputs = write_scenario_skeleton_package(params, nodes, links, micro_links, gates)
    else:
        outputs = write_network_package(params, nodes, links, micro_links, gates)
    print(write_report(params, outputs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
