param(
    [string]$ProjectRoot = "F:\migrated_from_C\Users\erzhu419\Nature_Emissions_cpu1_d159583_20260605_115807",
    [string]$PythonExe = "C:\Users\erzhu419\miniconda3\python.exe",
    [string]$DuarouterExe = "C:\Users\erzhu419\sumo_local_1_25\Sumo\bin\duarouter.exe",
    [string]$SumoExe = "C:\Users\erzhu419\sumo_local_1_25\Sumo\bin\sumo.exe"
)

$ErrorActionPreference = "Stop"

Set-Location -LiteralPath $ProjectRoot

$candidate = "-1079247911"
$safeCandidate = "m1079247911"
$matsimCutout = "05_experiment_runs\phase3_open_berlin_outside_mitte_cutout_1079247911_v1"
$osmCutout = "05_experiment_runs\phase3_open_berlin_outside_mitte_osm_cutout_1079247911_v1"
$gateOutput = "05_experiment_runs\phase3_open_berlin_outside_mitte_osm_strategy_gate_1079247911_v1"

$osmNet = Join-Path $osmCutout "sumo\$safeCandidate`_osm_derived.net.xml"
$matsimNet = Join-Path $matsimCutout "$safeCandidate`_matsim_derived_cutout.net.xml"
$routeSlice = Join-Path $matsimCutout "selected_cluster_route_slice.csv"
$nearestTable = Join-Path $osmCutout "qa\osm_cutout_nearest_edges_to_$safeCandidate.csv"
$baseRoute = Join-Path $osmCutout "routes\selected_cluster_osm_routed_human_local_target_window.rou.xml"
$clusterDefinition = Join-Path $osmCutout "cluster_definition_local_target_window.csv"

& $PythonExe `
    "scripts\real_road_mapping\build_open_berlin_osm_routed_slice.py" `
    --target-matsim-link-id=$candidate `
    --osm-target-edge-id="-1134445169#1" `
    --osm-net=$osmNet `
    --matsim-derived-net=$matsimNet `
    --route-slice=$routeSlice `
    --nearest-table=$nearestTable `
    --output-dir=$osmCutout `
    --duarouter=$DuarouterExe `
    --route-scope=local_target_window `
    --local-upstream-osm-edge="-1145125736" `
    --local-downstream-osm-edge="9896647#5" `
    --target-only-sink-osm-edge="9896647#5"

$clusterRows = @(
    "sumo_edge_id,cluster_role,cluster_order,slice_count,notes",
    "-1145125736,upstream,-1,11,local upstream gate into bridge/narrow-passage target window",
    "-1134445169#1,cluster,0,11,OSM edge matched to Open Berlin MATSim target -1079247911",
    "9896647#5,downstream,1,11,local downstream gate after target edge"
)
[System.IO.File]::WriteAllLines(
    (Resolve-Path -LiteralPath (Split-Path -Parent $clusterDefinition)).Path + "\" + (Split-Path -Leaf $clusterDefinition),
    $clusterRows,
    [System.Text.UTF8Encoding]::new($false)
)

$projectRootAbs = (Get-Location).Path
$osmNetAbs = (Resolve-Path -LiteralPath $osmNet).Path
$baseRouteAbs = (Resolve-Path -LiteralPath $baseRoute).Path
$routeSliceAbs = (Resolve-Path -LiteralPath $routeSlice).Path
$clusterDefinitionAbs = (Resolve-Path -LiteralPath $clusterDefinition).Path
$gateOutputAbs = Join-Path $projectRootAbs $gateOutput

& $PythonExe `
    "scripts\real_road_mapping\run_real_road_hybrid_strategy_gate.py" `
    --sumo-binary=$SumoExe `
    --sumo-tools="C:\Users\erzhu419\sumo_local_1_25\Sumo\tools" `
    --net-file=$osmNetAbs `
    --base-route=$baseRouteAbs `
    --route-slice=$routeSliceAbs `
    --cluster-definition=$clusterDefinitionAbs `
    --output-dir=$gateOutputAbs `
    --strategies=human_baseline,trip_wide_mild_eco_weaker,trip_wide_mild_eco_balanced `
    --penetration-rates=0.25,1.00 `
    --begin=64200 `
    --end=75000 `
    --no-control-trace

Write-Host "completed_gate=$gateOutput"
