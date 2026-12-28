# Geofabrik Berlin OSM Source

Status: downloaded locally for Tier-3a SUMO cutout generation. The raw PBF is
an external data asset and should not be committed to git.

## Source

- provider: Geofabrik Download Server
- region: Berlin
- file: `berlin-latest.osm.pbf`
- local path: `04_simulation_assets/osm_sources/geofabrik_berlin/berlin-latest.osm.pbf`
- reported size on Geofabrik page: about `93 MB`
- Geofabrik page status checked: `2026-06-30`
- Geofabrik metadata: data up to `2026-06-29T20:21:28Z`

## Integrity

```text
downloaded file MD5: a046dbc7bc0aea02547e0afb57e904d7
md5 file content:    a046dbc7bc0aea02547e0afb57e904d7  berlin-latest.osm.pbf
```

## Use In Pipeline

This source replaces fragile public Overpass requests for Tier-3a cutout
generation. The reproducible route is:

```text
Geofabrik Berlin PBF
    -> scripts/real_road_mapping/extract_osm_bbox_from_pbf.py
    -> bbox OSM XML
    -> SUMO netconvert
    -> geometry parity QA
    -> local route-gate
    -> SUMO human/control smoke
```

The raw `.osm.pbf` and `.osm.xml` extracts are data assets, not manuscript
source files. Commit only scripts, reports and small metadata files.
