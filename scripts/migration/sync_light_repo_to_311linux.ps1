param(
    [string]$ProjectRoot = "E:\papers\Nature_Emissions",
    [string]$TargetHost = "server3112080",
    [string]$CentralRoot = "/home/zhengliang/Nature_Emissions_Central"
)

$ErrorActionPreference = "Stop"

$items = @(
    ".git",
    ".gitignore",
    "README.md",
    "00_literature_sources",
    "01_research_package",
    "02_execution_plan",
    "03_experiment_design",
    "04_simulation_assets",
    "06_figures_and_tables",
    "07_manuscript_materials",
    "99_archive",
    "scripts",
    "tools"
)

Write-Host "This script copies the lightweight project layer only."
Write-Host "It intentionally excludes 05_experiment_runs raw outputs."
Write-Host "ProjectRoot=$ProjectRoot"
Write-Host "TargetHost=$TargetHost"
Write-Host "CentralRoot=$CentralRoot"

foreach ($item in $items) {
    $src = Join-Path $ProjectRoot $item
    if (-not (Test-Path -LiteralPath $src)) {
        Write-Warning "Skipping missing item: $item"
        continue
    }
    $target = "$TargetHost:$CentralRoot/repo/Nature_Emissions/"
    Write-Host "scp -r `"$src`" `"$target`""
    scp -r $src $target
}

Write-Host "Lightweight repo sync complete."
