# Open Berlin To SUMO Berlin-Mitte Micro-Region Definition

Status: first-pass footprint from local Berlin-Mitte SUMO route assets.

Definition used in this version:

```text
micro_region = transformed footprint of SUMO edges used by mitte.rou.gz and mitte_bus.rou.xml
buffer = 250 m around transformed active-edge midpoints
```

This is not yet the final publication micro-region. It is a reproducible engineering footprint for matching Open Berlin links to the local SUMO cutout.

EPSG:25832 bounding box:

```text
min_x=795360.84
min_y=5824778.08
max_x=802926.63
max_y=5831046.96
```

Approximate WGS84 bounding box:

```text
west=13.351414
south=52.493000
east=13.468223
north=52.545041
```

Current counts:

- SUMO route records parsed: 357978
- active SUMO edges with geometry: 4214 / 4214
- Open Berlin MATSim links inside first-pass bbox: 9698
