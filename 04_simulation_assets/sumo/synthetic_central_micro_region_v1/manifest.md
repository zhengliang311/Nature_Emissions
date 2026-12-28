# Synthetic Central Micro-Region SUMO Network

Status: plain SUMO network generated; net.xml is produced by netconvert.

Purpose: minimal SUMO micro-network matching MATSim synthetic central micro-region link ids.

Files:

- `plain/nodes.nod.xml`
- `plain/edges.edg.xml`
- `synthetic_central_micro_region.net.xml`

Counts:

- Micro-region directed edges: 32
- bottleneck: 2
- downstream_exit: 12
- internal: 6
- upstream_approach: 12

Build command:

```powershell
& 'D:\Sumo\bin\netconvert.exe' --node-files .\04_simulation_assets\sumo\synthetic_central_micro_region_v1\plain\nodes.nod.xml --edge-files .\04_simulation_assets\sumo\synthetic_central_micro_region_v1\plain\edges.edg.xml --output-file .\04_simulation_assets\sumo\synthetic_central_micro_region_v1\synthetic_central_micro_region.net.xml
```
