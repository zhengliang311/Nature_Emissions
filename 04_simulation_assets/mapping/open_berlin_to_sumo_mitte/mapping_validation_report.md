# Mapping Validation Report

Status: first-pass coordinate screening plus visual geometry QA.

What passed:

- Open Berlin MATSim network and SUMO Berlin-Mitte route footprint can be placed in a common EPSG:25832 coordinate frame.
- The script generated candidate SUMO edges, MATSim links, boundary gates, and bottleneck rows.
- Nearest MATSim matches prioritize `car`/`truck` links to avoid snapping SUMO road edges to PT-only links.
- Visual overlays have been generated and inspected. No gross coordinate-system mismatch is visible.
- The provisional primary bottleneck cluster (`bn_0001`-`bn_0004`) lies on a coherent road corridor with sub-15 m nearest-road matching distances.
- A topology-aware route-gate trace has been generated. The primary 4-edge cluster is traversed by 14,153 of 357,978 parsed SUMO route records.
- Fallback candidate `bn_0018` is available if the primary cluster cannot be cleanly sliced into a real-road micro test.
- The output is reproducible from local-only raw assets and tracked script/config notes.

What is not yet validated:

- nearest-link matches are geometric proximity only, not topology-aware conflation;
- boundary gate directions are inferred from a bounding box, not from route entry/exit events;
- bottleneck candidates use exposure and static speed/lane metadata, not observed Open Berlin delay or SUMO spillback;
- boundary gates are still summarized from route starts/ends and immediate upstream/downstream edges; they still need conversion into a final SUMO demand-slice recipe.

Next validation step:

Prepare the first real-road demand-slice recipe for the selected cluster, using the traced entry/exit and immediate upstream/downstream edges. Then run only a small human/protected SUMO sample before any MATSim B1/B2/B3 reinjection.
