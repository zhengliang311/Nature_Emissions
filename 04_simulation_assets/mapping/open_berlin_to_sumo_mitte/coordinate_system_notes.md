# Coordinate System Notes

Status: first-pass coordinate alignment for Open Berlin to SUMO Berlin-Mitte mapping.

Open Berlin emitted MATSim network CRS:

```text
EPSG:25832
```

SUMO net location:

```text
projParameter=+proj=utm +zone=33 +ellps=WGS84 +datum=WGS84 +units=m +no_defs
origBoundary=13.122591,52.383149,13.502221,52.618113
```

The mapping script transforms SUMO network coordinates by removing SUMO `netOffset`, interpreting the result in the SUMO UTM Zone 33 WGS84 projection, then transforming to MATSim EPSG:25832.

This is suitable for first-pass candidate screening. Final boundary gates still require visual QA or a stricter geometry matcher.
